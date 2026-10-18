"""Build the complete translated dialogue plus verified on-screen annotations."""
from pathlib import Path
import json
import re
import unicodedata

HERE=Path(__file__).resolve().parent
END=1748.648345

def ts(t):
    n=round(t*100)
    return f'{n//360000}:{n//6000%60:02}:{n//100%60:02}.{n%100:02}'

def width(s):
    return sum(1 if unicodedata.east_asian_width(c) in 'WF' else .55 for c in s)

def wrap(s):
    if width(s)<=29:return s
    options=[i for i in range(1,len(s)) if max(width(s[:i]),width(s[i:]))<=34]
    assert options,('Subtitle too long',s)
    def cost(i):
        value=abs(width(s[:i])-width(s[i:]))
        if s[i-1] in '，。；：？！、':value-=7
        if s[i] in '，。；：？！、”）':value+=20
        if s[i-1].isascii() and s[i].isascii() and s[i-1].isalnum() and s[i].isalnum():value+=25
        return value
    at=min(options,key=cost)
    return s[:at]+r'\N'+s[at:]

def main():
    en=json.loads((HERE.parent/'transcript.en.json').read_text());tr={}
    for path in HERE.glob('translation-*.txt'):
        for line in path.read_text().splitlines():
            i,s=line.split('|',1);i=int(i);assert i not in tr;tr[i]=s
    assert set(tr)==set(range(len(en)))
    header='''[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Dialogue,Heiti SC,48,&H00FFFFFF,&H00FFFFFF,&H00101010,&H80000000,0,0,0,0,100,100,0,0,1,2.8,0.6,2,90,90,66,1
Style: Note,Heiti SC,30,&H00FFFFFF,&H00FFFFFF,&H00101010,&H80000000,0,0,0,0,100,100,0,0,1,2,0,7,45,45,35,1
Style: Screen,Heiti SC,36,&H00FFFFFF,&H00FFFFFF,&H00101010,&H80000000,0,0,0,0,100,100,0,0,1,2,0,8,50,50,40,1
Style: Watermark,Arial,30,&HA6FFFFFF,&HA6FFFFFF,&HA6000000,&HFF000000,0,0,0,0,100,100,0,0,1,0.6,0,5,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''
    lines=[];caps=[]
    for i,e in enumerate(en):
        start=e['start'];end=min(e['end'],en[i+1]['start'] if i+1<len(en) else END)
        assert 0<=start<end<=END
        text=wrap(tr[i]);assert text.count(r'\N')<=1
        lines.append(f'Dialogue: 3,{ts(start)},{ts(end)},Dialogue,,0,0,0,,{text}')
        caps.append({**e,'end':end,'text':text.replace(r'\N','\n')})
    lines.append(f'Dialogue: 0,0:00:00.00,{ts(END)},Watermark,,0,0,0,,{{\\pos(960,540)}}hujohnclip_')
    # User explicitly requested dialogue/voice translation only on 2026-10-18.
    # Keep the source's signs, diagrams, maps and credits exactly as they are.
    notes=[]
    for n in notes:
        assert 0<=n['start']<n['end']<=END
        text=n.get('ass_text') or ('{\\an7\\pos(65,80)\\fs34}'+n['text'].replace('\n',r'\N'))
        lines.append(f'Dialogue: 2,{ts(n["start"])},{ts(n["end"])},Screen,,0,0,0,,{text}')
    (HERE/'subtitles.ass').write_text(header+'\n'.join(lines)+'\n')
    (HERE/'captions.zh-Hans.json').write_text(json.dumps(caps,ensure_ascii=False,indent=2)+'\n')
    def srt(t):
        n=round(t*1000)
        return f'{n//3600000:02}:{n//60000%60:02}:{n//1000%60:02},{n%1000:03}'
    (HERE/'captions.zh-Hans.srt').write_text('\n\n'.join(f'{i}\n{srt(c["start"])} --> {srt(c["end"])}\n{c["text"]}' for i,c in enumerate(caps,1))+'\n')
    print(f'{len(caps)} dialogue captions; {len(notes)} screen annotations')

if __name__=='__main__':main()
