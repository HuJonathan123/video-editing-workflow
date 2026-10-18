"""Reproducible local style trial; never uploads or modifies published media."""
import json,sys,subprocess,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'automation'))
import pipeline as p
SOURCE=ROOT/'automation/inbox/l8MO4SLaLU8-stoppage-winner.mp4'
OLD=ROOT/'automation/outputs/ce135117684c50e8'
sections=[(19.6,22.0),(24.2,34.5),(35.3,36.7),(39.8,43.85)]
content_duration=sum(b-a for a,b in sections);freeze=.65;duration=round(content_duration+freeze,3)
cues=[];cursor=0
for a,b in sections:
 for c in p.clip_subtitles(p.read_json(OLD/'transcript.en.json'),a,b):
  cues.append({**c,'start':c['start']+cursor,'end':c['end']+cursor})
 cursor+=b-a
translations={'Oh my days!':'我的天啊！','[shouting]':'［喊叫聲］',"Let's go!":'太好了！','Come on!':'來吧！'}
zh=[{**c,'text':translations[c['text']]} for c in cues]
for lang,cc in [('en',cues),('zh-Hant',zh)]:
 (HERE/f'captions.{lang}.srt').write_text('\n\n'.join(f"{i}\n{p.stamp(c['start'])} --> {p.stamp(c['end'])}\n{c['text']}" for i,c in enumerate(cc,1))+'\n')
ass='''[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Title,Arial,66,&H00FFFFFF,&H00FFFFFF,&H00100C09,&H90000000,1,0,0,0,100,100,0,0,1,3,1,8,60,60,120,1
Style: TitleZH,Heiti TC,42,&H00D8FF72,&H00FFFFFF,&H00100C09,&H90000000,1,0,0,0,100,100,1,0,1,2,1,8,60,60,205,1
Style: Caption,Arial,62,&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,1,0,0,0,100,100,0,0,1,4,2,2,60,60,300,1
Style: Chinese,Heiti TC,48,&H005CEAFF,&H00FFFFFF,&H00000000,&H90000000,1,0,0,0,100,100,0,0,1,3,1,2,60,60,215,1
Style: Brand,Arial,48,&H00FFFFFF,&H00FFFFFF,&H00100C09,&H90000000,1,0,0,0,100,100,1,0,1,2,1,5,0,0,0,1
Style: Label,Arial,29,&H00FFFFFF,&H00FFFFFF,&H00100C09,&H90000000,1,0,0,0,100,100,2,0,1,1,0,7,0,0,0,1
Style: Credit,Arial,25,&H00B9ABA2,&H00FFFFFF,&H00100C09,&H90000000,0,0,0,0,100,100,0,0,1,1,0,5,0,0,0,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''
def event(a,b,style,text,layer=1):
 global ass
 ass+=f'Dialogue: {layer},{p.stamp(a,True)},{p.stamp(b,True)},{style},,0,0,0,,{text}\n'
pop=r'{\fscx108\fscy108\t(0,100,\fscx100\fscy100)}'
for c in cues:event(c['start'],c['end'],'Caption',pop+p.ass_text(c['text']),3)
for c in zh:event(c['start'],c['end'],'Chinese',p.ass_text(c['text']),3)
for a,b,en,cn in [(0,2.4,'4–4. STOPPAGE TIME.','四比四，補時最後一搏。'),
 (2.4,7.0,'ONE LAST ATTACK.','最後一波攻勢。'),
 (9.3,12.7,'THE WINNER.','補時絕殺！'),
 (12.7,14.1,'4–4  →  5–4','反超比分。'),
 (14.1,15.92,'SECONDS LEFT.','最後幾秒。'),
 (15.92,18.15,'FULL TIME.','完場，拿下勝利。'),
 (18.15,duration,'WHAT A FINISH.','這個收尾太狠了。')]:
 event(a,b,'Title',pop+en)
 event(a,b,'TitleZH',cn)
event(0,duration,'Brand',r'{\pos(540,295)}hujohnclip_',4)
event(0,duration,'Label',r'{\pos(38,985)\c&H00D8FF72&}SPEED')
event(0,duration,'Label',r'{\pos(727,1010)}EZE')
event(0,duration,'Credit',r'{\pos(540,1785)}SOURCE: ISHOWSPEED  ·  SPEED VS. EZE')
(HERE/'captions.ass').write_text(ass)
# Chronological picture/sound trims, with 6 ms audio edge ramps to avoid edit clicks.
n=len(sections)
graph=f'[0:v]split={n}'+''.join(f'[v{i}]' for i in range(n))+';'
graph+=f'[0:a]asplit={n}'+''.join(f'[a{i}]' for i in range(n))+';'
for i,(a,b) in enumerate(sections):
 graph+=f'[v{i}]trim=start={a}:end={b},setpts=PTS-STARTPTS[vc{i}];'
 graph+=f'[a{i}]atrim=start={a}:end={b},asetpts=PTS-STARTPTS,afade=t=in:d=0.006,afade=t=out:st={b-a-.006}:d=0.006[ac{i}];'
graph+=''.join(f'[vc{i}][ac{i}]' for i in range(n))+f'concat=n={n}:v=1:a=1[edited][speech];'
graph+=f'[edited]tpad=stop_mode=clone:stop_duration={freeze},split=3[game][speed][eze];'
graph+=f'color=c=0x0c1017:s=1080x1920:r=30:d={duration}[canvas];'
graph+='[game]scale=1080:608[gamefit];[canvas][gamefit]overlay=0:350[withgame];'
graph+='[speed]split=2[speednear][speedwide];[speednear]crop=440:424:0:296,scale=650:626[closefit];[speedwide]crop=560:540:0:180,scale=650:626[widefit];[withgame][closefit]overlay=24:1035[withclose];'
graph+="[withclose][widefit]overlay=24:1035:enable='between(t,9.2,9.9)'[withspeed];"
graph+='[eze]split=2[ezenormal][ezeclose];[ezenormal]crop=174:268:1106:0,scale=340:524[ezefit];[ezeclose]crop=154:238:1116:25,scale=340:524[ezezoom];[withspeed][ezefit]overlay=716:1050[botheyes];'
graph+="[botheyes][ezezoom]overlay=716:1050:enable='between(t,9.3,12.7)'[panels];"
# Keep the full game visible; one restrained impact accent on goal.
graph+="[panels]drawbox=x=0:y=350:w=1080:h=608:color=0xd8ff72@0.70:t=4:enable='between(t,9.3,9.50)',drawbox=x=24:y=1035:w=650:h=626:color=0xd8ff72@0.8:t=3:enable='between(t,9.3,12.7)',drawbox=x=0:y=350:w=1080:h=608:color=white@0.18:t=fill:enable='between(t,9.3,9.36)'[accent];"
# Freeze and a gentle darkening give the final reaction a clean button.
graph+=f'[accent]fade=t=out:st={duration-.18}:d=0.18,ass=captions.ass,setsar=1[vout];'
graph+=f'[speech]apad=pad_dur={freeze},atrim=duration={duration},loudnorm=I=-16:TP=-1.5:LRA=10,asplit=2[voice][key];'
graph+=f'[1:a]atrim=duration={duration},asetpts=PTS-STARTPTS,volume=0.30[music];'
graph+='[music][key]sidechaincompress=threshold=0.045:ratio=5:attack=12:release=180[ducked];'
graph+=f'[voice][ducked]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.89:level=0:latency=1,afade=t=out:st={duration-.22}:d=0.22[aout]'
(HERE/'render-filter.txt').write_text(graph)
p.write_json(HERE/'plan.json',{'purpose':'local_style_trial_only','source_file':str(SOURCE),'source_url':'https://www.youtube.com/watch?v=l8MO4SLaLU8','source_duration':70,'original_start_seconds':5187,'timeline':[{'start':a,'end':b} for a,b in sections],'duration_seconds':duration,'freeze_seconds':freeze,'watermark':'hujohnclip_','music':{'file':'original-comeback-144bpm.wav','bpm':144,'hit_seconds':9.3,'usage_basis':'Original procedural composition and synthesis; no external samples.'},'note':'Re-edit of existing event for user-requested style preview, not eligible for duplicate publication.'})
args=['ffmpeg','-hide_banner','-y','-i',SOURCE,'-i',HERE/'original-comeback-144bpm.wav','-filter_complex_script',HERE/'render-filter.txt','-map','[vout]','-map','[aout]','-t',duration,'-r','30','-c:v','libx264','-preset','fast','-crf','19','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-ar','48000','-movflags','+faststart',HERE/'hujohnclip_trial.mp4']
p.command(args,HERE/'render.log',HERE)
print('Rendered',duration,'seconds',flush=True)
