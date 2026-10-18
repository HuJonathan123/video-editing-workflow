"""Original, deterministic instrumental arrangement. No sampled recordings."""
from pathlib import Path
import wave
import numpy as np
SR=48000
DURATION=20.0
DROP=9.3
rng=np.random.default_rng(1015)
y=np.zeros((int(SR*DURATION),2),dtype=np.float64)
def add(x,start,gain=1,pan=0):
 i=round(start*SR)
 if i<0: x=x[-i:];i=0
 n=min(len(x),len(y)-i)
 if n<=0:return
 y[i:i+n,0]+=x[:n]*gain*np.sqrt((1-pan)/2)
 y[i:i+n,1]+=x[:n]*gain*np.sqrt((1+pan)/2)
def env(t,decay):return (1-np.exp(-t*600))*np.exp(-t/decay)
def tone(freq,dur,kind='pluck'):
 t=np.arange(round(SR*dur))/SR
 if kind=='bass':return np.tanh(1.5*np.sin(2*np.pi*freq*t)+.35*np.sin(4*np.pi*freq*t))*env(t,.22)
 return (np.sin(2*np.pi*freq*t)+.32*np.sin(4*np.pi*freq*t)+.12*np.sin(8*np.pi*freq*t))*env(t,.16)
def kick(at,gain=1):
 t=np.arange(int(SR*.45))/SR
 phase=2*np.pi*(47*t+110*.022*(1-np.exp(-t/.022)))
 x=np.sin(phase)*np.exp(-t/.10)+rng.normal(0,.11,len(t))*np.exp(-t/.004)
 add(x,at,.75*gain)
def hat(at,gain=.13,open_=False):
 dur=.18 if open_ else .055
 t=np.arange(int(SR*dur))/SR;n=rng.normal(0,1,len(t));n=np.r_[0,np.diff(n)]
 add(n*np.exp(-t/(.04 if open_ else .012)),at,gain,(-.3 if int(at*10)%2 else .3))
def snare(at,gain=.30):
 t=np.arange(int(SR*.22))/SR;n=rng.normal(0,1,len(t));n=np.r_[0,np.diff(n)]
 add((n*.45+np.sin(2*np.pi*185*t)*.3)*env(t,.045),at,gain)
def impact(at,gain=.65):
 kick(at,gain)
 t=np.arange(int(SR*.8))/SR;n=rng.normal(0,1,len(t));n=np.r_[0,np.diff(n)]
 add(n*np.exp(-t/.17),at,.12*gain)
# F minor pulse / octave motif; restrained first act, full rhythm after the goal.
bpm=144;beat=60/bpm
roots=[43.6535,34.6478,51.9131,38.8909]
for at in np.arange(0,DROP-.35,beat/2):
 k=round(at/(beat/2));f=[349.228,415.305,523.251,698.456][k%4]
 add(tone(f,.38),at,.065 if at<5 else .085, .25 if k%2 else -.25)
 if k%2==0:kick(at,.28)
 hat(at,.025+(at/DROP)*.025)
# Broad, quiet sustained harmony.
for start in [0,3.2,6.4,9.3,12.7,16.0]:
 t=np.arange(round(SR*3.4))/SR
 chord=sum(np.sin(2*np.pi*f*t) for f in [174.614,207.652,261.626])/3
 e=np.minimum(1,t/.4)*np.minimum(1,(3.4-t)/.6)
 add(chord*e,start,.055)
# Rising filtered noise and tom roll, with a brief gap before impact.
t=np.arange(int(SR*1.65))/SR
rise=rng.normal(0,1,len(t));rise=np.convolve(rise,np.ones(7)/7,'same')
add(rise*(t/1.65)**2,DROP-1.8,.11)
for k,at in enumerate(np.arange(DROP-1.5,DROP-.16,beat/4)):
 snare(at,.06+.018*k)
# Goal downbeat. Driving halftime drums and bass follow.
for k,at in enumerate(np.arange(DROP,DURATION,beat/2)):
 bar=(k//16)%4;root=roots[bar]
 if k%8 in (0,3,6):kick(at,.85)
 if k%8==4:snare(at,.7)
 hat(at,.07, k%8==7)
 if k%2==0:add(tone(root,.40,'bass'),at,.28)
 semitones=[24,31,27,24,22,27,31,34]
 f=root*2**(semitones[k%8]/12)
 add(tone(f,.32),at,.075,.35 if k%2 else -.35)
impact(DROP,1.15)
impact(12.7,.55)
impact(14.1,.50)
# A short button ending underneath the frozen final reaction.
impact(18.15,.65)
fade=np.ones(len(y));end=18.8
fade[np.arange(len(y))/SR>end]=0
m=(np.arange(len(y))/SR>18.45)&(np.arange(len(y))/SR<=end)
fade[m]=(end-np.arange(len(y))[m]/SR)/.35
y*=fade[:,None]
y=np.tanh(y*1.2)
y*=.88/max(.01,np.max(np.abs(y)))
out=Path(__file__).parent/'original-comeback-144bpm.wav'
with wave.open(str(out),'wb') as f:
 f.setnchannels(2);f.setsampwidth(2);f.setframerate(SR);f.writeframes((y*32767).astype('<i2').tobytes())
print(out)
