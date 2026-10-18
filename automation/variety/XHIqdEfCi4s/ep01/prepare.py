from pathlib import Path
import json, re, sys
from opencc import OpenCC

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
END = 1197.663
cc = OpenCC('tw2sp')
data = json.loads((ROOT/'captions.zh-TW.json3').read_text())
events = [e for e in data['events'] if 'segs' in e and e['tStartMs']/1000 < END]
fix = {
0:'- 我要买那套衣服！\n- 噗咿噗咿！', 1:'太阳越来越有味道了',2:'就照这个样子买！',
3:'大家好，我是太阳的经纪人金京来',6:'- 他只比我大一岁\n- 真的吗？',7:'- 这等于又补了一刀\n- 真的？',
11:'- 现在是做经纪人的第十二年\n- 很有气场啊',13:'原来还有这样青涩的时候',18:'时隔六年，终于又要发行个人专辑了',
19:'- 就是这个！\n- 要出来了！',20:'大家～',21:'大家～',22:'真的，没必要这么深情吧',
24:'你们也！想！',25:'你们也想我了吗？',28:'所以中间有些地方有点硬接',30:'听说有从国外来的朋友！',
37:'- 没错！\n- 居然来了这么一出',38:'- 今天就是发专辑的日子\n- 对啊',40:'终于到了发行日',
45:'- 以前还没有这种直播呢\n- 出发吧',46:'- 也没有舞蹈挑战\n- 我们第一个正式行程……',
50:'你的眼睛都充血了',63:'- 那当然\n- 是啊，粉丝们……',69:'倒计时六小时',
78:'- 已经到了这样的年纪啊\n- 所以我就想',85:'就像传说中的宝可梦那种感觉？',86:'- 差不多吧\n- 传说中的宝可梦，哈哈',
88:'始祖鸟',89:'也可能像始祖鸟那样',91:'- 传说中的宝可梦\n- 这个形容太合适了',92:'休息得怎么样？',
104:'我们京来哥啊……',105:'好久没有这样不用我开口，就主动送香蕉来了',109:'以前活动忙的时候，京来哥……',
110:'我一直控制饮食，不能随便吃东西嘛',111:'可不知从什么时候开始！',115:'我敢说，他那天肯定也吃了什么好吃的',
120:'得好好吃京来哥拿来的香蕉',121:'京来哥拿来的香蕉',123:'有一次去美国拍摄',124:'当时我在严格控制饮食，什么都没吃',
125:'但去美国拍摄的时候',128:'我饿得不行，他又在饭点去餐车吃过饭了',131:'我饿坏了，就让他帮我找根香蕉',
138:'接过香蕉一摸，居然是热的',143:'我说“找根香蕉”，他听成了“烤根香蕉”',
146:'- 金京来经纪人好可爱\n- 不过确实好吃',148:'我说找根香蕉，你听成烤根香蕉了？',
160:'前不久拍音乐视频那天，志龙来了',161:'就是权志龙',162:'他问：“哥，你还在公司上班啊？”',
163:'还说：“从你给他烤香蕉时，我就看出来了！”',165:'我会一辈子陪在他身边',167:'想吃什么，我都给他烤！',
178:'待机室在这边',184:'看来是在找想吃的东西',188:'经纪人也紧张吗？',194:'那是什么？饭吗？',
195:'是他的饮食餐',196:'- 谁准备的？\n- 等等，难道是……',197:'是有人替他准备的！',198:'是家里给他做的！',
199:'- 不是你自己做的，是那位给你做的吧？\n- 对',200:'是不是很厉害？',204:'- 今天换成鸡蛋卷了\n- 鸡蛋卷',
206:'我开动了',207:'充满爱的料理',208:'看太阳的表情，就更感动了',209:'- 他太喜欢了\n- 眼神都甜得要滴蜜了',
217:'经纪人吃了紫菜包饭，心情也变好了吧',218:'离新歌公开',219:'还剩一个小时',228:'请朝椅子正前方这边看',
233:'评论刷得太快了',234:'粉丝们该等这一刻等了多久啊',235:'大家～',236:'现在已经完全接受这个梗了',
237:'他说“大家”的次数比尹福姬还多',238:'大家～',239:'真的好想你们',240:'你们也想我了吧',
249:'新歌《氛围》就要公开了，由防弹少年团朴智旻参与演唱',
254:'看看大家的期待留言',257:'“哇，传奇旁边又是传奇，迪格特、迪格特、迪格特”',258:'“迪格特、迪格特、迪格特”',
259:'这里其实表示“瑟瑟发抖”！',260:'- 你竟然逐个念字母？！\n- 逐个念字母？！',
261:'- 我一直以为就该这么念\n- 真的吗？',263:'“怎么会把这个缩写逐个念成字母呢？”',
269:'啊，原来是因为一直唱……',271:'- 已经到这种程度了吗？\n- 因为他是主唱？',
284:'声音氛围',285:'杨世炯，这是什么意思？',295:'我仍然能感受到你',
302:'- 次年黄昏，百花盛开的春天\n- 我喜欢这首歌',303:'- 仲夏夜之梦\n- 听这首就忍不住流泪',
305:'秋意渐浓，冬雪飘落',306:'一年四季，春天又来了',308:'- 如今，道一声再见\n- 太喜欢了',
309:'- 我的青春与大爆炸乐队相伴……\n- 我们曾经美好的',310:'春、夏、秋、冬',
312:'染上绯红，留下青蓝的伤痕，掠过心间',315:'我们将会美好的',317:'总之，能在今天久违地',
318:'通过倒计时直播见到大家，我真的很开心',319:'希望大家多多喜爱即将公开的新歌',320:'《氛围》，朴智旻参与演唱',
322:'我是太阳',325:'不知道自己表现得怎么样，时间过得太快了',326:'- 总之，谢谢大家\n- 辛苦了',327:'辛苦了',
332:'打扰了',333:'什么？！',335:'- 居然还是朋友\n- 乔纳森怎么会在这里？',
341:'从纪录节目《人间剧场》开始，我就看过他',342:'- 那你也看过帕特里夏吧\n- 原来你看过',
343:'那时给我留下了很深的印象',344:'- 我就像认识很久的朋友一样上前搭话\n- 好羡慕',
345:'还问了他的电话号码',346:'我们就这样熟起来了',347:'那你们经常见面、联系吗？',
350:'我也常邀请他来家里',352:'可你为什么完全没跟妹妹说呢？',354:'说是要跟太阳哥一起吃饭',
359:'- 我认识的人，他基本都……\n- 都知道',360:'这还是头一次听说',361:'居然有我不认识的人',
362:'这件事一直没跟哥说',363:'以前我常跟乔纳森见面，一起去吃好吃的',364:'那次是在面包店吧？',
365:'有个小朋友朝我们走过来',368:'“认出我了啊”',370:'我想着“这可怎么办”，结果那孩子直接进来了',
371:'头都不回，径直走向乔纳森',372:'说自己是他的超级粉丝',376:'- 帮他们拿了纸和笔\n- 没错',
380:'真不好意思',382:'但一想到能见乔纳森，还能吃平壤冷面',387:'经纪人，你吃过吗？',
388:'我经常吃，首尔的店基本都吃遍了',389:'- 真的吗？\n- 我们第一次就是一起去吃的',
396:'那我选平壤冷面',398:'乔纳森各种韩国菜都喜欢，也都吃得惯',
399:'- 但他说没吃过平壤冷面\n- 所以那是他第一次吃啊',401:'能品出它的味道，就算是韩国人了',
}

rows=[]
for i,e in enumerate(events):
    text = fix.get(i, cc.convert(''.join(s['utf8'] for s in e['segs'])))
    text = text.replace('\u200b','').replace('\u200d','').replace('慶來','京来').replace('庆来','京来').replace('BIGBANG','大爆炸乐队')
    text = re.sub(r'^[。，！、；\s]+', '', text)
    text = re.sub(r'\s+([，。！？])',r'\1',text)
    text = text.replace('——','- ').replace('──','- ')
    if ' - ' in text and '\n' not in text: text=text.replace(' - ','\n- ')
    # Uniformly use mainland spellings after editorial overrides too.
    text = cc.convert(text).replace('幺','么').replace('MV','音乐视频')
    if i == 358: text = '- 说不定是哪个朴太阳、崔太阳\n- 我想大概是假的吧'
    if not text: continue
    a=e['tStartMs']/1000; b=min(END,a+e['dDurationMs']/1000)
    rows.append({'index':i,'start':a,'end':b,'text':text,'source':'source Chinese track, converted and compared with Korean/English'})
(HERE/'captions.zh-Hans.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
def stamp(x):
    ms=round(x*1000);h,ms=divmod(ms,3600000);m,ms=divmod(ms,60000);s,ms=divmod(ms,1000)
    return f'{h:02}:{m:02}:{s:02},{ms:03}'
(HERE/'captions.zh-Hans.srt').write_text('\n\n'.join(f"{i}\n{stamp(c['start'])} --> {stamp(c['end'])}\n{c['text']}" for i,c in enumerate(rows,1))+'\n')
source={'file':str(HERE/'source.mp4'),'metadata':{'source_video_id':'XHIqdEfCi4s','source_url':'https://www.youtube.com/watch?v=XHIqdEfCi4s','source_channel_id':'UC70u2e8gK14R7QfFs7ehNDw','source_channel':'MBC WORLD','original_start_seconds':0,'rights':{'status':'unknown','creator_license_asserted':False}}}
(ROOT/'source.json').write_text(json.dumps(source,ensure_ascii=False,indent=2)+'\n')
plan={'start':0,'end':END,'episode':1,'source_video_id':'XHIqdEfCi4s','subtitle_languages':['zh-Hans'],'source_segment_seconds':END,'outro_seconds':6,'boundary_reason':'End before a new question at 19:57.663; episode2 starts at same time, preserving the entire next answer.','screen_translation_file':'screen-captions.zh-Hans.json','layout':'original_16_9_with_in_picture_simplified_subtitles_no_added_bands','watermark':{'text':'hujohnclip_','position':[960,540],'opacity':0.35,'burned_in':True},'original_audio':True,'extra_music':False,'extra_sfx':False,'extra_voiceover':False}
(HERE/'plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n')
meta={'title':'【简体中字】太阳回归准备：经纪人的烤香蕉名场面｜韩国综艺合集 ep1','description':'太阳回归前有多紧张？经纪人金京来的烤香蕉名场面、爱心便当、倒计时直播，还有与乔纳森的友情。\n本集为《全知干预视角》相关片段，按原片顺序分集，本集源片范围00:00–19:57.663；后续从同一时间点继续。\n来源：MBC WORLD 官方综艺合集 https://www.youtube.com/watch?v=XHIqdEfCi4s\n简体中文字幕整理及画面文字翻译：hujohnclip_。保留原音；素材及节目版权归原权利人。\n一键三连，关注看后续分集！','tags':['韩国综艺','太阳','全知干预视角','简体中文字幕','搞笑','综艺合集'],'language':'zh-Hans','tid':71,'category_name':'综艺','copyright':2,'source_url':'https://www.youtube.com/watch?v=XHIqdEfCi4s','target_uid':'3632309030881791'}
(HERE/'metadata.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n')
state_path=ROOT.parents[1]/'variety-state.json'; state=json.loads(state_path.read_text());state['episodes'][0]['end']=END;state['episodes'][1]['start']=END;state_path.write_text(json.dumps(state,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'dialogue_cues':len(rows),'editorial_overrides':len(fix),'source_end':END},ensure_ascii=False))
