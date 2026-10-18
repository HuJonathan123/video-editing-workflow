from pathlib import Path
import sys,datetime,json
ROOT=Path.cwd()/'automation'
sys.path.insert(0,str(ROOT));import pipeline as p
F=Path(__file__).resolve().parent
base=F.parent.parent.parent
raw=p.read_json(F/'heartbeat-20261018-1100-archives.json')
public=p.read_json(F/'heartbeat-20261018-1100-public.json')
item=next(x for x in raw['data']['arc_audits'] if x['Archive']['bvid']=='BV1C1nT67EZV')
a=item['Archive'];data=public['data'];now=datetime.datetime.now(datetime.timezone.utc).isoformat()
assert a['state']==-2 and data['state']==-2 and item['cid_list']==[42835574999] and data['cid']==42835574999 and data['duration']==1215
problems=item.get('problem_detail',[]);reasons=[x['reject_reason'] for x in problems]
fields={'state':'rejected','archive_state':-2,'archive_state_desc':a['state_desc'],'published_verified':False,'submission_verified':True,'schedule_verified':False,'current_cid':42835574999,'archive_duration_seconds':1215,'platform_duration_seconds':1215,'platform_revision_duration_verified':True,'public_revision_matches':True,'public_api_code':public['code'],'platform_dtime':0,'verified_at':now,'rejection_reason':'；'.join(reasons),'problem_detail':problems,'no_automatic_reupload':True,'matching_new_archives':1}
for name in ['bilibili-upload-state.json','run-result.json']:
 state=p.read_json(F/name);state.update(fields);state['official_ui_audit_in_progress']=False;state['previous_ui_proof_historical']=True;p.write_json(F/name,state)
canonical=p.read_json(base/'bilibili-upload-state.json');assert canonical['bvid']=='BV1C1nT67EZV';canonical.update(fields);p.write_json(base/'bilibili-upload-state.json',canonical)
p.write_json(F/'bilibili-archives-verification.json',raw);p.write_json(base/'bilibili-archives-verification.json',raw)
p.write_json(F/'bilibili-public-verification.json',public);p.write_json(base/'bilibili-public-verification.json',public)
run={'automation_id':'bilibili','trigger_time':'2026-10-18T02:59:31.295Z','checked_at':now,'target_slot':'2026-10-18T12:00:00+08:00','result':'no_upload_current_source_review_rejected','uploads_this_run':0,'episode3_bvid':'BV1C1nT67EZV','episode3_state':'rejected','episode3_cid':42835574999,'episode3_duration_seconds':1215,'rejection_reasons':reasons,'ep1_ep2_archive_states':[0,0],'ep4_state':'queued_not_prepared','ep4_export_available':False,'next_source_started':False,'navigation_updated':False,'reason_navigation_not_updated':'第三集未公开，不向ep2添加未公开下一集链接。','collection_check_before_upload_not_applicable':'本轮不投稿；最近核实功能仍要求Lv2。','youtube_tiktok_actions':False,'paid_calls':0,'raw_archive_receipt':str(F/'heartbeat-20261018-1100-archives.json'),'raw_public_receipt':str(F/'heartbeat-20261018-1100-public.json')}
p.write_json(ROOT/'variety/runs/20261018-1100.json',run)
with p.locked():
 vs=p.read_json(ROOT/'variety-state.json');ep=next(x for x in vs['episodes'] if x['episode']==3);ep.update({k:v for k,v in fields.items() if k!='problem_detail'});ep.update(last_verified_at=now,platform_ui_status=['退回仅自见'])
 for epn in [1,2]:
  e=next(x for x in vs['episodes'] if x['episode']==epn)
  audit=next(x['Archive'] for x in raw['data']['arc_audits'] if x['Archive']['bvid']==e['bvid']);assert audit['state']==0
  e.update(archive_state=0,archive_state_desc=audit['state_desc'],last_verified_at=now)
 vs['episode3_music_new_video'].update(fields)
 vs['source_publication_hold'].update(current_modified_submission_state='rejected',last_verified_at=now,last_updated_at=now,reason='用户要求的独立新稿BV1C1nT67EZV（CID42835574999、1215秒）亦因版权退回；保留全部稿件与证据，不自动重复投稿或继续同来源ep4。')
 vs.update(last_verified_at=now,last_heartbeat_run=run,next_episode_to_prepare=3)
 p.write_json(ROOT/'variety-state.json',vs)
 ai=p.read_json(ROOT/'ai-state.json');ai['bilibili_variety_episode3_music_new_video']=vs['episode3_music_new_video'];ai['bilibili_variety_last_heartbeat']=run;p.write_json(ROOT/'ai-state.json',ai)
 history=p.read_json(ROOT/'publication-history.json');hist=history[canonical['publication_history_key']]['platforms']['bilibili'];hist.update(status='failed',archive_state=-2,current_cid=42835574999,updated_at=now,rejection_reasons=reasons,no_automatic_reupload=True);p.write_json(ROOT/'publication-history.json',history)
 collection=p.read_json(ROOT/'variety/collection-state.json');collection['sources']['XHIqdEfCi4s']['latest_ep3_review']={'bvid':'BV1C1nT67EZV','state':'rejected','public_verified':False,'checked_at':now};p.write_json(ROOT/'variety/collection-state.json',collection)
workflow=ROOT/'variety-workflow.md';text=workflow.read_text();note=f'**{now} 最新核实：独立新稿也已退回。** `BV1C1nT67EZV`、CID`42835574999`、平台时长1215秒，Archive与公开接口均state=-2“退回仅自见”；理由“{fields["rejection_reason"]}”。此前“审核中”的记录已过时。本轮未上传，保留ep1/ep2公开导航；不重复ep3、不推进同来源ep4。11:00任务回执：`automation/variety/runs/20261018-1100.json`。\n\n'
workflow.write_text(text.replace('# Bilibili 韩国综艺翻译分集\n\n','# Bilibili 韩国综艺翻译分集\n\n'+note,1))
print(json.dumps(run,ensure_ascii=False))
