from pathlib import Path
import sys,datetime,json,hashlib,shutil
ROOT=Path.cwd()/'automation'
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'variety'))
import pipeline as p
import publish_episode as u
F=Path(__file__).resolve().parent
MUSIC=F.parent
BASE=MUSIC.parent.parent
VIDEO=MUSIC/'ep03-local-11min-music.mp4'
STATE=F/'bilibili-upload-state.json'
OLD_BVID='BV1aiJz6SEXJ'
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
state=p.read_json(STATE);meta=p.read_json(F/'metadata.json');q=p.read_json(MUSIC/'quality.json');sha=meta['video_sha256'];key=state['publication_history_key']
before=p.read_json(F/'bilibili-archives-preflight.json');before_ids={x['Archive']['bvid'] for x in before['data']['arc_audits']}
s=u.session(F);after=u.archives(s);p.write_json(F/'bilibili-archives-verification.json',after)
matches=[x for x in after['data']['arc_audits'] if x['Archive']['title']==meta['title'] and x['Archive']['bvid'] not in before_ids]
assert len(matches)==1,'New submission not unambiguously found; do not upload again'
audit=matches[0];a=audit['Archive'];bvid=a['bvid'];assert bvid!=OLD_BVID and str(a['mid'])=='3632309030881791'
public=s.get('https://api.bilibili.com/x/web-interface/view',params={'bvid':bvid},timeout=30).json();p.write_json(F/'bilibili-public-verification.json',public)
d=public.get('data',{});cid=(audit.get('cid_list') or [None])[0]
published=public.get('code')==0 and d.get('state')==0 and d.get('cid')==cid and str(d.get('owner',{}).get('mid'))=='3632309030881791'
status='published' if published else 'rejected' if a['state']==-2 else 'submitted_for_review'
state.update(state=status,bvid=bvid,url='https://www.bilibili.com/video/'+bvid,aid=a['aid'],current_cid=cid,submission_verified=True,published_verified=published,archive_state=a['state'],archive_state_desc=a['state_desc'],platform_dtime=a.get('dtime'),archive_duration_seconds=a.get('duration'),public_api_code=public.get('code'),verified_at=now(),archive_count_before=len(before_ids),archive_count_after=len(after['data']['arc_audits']),new_archive_created=True,uploaded=True)
if status=='rejected':state['problem_detail']=audit.get('problem_detail',[])
p.write_json(STATE,state);p.write_json(F/'run-result.json',state)
archive=F/'previous-canonical-state';archive.mkdir(exist_ok=True)
for name in ['bilibili-upload-state.json','metadata.json']:
 if (BASE/name).exists() and not (archive/name).exists():shutil.copy2(BASE/name,archive/name)
p.write_json(BASE/'bilibili-upload-state.json',state);p.write_json(BASE/'metadata.json',meta)
p.write_json(BASE/'bilibili-archives-verification.json',after);p.write_json(BASE/'bilibili-public-verification.json',public)
with p.locked():
 h=p.read_json(ROOT/'publication-history.json');h[key]['platforms']['bilibili'].update(status='published' if published else 'failed' if status=='rejected' else 'submitting',id=bvid,url=state['url'],archive_state=a['state'],current_cid=cid,updated_at=now());p.write_json(ROOT/'publication-history.json',h)
 vs=p.read_json(ROOT/'variety-state.json');ep=next(x for x in vs['episodes'] if x['episode']==3)
 ep.setdefault('previous_bvids',[])
 if OLD_BVID not in ep['previous_bvids']:ep['previous_bvids'].append(OLD_BVID)
 ep.update(state=status,bvid=bvid,url=state['url'],current_cid=cid,current_video_file=str(VIDEO),video_sha256=sha,publication_history_key=key,submission_verified=True,published_verified=published,archive_state=a['state'],archive_state_desc=a['state_desc'],verified_at=now(),scheduled_publication=None,platform_dtime=a.get('dtime'),replacement_state_file=None,new_video_state_file=str(STATE),platform_revision_duration_verified=False)
 vs['episode3_music_append_local'].update(state='previous_submission_rejected',previous_bvid_preserved=OLD_BVID,current_new_bvid=bvid)
 vs['episode3_music_new_video']={**state,'path':str(F)};vs.update(last_submitted_bvid=bvid,last_attempt_at=now(),last_attempt_episode=3,last_attempt_result='new_independent_video_submitted_per_user_request')
 vs['source_publication_hold'].update(bvid=bvid,current_modified_submission_bvid=bvid,current_modified_submission_state=status,last_verified_at=now(),reason='用户明确要求独立新视频，已新建BVID；保留原稿，等待新稿实际审核结果，不自动重传或继续ep4。')
 p.write_json(ROOT/'variety-state.json',vs)
 ai=p.read_json(ROOT/'ai-state.json');ai['bilibili_variety_episode3_music_new_video']=vs['episode3_music_new_video'];p.write_json(ROOT/'ai-state.json',ai)
 collection=p.read_json(ROOT/'variety/collection-state.json');pending=collection['sources']['XHIqdEfCi4s'].setdefault('pending_existing_bvids',[])
 if bvid not in pending:pending.append(bvid)
 collection['sources']['XHIqdEfCi4s']['pending_navigation_updates']=[{'from_bvid':'BV1XNJe6iE1E','to_episode':3,'to_bvid':bvid,'condition':'ep3 public_verified=true','state':'waiting_for_target_publication','action':'新稿公开后再添加真实下一集导航。'}]
 p.write_json(ROOT/'variety/collection-state.json',collection)
workflow=ROOT/'variety-workflow.md';text=workflow.read_text()
note=f'**{now()} 最新独立新稿：** 用户明确要求发布成新视频，不再替换原稿。已通过social-auto-upload新建`{bvid}`，CID`{cid}`，1214.717秒；平台“{a["state_desc"]}”，公开核实={published}。原`{OLD_BVID}`保留，其新增音乐版已确认退回（CID42835250363、时长1215秒）。本次独立投稿为用户明确要求的单次例外，不自动重复，也不自动推进ep4。新稿回执：`{STATE.relative_to(ROOT.parent)}`。\n\n'
workflow.write_text(text.replace('# Bilibili 韩国综艺翻译分集\n\n','# Bilibili 韩国综艺翻译分集\n\n'+note,1))
print(json.dumps({k:state[k] for k in ['state','bvid','url','current_cid','archive_state_desc','new_archive_created','archive_count_before','archive_count_after','published_verified']},ensure_ascii=False),flush=True)
