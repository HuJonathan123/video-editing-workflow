"""Native typography/layout over an unaltered documentary frame, no invented scenery."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import base64

ROOT=Path(__file__).resolve().parent/'review'
FONT='/System/Library/Fonts/STHeiti Medium.ttc'

def main():
    im=Image.open(ROOT/'cover-background.jpg').convert('RGB').resize((1920,1080),Image.Resampling.LANCZOS)
    # Retain the complete source frame and its Google Earth attribution.
    d=ImageDraw.Draw(im)
    d.rectangle((0,0,830,1080),fill='#132b2a')
    d.rectangle((830,0,838,1080),fill='#d9be72')
    font=lambda size:ImageFont.truetype(FONT,size)
    d.rectangle((70,75,80,116),fill='#d9be72')
    d.text((104,71),'世界遗忘角落',font=font(39),fill='#f4f0e7')
    d.text((695,71),'01',font=font(41),fill='#d9be72')
    d.text((68,238),'被遗忘的',font=font(116),fill='#f4f0e7',stroke_width=1)
    d.text((68,380),'州立公园',font=font(134),fill='#f4f0e7',stroke_width=1)
    d.text((74,597),'为什么会走到这一步？',font=font(49),fill='#d9be72')
    d.line((76,753,748,753),fill='#69837b',width=2)
    d.text((75,792),'COALCA LANDING',font=font(38),fill='#f4f0e7')
    d.text((75,852),'俄勒冈州 · 美国',font=font(33),fill='#c3d0ca')
    d.text((75,986),'Peter Dibble 原片  /  简体中字',font=font(28),fill='#c3d0ca')
    im.save(ROOT/'cover-16x9.jpg',quality=96,subsampling=0)
    im.resize((1280,720),Image.Resampling.LANCZOS).save(ROOT/'cover-upload.jpg',quality=95,subsampling=0)
    im.resize((320,180),Image.Resampling.LANCZOS).save(ROOT/'cover-mobile.jpg',quality=95)
    # Vector master: a reusable branded layout with embedded source frame.
    photo=base64.b64encode((ROOT/'cover-background.jpg').read_bytes()).decode()
    (ROOT/'cover-master.svg').write_text(f'''<svg xmlns="http://www.w3.org/2000/svg" width="1920" height="1080" viewBox="0 0 1920 1080">
<image href="data:image/jpeg;base64,{photo}" width="1920" height="1080"/>
<path fill="#132b2a" d="M0 0h830v1080H0z"/><path fill="#d9be72" d="M830 0h8v1080h-8zM70 75h10v41H70z"/>
<g font-family="PingFang SC,Heiti SC,sans-serif" fill="#f4f0e7">
<text x="104" y="111" font-size="39">世界遗忘角落</text><text x="695" y="111" font-size="41" fill="#d9be72">01</text>
<text x="68" y="345" font-size="116" font-weight="600">被遗忘的</text><text x="68" y="505" font-size="134" font-weight="600">州立公园</text>
<text x="74" y="648" font-size="49" fill="#d9be72">为什么会走到这一步？</text>
<path stroke="#69837b" stroke-width="2" d="M76 753H748"/>
<text x="75" y="835" font-size="38">COALCA LANDING</text><text x="75" y="889" font-size="33" fill="#c3d0ca">俄勒冈州 · 美国</text>
<text x="75" y="1017" font-size="28" fill="#c3d0ca">Peter Dibble 原片 / 简体中字</text></g></svg>''')
    print(ROOT/'cover-upload.jpg')

if __name__=='__main__':main()
