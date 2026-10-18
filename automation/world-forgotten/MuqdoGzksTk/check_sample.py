from pathlib import Path
import subprocess,json,re,hashlib,datetime
from PIL import Image,ImageDraw,ImageFont
F=Path(__file__).resolve().parent/'review';video=F/'sample.mp4'
info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_format','-show_streams','-of','json',str(video)]))
v=next(x for x in info['streams'] if x['codec_type']=='video');a=next(x for x in info['streams'] if x['codec_type']=='audio')
duration=float(info['format']['duration']);assert abs(duration-35.166667)<.2
assert (v['width'],v['height'])==(1920,1080) and v['r_frame_rate']=='30/1' and a['channels']==2
with (F/'full-decode-check.log').open('w') as log:r=subprocess.run(['ffmpeg','-hide_banner','-nostats','-i',str(video),'-af','volumedetect','-f','null','-'],stdout=log,stderr=subprocess.STDOUT)
assert r.returncode==0
log=(F/'full-decode-check.log').read_text();assert not re.search(r'error while decoding|invalid data found|non.monoton|corrupt decoded frame',log,re.I)
peak=float(re.findall(r'max_volume: ([\-0-9.]+) dB',log)[-1]);assert peak>-65
ass=(F/'subtitles.zh-en.ass').read_text();assert '\\pos(960,540)' in ass and 'Heiti SC\\fs48' in ass and 'Arial\\fs34' in ass
render=(F/'sample.render.log').read_text();assert not re.search(r'Missing glyph|failed to find.*(?:glyph|font)|fontselect:.*failed',render,re.I)
captions=json.loads((F/'captions.zh-en.json').read_text());assert all(x['zh-Hans'] and x['en'] for x in captions)
assert any('\n' in x['zh-Hans'] and '\n' in x['en'] for x in captions)
assert any('\n' not in x['zh-Hans'] and '\n' not in x['en'] for x in captions)
font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',22)
times=[2,8,16,24,27.3,30.5,33.5,duration-.3]
sheet=Image.new('RGB',(1920,2320),'#151515');d=ImageDraw.Draw(sheet)
for i,t in enumerate(times):
 p=F/f'final-{t:.3f}.jpg';subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-ss',str(t),'-i',str(video),'-frames:v','1',str(p)],check=True)
 x=i%2*960;y=i//2*580;sheet.paste(Image.open(p).resize((960,540)),(x,y+35));d.text((x+8,y+3),f'{t:.3f} seconds',font=font,fill='white')
sheet.save(F/'final-proof.jpg',quality=95)
cover=F/'cover-original-zh-EP2.png';c=Image.open(cover)
report={'checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'technical_pass':True,'full_decode_pass':True,'duration_seconds':duration,'source_range':[8.466,35.566],'body_seconds':27.1,'outro_seconds':8.066667,'dimensions':[1920,1080],'fps':30,'channels':2,'dialogue_caption_count':len(captions),'languages':['zh-Hans','en'],'order_top_to_bottom':['zh-Hans','en'],'actual_multi_line_cues_available':True,'screen_translation_count':0,'original_audio_kept':True,'added_music':False,'outro':'automation/variety/assets/outro-hujohnclip-serial.mp4','max_volume_dbfs':peak,'video_sha256':hashlib.sha256(video.read_bytes()).hexdigest(),'cover_sha256':hashlib.sha256(cover.read_bytes()).hexdigest(),'cover_dimensions':list(c.size),'visual_review_pending':True,'human_full_listening':False,'full_video_rendered':False,'submitted':False,'user_approval':False}
(F/'quality.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps(report,ensure_ascii=False))
