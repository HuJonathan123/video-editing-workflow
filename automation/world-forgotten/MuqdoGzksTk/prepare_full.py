from pathlib import Path
import sys,json,subprocess,datetime
from PIL import Image,ImageDraw,ImageFont
ROOT=Path.cwd();F=Path(__file__).resolve().parent;OUT=F/'ep02'
source=F/'full-source.mp4'
info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_format','-show_streams','-of','json',str(source)]));end=float(info['format']['duration']);assert abs(end-3422)<1,'Source incomplete'
(OUT/'source-ffprobe.json').write_text(json.dumps(info,indent=2)+'\n')
plan={'episode':2,'source_video_id':'MuqdoGzksTk','start':0,'end':end,'timeline':[{'start':0,'end':end}],'expected_caption_count':799,'branding_version':'2026-10-17-v2','subtitle_languages':['zh-Hans','en'],'audio':'original','outro':'automation/variety/assets/outro-hujohnclip-serial.mp4','outro_duration_seconds':8.066667,'title_prefix':'［中文字幕］','publication_mode':'immediate_user_requested','translation_scope':'spoken_dialogue_only','translate_screen_text':False}
(OUT/'plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n')
(F/'source.json').write_text(json.dumps({'metadata':{'source_video_id':'MuqdoGzksTk','channel':'Peter Dibble','original_start_seconds':0,'original_duration_seconds':end},'url':'https://www.youtube.com/watch?v=MuqdoGzksTk','rights':{'status':'not_verified','creator_authorization_asserted':False}},ensure_ascii=False,indent=2)+'\n')
meta=json.loads((F/'review/metadata.json').read_text());meta.update(episode=2,description='曾被寄望成为美国西北地区“迪士尼”的Pixieland游乐园，如何从一家海鲜餐厅的梦想起步，又为何在短短七个夏季后关闭？Peter Dibble通过历史影像、资料与亲历者访谈，追寻这座俄勒冈海岸游乐园的兴起、衰落和留下的记忆。\n\n本片为原作者2022年发布的历史调查，片中“如今”等表述以原作者拍摄和调查时为准，不代表2026年现状。保留完整故事及原片片尾署名。\n\n原作者：Peter Dibble\n原题：The Forgotten Story of Pixieland: The Oregon Coast Amusement Park\n原片：https://www.youtube.com/watch?v=MuqdoGzksTk\n人声字幕：简体中文在上，英文在下；原声保留，画面文字保留原样。\n素材版权归原权利人。\n\n上一集：https://www.bilibili.com/video/BV1NanG6aEyX\n片尾三连动画素材：https://www.youtube.com/watch?v=cBL8ty9uaNU\n一键三连，关注看后续故事！',tags=['世界遗忘角落','废弃游乐园','地方历史','俄勒冈','纪录片','中英字幕','Pixieland','Peter Dibble'],tid=37,copyright=2,cover_file=str((F/'review/cover-original-zh-EP2.png').resolve()),publication_mode='immediate_user_requested',publication_status='preparing_full_export',user_approval={'sample':True,'cover':True,'title':True,'user_message':'确认，之后按照这个格式发片，不需要再询问'},full_video_rendered=False)
meta.pop('human_reviewed',None);meta.pop('bvid',None);(OUT/'metadata.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n')
# Inspect these source sheets before approving the no-logo profile.
times=[10,180,360,540,720,900,1080,1260,1440,1620,1800,1980,2160,2340,2520,2700,2880,3060,3240,3380]
font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',20)
for first in range(0,len(times),8):
 group=times[first:first+8];sheet=Image.new('RGB',(1280,4*390),'#111111');d=ImageDraw.Draw(sheet)
 for i,t in enumerate(group):
  file=OUT/f'source-{t}.jpg';subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-ss',str(t),'-i',str(source),'-frames:v','1','-vf','scale=1280:-1',str(file)],check=True)
  x=i%2*640;y=i//2*390;sheet.paste(Image.open(file).resize((640,360)),(x,y));d.text((x+8,y+363),f'Source {t}s',font=font,fill='white')
 sheet.save(OUT/f'source-sheet-{first//8}.jpg',quality=95)
subprocess.run([str(ROOT/'automation/.venv/bin/python'),str(ROOT/'automation/world-forgotten/build_subtitles.py'),'--captions',str(OUT/'captions-reviewed-input.json'),'--end',str(end),'--output-dir',str(OUT)],check=True)
print(json.dumps({'source_seconds':end,'caption_count':799,'source_sheets':3,'ready_for_visual_source_check':True}),flush=True)
