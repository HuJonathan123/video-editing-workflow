"""Prepare a local review copy; preserve the rejected export and submission."""
from pathlib import Path
import datetime as dt
import hashlib
import json

HERE=Path(__file__).resolve().parent
ORIGINAL=HERE.parent
START=2397.317
DURATION=546.6
MUTES=[
    {'start':318.5,'end':396.0,'label':'《一天一天》演唱及伴奏整段静音'},
    {'start':470.8,'end':481.5,'label':'《眼、鼻、嘴》演唱整段静音'},
]

def write(name,data):
    (HERE/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')

def stamp(t):
    cs=round(t*100);h,cs=divmod(cs,360000);m,cs=divmod(cs,6000);s,cs=divmod(cs,100)
    return f'{h}:{m:02}:{s:02}.{cs:02}'

def seconds(text):
    h,m,s=text.split(':');return 3600*int(h)+60*int(m)+float(s)

original_plan=json.loads((ORIGINAL/'plan.json').read_text())
source_ass=(ORIGINAL/'captions.ass').read_text()
header,events=source_ass.split('[Events]\n',1)
header+='Style: CopyrightNotice,Heiti SC,34,&H008CEBFF,&H00FFFFFF,&H00000000,&H00000000,1,0,0,0,100,100,0,0,1,3,1,5,0,0,0,1\n'
lines=[]
for line in events.splitlines():
    if not line.startswith('Dialogue: '):
        lines.append(line);continue
    fields=line.split(',',9)
    begin,end=seconds(fields[1]),seconds(fields[2])
    if begin>=DURATION:continue
    fields[2]=stamp(min(end,DURATION));lines.append(','.join(fields))
notices=[
    (0,5,'本集演唱已静音；《广播明星》片段已跳过'),
    (318.5,396.0,'因版权问题，《一天一天》演唱已静音'),
    (470.8,481.5,'因版权问题，《眼、鼻、嘴》演唱已静音'),
    (539.5,DURATION,'因版权问题，已跳过本集《广播明星》片段'),
]
for begin,end,text in notices:
    lines.append(f'Dialogue: 4,{stamp(begin)},{stamp(end)},CopyrightNotice,,0,0,0,,{{\\pos(960,925)}}{text}')
(HERE/'captions.ass').write_text(header+'[Events]\n'+'\n'.join(lines)+'\n')
for name in ['captions.zh-Hans.json','screen-captions.zh-Hans.json','screen-notes.zh-Hans.json']:
    cues=json.loads((ORIGINAL/name).read_text())
    clipped=[{**c,'end':min(c['end'],DURATION)} for c in cues if c['start']<DURATION]
    write(name,clipped)
profile=json.loads((ORIGINAL/'logo-profile.json').read_text())
for r in profile['regions']:
    if 'end' in r:r['end']=min(r['end'],DURATION)
profile['review_scope']='Reuse checked early programme logo locations; no RadioStar frames retained.'
write('logo-profile.json',profile)
write('audio-mutes.json',MUTES)
write('copyright-notices.json',[{'start':a,'end':b,'text':c} for a,b,c in notices])
write('plan.json',{
    **original_plan,'start':START,'end':START+DURATION,
    'source_segment_seconds':DURATION,'episode':3,'revision':'muted-no-radio-star-local-preview',
    'layout':'original16:9 with in-picture simplified subtitles and copyright notices',
    'omitted_source_ranges':[[START+DURATION,original_plan['end']]],
    'original_audio':'retained outside specified muted intervals',
    'audio_mutes':MUTES,'local_preview_only':True,
    'boundary_reason':'Before RadioStar wipe-in; retain preceding programme conversation.',
    'original_episode_range':[original_plan['start'],original_plan['end']],
})
write('metadata.json',{
    'title':'【简体中字】大声与刘在石再聚｜第三集删减预览',
    'description':'第三集本地修改预览。保留《玩什么好呢》相关片段。\n'
        '《一天一天》《眼、鼻、嘴》演唱已静音，本集《广播明星》片段已跳过，画面内标明处理。\n'
        '本预览约九分十五秒，未投稿；不代表已获得版权授权或审核通过。\n'
        '来源：MBC WORLD https://www.youtube.com/watch?v=XHIqdEfCi4s\n'
        '简体中文字幕及画面文字翻译：hujohnclip_。素材及节目版权归原权利人。\n'
        '片尾素材：https://www.youtube.com/watch?v=cBL8ty9uaNU',
    'tags':['韩国综艺','大声','刘在石','简体中文字幕','玩什么好呢'],
    'copyright':2,'tid':71,'source_url':'https://www.youtube.com/watch?v=XHIqdEfCi4s',
    'language':'zh-Hans','local_preview_only':True,
})
write('sample-times.json',[0.2,3,80,136,200,310,318.3,319,327,345.8,374,395,396.2,444,470.6,471,475,481.3,481.8,539.7,545,546.8,549.5,553.8])
write('edit-manifest.json',{
    'created_at':dt.datetime.now(dt.timezone.utc).isoformat(),
    'user_request':'演唱禁音；跳过本集广播明星；简体中文版权处理提示',
    'base_export_sha256':hashlib.sha256((ORIGINAL/'preview.mp4').read_bytes()).hexdigest(),
    'base_bvid':'BV1aiJz6SEXJ','base_export_preserved':True,
    'audio_mutes':MUTES,'removed_original_episode_seconds':[DURATION,original_plan['source_segment_seconds']],
    'kept_source_range':[START,START+DURATION],
    'notice_scope':'Singing section mutes include interleaved reactions; original audio retained elsewhere.',
    'expected_export_seconds':DURATION+original_plan['outro_seconds'],
    'publication':'local_preview_only; no new upload and no appeal submitted',
    'rights':'User confirmed no authorization; original source publication hold remains.',
})
write('editorial-review.json',{'ready_to_publish':False,'reason':'Local preview requested; source rights unresolved; actual export QA pending.'})
print(json.dumps({'kept_seconds':DURATION,'expected_export_seconds':DURATION+original_plan['outro_seconds'],'mutes':MUTES},ensure_ascii=False))
