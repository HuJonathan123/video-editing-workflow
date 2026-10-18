from pathlib import Path
import sys,datetime,json,hashlib,subprocess,os,re,shutil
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
assert not STATE.exists(),'Attempt already exists. Verify rather than upload again.'
q=p.read_json(MUSIC/'quality.json');sha=p.digest(VIDEO)
assert q['technical_pass'] and q['visual_review_pass'] and sha==q['output_sha256']
meta=p.read_json(MUSIC/'submission-metadata.json')
meta.update(title='【简体中字】大声与刘在石聊近况、展示个人技｜韩国综艺 ep3＋11分钟音乐片尾',publication_mode='immediate_new_archive',user_explicit_new_archive_authorization=True)
meta.pop('target_bvid',None)
p.write_json(F/'metadata.json',meta)
s=u.session(F);before=u.archives(s);p.write_json(F/'bilibili-archives-preflight.json',before)
before_ids={x['Archive']['bvid'] for x in before['data']['arc_audits']}
assert not any(x['Archive']['title']==meta['title'] for x in before['data']['arc_audits']),'Matching new-video title already exists'
old_audit=next(x for x in before['data']['arc_audits'] if x['Archive']['bvid']==OLD_BVID)
assert old_audit['Archive']['state']==-2,'Prior archive is not a confirmed rejection; inspect first'
assert old_audit['cid_list']==[42835250363]
old_problem=old_audit.get('problem_detail',[])
old_receipt=p.read_json(MUSIC/'replacement-state.json');old_receipt.update(state='rejected',archive_state=-2,archive_state_desc=old_audit['Archive']['state_desc'],platform_duration_current_field=old_audit['Archive']['duration'],platform_revision_duration_verified=True,problem_detail=old_problem,verified_at=now(),published_verified=False)
p.write_json(MUSIC/'replacement-state.json',old_receipt)
p.write_json(MUSIC/'run-result.json',old_receipt)
key=hashlib.sha256(str(F).encode()).hexdigest()[:20]
state={'state':'submitting','started_at':now(),'tool':'social-auto-upload','publication_history_key':key,'video_sha256':sha,'current_video_file':str(VIDEO),'duration_seconds':q['duration_seconds'],'publication_mode':'immediate_new_archive','scheduled_publication':None,'expected_dtime':None,'target_uid':'3632309030881791','previous_bvid_preserved':OLD_BVID,'new_archive_requested':True,'user_authorization':'用户明确要求：发布成一个新的视频，不要重新投稿；新建独立BVID，不再更换原稿。','user_explicit_duplicate_source_authorization':True,'rights':'user_confirmed_no_authorization','published_verified':False,'submission_verified':False,'schedule_verified':False,'no_automatic_reupload':True}
with p.locked():
 h=p.read_json(ROOT/'publication-history.json');assert key not in h
 old_entry=h['d802338f14bbb81205f5'];old_entry['platforms']['bilibili'].update(status='failed',archive_state=-2,current_cid=42835250363,updated_at=now(),rejection_reasons=[x['reject_reason'] for x in old_problem])
 for rev in old_entry.get('revisions',[]):
  if rev.get('cid')==42835250363:rev.update(status='rejected',problem_detail=old_problem,verified_at=now())
 h[key]={'clip_folder':str(F),'source_video_id':'XHIqdEfCi4s','ranges':[[2397.317,2943.917]],'event':'kpop-variety-XHIqdEfCi4s-ep3-music-new-video-user-requested','video_sha256':sha,'state':'committed','created_at':now(),'previous_bvid_preserved':OLD_BVID,'explicit_duplicate_source_exception':state['user_authorization'],'platforms':{'bilibili':{'status':'submitting','publish_at':None,'updated_at':now()}}}
 p.write_json(ROOT/'publication-history.json',h);p.write_json(STATE,state)
 vs=p.read_json(ROOT/'variety-state.json');vs['episode3_music_new_video']={**state,'path':str(F)};p.write_json(ROOT/'variety-state.json',vs)
log=F/'bilibili-social-auto-upload-receipt.log'
cmd=[ROOT/'tools/social-auto-upload/.venv/bin/sau','bilibili','upload-video','--account','hujohnclip_','--file',VIDEO,'--title',meta['title'],'--desc',meta['description'],'--tid','71','--copyright','2','--source',meta['source_url'],'--tags',','.join(meta['tags']),'--thumbnail',F/'poster-bilibili.jpg']
print(json.dumps({'state':'submitting','new_archive_requested':True,'title':meta['title'],'bytes':VIDEO.stat().st_size},ensure_ascii=False),flush=True)
env=os.environ.copy();env['TZ']='Asia/Hong_Kong'
try:
 with log.open('w') as out:
  log.chmod(0o600)
  result=subprocess.run([str(x) for x in cmd],cwd=ROOT/'tools/social-auto-upload',env=env,stdout=out,stderr=subprocess.STDOUT,timeout=1800)
 state.update(state='submitted_awaiting_verification' if result.returncode==0 else 'unknown',cli_returncode=result.returncode,response_at=now(),raw_receipt=str(log))
except Exception as e:state.update(state='unknown',error_type=type(e).__name__,response_at=now(),raw_receipt=str(log))
p.write_json(STATE,state)
after=u.archives(s);p.write_json(F/'bilibili-archives-verification.json',after)
matches=[x for x in after['data']['arc_audits'] if x['Archive']['title']==meta['title'] and x['Archive']['bvid'] not in before_ids]
if len(matches)!=1:
 state.update(state='unknown',matching_new_archives=len(matches));p.write_json(STATE,state)
 print(json.dumps(state,ensure_ascii=False),flush=True);sys.exit(1)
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
