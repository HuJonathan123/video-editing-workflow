"""Check the actual exported episode and save representative final stills."""
from pathlib import Path
from opencc import OpenCC
from PIL import Image,ImageDraw,ImageFont
import argparse,hashlib,json,re,subprocess

def main():
    parser=argparse.ArgumentParser();parser.add_argument('folder',type=Path);parser.add_argument('--sample-times',type=Path);a=parser.parse_args();folder=a.folder.resolve()
    video=folder/'preview.mp4';plan=json.loads((folder/'plan.json').read_text())
    info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(video)]))
    v=next(s for s in info['streams'] if s['codec_type']=='video');audio=next(s for s in info['streams'] if s['codec_type']=='audio')
    duration=float(info['format']['duration']);expected=plan['source_segment_seconds']+plan['outro_seconds']
    assert (v['width'],v['height'])==(1920,1080),'Wrong aspect ratio or added bands'
    assert abs(duration-expected)<.2,(duration,expected)
    assert audio['sample_rate']=='48000' and audio['channels']==2
    cc=OpenCC('t2s');counts={}
    for name in ['captions.zh-Hans.json','screen-captions.zh-Hans.json','screen-notes.zh-Hans.json']:
        cues=json.loads((folder/name).read_text());counts[name]=len(cues)
        assert cues and all(0<=c['start']<c['end']<=plan['source_segment_seconds']+.001 for c in cues),name
        assert all(cc.convert(c['text'])==c['text'] for c in cues),name
    meta=json.loads((folder/'metadata.json').read_text())
    for text in [meta['title'],meta['description'],*meta['tags']]:assert cc.convert(text)==text,'Traditional public metadata'
    ass=(folder/'captions.ass').read_text();assert 'PlayResY: 1080' in ass and r'\pos(960,540)' in ass and 'hujohnclip_' in ass
    renderpath=max(folder.glob('*.render.log'),key=lambda x:x.stat().st_mtime)
    renderlog=renderpath.read_text()
    # libass reports a primary-font miss before a successful fallback. Only
    # accept it when the following selection actually resolves another font.
    assert not re.search(r'Missing glyph|failed to find.*(?:glyph|font)|fontselect:.*failed',renderlog,re.I),'Missing font glyph'
    glyph_fallbacks=[];lines=renderlog.splitlines()
    for i,line in enumerate(lines):
        if re.search(r'Glyph.*not found',line):
            following=next((s for s in lines[i+1:] if s.strip()),'')
            assert 'selecting one more font' in line and re.search(r'fontselect:.* -> /.+, .+',following),(line,following)
            glyph_fallbacks.append({'lookup':line,'resolved_font':following})
    with (folder/'decode-quality.log').open('w') as log:
        result=subprocess.run(['ffmpeg','-hide_banner','-nostats','-i',str(video),'-vf','blackdetect=d=1:pix_th=0.1','-af','volumedetect','-f','null','-'],stdout=log,stderr=subprocess.STDOUT)
    assert result.returncode==0
    decoded=(folder/'decode-quality.log').read_text()
    errors=re.findall(r'(?im)^.*(?:error while decoding|invalid data found|corrupt decoded frame|non.monoton).*$' ,decoded)
    assert not errors,errors
    peak=re.findall(r'max_volume: ([\-0-9.]+) dB',decoded)
    sha=hashlib.sha256(video.read_bytes()).hexdigest()
    quality={'technical_pass':True,'video_sha256':sha,'dimensions':[1920,1080],'duration_seconds':duration,'expected_seconds':expected,'source_seconds':plan['source_segment_seconds'],'outro_seconds':plan['outro_seconds'],'video_codec':v['codec_name'],'audio_codec':audio['codec_name'],'sample_rate':48000,'channels':2,'full_export_decode_pass':True,'max_volume_db':float(peak[-1]) if peak else None,'cue_counts':counts,'extra_bands':False,'watermark_burned_in':True,'branding_version':plan['branding_version'],'render_log':str(renderpath),'logo_blur_verified':False,'new_outro_verified':False,'visual_review_pending':True,'blackdetect_events':re.findall(r'black_start:[^\n]+',decoded),'decode_errors':errors}
    quality['resolved_font_fallbacks']=glyph_fallbacks
    (folder/'quality.json').write_text(json.dumps(quality,ensure_ascii=False,indent=2)+'\n')
    times=[0.2,20,80,109,149,229,341,444,462,475,512,553,620,674,750,838,882,980,1039,1095,1106,1170,1198,1203]
    if a.sample_times:
        times=json.loads(a.sample_times.read_text())
        assert len(times)==24 and all(isinstance(t,(int,float)) and 0<=t<duration for t in times),'Supply24 valid export sample times'
    (folder/'final-stills').mkdir(exist_ok=True)
    for page in range(3):
        sheet=Image.new('RGB',(1920,2320),'#121212');d=ImageDraw.Draw(sheet);font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',24)
        for j,t in enumerate(times[page*8:(page+1)*8]):
            path=folder/'final-stills'/f'{t}.jpg'
            subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-ss',str(t),'-i',str(video),'-frames:v','1',str(path)],check=True)
            x=j%2*960;y=j//2*580
            sheet.paste(Image.open(path).resize((960,540)),(x,y+40));d.text((x+12,y+6),f'{t} sec',font=font,fill='white')
        sheet.save(folder/f'final-proof-{page}.jpg',quality=95)
    print(json.dumps(quality,ensure_ascii=False),flush=True)

if __name__=='__main__':main()
