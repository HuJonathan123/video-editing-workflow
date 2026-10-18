"""Personalize the user-provided CTA animation. Run with automation/.venv/bin/python."""
from pathlib import Path
import argparse
import json
import subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / 'assets'
FONT = '/System/Library/Fonts/STHeiti Medium.ttc'

def avatar_bounds(im):
    # The reference animation has a connected white avatar ring. Track that
    # ring in every frame, including the opening/closing scale and movement.
    a = np.asarray(im.resize((640, 360)))
    mask = (a.min(axis=2) > 240) & ((a.max(axis=2)-a.min(axis=2)) < 10)
    candidates = []
    for y, x in zip(*np.where(mask)):
        if not mask[y, x]:
            continue
        stack = [(int(y), int(x))]; mask[y, x] = False
        count = 0; x0=x1=int(x); y0=y1=int(y)
        while stack:
            cy, cx = stack.pop(); count += 1
            x0=min(x0,cx); x1=max(x1,cx); y0=min(y0,cy); y1=max(y1,cy)
            for ny,nx in ((cy-1,cx),(cy+1,cx),(cy,cx-1),(cy,cx+1)):
                if 0 <= ny < 360 and 0 <= nx < 640 and mask[ny,nx]:
                    mask[ny,nx]=False; stack.append((ny,nx))
        w=x1-x0+1; h=y1-y0+1
        if count >= 3 and .8 < w/max(h,1) < 1.2:
            candidates.append((count,(2*x0,2*y0,2*(x1+1),2*(y1+1))))
    bbox=max(candidates, default=(0,None))[1]
    if bbox is None:
        # At the very small opening/closing sizes the ring breaks into separate
        # compressed pixels. Those frames contain only the circle on black.
        original=np.asarray(im)
        yy,xx=np.where(original.max(axis=2)>15)
        if len(xx):
            x0,x1=int(xx.min()),int(xx.max())+1
            y0,y1=int(yy.min()),int(yy.max())+1
            if .7 < (x1-x0)/max(y1-y0,1) < 1.3 and y0>200 and y1<520:
                bbox=(x0,y0,x1,y1)
    return bbox

def run(cmd):
    subprocess.run([str(v) for v in cmd], check=True)

def build(last=False):
    tag = 'final' if last else 'serial'
    work = ASSETS / ('outro-frames-' + tag)
    work.mkdir(exist_ok=True)
    raw = ASSETS / 'cta-reference-frames'
    raw.mkdir(exist_ok=True)
    if not (raw/'000193.png').exists():
        run(['ffmpeg','-hide_banner','-loglevel','error','-y','-i',ASSETS/'cta-source-cBL8ty9uaNU.mp4','-fps_mode','passthrough',raw/'%06d.png'])
    avatar = ImageOps.fit(Image.open(ASSETS/'avatar-hujohnclip.jpg').convert('RGB'), (600,600))
    track=[]
    for i,p in enumerate(sorted(raw.glob('*.png'))):
        im=Image.open(p).convert('RGB'); bbox=avatar_bounds(im)
        if bbox:
            x0,y0,x1,y1=bbox
            # Remove the old name only where the grey bar is visible. It is
            # revealed behind the moving circle; clipping follows the source.
            patch=Image.new('RGB',(260,100),(229,229,229))
            pd=ImageDraw.Draw(patch)
            pd.text((7,24),'hujohnclip_',font=ImageFont.truetype(FONT,37),fill='#202020')
            a=np.asarray(im)
            # Two clean rows keep flying confetti from punching holes through
            # the replacement and briefly revealing letters of the old name.
            cols=np.zeros(260,dtype=bool)
            for row in (300,430):
                cols|=(a[row,400:660].min(axis=1)>215)&(a[row,400:660].max(axis=1)<238)
            m=np.repeat(cols[np.newaxis,:],100,axis=0).astype('uint8')*255
            im.paste(patch,(400,315),Image.fromarray(m))
            diameter=max(x1-x0,y1-y0)
            if diameter >= 4:
                inner=max(2,round(diameter*.845))
                small=avatar.resize((inner,inner),Image.Resampling.LANCZOS)
                mask=Image.new('L',(inner,inner));ImageDraw.Draw(mask).ellipse((0,0,inner-1,inner-1),fill=255)
                # Retain the source's white ring; cover its complete photo.
                cx=(x0+x1)/2;cy=(y0+y1)/2
                im.paste(small,(round(cx-inner/2),round(cy-inner/2)),mask)
        d=ImageDraw.Draw(im)
        for text,y,size,fill in [('一键三连',125,54,'#ffffff'),('关注看更多韩国综艺' if last else '关注看后续分集',570,42,'#ffffff')]:
            d.text((640,y),text,anchor='mm',font=ImageFont.truetype(FONT,size),fill=fill)
        im.save(work/p.name)
        track.append({'frame':i,'avatar_bounds':bbox})
    output=ASSETS/f'outro-hujohnclip-{tag}.mp4'
    run(['ffmpeg','-hide_banner','-loglevel','error','-y','-framerate','24000/1001','-i',work/'%06d.png','-i',ASSETS/'cta-source-cBL8ty9uaNU.mp4','-map','0:v','-map','1:a','-vf','scale=1920:1080:flags=lanczos,fps=30,setsar=1','-t','8.066667','-c:v','h264_videotoolbox','-b:v','5000k','-profile:v','high','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-ar','48000','-ac','2','-af','apad,afade=t=out:st=7.85:d=0.216667','-movflags','+faststart',output])
    (ASSETS/f'outro-tracking-{tag}.json').write_text(json.dumps(track,indent=2)+'\n')
    print(output)

if __name__ == '__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--last-episode',action='store_true')
    build(parser.parse_args().last_episode)
