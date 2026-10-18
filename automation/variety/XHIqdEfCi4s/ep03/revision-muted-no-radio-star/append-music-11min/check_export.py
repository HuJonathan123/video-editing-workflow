from pathlib import Path
import datetime as dt
import hashlib
import json
import re
import subprocess
import numpy as np
import soundfile as sf
from PIL import Image,ImageDraw,ImageFont

HERE=Path(__file__).resolve().parent
VIDEO=HERE/'ep03-local-11min-music.mp4'
BASE=HERE.parent/'preview.mp4'
def probe(path):
    return json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(path)]))

info=probe(VIDEO);base_info=probe(BASE);tail=probe(HERE/'music-cta-11min.mp4')
v=next(s for s in info['streams'] if s['codec_type']=='video')
a=next(s for s in info['streams'] if s['codec_type']=='audio')
base_v=next(s for s in base_info['streams'] if s['codec_type']=='video')
duration=float(info['format']['duration']);base_duration=float(base_info['format']['duration'])
assert (v['width'],v['height'])==(1920,1080)
assert v['r_frame_rate']=='30/1' and a['channels']==2 and a['sample_rate']=='48000'
assert abs(float(tail['format']['duration'])-660)<.08
assert abs(duration-base_duration-660)<.2
with (HERE/'full-decode-check.log').open('w') as log:
    result=subprocess.run(['ffmpeg','-hide_banner','-nostats','-i',str(VIDEO),'-af','volumedetect','-f','null','-'],stdout=log,stderr=subprocess.STDOUT)
assert result.returncode==0
log=(HERE/'full-decode-check.log').read_text()
assert not re.search(r'error while decoding|invalid data found|corrupt decoded frame|non.monoton',log,re.I)
peak=float(re.findall(r'max_volume: ([\-0-9.]+) dB',log)[-1]);assert peak<=0
renderlog=(HERE/'tail-render.log').read_text()
assert not re.search(r'Missing glyph|failed to find.*(?:glyph|font)|fontselect:.*failed',renderlog,re.I)
assert '\\pos(960,540)' in (HERE/'cta.ass').read_text()

# Compare the compressed picture data, ignoring repeated codec headers that
# concat may insert. This verifies that all original video frames were copied.
def picture_hash(path,frames=None):
    args=['ffmpeg','-hide_banner','-loglevel','error','-i',str(path),'-map','0:v:0','-an','-c:v','copy',
          '-bsf:v','h264_mp4toannexb,filter_units=remove_types=6|7|8|9']
    if frames:args+=['-frames:v',str(frames)]
    args+=['-f','hash','-hash','sha256','-']
    return subprocess.check_output(args,text=True).strip()
original_picture_hash=picture_hash(BASE)
prefix_picture_hash=picture_hash(VIDEO,int(base_v['nb_frames']))
assert original_picture_hash==prefix_picture_hash,'Original picture payload changed'

def peak_at(start,end):
    raw=subprocess.check_output(['ffmpeg','-v','error','-ss',str(start),'-i',str(VIDEO),'-t',str(end-start),'-vn','-ac','2','-ar','48000','-f','f32le','pipe:1'])
    samples=np.frombuffer(raw,dtype='<f4');return float(np.max(np.abs(samples)))
mute_checks=[]
for begin,end in [(319,395.5),(471.2,481.1)]:
    value=peak_at(begin,end);assert value<.0001
    mute_checks.append({'start':begin,'end':end,'peak':value,'pass':True})
music_checks=[]
for relative in [6,60,150,270,390,510,630]:
    value=peak_at(base_duration+relative,base_duration+relative+4);assert value>.005
    music_checks.append({'tail_seconds':relative,'peak':value,'pass':True})
with sf.SoundFile(HERE/'original-instrumental-11min.wav') as f:
    assert f.frames==660*48000 and f.channels==2 and f.samplerate==48000

times=[3,327,545,base_duration-.1,base_duration+.3,base_duration+60,base_duration+330,duration-.7]
sheet=Image.new('RGB',(1920,2320),'#111111');draw=ImageDraw.Draw(sheet)
font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',24)
(HERE/'final-stills').mkdir(exist_ok=True)
for i,t in enumerate(times):
    path=HERE/'final-stills'/f'{t:.3f}.jpg'
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-ss',str(t),'-i',str(VIDEO),'-frames:v','1',str(path)],check=True)
    x=i%2*960;y=i//2*580;sheet.paste(Image.open(path).resize((960,540)),(x,y+40));draw.text((x+12,y+6),f'{t:.3f} sec',font=font,fill='white')
sheet.save(HERE/'final-proof.jpg',quality=95)
report={
    'checked_at':dt.datetime.now(dt.timezone.utc).isoformat(),'technical_pass':True,
    'duration_seconds':duration,'appended_music_seconds':660,'dimensions':[1920,1080],
    'fps':30,'sample_rate':48000,'channels':2,'max_volume_dbfs':peak,
    'full_export_decode_pass':True,'original_video_payload_unchanged':True,
    'original_picture_payload_hash':original_picture_hash,
    'original_muted_ranges_still_silent':mute_checks,'appended_music_spot_checks':music_checks,
    'output_sha256':hashlib.sha256(VIDEO.read_bytes()).hexdigest(),
    'visual_review_pending':True,'human_listening':False,'uploaded':False,
}
(HERE/'quality.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(report,ensure_ascii=False),flush=True)
