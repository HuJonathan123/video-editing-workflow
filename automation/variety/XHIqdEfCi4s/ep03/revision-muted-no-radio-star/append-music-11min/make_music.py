"""AI-composed, seeded instrumental arrangement, synthesized locally.

No music-generation model, external API, sampled recording or existing melody
is used. The AI-authored score and synthesis are reproducible from the seed.
"""
from pathlib import Path
import datetime as dt
import json
import secrets
import numpy as np
import soundfile as sf

HERE=Path(__file__).resolve().parent
SR=48000
DURATION=660
BPM=96
BEAT=60/BPM
BAR=4*BEAT
SEED=secrets.randbits(32)
rng=np.random.default_rng(SEED)
y=np.zeros((round(SR*DURATION),2),dtype=np.float32)
score=[]
cache={}

def hz(note):return 440*2**((note-69)/12)

def add(x,at,gain=1,pan=0):
    i=round(at*SR)
    if i<0:x=x[-i:];i=0
    n=min(len(x),len(y)-i)
    if n<=0:return
    y[i:i+n,0]+=x[:n]*gain*np.sqrt((1-pan)/2)
    y[i:i+n,1]+=x[:n]*gain*np.sqrt((1+pan)/2)

def tone(note,duration,kind):
    key=(note,round(duration,3),kind)
    if key in cache:return cache[key]
    t=np.arange(round(duration*SR),dtype=np.float32)/SR
    f=hz(note)
    if kind=='pad':
        x=(np.sin(2*np.pi*f*t)+.22*np.sin(2*np.pi*f*1.0015*t)+.12*np.sin(4*np.pi*f*t))/1.34
        envelope=np.minimum(1,t/.3)*np.minimum(1,np.maximum(0,(duration-t)/.7))
    elif kind=='keys':
        mod=.9*np.sin(2*np.pi*f*2*t)*np.exp(-t/.14)
        x=np.sin(2*np.pi*f*t+mod)+.12*np.sin(4*np.pi*f*t)
        envelope=(1-np.exp(-t*250))*np.exp(-t/.55)*np.minimum(1,np.maximum(0,(duration-t)/.1))
    elif kind=='bass':
        x=np.tanh(1.2*np.sin(2*np.pi*f*t)+.12*np.sin(4*np.pi*f*t))
        envelope=(1-np.exp(-t*120))*np.exp(-t/.48)*np.minimum(1,np.maximum(0,(duration-t)/.12))
    else:
        x=np.sin(2*np.pi*f*t)+.13*np.sin(2*np.pi*f*3*t)*np.exp(-t/.12)
        envelope=(1-np.exp(-t*190))*np.exp(-t/.32)*np.minimum(1,np.maximum(0,(duration-t)/.08))
    value=(x*envelope).astype(np.float32)
    cache[key]=value
    return value

def note(n,at,length,kind,gain,pan):
    add(tone(n,length,kind),at,gain,pan)
    if kind in ['keys','bell']:
        add(tone(n,length,kind),at+BEAT*.75,gain*.13,-pan)
        add(tone(n,length,kind),at+BEAT*1.5,gain*.045,pan)
    score.append({'midi':int(n),'start':round(at,4),'duration':length,'instrument':kind,'gain':round(gain,4),'pan':round(pan,3)})

def kick(at,gain):
    t=np.arange(round(SR*.36),dtype=np.float32)/SR
    x=np.sin(2*np.pi*(46*t+72*.024*(1-np.exp(-t/.024))))*np.exp(-t/.085)
    add(x,at,gain)

def brush(at,gain,pan):
    t=np.arange(round(SR*.18),dtype=np.float32)/SR
    noise=rng.normal(0,1,len(t)).astype(np.float32)
    noise=(noise+np.roll(noise,1)+np.roll(noise,2))/3
    add((noise*.65+.14*np.sin(2*np.pi*175*t))*np.exp(-t/.035)*(1-np.exp(-t*1000)),at,gain,pan)

def hat(at,gain,pan):
    t=np.arange(round(SR*.055),dtype=np.float32)/SR
    noise=rng.normal(0,1,len(t)).astype(np.float32)
    add(np.r_[0,np.diff(noise)]*np.exp(-t/.010),at,gain,pan)

chords=[
    {'root':45,'voicing':[57,60,64,67]},
    {'root':41,'voicing':[57,60,64,65]},
    {'root':48,'voicing':[55,59,60,64]},
    {'root':43,'voicing':[55,59,62,64]},
    {'root':50,'voicing':[57,60,62,65]},
    {'root':45,'voicing':[55,60,64,69]},
]
progressions=[[0,1,2,3],[1,2,0,3],[0,4,1,3],[2,3,0,1]]
scale=np.array([60,62,64,67,69,72,74,76,79])
phrase_motifs={}
for phrase in range(33):
    # Repeated contour with fresh rhythmic rests and phrase endings.
    contour=np.array([0,2,3,2,1,3,2,0])+int(rng.integers(0,3))
    contour=np.clip(contour+rng.choice([-1,0,0,0,1],8),0,len(scale)-1)
    phrase_motifs[phrase]=scale[contour].tolist()

sections=[]
for bar in range(264):
    at=bar*BAR
    phrase=bar//8
    section=bar//32
    prog=progressions[section%len(progressions)]
    chord=chords[prog[(bar//2)%4]]
    intro=bar<8
    breakdown=136<=bar<152 or 72<=bar<88
    outro=bar>=248
    intensity=.55 if intro or breakdown else .75 if outro else 1.0
    if bar%32==0:sections.append({'start':at,'bar':bar,'variant':section,'intensity':intensity})
    for j,n in enumerate(chord['voicing']):
        note(n,at+j*.011,BAR+.55,'pad',.034*intensity,(-.5,-.18,.18,.5)[j])
    if not intro:
        bass_offsets=[0,1.75,2.5] if bar%4!=3 else [0,1.5,3]
        for b in bass_offsets:
            note(chord['root']+(12 if b==3 and bar%8==7 else 0),at+b*BEAT,.62,'bass',.15*intensity,0)
    # Syncopated electric keys; different voicing emphasis on each bar.
    offsets=[.5,2.25] if breakdown else [0,.75,1.5,2.75]
    for k,b in enumerate(offsets):
        if intro and bar<4 and k%2:continue
        n=chord['voicing'][(bar+k)%4]+12
        note(n,at+b*BEAT,.85,'keys',float(rng.uniform(.045,.068))*intensity,float(rng.uniform(-.35,.35)))
    if not intro and not breakdown:
        for beat in [0,2,3.5] if bar%4==3 else [0,2]:kick(at+beat*BEAT,.20*intensity)
        for beat in [1,3]:brush(at+beat*BEAT+float(rng.uniform(-.008,.008)),.075*intensity,.12)
        for k in range(8):
            if outro and k%2:continue
            hat(at+k*.5*BEAT+(.014 if k%2 else 0),float(rng.uniform(.013,.025))*intensity,(-.35 if k%2 else .35))
    # Melody leaves alternate bars and section openings room to breathe.
    melody_active=8<=bar<248 and bar%8 not in [0,7] and not (breakdown and bar%2)
    if melody_active:
        motif=phrase_motifs[phrase]
        for k,b in enumerate([.5,1.5,2.25,3.25]):
            if rng.random()<.24:continue
            n=motif[(bar%8+k)%8]
            if section%3==2:n-=12
            note(n,at+b*BEAT,.75,'bell',float(rng.uniform(.040,.060))*intensity,float(rng.uniform(-.22,.22)))

# Gentle final chord and controlled beginning/end, without a sudden loud tail.
for n in [57,60,64,69]:note(n,650,7,'pad',.035,0)
y=np.tanh(y*.95)
peak=float(np.max(np.abs(y)))
y*=.72/max(peak,.001)
fade_in=np.minimum(1,np.arange(4*SR,dtype=np.float32)/(4*SR))
fade_out=np.linspace(1,0,8*SR,dtype=np.float32)
y[:len(fade_in)]*=fade_in[:,None]
y[-len(fade_out):]*=fade_out[:,None]
raw=HERE/'original-instrumental-raw.wav'
sf.write(raw,y,SR,subtype='PCM_24')
manifest={
    'created_at':dt.datetime.now(dt.timezone.utc).isoformat(),
    'description':'原创轻快器乐：电钢琴、柔和合成器、贝斯及轻鼓组；随机变化的旋律与段落。',
    'generation_method':'AI-authored score and local procedural synthesis; no trained audio-generation model used',
    'seed':SEED,'duration_seconds':DURATION,'tempo_bpm':BPM,'bars':264,
    'sample_rate':SR,'channels':2,'external_calls':0,'paid_services':False,
    'samples_used':False,'existing_music_recordings_used':False,
    'note_events':len(score),'sections':sections,'score_file':'score.json',
    'subjective_human_listening':False,
}
(HERE/'score.json').write_text(json.dumps(score,ensure_ascii=False)+'\n')
(HERE/'music-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(manifest,ensure_ascii=False),flush=True)
