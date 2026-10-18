"""Submit one complete reviewed episode once; verify its existing BVID separately."""
from pathlib import Path
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import sys
import requests

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import pipeline as p
import publication_history as history

def now():return dt.datetime.now(dt.timezone.utc).isoformat()
def write(path,data):p.write_json(path,data)

def session(folder):
    saved=p.read_json(ROOT/'tools/social-auto-upload/cookies/bilibili_hujohnclip_.json')
    s=requests.Session()
    s.cookies.update({c['name']:c['value'] for c in saved['cookie_info']['cookies']})
    s.headers.update({'User-Agent':'Mozilla/5.0','Referer':'https://www.bilibili.com/'})
    result=s.get('https://api.bilibili.com/x/web-interface/nav',timeout=30).json()
    d=result.get('data',{});identity={k:d.get(k) for k in ['isLogin','mid','uname']}
    write(folder/'bilibili-identity.json',identity)
    assert result.get('code')==0 and identity['isLogin'] and str(identity['mid'])=='3632309030881791','Wrong or expired account'
    return s

def archives(s,folder,filename):
    result=s.get('https://member.bilibili.com/x/web/archives',params={'pn':1,'ps':50,'status':'pubed,not_pubed,is_pubing'},timeout=30).json()
    assert result.get('code')==0,'Archive lookup failed'
    write(folder/filename,result)
    return result.get('data',{}).get('arc_audits',[])

def sync_state(state):
    path=ROOT/'world-forgotten-state.json';d=p.read_json(path)
    d['publishing'].update(state)
    d['phase']=state['state'];d['updated_at']=now()
    write(path,d)

def submit(folder):
    sp=folder/'bilibili-upload-state.json';assert not sp.exists(),'Already attempted; verify the same attempt'
    state=p.read_json(ROOT/'world-forgotten-state.json')
    assert all(state['approval'][k] for k in ['sample','cover','title'])
    assert state['format']['translation_scope']=='spoken_dialogue_only'
    meta=p.read_json(folder/'metadata.json');plan=p.read_json(folder/'plan.json')
    q=p.read_json(folder/'quality.json');review=p.read_json(folder/'editorial-review.json')
    video=folder/'preview.mp4';sha=p.digest(video)
    assert q['technical_pass'] and review['ready_to_publish']
    assert sha==q['video_sha256']==review['video_sha256'],'Stale review'
    assert q['dialogue_caption_count']==422 and q['screen_translation_count']==0
    assert abs(q['duration_seconds']-(plan['end']+plan['outro_duration_seconds']))<.3
    assert meta['copyright']==2 and meta['source_url']==state['source_url']
    cover=Path(meta['cover_file']);cover=cover if cover.is_absolute() else ROOT.parent/cover
    assert cover.is_file() and p.digest(cover)==review['cover_sha256'],'Cover differs from approved revision'
    s=session(folder);rows=archives(s,folder,'bilibili-archives-preflight.json')
    assert not any(row.get('Archive',row).get('title')==meta['title'] for row in rows),'Matching archive exists'
    candidate=history.identity(folder,'world-forgotten-uRPu9_Nf1TU-ep1')
    key=hashlib.sha256(str(folder).encode()).hexdigest()[:20]
    with p.locked():
        records=p.read_json(ROOT/'publication-history.json',{})
        assert not history.conflicts(candidate,records),'Historical source/file overlap'
        records[key]={**candidate,'state':'committed','created_at':now(),'platforms':{'bilibili':{'status':'submitting','updated_at':now()}}}
        write(ROOT/'publication-history.json',records)
        state={'state':'submitting','started_at':now(),'publication_history_key':key,'video_sha256':sha,'tool':'social-auto-upload','publication_mode':'immediate','published_verified':False,'submission_verified':False}
        write(sp,state);sync_state(state)
    command=[ROOT/'tools/social-auto-upload/.venv/bin/sau','bilibili','upload-video','--account','hujohnclip_','--file',video,'--title',meta['title'],'--desc',meta['description'],'--tid',str(meta['tid']),'--copyright','2','--source',meta['source_url'],'--tags',','.join(meta['tags']),'--thumbnail',cover]
    log=folder/'bilibili-social-auto-upload-receipt.log'
    try:
        with log.open('w') as output:
            log.chmod(0o600)
            result=subprocess.run([str(x) for x in command],cwd=ROOT/'tools/social-auto-upload',stdout=output,stderr=subprocess.STDOUT,timeout=1800)
        state.update(state='submitted_awaiting_verification' if result.returncode==0 else 'unknown',cli_returncode=result.returncode)
    except Exception as e:
        state.update(state='unknown',error_type=type(e).__name__)
    state.update(response_at=now(),raw_receipt=str(log))
    bvids=sorted(set(re.findall(r'BV[A-Za-z0-9]{10}',log.read_text())))
    if len(bvids)==1:state.update(bvid=bvids[0],url='https://www.bilibili.com/video/'+bvids[0])
    write(sp,state);sync_state(state)
    print(json.dumps({k:state.get(k) for k in ['state','bvid','url','cli_returncode']},ensure_ascii=False),flush=True)

def verify(folder):
    sp=folder/'bilibili-upload-state.json';state=p.read_json(sp);assert state,'No prior attempt to verify'
    s=session(folder);meta=p.read_json(folder/'metadata.json')
    rows=archives(s,folder,'bilibili-archives-verification.json')
    matches=[row for row in rows if row.get('Archive',row).get('title')==meta['title']]
    if not state.get('bvid') and len(matches)==1:
        bvid=matches[0].get('Archive',matches[0])['bvid'];state.update(bvid=bvid,url='https://www.bilibili.com/video/'+bvid)
    if not state.get('bvid'):
        state.update(state='unknown',matching_archives=len(matches),verified_at=now());write(sp,state);sync_state(state);print(json.dumps(state,ensure_ascii=False));return
    match=next((row for row in matches if row.get('Archive',row).get('bvid')==state['bvid']),None)
    assert match is not None,'Original submitted archive not found'
    arc=match.get('Archive',match)
    assert str(arc.get('mid'))=='3632309030881791'
    result=s.get('https://api.bilibili.com/x/web-interface/view',params={'bvid':state['bvid']},timeout=30).json()
    write(folder/'bilibili-public-verification.json',result);d=result.get('data',{})
    page=s.get(state['url'],timeout=30)
    expected=p.read_json(folder/'quality.json')['duration_seconds']
    public=result.get('code')==0 and d.get('state')==0 and str(d.get('owner',{}).get('mid'))=='3632309030881791' and page.status_code==200 and abs(float(d.get('duration',0))-expected)<2
    rejected=arc.get('state')==-2
    status='published' if public else 'rejected' if rejected else 'submitted_for_review'
    state.update(state=status,submitted=True,submission_verified=True,published_verified=public,verified_at=now(),archive_state=arc.get('state'),archive_state_desc=arc.get('state_desc'),archive_duration_seconds=arc.get('duration'),public_api_code=result.get('code'),public_page_status=page.status_code,aid=arc.get('aid'),matching_archives=len(matches))
    videos=match.get('Videos') or match.get('videos') or []
    if videos:state['current_cid']=videos[0].get('cid')
    if d:state.update(duration_seconds=d.get('duration'),public_cid=d.get('cid'))
    if rejected:
        state['rejection_details']=match.get('problem_detail') or match.get('ProblemDetail') or []
    write(sp,state);sync_state(state)
    with p.locked():
        records=p.read_json(ROOT/'publication-history.json');entry=records[state['publication_history_key']]
        entry['platforms']['bilibili'].update(status='published' if public else 'failed' if rejected else 'submitting',id=state['bvid'],url=state['url'],archive_state=arc.get('state'),updated_at=now())
        write(ROOT/'publication-history.json',records)
    print(json.dumps({k:state.get(k) for k in ['state','bvid','url','archive_state','archive_state_desc','submission_verified','published_verified','archive_duration_seconds','duration_seconds']},ensure_ascii=False),flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['submit','verify']);parser.add_argument('folder',type=Path);args=parser.parse_args()
    (submit if args.action=='submit' else verify)(args.folder.resolve())
