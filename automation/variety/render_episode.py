"""Render future variety episodes with verified logo boxes, subtitles and CTA.

ASS must use episode-local timing and already contain the central watermark.
Do not reuse the historical ep01 renderer: that export was already submitted.
"""
from pathlib import Path
import argparse
import json
import subprocess
import platform

ROOT=Path(__file__).resolve().parent

def logo_filter(profile):
    regions=profile.get('regions',[])
    if not profile.get('visually_reviewed'):
        raise ValueError('Inspect this source and mark its logo profile visually_reviewed first')
    parts=['[0:v]scale=1920:1080:flags=lanczos,fps=30,setsar=1[scaled]']
    previous='scaled'
    for i,r in enumerate(regions):
        x,y,w,h=[r[k] for k in ('x','y','w','h')]
        parts.extend([f'[{previous}]split=2[base{i}][patch{i}]',
                      f'[patch{i}]crop={w}:{h}:{x}:{y},gblur=sigma=26:steps=3[blur{i}]'])
        enable=''
        if 'start' in r or 'end' in r:
            enable=f":enable='between(t,{r.get('start',0)},{r.get('end',1e9)})'"
        previous=f'logo{i}'
        parts.append(f'[base{i}][blur{i}]overlay={x}:{y}{enable}[{previous}]')
    # Local basename is deliberately used for ASS; cwd is the episode folder.
    parts.append(f'[{previous}]ass=render-subtitles.ass[outv]')
    return ';'.join(parts)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--start',type=float,default=0)
    p.add_argument('--end',type=float,required=True)
    p.add_argument('--ass',type=Path,required=True)
    p.add_argument('--logo-profile',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--last-episode',action='store_true')
    p.add_argument('--encoder',choices=['libx264','h264_videotoolbox'],
                   default='h264_videotoolbox' if platform.system()=='Darwin' else 'libx264')
    p.add_argument('--audio-mutes',type=Path,help='JSON list of start/end seconds on the episode-local timeline')
    a=p.parse_args();output=a.output.resolve();output.parent.mkdir(parents=True,exist_ok=True)
    if output.exists():raise FileExistsError(output)
    duration=a.end-a.start
    if duration<=0:raise ValueError('end must be greater than start')
    mutes=json.loads(a.audio_mutes.read_text()) if a.audio_mutes else []
    previous_end=0
    for interval in mutes:
        begin,end=float(interval['start']),float(interval['end'])
        if not 0<=previous_end<=begin<end<=duration:
            raise ValueError('Mute intervals must be ordered, non-overlapping and inside the episode')
        previous_end=end
    profile=json.loads(a.logo_profile.read_text())
    ass=a.ass.read_text()
    if 'hujohnclip_' not in ass or '\\pos(960,540)' not in ass:
        raise ValueError('ASS must include the central hujohnclip_ watermark')
    (output.parent/'render-subtitles.ass').write_text(ass)
    outro=ROOT/'assets'/('outro-hujohnclip-final.mp4' if a.last_episode else 'outro-hujohnclip-serial.mp4')
    if not outro.exists():raise FileNotFoundError('Build CTA with compose_outro.py first')
    body=output.with_name(output.stem+'-body.mp4')
    cmd=['ffmpeg','-hide_banner','-y','-ss',str(a.start),'-i',str(a.source.resolve()),'-t',str(duration),'-filter_complex',logo_filter(profile),'-map','[outv]','-map','0:a:0','-c:v',a.encoder,'-b:v','5000k','-maxrate','7000k','-bufsize','10000k','-profile:v','high','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-ar','48000','-ac','2','-movflags','+faststart',str(body)]
    if mutes:
        cmd[-1:-1]=['-af',','.join(f"volume=0:enable='between(t,{r['start']},{r['end']})'" for r in mutes)]
    with output.with_suffix('.render.log').open('w') as log:
        subprocess.run(cmd,cwd=output.parent,stdout=log,stderr=subprocess.STDOUT,check=True)
    # Decode both audio streams during the join to avoid AAC priming DTS shifts.
    concat=output.with_suffix('.concat.txt')
    concat.write_text(f"file '{body}'\nfile '{outro}'\n")
    with output.with_suffix('.concat.log').open('w') as log:
        subprocess.run(['ffmpeg','-hide_banner','-y','-f','concat','-safe','0','-i',str(concat),'-c:v','copy','-c:a','aac','-b:a','192k','-ar','48000','-ac','2','-movflags','+faststart',str(output)],stdout=log,stderr=subprocess.STDOUT,check=True)
    output.with_suffix('.branding.json').write_text(json.dumps({'template':'2026-10-17-v2','logo_profile':profile,'source':str(a.source.resolve()),'start':a.start,'end':a.end,'outro':str(outro),'ass':str(a.ass.resolve()),'audio_mutes':mutes,'layout':'1920x1080; in-picture subtitles; no added bands'},ensure_ascii=False,indent=2)+'\n')
    print(output)

if __name__=='__main__':main()
