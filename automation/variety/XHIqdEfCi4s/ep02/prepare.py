from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from opencc import OpenCC
import json, re

HERE=Path(__file__).resolve().parent
if (HERE/'bilibili-upload-state.json').exists():
    raise RuntimeError('This episode has a submission attempt; preserve it and verify the same BVID before any changes.')
START,END=1197.663,2397.317
DURATION=END-START
cc=OpenCC('t2s')
FONT='/System/Library/Fonts/STHeiti Medium.ttc'
def write(name,value): (HERE/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
def mapping(name):
    return {int(k):v.replace(r'\n','\n') for k,v in (line.split('|',1) for line in (HERE/name).read_text().splitlines())}
translations=mapping('dialogue.zh-Hans.txt')
source=json.loads((HERE/'dialogue-source-review.json').read_text())
rows=[]
for c in source:
    if c['start']>=END:continue
    text=translations[c['index']]
    assert text==cc.convert(text),(c['index'],text)
    rows.append({'index':c['index'],'start':max(0,c['start']-START),'end':min(DURATION,c['end']-START),'text':text,'source':'agent translation checked against supplied Korean, English and Chinese tracks'})
assert len(rows)==453 and set(translations)==set(c['index'] for c in rows)
write('captions.zh-Hans.json',rows)
def srtstamp(t):
    ms=round(t*1000);h,ms=divmod(ms,3600000);m,ms=divmod(ms,60000);s,ms=divmod(ms,1000)
    return f'{h:02}:{m:02}:{s:02},{ms:03}'
(HERE/'captions.zh-Hans.srt').write_text('\n\n'.join(f"{i}\n{srtstamp(c['start'])} --> {srtstamp(c['end'])}\n{c['text']}" for i,c in enumerate(rows,1))+'\n')
screen_trans=mapping('screen-translations.txt');groups=json.loads((HERE/'ocr-groups.json').read_text())
assert set(screen_trans)==set(g['id'] for g in groups)
screen=[{'start':g['start'],'end':min(g['end'],DURATION),'text':screen_trans[g['id']],'ocr_group':g['id'],'timing_precision':'one-second sampled frames, representative visual review'} for g in groups if screen_trans[g['id']]]
assert all(c['text']==cc.convert(c['text']) for c in screen)
write('screen-captions.zh-Hans.json',screen)

# Same styling as ep1, with no letterboxing or subtitle bars.
ass=(HERE.parent/'ep01/captions.ass').read_text().split('[Events]')[0]
ass+='''Style: Note,Heiti SC,25,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,2,1,5,0,0,0,1
Style: Long,Heiti SC,31,&H008CEBFF,&H00FFFFFF,&H00000000,&H00000000,1,0,0,0,100,100,0,0,1,3,1,8,0,0,0,1
Style: Profile,Heiti SC,23,&H00181818,&H00181818,&H00FFFFFF,&H00FFFFFF,0,0,0,0,100,100,0,0,1,1,0,7,0,0,0,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''
def stamp(t):
    cs=round(t*100);h,cs=divmod(cs,360000);m,cs=divmod(cs,6000);s,cs=divmod(cs,100)
    return f'{h}:{m:02}:{s:02}.{cs:02}'
def wrap(t,cap=42):
    lines=[]
    for line in t.split('\n'):
        while len(line)>cap:
            cut=max([line.rfind(s,0,cap+1)+1 for s in '，。？！／；']+[0])
            if cut<cap//2:cut=cap
            lines.append(line[:cut]);line=line[cut:]
        if line:lines.append(line)
    return r'\N'.join(lines)
def event(a,b,style,text,layer=2):
    global ass
    if b>a:ass+=f'Dialogue: {layer},{stamp(a)},{stamp(b)},{style},,0,0,0,,{text}\n'
for c in rows:event(c['start'],c['end'],'Dialogue',r'{\pos(960,1010)}'+wrap(c['text'],31))
for c in screen:
    if c['ocr_group'] in [38,461,462]:
        event(c['start'],c['end'],'Long',r'{\pos(960,240)}'+wrap(c['text'],48))
    else:event(c['start'],c['end'],'Screen',r'{\pos(960,70)}'+wrap('画面：'+c['text']))
event(0,673.4,'Credit',r'{\an7\pos(32,224)}全知干预视角')
event(673.4,1168,'Credit',r'{\an7\pos(32,224)}玩什么好呢 · 娱乐公司企划')
event(1173,DURATION,'Credit',r'{\an7\pos(32,224)}玩什么好呢 · 娱乐公司企划')
event(0,DURATION,'Watermark',r'{\pos(960,540)}hujohnclip_')

notes=[]
ocr=[json.loads(line) for line in (HERE/'ocr.jsonl').read_text().splitlines()]
sign_times=[];menu_times=[];poster_times=[]
for r in ocr:
    t=r['time']
    if t>=DURATION or 1168<=t<1173:continue
    alltext=' '.join(c['text'] for c in r['texts'])
    if t<673.4 and re.search('담배|청소년|판매 금지',alltext):sign_times.append(t)
    if t>=673.4 and (re.search(r'15[,.]?000|막.?걸리|차림|처럼|머리.?고기|국내산',alltext)):menu_times.append(t)
    if t>=673.4 and '라거' in alltext:poster_times.append(t)
def spans(times):
    result=[]
    for t in times:
        if result and t-result[-1][1]<=.1:result[-1][1]=t+1
        else:result.append([t,t+1])
    return result
def note(times,text,pos,size=25):
    for a,b in spans(times):
        event(a,min(b,DURATION),'Note',r'{\pos('+pos+r')\fs'+str(size)+'}'+wrap(text,60))
        notes.append({'start':a,'end':min(b,DURATION),'text':text,'position':pos,'kind':'background text'})
note(sign_times,'告示：禁止向未满十九岁者出售烟酒','960,150',24)
menu='菜单（韩元）：血肠汤饭九千；汤饭分装的大份一万。\n血肠拼盘一万五、鲜血血肠一万二、血肠七千；内脏肉、猪头肉、熟肉片、下酒汤各一万五。\n火锅大份二万八、中份二万三；真露烧酒四千、梅花酒五千、泰拉啤酒四千、米酒四千。猪副产品和大米均产自韩国。'
note(menu_times,menu,'960,210',24)
note(poster_times,'啤酒海报：拉格啤酒的新面貌','960,310',24)

# Programme resume insert: translated locally inside the source card area.
profile='''节目当时所列资料：姜大声
一九八九年四月二十六日生，时年三十四岁
家乡：首尔九老区梧柳洞；身高：一七四厘米
性格类型：守护者，勤恳、温和、善于合作
爱好特长：普拉提、弹棋子、架子鼓；技能：日语
家人：父亲、母亲、姐姐
近期兴趣：威士忌（酒量一杯）、徒手理疗
无个人社交账号；经营视频频道，四十六万五千订阅
最近视频：二三年十月十日，鼓演奏约二千七百次观看
高中退学后通过学历认定考试；父亲严格，兼顾学业
庆熙大学后现代音乐系肄业，国际网络大学休闲运动学本科毕业
日本性感明星：谈话演唱巡演十场售罄，参加名古屋水弹音乐节
华岳山老虎教官：曾任新兵教官
与周元、高庚杓、林成彬、太阳组成军中朋友圈
二代代表综艺偶像：曾为录《家族诞生》放弃日本电视出道节目
节目调侃：综艺感还停留在过去
流行音乐之王，组合成员：二〇〇六年出道，发表四十五张唱片
二〇一一年获欧洲音乐大奖全球最佳艺人奖
二〇一二年，组合唱片登上美国主要专辑榜
特别事项：组合中唯一获直通出道；定位“天平双臂”
外号“不得了的姜”；另一个身份：统领四十六万人的老虎教官
绝对音感：五到十；须保证声乐和日语课程
性格：毫无怨言型；会弹棋子、模仿声音、架子鼓
柔软如驱魔人、余光透视；像金振浩、金炯秀、金钟国、姜丹尼尔'''
event(1168,1173,'Profile',r'{\an7\pos(138,56)\p1\bord0\shad0\1c&HFFFFFF&}m 0 0 l 690 0 690 970 0 970{\p0}',1)
event(1168,1173,'Profile',r'{\an7\pos(158,80)}'+wrap(profile,27),2)
notes.append({'start':1168,'end':1173,'text':profile,'kind':'programme resume, historic programme facts, not current biography','position':'inside original left card only'})
write('screen-notes.zh-Hans.json',notes)
(HERE/'captions.ass').write_text(ass)

plan={'episode':2,'start':START,'end':END,'source_video_id':'XHIqdEfCi4s','source_segment_seconds':DURATION,'subtitle_languages':['zh-Hans'],'outro_seconds':8.066667,'boundary_reason':'End after complete thanks sentence at2397.315, before new story at2397.317; ep3 starts at identical boundary.','layout':'original_16_9_with_in_picture_simplified_subtitles_no_added_bands','watermark':{'text':'hujohnclip_','position':[960,540],'opacity':.35,'burned_in':True},'branding_version':'2026-10-17-v2','logo_profile':'../logo-profile.json','screen_translation_file':'screen-captions.zh-Hans.json','screen_notes_file':'screen-notes.zh-Hans.json','original_audio':True,'extra_music':False,'extra_voiceover':False}
write('plan.json',plan)
meta={'title':'【简体中字】太阳猜新词翻车！大声重逢刘在石｜韩国综艺合集 ep2','description':'太阳带乔纳森挑战平壤冷面，猜流行语却接连翻车；大声与刘在石久违重逢，聊起团体活动、跳舞和各付各的饭钱。\n本集包含《全知干预视角》《玩什么好呢》相关片段，按原片顺序分集，源片范围19:57.663–39:57.317；下集从同一时间点继续。\n分集导航：ep1 https://www.bilibili.com/video/BV1mdJe6hEDh\n来源：MBC WORLD 官方综艺合集 https://www.youtube.com/watch?v=XHIqdEfCi4s\n简体中文字幕及画面文字翻译：hujohnclip_。保留原音，素材及节目版权归原权利人。\n片尾三连动画素材：https://www.youtube.com/watch?v=cBL8ty9uaNU\n一键三连，关注看后续分集！','tags':['韩国综艺','太阳','大声','刘在石','简体中文字幕','全知干预视角','玩什么好呢','搞笑'],'language':'zh-Hans','tid':71,'copyright':2,'source_url':'https://www.youtube.com/watch?v=XHIqdEfCi4s','target_uid':'3632309030881791','scheduled_publication':'2026-10-17T17:00:00+08:00'}
write('metadata.json',meta)

im=Image.open(HERE/'frames/0460.jpg').resize((1920,1080)).convert('RGBA')
for box in [(56,38,378,210),(1580,44,1880,198)]:
    im.paste(im.crop(box).filter(ImageFilter.GaussianBlur(26)),box)
overlay=Image.new('RGBA',im.size);d=ImageDraw.Draw(overlay)
d.rectangle((0,700,1920,1080),fill=(10,18,25,225));d.rounded_rectangle((60,40,580,142),radius=18,fill='#122432')
f=lambda s:ImageFont.truetype(FONT,s)
d.text((90,59),'简体中字  第二集',font=f(52),fill='white')
d.text((70,735),'太阳：突然变帅了？！',font=f(96),fill='white')
d.text((70,866),'猜词翻车现场  ×  大声重逢刘在石',font=f(67),fill='#88e5ed')
d.text((70,995),'韩国综艺合集 · 按原片顺序分集',font=f(38),fill='#c1ced5')
Image.alpha_composite(im,overlay).convert('RGB').save(HERE/'poster-bilibili.jpg',quality=95)

state_path=HERE.parents[2]/'variety-state.json';state=json.loads(state_path.read_text())
state['episodes'][1].update(start=START,end=END,state='translated_pending_export')
state['episodes'][2]['start']=END
state_path.write_text(json.dumps(state,ensure_ascii=False,indent=2)+'\n')
write('translation-review.json',{'dialogue_cues':len(rows),'dialogue_method':'All453 cues rewritten against supplied ko/en/zh-TW tracks; proper names checked with local glossary.','screen_groups_reviewed':len(groups),'source_contact_sheets_reviewed':31,'screen_cues':len(screen),'background_note_spans':len(notes),'sampling_interval_seconds':1,'background_text_handling':'Repeated smoke/alcohol sign and menus have separate translated notes; small apparel brand names retained as proper names; OCR noise and already-legible numbers are not invented into captions.','detailed_inserts':['cold-noodle instructions','English worksheet visible portion, clipped final clause indicated','historic programme resume'],'full_realtime_audio_listening':False})
print(json.dumps({'dialogue':len(rows),'screen':len(screen),'notes':len(notes),'duration':DURATION},ensure_ascii=False))
