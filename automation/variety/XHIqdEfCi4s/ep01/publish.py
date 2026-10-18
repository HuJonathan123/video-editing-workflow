"""Submit only this first episode, once; verify the same BVID on later calls."""
from pathlib import Path
import argparse, datetime as dt, hashlib, json, re, subprocess, sys
import requests

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT))
import pipeline as p
import publication_history as history

STATE=HERE/'bilibili-upload-state.json'
def now():return dt.datetime.now(dt.timezone.utc).isoformat()
def write(path,data):p.write_json(path,data)
def session():
    saved=p.read_json(ROOT/'tools/social-auto-upload/cookies/bilibili_hujohnclip_.json')
    s=requests.Session();s.cookies.update({c['name']:c['value'] for c in saved.get('cookie_info',{}).get('cookies',[])})
    s.headers.update({'User-Agent':'Mozilla/5.0','Referer':'https://www.bilibili.com/'})
    d=s.get('https://api.bilibili.com/x/web-interface/nav',timeout=30).json().get('data',{})
    identity={k:d.get(k) for k in ['isLogin','mid','uname']};write(HERE/'bilibili-identity.json',identity)
    assert identity['isLogin'] and str(identity['mid'])=='3632309030881791','Wrong or expired account'
    return s
def update_episode(**fields):
    path=ROOT/'variety-state.json';d=p.read_json(path);d['episodes'][0].update(fields);write(path,d)
def archives(s):
    payload=s.get('https://member.bilibili.com/x/web/archives',params={'pn':1,'ps':30,'status':'pubed,not_pubed,is_pubing'},timeout=30).json()
    assert payload.get('code')==0,'Cannot verify archives before publishing'
    return payload
def submit():
    assert not STATE.exists(),'Submission already attempted; verify the existing attempt first'
    quality=p.read_json(HERE/'quality.json');review=p.read_json(HERE/'editorial-review.json')
    sha=p.digest(HERE/'preview.mp4')
    assert quality['technical_pass'] and review['ready_to_publish']
    assert sha==quality['video_sha256']==review['video_sha256'],'Review is stale'
    meta=p.read_json(HERE/'metadata.json');assert meta['tid']==71 and meta['copyright']==2
    s=session();pre=archives(s);write(HERE/'bilibili-archives-preflight.json',pre)
    assert not any(a.get('Archive',a).get('title')==meta['title'] for a in pre.get('data',{}).get('arc_audits',[])),'Matching archive already exists'
    event='kpop-variety-XHIqdEfCi4s-ep1'
    candidate=history.identity(HERE,event);key=hashlib.sha256(str(HERE).encode()).hexdigest()[:20]
    with p.locked():
        records=p.read_json(ROOT/'publication-history.json',{});assert not history.conflicts(candidate,records),'Historical source overlap'
        records[key]={**candidate,'state':'committed','created_at':now(),'platforms':{'bilibili':{'status':'submitting','updated_at':now()}}}
        write(ROOT/'publication-history.json',records)
        state={'state':'submitting','started_at':now(),'publication_history_key':key,'video_sha256':sha,'tool':'social-auto-upload','published_verified':False}
        write(STATE,state);update_episode(state='submitting',publication_history_key=key,video_sha256=sha)
    cmd=[ROOT/'tools/social-auto-upload/.venv/bin/sau','bilibili','upload-video','--account','hujohnclip_','--file',HERE/'preview.mp4','--title',meta['title'],'--desc',meta['description'],'--tid','71','--copyright','2','--source',meta['source_url'],'--tags',','.join(meta['tags']),'--thumbnail',HERE/'poster-bilibili.jpg']
    log=HERE/'bilibili-social-auto-upload-receipt.log'
    try:
        with log.open('w') as f:
            log.chmod(0o600)
            r=subprocess.run([str(x) for x in cmd],cwd=ROOT/'tools/social-auto-upload',stdout=f,stderr=subprocess.STDOUT,timeout=1800)
        state.update(state='submitted_awaiting_verification' if r.returncode==0 else 'unknown',cli_returncode=r.returncode,response_at=now(),raw_receipt=str(log))
    except Exception as e:state.update(state='unknown',response_at=now(),error_type=type(e).__name__,raw_receipt=str(log))
    bvids=sorted(set(re.findall(r'BV[A-Za-z0-9]{10}',log.read_text())))
    if len(bvids)==1:state['bvid']=bvids[0];state['url']='https://www.bilibili.com/video/'+bvids[0]
    write(STATE,state);update_episode(state=state['state'],bvid=state.get('bvid'),url=state.get('url'))
    print(json.dumps({k:state.get(k) for k in ['state','cli_returncode','bvid','url']},ensure_ascii=False),flush=True)
def verify():
    state=p.read_json(STATE);s=session();meta=p.read_json(HERE/'metadata.json')
    arc=archives(s);write(HERE/'bilibili-archives-verification.json',arc)
    matches=[a.get('Archive',a) for a in arc.get('data',{}).get('arc_audits',[]) if a.get('Archive',a).get('title')==meta['title']]
    if not state.get('bvid') and len(matches)==1:state['bvid']=matches[0]['bvid'];state['url']='https://www.bilibili.com/video/'+state['bvid']
    if not state.get('bvid'):
        write(STATE,state);print(json.dumps({'state':'unknown','matching_archives':len(matches)}));return
    bvid=state['bvid'];v=s.get('https://api.bilibili.com/x/web-interface/view',params={'bvid':bvid},timeout=30).json();write(HERE/'bilibili-public-verification.json',v)
    d=v.get('data',{});page=s.get(state['url'],timeout=30)
    public=v.get('code')==0 and d.get('state')==0 and str(d.get('owner',{}).get('mid'))=='3632309030881791' and page.status_code==200
    archive=next((a for a in matches if a.get('bvid')==bvid),{})
    state.update(state='published' if public else 'submitted_for_review',published_verified=public,verified_at=now(),public_api_code=v.get('code'),archive_state=archive.get('state'),public_page_status=page.status_code)
    if d:state['aid']=d.get('aid');state['duration_seconds']=d.get('duration')
    write(STATE,state);update_episode(state=state['state'],bvid=bvid,url=state['url'],published_verified=public)
    with p.locked():
        records=p.read_json(ROOT/'publication-history.json');entry=records[state['publication_history_key']];entry['platforms']['bilibili'].update(status='published' if public else 'submitting',id=bvid,url=state['url'],updated_at=now(),archive_state=archive.get('state'));write(ROOT/'publication-history.json',records)
    print(json.dumps({k:state.get(k) for k in ['state','bvid','url','archive_state','public_api_code','duration_seconds']},ensure_ascii=False),flush=True)
parser=argparse.ArgumentParser();parser.add_argument('action',choices=['submit','verify']);args=parser.parse_args()
submit() if args.action=='submit' else verify()
