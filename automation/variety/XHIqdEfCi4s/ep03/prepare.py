from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from opencc import OpenCC
import json,re,ast,sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT));import pipeline as p
assert not (HERE/'bilibili-upload-state.json').exists(),'Preserve attempted submission; verify original BVID.'
START,END=2397.317,3594.225
D=END-START
cc=OpenCC('t2s')
def write(name,value):p.write_json(HERE/name,value)
def mapping(name):
 return {int(k):v.replace(r'\n','\n') for k,v in (line.split('|',1) for line in (HERE/name).read_text().splitlines())}
translation=mapping('dialogue.zh-Hans.txt')
source=json.loads((HERE/'dialogue-source-review.json').read_text())
rows=[{'index':c['index'],'start':max(0,c['start']-START),'end':min(D,c['end']-START),'text':translation[c['index']],'source':'Agent rewritten translation checked against supplied ko/en/zh-TW tracks.'} for c in source if c['start']<END and c['end']>START]
assert len(rows)==458 and set(translation)==set(c['index'] for c in rows)
assert all(cc.convert(c['text'])==c['text'] for c in rows)
write('captions.zh-Hans.json',rows)
def srtstamp(t):
 ms=round(t*1000);h,ms=divmod(ms,3600000);m,ms=divmod(ms,60000);s,ms=divmod(ms,1000)
 return f'{h:02}:{m:02}:{s:02},{ms:03}'
(HERE/'captions.zh-Hans.srt').write_text('\n\n'.join(f"{i}\n{srtstamp(c['start'])} --> {srtstamp(c['end'])}\n{c['text']}" for i,c in enumerate(rows,1))+'\n')
trans=mapping('screen-translations.txt');groups=json.loads((HERE/'ocr-groups.json').read_text())
assert set(trans)==set(g['id'] for g in groups)
screen=[{'start':g['start'],'end':min(g['end'],D),'text':trans[g['id']],'ocr_group':g['id'],'timing_precision':'one-second OCR sampling and visual contact-sheet review'} for g in groups if trans[g['id']]]
assert all(cc.convert(c['text'])==c['text'] for c in screen)
write('screen-captions.zh-Hans.json',screen)

ass=(HERE.parent/'ep01/captions.ass').read_text().split('[Events]')[0]
ass+='''Style: Note,Heiti SC,24,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,2,1,5,0,0,0,1
Style: Profile,Heiti SC,23,&H00181818,&H00181818,&H00FFFFFF,&H00FFFFFF,0,0,0,0,100,100,0,0,1,1,0,7,0,0,0,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''
def stamp(t):
 cs=round(t*100);h,cs=divmod(cs,360000);m,cs=divmod(cs,6000);s,cs=divmod(cs,100)
 return f'{h}:{m:02}:{s:02}.{cs:02}'
def wrap(text,cap):
 result=[]
 for line in text.split('\n'):
  while len(line)>cap:
   cut=max([line.rfind(s,0,cap+1)+1 for s in '，。？！／；']+[0]);cut=cut if cut>=cap//2 else cap
   result.append(line[:cut]);line=line[cut:]
  if line:result.append(line)
 return r'\N'.join(result)
def event(a,b,style,text,layer=2):
 global ass
 if b>a:ass+=f'Dialogue: {layer},{stamp(a)},{stamp(b)},{style},,0,0,0,,{text}\n'
profile_spans=json.loads((HERE/'profile-spans.json').read_text())
def has_profile(t):return any(a<=t<b for a,b in profile_spans)
for c in rows:event(c['start'],c['end'],'Dialogue',r'{\pos(960,1010)}'+wrap(c['text'],31))
for c in screen:
 card=any(c['start']<b and c['end']>a for a,b in profile_spans)
 pos='1380,70' if card else '960,70';cap=24 if card else 42
 event(c['start'],c['end'],'Screen',r'{\pos('+pos+')}'+wrap('画面：'+c['text'],cap))
event(0,D,'Watermark',r'{\pos(960,540)}hujohnclip_')
cursor=0
for a,b in profile_spans:
 event(cursor,a,'Credit',r'{\an7\pos(32,224)}玩什么好呢 · 娱乐公司企划');cursor=b
event(cursor,546.758,'Credit',r'{\an7\pos(32,224)}玩什么好呢 · 娱乐公司企划')
event(546.758,D,'Credit',r'{\an7\pos(32,224)}广播明星 · 节目资料片段')
notes=[]
def add_note(a,b,text,pos='960,860',size=24):
 event(a,min(b,D),'Note',r'{\pos('+pos+r')\fs'+str(size)+'}'+wrap(text,65))
 notes.append({'start':a,'end':min(b,D),'text':text,'position':pos,'kind':'translated background text'})
def spans(times):
 out=[]
 for t in times:
  if out and abs(out[-1][1]-t)<.01:out[-1][1]=t+1
  else:out.append([t,t+1])
 return out
ocr=[json.loads(l) for l in (HERE/'ocr.jsonl').read_text().splitlines()]
menu_times=[];poster_times=[];bottle_times=[];decor_times=[]
for row in ocr:
 t=row['time']
 if t>=D or has_profile(t):continue
 text=' '.join(x['text'] for x in row['texts'])
 if t<546.758:
  if re.search(r'15[,.]?000|막.?걸.?리|머리.?고기|국내산|선지.?순대',text):menu_times.append(t)
  if '라거' in text:poster_times.append(t)
 else:
  if '백산' in text:bottle_times.append(t)
  if re.search(r'ON\s*AIR|ONAIR|ORAIR',text,re.I):decor_times.append(t)
menu='菜单（韩元）：血肠汤饭九千，汤饭分装大份一万；血肠拼盘一万五、鲜血血肠一万二、血肠七千。\n内脏肉、猪头肉、熟肉片、下酒汤各一万五；火锅大份二万八、中份二万三。\n真露烧酒四千、梅花酒五千、泰拉啤酒四千、米酒四千；猪副产品和大米均产自韩国。'
for a,b in spans(menu_times):add_note(a,b,menu)
for a,b in spans(poster_times):add_note(a,b,'啤酒海报：拉格啤酒的新面貌','960,160')
for a,b in spans(bottle_times):add_note(a,b,'瓶身：白山水','960,160')
for a,b in spans(decor_times):add_note(a,b,'背景装饰字样：播出中','960,200')
tree=ast.parse((HERE.parent/'ep02/prepare.py').read_text())
profile=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='profile' for t in n.targets))
for a,b in profile_spans:
 event(a,b,'Profile',r'{\an7\pos(138,56)\p1\bord0\shad0\1c&HFFFFFF&}m 0 0 l 690 0 690 970 0 970{\p0}',1)
 event(a,b,'Profile',r'{\an7\pos(158,80)}'+wrap(profile,27))
 notes.append({'start':a,'end':b,'text':profile,'position':'inside original left resume card','kind':'Programme historical resume, not current biography.'})
write('screen-notes.zh-Hans.json',notes);(HERE/'captions.ass').write_text(ass)
logo=json.loads((HERE.parent/'logo-profile.json').read_text());left,right=logo['regions'];regions=[];cursor=0
for a,b in profile_spans:
 if a>cursor:regions.append({**left,'start':cursor,'end':a})
 cursor=b
regions.append({**left,'start':cursor,'end':D});regions.append(right)
logo.update(regions=regions,episode=3,review_scope='Programme switches and top corner marks reviewed; left mark absent during five resume inserts, excluded from blur there. Same1920x1080 source coordinates.');write('logo-profile.json',logo)
plan={'episode':3,'start':START,'end':END,'source_video_id':'XHIqdEfCi4s','source_segment_seconds':D,'subtitle_languages':['zh-Hans'],'outro_seconds':8.066667,'boundary_reason':'End after complete statement about GD lyrics at3594.224; next topic starts3594.225. ep4 continues at identical boundary.','layout':'original_16_9_with_in_picture_simplified_subtitles_no_added_bands','watermark':{'text':'hujohnclip_','position':[960,540],'opacity':.35,'burned_in':True},'branding_version':'2026-10-17-v2','logo_profile':'logo-profile.json','screen_translation_file':'screen-captions.zh-Hans.json','screen_notes_file':'screen-notes.zh-Hans.json','original_audio':True,'extra_music':False,'extra_voiceover':False}
write('plan.json',plan)
description='''大声与刘在石现场合唱《一天一天》，再挑战《眼、鼻、嘴》；随后进入 BIGBANG《广播明星》（Radio Star）片段，成员聊太阳与闵孝琳的恋爱往事，以及大声的个人舞台。
本集按原片顺序分集，源片范围39:57.317–59:54.225；下集从同一时间点继续。资料卡、歌曲登记数、关注者数及恋爱状态均为节目当时口径，不代表现况。
分集导航：ep1 https://www.bilibili.com/video/BV1mdJe6hEDh
ep2 https://www.bilibili.com/video/BV1XNJe6iE1E
来源：MBC WORLD 官方综艺合集 https://www.youtube.com/watch?v=XHIqdEfCi4s
简体中文字幕及画面文字翻译：hujohnclip_。保留原音，素材及节目版权归原权利人。
片尾三连动画素材：https://www.youtube.com/watch?v=cBL8ty9uaNU
一键三连，关注看后续分集！'''
meta={'title':'【简体中字】大声现场开唱！太阳恋爱往事被成员爆料｜韩国综艺合集 ep3','description':description,'tags':['韩国综艺','BIGBANG','大声','太阳','权志龙','刘在石','简体中文字幕','广播明星','玩什么好呢'],'language':'zh-Hans','tid':71,'copyright':2,'source_url':'https://www.youtube.com/watch?v=XHIqdEfCi4s','target_uid':'3632309030881791','scheduled_publication':'2026-10-17T21:00:00+08:00'}
write('metadata.json',meta)
im=Image.open(HERE/'frames/0337.jpg').resize((1920,1080)).convert('RGBA')
for r in [left,right]:
 box=(r['x'],r['y'],r['x']+r['w'],r['y']+r['h']);im.paste(im.crop(box).filter(ImageFilter.GaussianBlur(26)),box)
overlay=Image.new('RGBA',im.size);d=ImageDraw.Draw(overlay);font=lambda n:ImageFont.truetype('/System/Library/Fonts/STHeiti Medium.ttc',n)
d.rectangle((0,750,1920,1080),fill=(10,18,25,228));d.rounded_rectangle((60,40,580,142),radius=18,fill='#122432')
d.text((90,59),'简体中字  第三集',font=font(52),fill='white');d.text((70,775),'大声现场开唱！',font=font(102),fill='white');d.text((70,900),'唱功验证  ×  成员互揭恋爱往事',font=font(65),fill='#88e5ed');d.text((70,1003),'韩国综艺合集 · 按原片顺序分集',font=font(36),fill='#c1ced5')
Image.alpha_composite(im,overlay).convert('RGB').save(HERE/'poster-bilibili.jpg',quality=95)
write('translation-review.json',{'dialogue_cues':458,'dialogue_method':'All458 rewritten against supplied Korean, English and Traditional Chinese tracks; corrected speaker continuity, step-back movement, names, lyrics and source-track mistranslations.','screen_groups_reviewed':497,'screen_cues':len(screen),'background_note_spans':len(notes),'source_contact_sheets_reviewed':30,'sampling_interval_seconds':1,'profile_timing_sampling_seconds':.1,'historical_numbers':'Account11.5 million verified on full-size source555s; no present-day claim.','full_realtime_audio_listening':False,'review_pending':'Actual exported subtitles, logo blur, watermark and outro proof frames.'})
with p.locked():
 state=p.read_json(ROOT/'variety-state.json');state['episodes'][2].update(state='translated_pending_export',start=START,end=END);state['episodes'][3]['start']=END;p.write_json(ROOT/'variety-state.json',state)
print(json.dumps({'dialogue':len(rows),'screen':len(screen),'notes':len(notes),'duration':D},ensure_ascii=False))
