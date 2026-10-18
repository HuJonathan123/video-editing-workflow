from pathlib import Path
import json,subprocess,datetime,re,sys
import numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path.cwd();sys.path.insert(0,str(ROOT/'automation'));import pipeline as p
F=Path(__file__).resolve().parent;VIDEO=F/'preview.mp4';SOURCE=F.parent/'full-source.mp4'
def run(args):return subprocess.check_output([str(x) for x in args])
info=json.loads(run(['ffprobe','-v','error','-show_format','-show_streams','-of','json',VIDEO]));p.write_json(F/'ffprobe.json',info)
v=next(x for x in info['streams'] if x['codec_type']=='video');a=next(x for x in info['streams'] if x['codec_type']=='audio');duration=float(info['format']['duration']);plan=p.read_json(F/'plan.json')
log=(F/'full-decode.log').open('w');decode=subprocess.Popen(['ffmpeg','-hide_banner','-nostats','-i',str(VIDEO),'-af','volumedetect','-f','null','-'],stdout=log,stderr=subprocess.STDOUT)
caps=p.read_json(F/'captions.zh-en.json');ass=(F/'render-subtitles.ass').read_text();events=[x for x in ass.splitlines() if x.startswith('Dialogue:')];onscreen=[x for x in events if ',Screen,' in x or ',Note,' in x]
assert len(caps)==799 and all(x['zh-Hans'] and x['en'] for x in caps)
assert len(events)==800 and not onscreen and '\\pos(960,540)' in ass
assert all(0<=x['start']<x['end']<=plan['end'] for x in caps)
assert all(caps[i]['end']<=caps[i+1]['start'] for i in range(len(caps)-1))
assert ass.count('\\fnHeiti SC\\fs48')==799 and ass.count('\\fnArial\\fs34')==799
assert any('\n' in x['zh-Hans'] for x in caps) and any('\n' in x['en'] for x in caps)
render=(F/'preview.render.log').read_text();assert not re.search(r'Missing glyph|failed to find.*(?:glyph|font)|fontselect:.*failed',render,re.I)
# Check original audio across the complete story and source credits.
def pcm(file,start,length=10,rate=8000):return np.frombuffer(run(['ffmpeg','-v','error','-ss',start,'-i',file,'-t',length,'-vn','-ac','1','-ar',rate,'-f','f32le','-']),dtype='<f4')
checks=[]
for start in [10,650,1350,2050,2750,3300,3380]:
 ref=pcm(SOURCE,start);out=pcm(VIDEO,start);best=(-1,None)
 for lag in range(-320,321):
  x=ref[max(0,lag):len(ref)+min(0,lag)];y=out[max(0,-lag):len(out)+min(0,-lag)];n=min(len(x),len(y));x=x[:n];y=y[:n];score=float(np.dot(x,y)/(np.linalg.norm(x)*np.linalg.norm(y)+1e-12))
  if score>best[0]:best=(score,lag)
 # Refine at 48kHz: AAC's 1024-sample priming is a fractional sample at
 # 8kHz, which depresses an integer-lag correlation for high frequencies.
 coarse=best;ref=pcm(SOURCE,start,rate=48000);out=pcm(VIDEO,start,rate=48000);best=(-1,None)
 for lag in range(coarse[1]*6-12,coarse[1]*6+13):
  x=ref[max(0,lag):len(ref)+min(0,lag)];y=out[max(0,-lag):len(out)+min(0,-lag)];n=min(len(x),len(y));x=x[:n];y=y[:n];score=float(np.dot(x,y)/(np.linalg.norm(x)*np.linalg.norm(y)+1e-12))
  if score>best[0]:best=(score,lag)
 checks.append({'start':start,'seconds':10,'correlation':best[0],'lag_ms':best[1]/48,'comparison_sample_rate':48000,'coarse_8k_correlation':coarse[0]})
 assert best[0]>.975 and abs(best[1]/48)<50,checks[-1]
frames=F/'qa-frames';frames.mkdir(exist_ok=True)
longest=sorted(caps,key=lambda x:x['zh-Hans'].count('\n')+x['en'].count('\n'),reverse=True)[:5]
times=sorted(set([10,20,33,70,130]+list(range(210,3330,150))+[3310,3360,3400,plan['end']-.3,plan['end']+.3,plan['end']+3.4,plan['end']+6.5]+[round((x['start']+x['end'])/2,3) for x in longest]))
font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',22)
for i,t in enumerate(times):subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-ss',str(t),'-i',str(VIDEO),'-frames:v','1','-vf','scale=1280:-1',str(frames/f'{i:02}-{t:.3f}.jpg')],check=True)
for first in range(0,len(times),8):
 group=times[first:first+8];sheet=Image.new('RGB',(1920,4*580),'#111111');d=ImageDraw.Draw(sheet)
 for i,t in enumerate(group):
  x=i%2*960;y=i//2*580;sheet.paste(Image.open(frames/f'{first+i:02}-{t:.3f}.jpg').resize((960,540)),(x,y+34));d.text((x+10,y+3),f'Final export {t:.3f}s',font=font,fill='white')
 sheet.save(F/f'qa-sheet-{first//8}.jpg',quality=95)
code=decode.wait();log.close();text=(F/'full-decode.log').read_text();assert code==0 and not re.search(r'error while decoding|invalid data found|non.monoton|corrupt decoded frame',text,re.I)
assert abs(duration-plan['end']-plan['outro_duration_seconds'])<.3 and (v['width'],v['height'])==(1920,1080) and v['r_frame_rate']=='30/1'
assert a['channels']==2 and a['sample_rate']=='48000'
peak=float(re.findall(r'max_volume: ([\-0-9.]+) dB',text)[-1])
quality={'checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'video_sha256':p.digest(VIDEO),'duration_seconds':duration,'expected_duration_seconds':plan['end']+plan['outro_duration_seconds'],'dimensions':[1920,1080],'fps':30,'channels':2,'sample_rate':48000,'full_decode_pass':True,'max_volume_dbfs':peak,'caption_count_zh':799,'caption_count_en':799,'screen_translation_count':0,'original_audio_preserved':True,'audio_checks':checks,'outro_file':'automation/variety/assets/outro-hujohnclip-serial.mp4','outro_sha256':p.digest(ROOT/'automation/variety/assets/outro-hujohnclip-serial.mp4'),'actual_export_review_times':times,'qa_sheet_count':(len(times)+7)//8,'visual_review_pending':True,'technical_checks_passed':True,'technical_pass':False,'human_full_audio_listening':False,'source_time_context':'2022 original documentary; not a new 2026 investigation'}
p.write_json(F/'quality.json',quality);print(json.dumps({'technical_checks_passed':True,'duration_seconds':duration,'frames':len(times),'qa_sheets':quality['qa_sheet_count'],'audio_checks':checks},ensure_ascii=False),flush=True)
