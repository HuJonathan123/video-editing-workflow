from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from opencc import OpenCC
import json, math, re, subprocess, sys

HERE=Path(__file__).resolve().parent
END=1197.663
W,H=1920,1320
cc=OpenCC('t2s')
fontpath='/System/Library/Fonts/STHeiti Medium.ttc'
def font(size):return ImageFont.truetype(fontpath,size)
def center(draw,xy,text,size,fill):
    f=font(size);box=draw.textbbox((0,0),text,font=f)
    draw.text((xy[0]-(box[2]-box[0])/2,xy[1]-(box[3]-box[1])/2),text,font=f,fill=fill)
def write(name,d): (HERE/name).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')

groups=json.loads((HERE/'ocr-groups.json').read_text())
trans={int(l.split('|',1)[0]):l.split('|',1)[1] for l in (HERE/'screen-translations.txt').read_text().splitlines()}
corrections={1:'太阳／门上标识：紧急出口',2:'紧急出口',104:'经纪人拿来了什么东西',110:'我们京来哥啊……',170:'好紧张',171:'妆容完成',197:'啊……好紧张',203:'经纪人也同样紧张，别误会',204:'经纪人也同样紧张，别误会',205:'经纪人，你看起来睡得很好啊……？',231:'准备好了，请坐到椅子上',258:'太阳哥！／太阳！／啊啊啊！',259:'太阳哥！／太阳！／啊啊啊！',287:'拍摄后才知道“瑟瑟发抖”的正确念法',300:'什么？居然这样问偶像界顶尖舞者？／期待留言回顾',303:'“太阳不是主唱吗？怎么想象不出他跳舞？”／六天前，四千九百八十五次浏览，四人推荐',319:'第二环节：太阳的氛围／第一项：空白氛围；第二项：声音氛围',324:'咂嘴／杨世炯，这是什么意思？',327:'接下来，聆听太阳的音乐',366:'大爆炸乐队全员的歌，好想念',378:'为了那一刻～',380:'声音氛围',381:'我们将会美好的',444:'如果死前只能吃一样东西？'}
trans.update(corrections)
# UI digits already remain legible in the original frame. Translate labels rather
# than attaching a sampled, changing viewer count to a multi-second group.
for k,v in list(trans.items()):
    v=re.sub(r'／一百二十八万订阅者，[^／]*赞','／订阅者、点赞、分享',v)
    v=re.sub(r'／[一二三四五六七八九十百千万零]+人观看','／当前观看人数',v)
    v=re.sub(r'／[一二三四五六七八九十百千万零]+赞','／点赞',v)
    trans[k]=cc.convert(v).replace('幺','么')
screen=[]
for g in groups:
    text=trans[g['id']]
    if text:
        screen.append({'start':g['start'],'end':min(g['end'],END),'text':text,'ocr_group':g['id'],'timing_precision':'one-second frame samples; editorial representative-image check'})
# Source programme logo is preserved and identified in Chinese on every frame.
write('screen-captions.zh-Hans.json',screen)

def stamp(t):
    cs=round(t*100);h,cs=divmod(cs,360000);m,cs=divmod(cs,6000);s,cs=divmod(cs,100)
    return f'{h}:{m:02}:{s:02}.{cs:02}'
def wrap(text,cap):
    lines=[]
    for line in text.split('\n'):
        while len(line)>cap:
            cut=max([line.rfind(s,0,cap+1)+1 for s in '，。？！／；']+[0])
            if cut<cap//2:cut=cap
            lines.append(line[:cut]);line=line[cut:]
        if line:lines.append(line)
    return r'\N'.join(lines)
ass='''[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Dialogue,Heiti SC,54,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,1,0,0,0,100,100,0,0,1,4,2,5,50,50,0,1
Style: Screen,Heiti SC,37,&H008CEBFF,&H00FFFFFF,&H00000000,&H00000000,1,0,0,0,100,100,0,0,1,3,1,5,50,50,0,1
Style: Credit,Heiti SC,24,&H00B6B6B6,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,1,0,5,0,0,0,1
Style: Watermark,Arial,32,&HA6FFFFFF,&HA6FFFFFF,&HCC000000,&H00000000,0,0,0,0,100,100,0,0,1,1,0,5,0,0,0,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''
def event(a,b,style,text):
    global ass
    ass+=f'Dialogue: 2,{stamp(a)},{stamp(b)},{style},,0,0,0,,{text}\n'
for c in json.loads((HERE/'captions.zh-Hans.json').read_text()):
    event(c['start'],c['end'],'Dialogue',r'{\pos(960,1010)}'+wrap(c['text'],31))
for c in screen:
    event(c['start'],c['end'],'Screen',r'{\pos(960,70)}'+wrap('画面：'+c['text'],42))
event(0,END,'Credit',r'{\an7\pos(32,180)}全知干预视角')
event(0,END,'Watermark',r'{\pos(960,540)}hujohnclip_')
(HERE/'captions.ass').write_text(ass)

im=Image.new('RGB',(W,H),'#101824');d=ImageDraw.Draw(im)
d.rounded_rectangle((100,100,W-100,H-100),radius=45,outline='#31404d',width=3)
center(d,(960,235),'这一集先看到这里',80,'#ffffff')
center(d,(960,360),'一键三连',108,'#66d9ef')
for x in [500,960,1420]:d.ellipse((x-130,500,x+130,760),fill='#223447',outline='#66d9ef',width=5)
# Geometric thumbs-up, coin and star avoid missing emoji glyphs.
d.polygon([(436,620),(484,620),(513,548),(542,548),(544,594),(564,603),(568,618),(554,687),(489,687),(484,677),(436,677)],fill='#ffffff')
d.line([(481,620),(481,677)],fill='#223447',width=6)
d.ellipse((889,559,1031,701),outline='#ffffff',width=10)
d.ellipse((903,573,1017,687),outline='#ffffff',width=3)
center(d,(960,631),'币',65,'#ffffff')
points=[]
for i in range(10):
    a=-math.pi/2+i*math.pi/5;r=82 if i%2==0 else 36
    points.append((1420+r*math.cos(a),630+r*math.sin(a)))
d.polygon(points,fill='#ffffff')
for x,label in [(500,'点赞'),(960,'投币'),(1420,'收藏')]:center(d,(x,820),label,64,'#ffffff')
center(d,(960,1000),'关注看后续分集',88,'#ffffff')
center(d,(960,1130),'韩国综艺 · 简体中文字幕',40,'#9dafbf')
im.resize((1920,1080),Image.Resampling.LANCZOS).save(HERE/'outro.png')

# A source still and restrained Chinese cover; no generated likeness or image.
cover=Image.open(HERE/'frames/0483.jpg').resize((1920,1080))
overlay=Image.new('RGBA',cover.size,(0,0,0,0));od=ImageDraw.Draw(overlay)
od.rectangle((0,690,1920,1080),fill=(9,18,29,220));cover=Image.alpha_composite(cover.convert('RGBA'),overlay);d=ImageDraw.Draw(cover)
d.rounded_rectangle((70,65,590,160),radius=18,fill='#111c2b');d.text((100,83),'简体中字  第一集',font=font(52),fill='#ffffff')
d.text((70,730),'太阳回归前的紧张日常',font=font(96),fill='#ffffff')
d.text((70,865),'经纪人：“想吃什么，我都给你烤！”',font=font(66),fill='#80e4ec')
d.text((70,995),'全知干预视角 · 综艺合集',font=font(40),fill='#c1c9d5')
cover.convert('RGB').save(HERE/'poster-bilibili.jpg',quality=95)

def run(cmd,log):
    with (HERE/log).open('w') as f:
        subprocess.run([str(x) for x in cmd],cwd=HERE,stdout=f,stderr=subprocess.STDOUT,check=True)
if '--assets-only' in sys.argv:
    print(json.dumps({'screen_cues':len(screen),'dialogue_cues':402,'assets_ready':True}));sys.exit()
if not (HERE/'body.mp4').exists() or '--force' in sys.argv:
    run(['ffmpeg','-hide_banner','-y','-i',HERE/'source.mp4','-t',END,'-vf',"fps=30,ass=captions.ass,setsar=1",'-c:v','h264_videotoolbox','-b:v','5000k','-maxrate','7000k','-bufsize','10000k','-profile:v','high','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-ar','48000','-ac','2','-movflags','+faststart','body.mp4'],'render.log')
run(['ffmpeg','-hide_banner','-y','-loop','1','-framerate','30','-i','outro.png','-f','lavfi','-i','anullsrc=r=48000:cl=stereo','-t','6','-c:v','h264_videotoolbox','-b:v','5000k','-profile:v','high','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-ar','48000','-ac','2','-movflags','+faststart','outro.mp4'],'outro-render.log')
(HERE/'concat.txt').write_text("file 'body.mp4'\nfile 'outro.mp4'\n")
run(['ffmpeg','-hide_banner','-y','-f','concat','-safe','0','-i','concat.txt','-c','copy','-movflags','+faststart','preview.mp4'],'concat.log')
print(json.dumps({'rendered':str(HERE/'preview.mp4'),'screen_cues':len(screen)},ensure_ascii=False),flush=True)
