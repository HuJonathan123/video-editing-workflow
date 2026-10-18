"""Publish one complete story using standing format approval and durable dedupe."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,os,re,subprocess,sys
from zoneinfo import ZoneInfo
import requests
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import pipeline as p

def now():return dt.datetime.now(dt.timezone.utc).isoformat()
def write(path,data):p.write_json(path,data)
def session(folder):
 saved=p.read_json(ROOT/'tools/social-auto-upload/cookies/bilibili_hujohnclip_.json')
 s=requests.Session();s.cookies.update({c['name']:c['value'] for c in saved['cookie_info']['cookies']});s.headers.update({'User-Agent':'Mozilla/5.0','Referer':'https://www.bilibili.com/'})
 result=s.get('https://api.bilibili.com/x/web-interface/nav',timeout=30).json();d=result.get('data',{});identity={k:d.get(k) for k in ['isLogin','mid','uname']};write(folder/'bilibili-identity.json',identity)
 assert result.get('code')==0 and identity['isLogin'] and str(identity['mid'])=='3632309030881791','Wrong or expired account'
 return s

def archives(s,folder,name):
 r=s.get('https://member.bilibili.com/x/web/archives',params={'pn':1,'ps':50,'status':'pubed,not_pubed,is_pubing'},timeout=30).json();assert r.get('code')==0,'Archive lookup failed';write(folder/name,r);return r['data']['arc_audits']

def sync_state(folder,state):
 with p.locked():
  path=ROOT/'world-forgotten-state.json';d=p.read_json(path);plan=p.read_json(folder/'plan.json');meta=p.read_json(folder/'metadata.json')
  episodes=d.setdefault('episodes',[])
  if not episodes and d.get('publishing',{}).get('bvid'):
   episodes.append({'episode':1,'source_id':d['current_source_id'],'publishing':d['publishing'],'full_episode':d.get('full_episode'),'approval':d.get('approval'),'source_url':d['source_url'],'source_upload_date':d.get('source_upload_date'),'active_run':d.get('active_run'),'review_package':d.get('review_package')})
  item=next((e for e in episodes if e['episode']==plan['episode']),None)
  if item is None:item={'episode':plan['episode'],'source_id':plan['source_video_id']};episodes.append(item)
  item.update(publishing=state,folder=str(folder),source_url=meta['source_url'],full_episode={'path':str(folder/'preview.mp4'),'video_sha256':state.get('video_sha256')})
  d.update(current_source_id=plan['source_video_id'],source_url=meta['source_url'],source_channel=meta['source_channel'],source_duration_seconds=plan['end'],phase=state['state'],publishing=state,updated_at=now())
  d['source_upload_date']=meta.get('source_upload_date')
  d['format']={**d.get('future_format',{}),'applies_to':'current_and_future_episodes'}
  d['active_run']={'episode':plan['episode'],'source_id':plan['source_video_id'],'current_video':str(folder/'preview.mp4'),'status':state['state'],'verified_at':state.get('verified_at'),'upload_attempts':1}
  if d.get('next_episode',{}).get('source_id')==plan['source_video_id']:
   d['approval']=d['next_episode']['approval'];d['review_package']=d['next_episode'].get('review_package')
  d['publishing']['target_uid']='3632309030881791';d['publishing']['workflow']='social-auto-upload';d['publishing']['run_times']=['07:00','12:00','17:00','21:00'];d['publishing']['timezone']='Asia/Hong_Kong'
  d['full_episode']={'path':str(folder/'preview.mp4'),'video_sha256':state.get('video_sha256'),'duration_seconds':state.get('expected_duration_seconds'),'dialogue_caption_count':state.get('dialogue_caption_count'),'screen_translation_count':0,'review_file':str(folder/'editorial-review.json')}
  if d.get('next_episode',{}).get('source_id')==plan['source_video_id']:d['next_episode'].update(phase=state['state'],submitted=state.get('submission_verified',False),publishing=state,full_render_started=True)
  d['next_episode_to_prepare']=plan['episode']+1 if state.get('submission_verified') else plan['episode']
  write(path,d)

def history_cli(folder,action,event=None):
 cmd=[sys.executable,str(ROOT/'publication_history.py'),action]
 if event:cmd += [str(folder),'--event',event]
 r=subprocess.run(cmd,capture_output=True,text=True);(folder/f'dedupe-{action}.json').write_text(r.stdout)
 assert r.returncode==0,f'Deduplication {action} blocked: inspect dedupe-{action}.json'
 return json.loads(r.stdout)

def submit(folder):
 sp=folder/'bilibili-upload-state.json';assert not sp.exists(),'Prior attempt exists; verify the same BVID instead of uploading again'
 global_state=p.read_json(ROOT/'world-forgotten-state.json');auth=global_state.get('format_authorization',{})
 assert auth.get('confirmed') and auth.get('publishing_authorized') and auth.get('full_production_authorized'),'No standing user authorization'
 plan=p.read_json(folder/'plan.json');meta=p.read_json(folder/'metadata.json');quality=p.read_json(folder/'quality.json');review=p.read_json(folder/'editorial-review.json')
 assert quality['technical_pass'] and not quality['visual_review_pending'] and review['ready_to_publish']
 sha=p.digest(folder/'preview.mp4');assert sha==quality['video_sha256']==review['video_sha256']
 assert quality['caption_count_zh']==quality['caption_count_en']==plan['expected_caption_count'] and quality['screen_translation_count']==0
 assert quality['outro_file']=='automation/variety/assets/outro-hujohnclip-serial.mp4' and quality['original_audio_preserved']
 assert meta['title'].startswith('［中文字幕］') and meta['copyright']==2 and meta['source_url'].endswith(plan['source_video_id'])
 assert p.digest(Path(meta['cover_file']))==review['cover_sha256']
 schedule=meta.get('scheduled_publication');target=None
 if schedule:
  target=dt.datetime.fromisoformat(schedule);assert target.utcoffset()==dt.timedelta(hours=8) and (target-dt.datetime.now(dt.timezone.utc)).total_seconds()>420
 s=session(folder);rows=archives(s,folder,'bilibili-archives-preflight.json');assert not any(r['Archive']['title']==meta['title'] for r in rows),'Matching archive exists'
 event=f"world-forgotten-{plan['source_video_id']}-ep{plan['episode']}"
 history_cli(folder,'sync');check=history_cli(folder,'check',event);assert check['allowed'];reservation=history_cli(folder,'reserve',event);key=reservation['key']
 state={'state':'submitting','started_at':now(),'publication_history_key':key,'video_sha256':sha,'expected_duration_seconds':quality['duration_seconds'],'dialogue_caption_count':plan['expected_caption_count'],'source_video_id':plan['source_video_id'],'episode':plan['episode'],'tool':'social-auto-upload','publication_mode':'scheduled' if target else 'immediate_user_requested','scheduled_publication':schedule,'expected_dtime':int(target.timestamp()) if target else None,'published_verified':False,'submission_verified':False,'schedule_verified':False,'user_authorization':auth['user_approval_record']}
 write(sp,state);sync_state(folder,state)
 with p.locked():
  h=p.read_json(ROOT/'publication-history.json');h[key]['state']='committed';h[key]['platforms']['bilibili']={'status':'submitting','updated_at':now(),'publish_at':schedule};write(ROOT/'publication-history.json',h)
 cmd=[ROOT/'tools/social-auto-upload/.venv/bin/sau','bilibili','upload-video','--account','hujohnclip_','--file',folder/'preview.mp4','--title',meta['title'],'--desc',meta['description'],'--tid',str(meta['tid']),'--copyright','2','--source',meta['source_url'],'--tags',','.join(meta['tags']),'--thumbnail',meta['cover_file']]
 if target:cmd+=['--schedule',target.astimezone(ZoneInfo('Asia/Hong_Kong')).strftime('%Y-%m-%d %H:%M')]
 log=folder/'bilibili-social-auto-upload-receipt.log';env=os.environ.copy();env['TZ']='Asia/Hong_Kong'
 try:
  with log.open('w') as output:
   log.chmod(0o600);r=subprocess.run([str(x) for x in cmd],cwd=ROOT/'tools/social-auto-upload',env=env,stdout=output,stderr=subprocess.STDOUT,timeout=1800)
  state.update(state='submitted_awaiting_verification' if r.returncode==0 else 'unknown',cli_returncode=r.returncode)
 except Exception as e:state.update(state='unknown',error_type=type(e).__name__)
 state.update(response_at=now(),raw_receipt=str(log));bvids=sorted(set(re.findall(r'BV[A-Za-z0-9]{10}',log.read_text())))
 if len(bvids)==1:state.update(bvid=bvids[0],url='https://www.bilibili.com/video/'+bvids[0])
 write(sp,state);sync_state(folder,state);print(json.dumps({k:state.get(k) for k in ['state','bvid','url','cli_returncode']},ensure_ascii=False),flush=True)

def verify(folder):
 sp=folder/'bilibili-upload-state.json';state=p.read_json(sp);assert state,'No attempt exists';meta=p.read_json(folder/'metadata.json');s=session(folder)
 rows=archives(s,folder,'bilibili-archives-verification.json');matches=[r for r in rows if r['Archive']['title']==meta['title']]
 if not state.get('bvid') and len(matches)==1:state.update(bvid=matches[0]['Archive']['bvid'],url='https://www.bilibili.com/video/'+matches[0]['Archive']['bvid'])
 if not state.get('bvid'):
  state.update(state='unknown',matching_archives=len(matches),verified_at=now());write(sp,state);sync_state(folder,state);print(json.dumps({'state':'unknown','matching_archives':len(matches)}));return
 match=next((r for r in rows if r['Archive']['bvid']==state['bvid']),None);assert match,'Prior BVID missing; do not upload again'
 arc=match['Archive'];assert str(arc['mid'])=='3632309030881791';cid=(match.get('cid_list') or [None])[0]
 r=s.get('https://api.bilibili.com/x/web-interface/view',params={'bvid':state['bvid']},timeout=30).json();write(folder/'bilibili-public-verification.json',r);data=r.get('data',{})
 public=r.get('code')==0 and data.get('state')==0 and str(data.get('owner',{}).get('mid'))=='3632309030881791' and cid is not None and data.get('cid')==cid and abs(float(data.get('duration',0))-state['expected_duration_seconds'])<2
 scheduled=bool(state.get('expected_dtime')) and arc.get('dtime')==state['expected_dtime']
 status='published' if public else 'rejected' if arc['state']==-2 else 'scheduled' if scheduled else 'submitted_for_review'
 state.update(state=status,bvid=arc['bvid'],aid=arc['aid'],current_cid=cid,submission_verified=True,published_verified=public,schedule_verified=scheduled,platform_dtime=arc.get('dtime'),archive_state=arc['state'],archive_state_desc=arc['state_desc'],archive_duration_seconds=arc.get('duration'),public_api_code=r.get('code'),public_cid=data.get('cid'),verified_at=now(),matching_archives=len(matches))
 if status=='rejected':state['rejection_details']=match.get('problem_detail',[])
 write(sp,state);sync_state(folder,state)
 with p.locked():
  h=p.read_json(ROOT/'publication-history.json');h[state['publication_history_key']]['platforms']['bilibili'].update(status='published' if public else 'failed' if status=='rejected' else 'scheduled' if scheduled else 'submitting',id=state['bvid'],url=state['url'],archive_state=arc['state'],current_cid=cid,publish_at=state.get('scheduled_publication'),updated_at=now());write(ROOT/'publication-history.json',h)
 write(folder/'run-result.json',state)
 print(json.dumps({k:state.get(k) for k in ['state','bvid','url','current_cid','archive_state_desc','published_verified','schedule_verified','platform_dtime']},ensure_ascii=False),flush=True)

if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('action',choices=['submit','verify']);a.add_argument('folder',type=Path);args=a.parse_args();(submit if args.action=='submit' else verify)(args.folder.resolve())
