"""Check the actual full export; visual samples remain for the agent to inspect."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib
import json
import subprocess
import numpy as np
from PIL import Image,ImageDraw

HERE=Path(__file__).resolve().parent
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def run(cmd):return subprocess.check_output([str(x) for x in cmd])

def main():
    video=HERE/'preview.mp4'
    probe=json.loads(run(['ffprobe','-v','error','-show_streams','-show_format','-of','json',video]))
    (HERE/'ffprobe.json').write_text(json.dumps(probe,indent=2)+'\n')
    v=next(s for s in probe['streams'] if s['codec_type']=='video');a=next(s for s in probe['streams'] if s['codec_type']=='audio')
    duration=float(probe['format']['duration'])
    with (HERE/'full-decode.log').open('w') as log:
        decoded=subprocess.run(['ffmpeg','-hide_banner','-nostats','-i',str(video),'-af','volumedetect','-f','null','-'],stdout=log,stderr=subprocess.STDOUT)
    # Compare voice/music to source at widely separated points; no listening claim.
    def pcm(path,start):
        return np.frombuffer(run(['ffmpeg','-v','error','-ss',start,'-i',path,'-t','12','-vn','-ac','1','-ar','8000','-f','f32le','-']),dtype='<f4')
    audio_checks=[]
    for start in [10,550,1095,1490,1698]:
        ref=pcm(HERE.parent/'full-source.mp4',start);out=pcm(video,start)
        best=(-1,None)
        for lag in range(-240,241):
            x=ref[max(0,lag):len(ref)+min(0,lag)];y=out[max(0,-lag):len(out)+min(0,-lag)];n=min(len(x),len(y));x=x[:n];y=y[:n]
            score=float(np.dot(x,y)/(np.linalg.norm(x)*np.linalg.norm(y)+1e-12))
            if score>best[0]:best=(score,lag)
        audio_checks.append({'start':start,'correlation':best[0],'lag_ms':best[1]/8})
    caps=json.loads((HERE/'captions.zh-Hans.json').read_text());ass=(HERE/'render-subtitles.ass').read_text()
    event_lines=[s for s in ass.splitlines() if s.startswith('Dialogue:')]
    onscreen=[s for s in event_lines if ',Screen,' in s or ',Note,' in s]
    quality={'checked_at':datetime.now(timezone.utc).isoformat(),'video_sha256':digest(video),'duration_seconds':duration,'expected_duration_seconds':1748.648345+8.066667,'width':v['width'],'height':v['height'],'fps':v['r_frame_rate'],'video_codec':v['codec_name'],'audio_codec':a['codec_name'],'audio_channels':a['channels'],'audio_sample_rate':a['sample_rate'],'full_decode_passed':decoded.returncode==0,'dialogue_caption_count':len(caps),'screen_translation_count':len(onscreen),'voice_check_samples':audio_checks,'original_audio_preserved':all(x['correlation']>.975 and abs(x['lag_ms'])<50 for x in audio_checks),'outro_file':'automation/variety/assets/outro-hujohnclip-serial.mp4','outro_source_sha256':digest(HERE.parents[2]/'variety/assets/outro-hujohnclip-serial.mp4'),'visual_review_pending':True,'technical_pass':False}
    checks=[quality['full_decode_passed'],abs(duration-quality['expected_duration_seconds'])<.3,v['width']==1920,v['height']==1080,v['r_frame_rate']=='30/1',len(caps)==422,len(onscreen)==0,len(event_lines)==423,quality['original_audio_preserved']]
    quality['technical_checks_passed']=all(checks)
    (HERE/'quality.json').write_text(json.dumps(quality,ensure_ascii=False,indent=2)+'\n')
    folder=HERE/'qa-frames';folder.mkdir(exist_ok=True)
    times=[10,31,42,79,175,222,270,350,430,500,570,660,742,795,845,945,1000,1105,1163,1243,1322,1385,1488,1553,1595,1638,1709,1722,1742,1751.7,1754.7]
    for i,t in enumerate(times):
        subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-ss',str(t),'-i',str(video),'-frames:v','1','-vf','scale=1280:-1',str(folder/f'{i:02}-{t}.jpg')],check=True)
    for first in range(0,len(times),8):
        group=times[first:first+8];sheet=Image.new('RGB',(1280,4*390),'#111111');draw=ImageDraw.Draw(sheet)
        for i,t in enumerate(group):
            x=i%2*640;y=i//2*390
            sheet.paste(Image.open(folder/f'{first+i:02}-{t}.jpg').resize((640,360)),(x,y));draw.text((x+10,y+365),f'Final export {t}s',fill='white')
        sheet.save(HERE/f'qa-sheet-{first//8:02}.jpg',quality=94)
    print(json.dumps({'technical_checks_passed':quality['technical_checks_passed'],'duration_seconds':duration,'audio_checks':audio_checks,'qa_sheets':4},ensure_ascii=False),flush=True)

if __name__=='__main__':main()
