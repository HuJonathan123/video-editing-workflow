"""Prepare only the user-requested sample; never renders or publishes the full film."""
from pathlib import Path
import json
import subprocess

HERE = Path(__file__).resolve().parent
START = 8.8
END = 68.633
REVIEW = HERE / 'review'
TRANSLATIONS = [
    (8.8, 11.2, '在俄勒冈州的威拉米特河畔，'),
    (11.2, 14.3, '河道里程30.7英里处的树林间，'),
    (14.3, 17.566, '藏着一处被遗忘的旧日遗迹。'),
    (17.566, 19.533, '这里就是科尔卡渡口（Coalca Landing），'),
    (19.533, 23.7, '一片已被弃置多年的小型自然保护地。'),
    (23.7, 26.166, '自从知道这座公园的存在，'),
    (26.166, 29.833, '我就一直想查清它何时关闭，又为何关闭。'),
    (29.833, 32, '相关资料一直很难找，'),
    (32, 35.1, '但我终于拼凑出了足够的线索，'),
    (35.1, 38.666, '让我们大致了解这里究竟发生了什么。'),
    (50.533, 52.933, '几年前，我在查看谷歌地图，'),
    (52.933, 55.3, '看的是波特兰都会区一带，'),
    (55.3, 58.833, '具体是坎比与俄勒冈城之间的区域。'),
    (58.833, 64.166, '俄勒冈州99E公路沿着河流，\\N在两座城市之间延伸约7英里。'),
    (64.166, 68.633, '沿途风景虽好，却没什么特别的去处。'),
    (68.633, 73.4, '不过，我偶然看到了一个地名：\\N“科尔卡渡口州立公园”。'),
    (73.4, 76.066, '我从不知道这里竟然有座州立公园。'),
    (76.066, 80.433, '更奇怪的是，它被标成了“永久关闭”。'),
]

def run(args, log):
    with log.open('w') as out:
        subprocess.run([str(a) for a in args], stdout=out, stderr=subprocess.STDOUT, check=True)

def ass_time(t):
    cs=round(t*100)
    return f'{cs//360000}:{cs//6000%60:02}:{cs//100%60:02}.{cs%100:02}'

def main():
    REVIEW.mkdir(exist_ok=True)
    subtitle_header='''[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Dialogue,Heiti SC,48,&H00FFFFFF,&H00FFFFFF,&H00101010,&H80000000,0,0,0,0,100,100,0,0,1,2.8,0.6,2,90,90,66,1
Style: Note,Heiti SC,30,&H00FFFFFF,&H00FFFFFF,&H00101010,&H80000000,0,0,0,0,100,100,0,0,1,2,0,7,45,45,35,1
Style: Screen,Heiti SC,40,&H00FFFFFF,&H00FFFFFF,&H00101010,&H80000000,0,0,0,0,100,100,0,0,1,2.5,0,8,50,50,40,1
Style: Watermark,Arial,30,&HA6FFFFFF,&HA6FFFFFF,&HA6000000,&HFF000000,0,0,0,0,100,100,0,0,1,0.6,0,5,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''
    lines=[]
    entries=[]
    for begin,end,text in TRANSLATIONS:
        begin=max(0,begin-START);end=min(END-START,end-START)
        if end<=begin:continue
        lines.append(f'Dialogue: 3,{ass_time(begin)},{ass_time(end)},Dialogue,,0,0,0,,{text}')
        entries.append({'start':begin,'end':end,'text':text.replace('\\N','\n')})
    lines.extend([
        f'Dialogue: 0,0:00:00.00,{ass_time(END-START)},Watermark,,0,0,0,,{{\\pos(960,540)}}hujohnclip_',
        'Dialogue: 1,0:00:00.00,0:00:06.00,Note,,0,0,0,,世界遗忘角落 01 · 样片\\N原片：Peter Dibble｜2021年调查记录',
    ])
    # Add scene-specific translations only after viewing their exact positions.
    screen_file=REVIEW/'screen-notes.zh-Hans.json'
    if screen_file.exists():
        for e in json.loads(screen_file.read_text()):
            lines.append(f'Dialogue: 2,{ass_time(e["start"])},{ass_time(e["end"])},Screen,,0,0,0,,{e["ass_text"]}')
    ass=REVIEW/'sample.zh-Hans.ass'
    ass.write_text(subtitle_header+'\n'.join(lines)+'\n')
    (REVIEW/'captions.zh-Hans.json').write_text(json.dumps(entries,ensure_ascii=False,indent=2)+'\n')
    def srt(t):
        ms=round(t*1000)
        return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
    (REVIEW/'sample.zh-Hans.srt').write_text('\n\n'.join(f'{i}\n{srt(e["start"])} --> {srt(e["end"])}\n{e["text"]}' for i,e in enumerate(entries,1))+'\n')
    body=REVIEW/'sample-body.mp4'
    run(['ffmpeg','-hide_banner','-y','-ss',START,'-i',HERE/'review-source-70s.mp4','-t',END-START,
         '-vf',f'scale=1920:1080:flags=lanczos,fps=30,setsar=1,ass={ass}',
         '-map','0:v:0','-map','0:a:0','-c:v','h264_videotoolbox','-b:v','5000k','-profile:v','high',
         '-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-ar','48000','-ac','2','-movflags','+faststart',body],REVIEW/'render.log')
    outro=HERE.parents[1]/'variety/assets/outro-hujohnclip-serial.mp4'
    join=REVIEW/'sample.concat.txt';join.write_text(f"file '{body}'\nfile '{outro}'\n")
    run(['ffmpeg','-hide_banner','-y','-f','concat','-safe','0','-i',join,'-c:v','copy','-c:a','aac','-b:a','192k','-ar','48000','-ac','2','-movflags','+faststart',REVIEW/'sample.mp4'],REVIEW/'join.log')
    print(REVIEW/'sample.mp4')

if __name__=='__main__':main()
