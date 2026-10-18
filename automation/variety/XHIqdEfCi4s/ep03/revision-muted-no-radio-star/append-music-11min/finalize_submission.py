from pathlib import Path
import sys,json,datetime,shutil
ROOT=Path(__file__).resolve().parents[5]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/'variety'))
import pipeline as p
import publish_episode as u
folder=Path(__file__).resolve().parent
base=folder.parent.parent
now=datetime.datetime.now(datetime.timezone.utc).isoformat()
s=u.session(folder)
r=u.archives(s);p.write_json(folder/'bilibili-archives-after-replacement.json',r)
audit=next(x for x in r['data']['arc_audits'] if x['Archive']['bvid']=='BV1aiJz6SEXJ')
a=audit['Archive'];cid=audit['cid_list'][0]
assert str(a['mid'])=='3632309030881791' and cid!=42834136039
meta=p.read_json(folder/'submission-metadata.json')
assert a['title']==meta['title'] and a['desc']==meta['description']
old=p.read_json(base/'bilibili-upload-state.json')
public=s.get('https://api.bilibili.com/x/web-interface/view',params={'bvid':a['bvid']},timeout=30).json()
p.write_json(folder/'bilibili-public-after-replacement.json',public)
data=public.get('data',{})
published=public.get('code')==0 and data.get('state')==0 and data.get('cid')==cid
rejected=a.get('state')==-2
status='published' if published else 'rejected' if rejected else 'submitted_for_review'
receipt=p.read_json(folder/'replacement-state.json')
receipt.update(state=status,submission_verified=True,submitted_at=now,verified_at=now,new_cid=cid,previous_cid=42834136039,archive_state=a['state'],archive_state_desc=a['state_desc'],platform_dtime=a.get('dtime'),published_verified=published,uploaded=True,new_archives_created=0,archive_count_after=len(r['data']['arc_audits']),duration_seconds=1214.717,platform_duration_current_field=a.get('duration'),platform_revision_duration_verified=data.get('cid')==cid,transcode_complete_verified_ui=False,tool='Bilibili official editor via browser',user_explicit_upload_authorization=True,no_automatic_reupload=True)
if rejected:receipt['problem_detail']=audit.get('problem_detail')
p.write_json(folder/'replacement-state.json',receipt)
p.write_json(folder/'run-result.json',receipt)
backup=folder/'attempts'/'previous-9min-rejected';backup.mkdir(parents=True,exist_ok=True)
for name in ['bilibili-upload-state.json','metadata.json','bilibili-archives-verification.json','bilibili-public-verification.json']:
 if (base/name).exists() and not (backup/name).exists():shutil.copy2(base/name,backup/name)
canonical={**old,**{k:receipt[k] for k in ['state','archive_state','archive_state_desc','submission_verified','published_verified','verified_at','duration_seconds']},'video_sha256':meta['video_sha256'],'current_video_file':meta['video_file'],'previous_cid':42834136039,'current_cid':cid,'raw_receipt':str(folder/'replacement-state.json'),'response_at':now,'publication_mode':'immediate_revision','scheduled_publication':None,'expected_dtime':None,'platform_dtime':0,'schedule_verified':False,'public_revision_matches':data.get('cid')==cid,'platform_duration_update_pending':data.get('cid')!=cid,'platform_revision_duration_verified':data.get('cid')==cid,'archive_duration_seconds':a.get('duration'),'previous_revision_rejection_reason':old.get('rejection_reason')}
for stale in ['rejection_reason','problem_detail','public_api_code','public_page_status']:
 canonical.pop(stale,None)
canonical['public_api_code']=public.get('code')
p.write_json(base/'bilibili-upload-state.json',canonical)
p.write_json(base/'metadata.json',meta)
p.write_json(base/'bilibili-archives-verification.json',r)
p.write_json(base/'bilibili-public-verification.json',public)
with p.locked():
 state=p.read_json(ROOT/'variety-state.json');ep=next(x for x in state['episodes'] if x['episode']==3)
 ep.update(state=status,video_sha256=meta['video_sha256'],current_video_file=meta['video_file'],current_cid=cid,archive_state=a['state'],archive_state_desc=a['state_desc'],submitted_at=now,verified_at=now,submission_verified=True,published_verified=published,platform_duration_current_field=a.get('duration'),platform_revision_duration_verified=data.get('cid')==cid,replacement_state_file=str(folder/'replacement-state.json'))
 for k in ['rejection_reason','violation_time','platform_duration_seconds']:ep.pop(k,None)
 state['last_attempt_at']=now;state['last_attempt_result']='submitted_appended_music_revision_for_review'
 state['source_publication_hold'].update(current_modified_submission_state=status,last_verified_at=now,reason='用户明确要求上传新增11分钟音乐版；已替换同一ep3稿件，待本次审核结果。保留后续自动投稿暂停，不自动重复投递。')
 state['episode3_music_append_local'].update(state=status,upload_requested_this_turn=True,uploaded=True,published=published,bvid=a['bvid'],current_cid=cid,submitted_at=now,receipt_file=str(folder/'replacement-state.json'),automatic_upload_authorized=False)
 p.write_json(ROOT/'variety-state.json',state)
 ai=p.read_json(ROOT/'ai-state.json');ai['bilibili_variety_episode3_music_append_local']=state['episode3_music_append_local'];p.write_json(ROOT/'ai-state.json',ai)
 h=p.read_json(ROOT/'publication-history.json');item=h[old['publication_history_key']]
 item['video_sha256']=meta['video_sha256'];item['platforms']['bilibili'].update(status='published' if published else 'failed' if rejected else 'submitting',id=a['bvid'],url=old['url'],archive_state=a['state'],current_cid=cid,updated_at=now,publish_at=None)
 for stale in ['rejection_reason','violation_time']:item['platforms']['bilibili'].pop(stale,None)
 item.setdefault('revisions',[]).append({'submitted_at':now,'bvid':a['bvid'],'cid':cid,'video_sha256':meta['video_sha256'],'asset_folder':str(folder),'status':status,'user_explicitly_requested':True,'appended_music_seconds':660,'total_duration_seconds':1214.717})
 p.write_json(ROOT/'publication-history.json',h)
 c=p.read_json(ROOT/'variety/collection-state.json');c.update(checked_at=now,available=False,observed_surface='ep3 replacement official edit page',download_disable_control_found=False);p.write_json(ROOT/'variety/collection-state.json',c)
for file in ['edit-manifest.json','quality.json']:
 d=p.read_json(folder/file);d.update(uploaded=True,published_verified=published,submission_receipt=str(folder/'replacement-state.json'))
 if file=='edit-manifest.json':d.update(status=status,publishing_authorized_this_turn=True)
 p.write_json(folder/file,d)
workflow=ROOT/'variety-workflow.md'
text=workflow.read_text()
note=f'**{now} 最新：用户明确要求上传新增11分钟音乐版。** 已替换同一第三集`BV1aiJz6SEXJ`，新CID`{cid}`，本地文件1214.717秒；当前平台“{a["state_desc"]}”，状态{a["state"]}，尚未核实公开。简介如实注明新增音乐。历史9分15秒版本退回记录保留；平台时长字段可能暂为旧值，核实必须匹配新CID。此明确指令仅授权本次替换，不自动重传或推进ep4。回执：`{folder.relative_to(ROOT.parent)}/replacement-state.json`。\n\n'
workflow.write_text(text.replace('# Bilibili 韩国综艺翻译分集\n\n','# Bilibili 韩国综艺翻译分集\n\n'+note,1))
print(json.dumps({'state':status,'bvid':a['bvid'],'new_cid':cid,'platform_status':a['state_desc'],'published':published,'archive_count':len(r['data']['arc_audits'])},ensure_ascii=False))
