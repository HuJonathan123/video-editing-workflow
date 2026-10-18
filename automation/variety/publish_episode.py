"""Submit one reviewed variety episode with an exact platform schedule, once."""
from pathlib import Path
from zoneinfo import ZoneInfo
import argparse,datetime as dt,hashlib,json,os,re,subprocess,sys
import requests

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import pipeline as p
import publication_history as history

def now():return dt.datetime.now(dt.timezone.utc).isoformat()
def write(path,data):p.write_json(path,data)
def session(folder):
    saved=p.read_json(ROOT/'tools/social-auto-upload/cookies/bilibili_hujohnclip_.json')
    s=requests.Session();s.cookies.update({c['name']:c['value'] for c in saved.get('cookie_info',{}).get('cookies',[])})
    s.headers.update({'User-Agent':'Mozilla/5.0','Referer':'https://www.bilibili.com/'})
    r=s.get('https://api.bilibili.com/x/web-interface/nav',timeout=30).json();d=r.get('data',{})
    identity={k:d.get(k) for k in ['isLogin','mid','uname']};write(folder/'bilibili-identity.json',identity)
    assert r.get('code')==0 and identity['isLogin'] and str(identity['mid'])=='3632309030881791','Wrong or expired account'
    return s
def archives(s):
    r=s.get('https://member.bilibili.com/x/web/archives',params={'pn':1,'ps':30,'status':'pubed,not_pubed,is_pubing'},timeout=30).json()
    assert r.get('code')==0,'Cannot verify existing archives'
    return r
def update_episode(episode,**fields):
    path=ROOT/'variety-state.json';d=p.read_json(path)
    item=next(c for c in d['episodes'] if c['episode']==episode);item.update(fields)
    if fields.get('bvid'):
        d['last_submitted_bvid']=fields['bvid']
        if not d.get('source_publication_hold',{}).get('resolve_before_next_upload'):
            d['next_episode_to_prepare']=episode+1
    write(path,d)
def submit(folder):
    state_path=folder/'bilibili-upload-state.json'
    assert not state_path.exists(),'Already attempted: verify the same submission, do not upload again'
    plan=p.read_json(folder/'plan.json');meta=p.read_json(folder/'metadata.json')
    episode=plan['episode'];sha=p.digest(folder/'preview.mp4')
    q=p.read_json(folder/'quality.json');review=p.read_json(folder/'editorial-review.json')
    assert q['technical_pass'] and not q['visual_review_pending'] and review['ready_to_publish']
    assert sha==q['video_sha256']==review['video_sha256'],'Reviewed export does not match'
    assert plan['branding_version']=='2026-10-17-v2' and q['logo_blur_verified'] and q['new_outro_verified']
    target=dt.datetime.fromisoformat(meta['scheduled_publication'])
    assert target.utcoffset()==dt.timedelta(hours=8)
    assert (target-dt.datetime.now(dt.timezone.utc)).total_seconds()>420,'Too late for the chosen slot; allow upload time plus the verified five-minute minimum'
    assert meta['copyright']==2 and meta['tid']==71
    s=session(folder);before=archives(s);write(folder/'bilibili-archives-preflight.json',before)
    assert not any(a.get('Archive',a).get('title')==meta['title'] for a in before.get('data',{}).get('arc_audits',[])),'Matching archive exists'
    candidate=history.identity(folder,f"kpop-variety-{plan['source_video_id']}-ep{episode}")
    key=hashlib.sha256(str(folder).encode()).hexdigest()[:20]
    with p.locked():
        records=p.read_json(ROOT/'publication-history.json',{});assert not history.conflicts(candidate,records),'Duplicate source range/event'
        records[key]={**candidate,'state':'committed','created_at':now(),'platforms':{'bilibili':{'status':'submitting','publish_at':target.isoformat(),'updated_at':now()}}}
        write(ROOT/'publication-history.json',records)
        state={'state':'submitting','started_at':now(),'publication_history_key':key,'video_sha256':sha,'tool':'social-auto-upload','scheduled_publication':target.isoformat(),'expected_dtime':int(target.timestamp()),'published_verified':False,'schedule_verified':False}
        write(state_path,state);update_episode(episode,state='submitting',publication_history_key=key,video_sha256=sha,scheduled_publication=target.isoformat())
    command=[ROOT/'tools/social-auto-upload/.venv/bin/sau','bilibili','upload-video','--account','hujohnclip_','--file',folder/'preview.mp4','--title',meta['title'],'--desc',meta['description'],'--tid','71','--copyright','2','--source',meta['source_url'],'--tags',','.join(meta['tags']),'--thumbnail',folder/'poster-bilibili.jpg','--schedule',target.astimezone(ZoneInfo('Asia/Hong_Kong')).strftime('%Y-%m-%d %H:%M')]
    log=folder/'bilibili-social-auto-upload-receipt.log';env=os.environ.copy();env['TZ']='Asia/Hong_Kong'
    try:
        with log.open('w') as f:
            log.chmod(0o600)
            result=subprocess.run([str(c) for c in command],cwd=ROOT/'tools/social-auto-upload',env=env,stdout=f,stderr=subprocess.STDOUT,timeout=1800)
        state.update(state='submitted_awaiting_verification' if result.returncode==0 else 'unknown',cli_returncode=result.returncode,response_at=now(),raw_receipt=str(log))
    except Exception as e:state.update(state='unknown',response_at=now(),error_type=type(e).__name__,raw_receipt=str(log))
    found=sorted(set(re.findall(r'BV[A-Za-z0-9]{10}',log.read_text())))
    if len(found)==1:state.update(bvid=found[0],url='https://www.bilibili.com/video/'+found[0])
    write(state_path,state);update_episode(episode,state=state['state'],bvid=state.get('bvid'),url=state.get('url'))
    print(json.dumps({k:state.get(k) for k in ['state','bvid','url','cli_returncode','scheduled_publication']},ensure_ascii=False),flush=True)

def verify(folder):
    path=folder/'bilibili-upload-state.json';state=p.read_json(path)
    assert state,'No submission exists'
    meta=p.read_json(folder/'metadata.json');plan=p.read_json(folder/'plan.json');s=session(folder)
    payload=archives(s);write(folder/'bilibili-archives-verification.json',payload)
    matches=[a.get('Archive',a) for a in payload.get('data',{}).get('arc_audits',[]) if a.get('Archive',a).get('title')==meta['title']]
    if not state.get('bvid') and len(matches)==1:state.update(bvid=matches[0]['bvid'],url='https://www.bilibili.com/video/'+matches[0]['bvid'])
    if not state.get('bvid'):
        write(path,state);print(json.dumps({'state':'unknown','matching_archives':len(matches)}));return
    bvid=state['bvid'];archive=next((a for a in matches if a.get('bvid')==bvid),{})
    assert archive and str(archive.get('mid'))=='3632309030881791','Archive identity mismatch'
    response=s.get('https://api.bilibili.com/x/web-interface/view',params={'bvid':bvid},timeout=30).json();write(folder/'bilibili-public-verification.json',response)
    d=response.get('data',{});page=s.get(state['url'],timeout=30)
    revision_matches=not state.get('current_cid') or d.get('cid')==state['current_cid']
    public=response.get('code')==0 and d.get('state')==0 and str(d.get('owner',{}).get('mid'))=='3632309030881791' and page.status_code==200 and revision_matches
    scheduled=bool(state.get('expected_dtime')) and int(archive.get('dtime') or 0)==state['expected_dtime']
    rejected=archive.get('state')==-2
    status='published' if public else 'rejected' if rejected else 'scheduled' if scheduled else 'submitted_for_review' if state.get('publication_mode')=='immediate_revision' else 'submitted_for_review_schedule_unverified'
    state.update(state=status,published_verified=public,schedule_verified=scheduled,verified_at=now(),archive_state=archive.get('state'),archive_state_desc=archive.get('state_desc'),platform_dtime=archive.get('dtime'),public_api_code=response.get('code'),public_page_status=page.status_code,aid=archive.get('aid'),submission_verified=True)
    state['public_revision_matches']=revision_matches
    state['archive_duration_seconds']=archive.get('duration')
    if d and revision_matches:state['duration_seconds']=d.get('duration')
    write(path,state);update_episode(plan['episode'],**{k:state[k] for k in ['state','bvid','url','published_verified','schedule_verified','platform_dtime','submission_verified','archive_state','archive_state_desc','verified_at']})
    with p.locked():
        records=p.read_json(ROOT/'publication-history.json');entry=records[state['publication_history_key']]
        entry['platforms']['bilibili'].update(status='published' if public else 'failed' if rejected else 'scheduled' if scheduled else 'submitting',id=bvid,url=state['url'],publish_at=state['scheduled_publication'],platform_dtime=archive.get('dtime'),archive_state=archive.get('state'),updated_at=now())
        write(ROOT/'publication-history.json',records)
    print(json.dumps({k:state.get(k) for k in ['state','bvid','url','archive_state','archive_state_desc','platform_dtime','expected_dtime','schedule_verified','public_api_code']},ensure_ascii=False),flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['submit','verify']);parser.add_argument('folder',type=Path);args=parser.parse_args()
    folder=args.folder.resolve()
    submit(folder) if args.action=='submit' else verify(folder)
