"""New Kai Outlast event: in-picture watermark, kinetic captions and impact edits."""
from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'automation'))
import pipeline as p
SOURCE=ROOT/'automation/research/run-20261015-0900/kai-scare-context.mp4'
sections=[(8.8,11.0,'split'),(15.2,18.7,'split'),(18.7,22.2,'face'),(24.4,26.4,'face'),(41.0,45.4,'face')]
D=16.3
ass='''[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: EN,Arial Black,98,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,1,0,0,0,100,100,-1,0,1,7,4,5,0,0,0,1
Style: ZH,Heiti TC,68,&H0000EAFF,&H00FFFFFF,&H00000000,&H80000000,1,0,0,0,100,100,1,0,1,5,3,5,0,0,0,1
Style: Meme,Arial Black,120,&H005C4CFF,&H00FFFFFF,&H00000000,&H80000000,1,0,0,0,100,100,-2,0,1,8,4,5,0,0,0,1
Style: Watermark,Arial,46,&HA6FFFFFF,&HA6FFFFFF,&HD0000000,&HE0000000,1,0,0,0,100,100,1,0,1,1,0,5,0,0,0,1
Style: Credit,Arial,24,&H60FFFFFF,&H00FFFFFF,&H80000000,&HA0000000,0,0,0,0,100,100,1,0,1,1,0,5,0,0,0,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''
def event(a,b,style,text,layer=3):
 global ass
 ass+=f'Dialogue: {layer},{p.stamp(a,True)},{p.stamp(b,True)},{style},,0,0,0,,{text}\n'
def pop(x,y,tilt=0,size=135):
 return r'{\pos(%s,%s)\frz%s\fscx%s\fscy%s\t(0,110,\fscx100\fscy100\frz0)}'%(x,y,tilt,size,size)
def caption(a,b,en,zh,y=1290,red=False):
 event(a,b,'EN',pop(540,y,-3)+(r'{\c&H005C4CFF&}' if red else '')+en)
 event(a,b,'ZH',pop(540,y+125,2,115)+zh)
# Editorial hooks are marked by asterisks; timed speech below is kept separate.
event(0,1.65,'EN',pop(540,1090,-3)+r'ONE {\c&H0000EAFF&}DOOR.')
event(0,1.65,'ZH',pop(540,1210,2,115)+'一扇門而已…')
event(2.2,3.55,'EN',pop(540,1130,3)+r'{\fs83}*TOO QUIET*')
event(2.2,3.55,'ZH',pop(540,1240,-2,115)+'＊安靜得不對勁＊')
event(4.82,5.6,'Meme',pop(540,1140,-7,160)+'?!')
event(5.7,7.5,'Meme',pop(540,1340,6,150)+'*PANIC*')
event(5.7,7.5,'ZH',pop(540,1470,-4,120)+'＊直接嚇飛＊')
caption(9.2,10.15,"I'M {\\c&H005C4CFF&}NOT",'我不玩了！',1310)
caption(10.15,11.2,'DOING THIS!','真的不玩了！',1310,True)
caption(11.2,11.7,'BRO…','兄弟…',1310)
caption(11.7,12.85,r'MY WHOLE\N{\c&H0000EAFF&}SETUP','我整套設備',1260)
caption(12.85,15.6,r'JUST {\c&H005C4CFF&}SHIFTED!','都被我弄移位了！',1310)
event(15.6,D,'Meme',pop(540,1320,-5,145)+r'{\fs100}SETUP: SHAKEN')
event(15.6,D,'ZH',pop(540,1440,3,115)+'設備也嚇到了。')
# Always inside the actual moving image, near centre, 35% opacity.
event(0,D,'Watermark',r'{\pos(540,955)}hujohnclip_',5)
event(0,D,'Credit',r'{\pos(540,1800)}SOURCE: KAI CENAT LIVE · OUTLAST',4)
(HERE/'captions.ass').write_text(ass)
n=len(sections)
g=f'[0:v]split={n}'+''.join(f'[v{i}]' for i in range(n))+';'
g+=f'[0:a]asplit={n}'+''.join(f'[a{i}]' for i in range(n))+';'
for i,(a,b,layout) in enumerate(sections):
 g+=f'[v{i}]trim=start={a}:end={b},setpts=PTS-STARTPTS,fps=30[s{i}];'
 g+=f'[a{i}]atrim=start={a}:end={b},asetpts=PTS-STARTPTS,afade=t=in:d=0.005,afade=t=out:st={b-a-.005}:d=0.005[ac{i}];'
 if layout=='split':
  g+=f'[s{i}]split=2[face{i}][game{i}];'
  g+=f'[face{i}]crop=300:180:10:0,scale=1080:648,eq=contrast=1.06:saturation=1.10[fc{i}];'
  g+=f'[game{i}]crop=610:720:335:0,scale=1080:1272,eq=gamma=1.32:contrast=1.04[gm{i}];'
  g+=f'[fc{i}][gm{i}]vstack=inputs=2,setsar=1[vc{i}];'
 else:
  # Fill the frame with the original camera image; no external title area or black frame.
  g+=f'[s{i}]crop=300:180:10:0,split=2[bg{i}][fg{i}];'
  g+=f'[bg{i}]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=30:3,eq=brightness=-0.09[back{i}];'
  g+=f'[fg{i}]crop=180:180:60:0,scale=1080:1080,eq=contrast=1.08:saturation=1.12[front{i}];'
  g+=f'[back{i}][front{i}]overlay=0:350,setsar=1[vc{i}];'
g+=''.join(f'[vc{i}][ac{i}]' for i in range(n))+f'concat=n={n}:v=1:a=1[edited][speech];'
g+='[edited]tpad=stop_mode=clone:stop_duration=0.7,split=3[normal][punch][endcopy];'
# 14% impact zoom, with decaying handheld shake; original chronology is unchanged.
g+="[punch]scale=1232:2190,crop=1080:1920:x='76+16*sin(t*87)':y='135+11*cos(t*103)'[punched];"
g+="[normal][punched]overlay=enable='between(t,4.80,5.22)+between(t,12.85,13.18)'[hit];"
g+='[endcopy]scale=1188:2112,crop=1080:1920,eq=contrast=1.13:saturation=1.18[ending];'
g+="[hit][ending]overlay=enable='gte(t,15.6)'[vivid];"
g+="[vivid]drawbox=color=white@0.24:t=fill:enable='between(t,4.80,4.86)',drawbox=color=red@0.12:t=fill:enable='between(t,12.85,12.92)',ass=captions.ass,setsar=1[vout];"
g+=f'[speech]apad=pad_dur=0.7,atrim=duration={D},loudnorm=I=-16:TP=-1.8:LRA=10,asplit=2[voice][key];'
g+=f'[1:a]atrim=duration={D},asetpts=PTS-STARTPTS,volume=0.28[music];'
g+='[music][key]sidechaincompress=threshold=0.04:ratio=5:attack=10:release=160[ducked];'
g+=f'[voice][ducked]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.84:level=0:latency=1,afade=t=out:st={D-.15}:d=0.15[aout]'
(HERE/'render-filter.txt').write_text(g)
plan={'start':8.8,'end':45.4,'timeline':[{'start':a,'end':b,'layout':l} for a,b,l in sections], 'source_file':str(SOURCE),'source_video_id':'tsyYZd8oXs4','original_start_seconds':1470,'duration_seconds':D,'watermark':{'text':'hujohnclip_','position':[540,955],'opacity':.35,'inside_picture':True},'event':'kai-outlast-library-door-scare-setup-shifted','music':{'file':'original-panic-150bpm.wav','hit_seconds':4.8,'bpm':150,'usage_basis':'Original procedural composition; no external samples.'},'effects':['phrase pop captions','colored emphasis','scare zoom and shake','short impact flash','reaction close-up','freeze punch ending'],'source_rights':'unknown; local preview only','subtitle_note':'Manually split phrase captions based on source transcripts and targeted ASR; not word-aligned.'}
p.write_json(HERE/'plan.json',plan)
p.command(['ffmpeg','-hide_banner','-y','-i',SOURCE,'-i',HERE/'original-panic-150bpm.wav','-filter_complex_script',HERE/'render-filter.txt','-map','[vout]','-map','[aout]','-t',D,'-r','30','-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-ar','48000','-movflags','+faststart',HERE/'hujohnclip_kai_outlast.mp4'],HERE/'render.log',HERE)
print('Rendered',D,'seconds',flush=True)
