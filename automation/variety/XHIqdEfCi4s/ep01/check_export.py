"""Decode the actual final export, check its media shape and export QA stills."""
from pathlib import Path
import hashlib,json,re,subprocess
from opencc import OpenCC
from PIL import Image,ImageDraw,ImageFont

HERE=Path(__file__).resolve().parent
video=HERE/'preview.mp4'
assert video.exists()
probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_format','-show_streams','-of','json',str(video)]))
v=next(s for s in probe['streams'] if s['codec_type']=='video')
a=next(s for s in probe['streams'] if s['codec_type']=='audio')
duration=float(probe['format']['duration'])
assert v['width']==1920 and v['height']==1080,'Wrong layout or extra bands'
assert abs(duration-(1197.663+6))<.15,'Unexpected duration'
assert int(a['sample_rate'])==48000 and a['channels']==2
cc=OpenCC('t2s')
for name in ['captions.zh-Hans.json','screen-captions.zh-Hans.json']:
    cues=json.loads((HERE/name).read_text())
    assert cues and all(0<=c['start']<c['end']<=1197.664 for c in cues)
    assert all(cc.convert(c['text'])==c['text'] for c in cues),'Traditional characters in export captions'
dialogue=json.loads((HERE/'captions.zh-Hans.json').read_text())
assert not any(re.search('[A-Za-z]|幺',c['text']) for c in dialogue)
ass=(HERE/'captions.ass').read_text()
assert 'PlayResY: 1080' in ass and r'\pos(960,540)' in ass and 'hujohnclip_' in ass
assert not re.search(r'Glyph.*not found|Missing glyph', (HERE/'render.log').read_text())
with (HERE/'decode-quality.log').open('w') as log:
    result=subprocess.run(['ffmpeg','-hide_banner','-i',str(video),'-vf','blackdetect=d=1:pix_th=0.1','-af','volumedetect','-f','null','-'],stdout=log,stderr=subprocess.STDOUT)
assert result.returncode==0,'Decode failed'
log=(HERE/'decode-quality.log').read_text()
bad=re.findall(r'(?im)^.*(?:error while decoding|invalid data found|corrupt decoded frame).*$' , log)
assert not bad,bad
peak=re.findall(r'max_volume: ([\-0-9.]+) dB',log)
sha=hashlib.sha256(video.read_bytes()).hexdigest()
quality={'technical_pass':True,'video_sha256':sha,'dimensions':[v['width'],v['height']],'duration_seconds':duration,'source_seconds':1197.663,'outro_seconds':6,'video_codec':v['codec_name'],'audio_codec':a['codec_name'],'sample_rate':48000,'channels':2,'full_export_decode_pass':True,'max_volume_db':float(peak[-1]) if peak else None,'dialogue_cues':len(dialogue),'screen_cues':448,'extra_bands':False,'watermark_burned_in':True,'visual_review_pending':True,'blackdetect_events':re.findall(r'black_start:[^\n]+',log)}
(HERE/'quality.json').write_text(json.dumps(quality,ensure_ascii=False,indent=2)+'\n')
times=[20,215,410,622,756,794,914,1196,1201]
sheet=Image.new('RGB',(1920,3*390),'#eee');draw=ImageDraw.Draw(sheet);font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',23)
for i,t in enumerate(times):
    path=HERE/f'final-proof-{t}.jpg'
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-ss',str(t),'-i',str(video),'-frames:v','1',str(path)],check=True)
    x=(i%3)*640;y=(i//3)*390
    sheet.paste(Image.open(path).resize((640,360)),(x,y+30));draw.text((x+8,y+3),f'{t}s',font=font,fill='#111')
sheet.save(HERE/'final-proof-sheet.jpg',quality=94)
print(json.dumps(quality,ensure_ascii=False),flush=True)
