"""Future episodes: Simplified Chinese above English, spoken dialogue only.

Input: reviewed JSON rows containing start, end, text (Chinese), and en.
Published episode files must never be used as the output directory.
"""
from pathlib import Path
import argparse
import json
import textwrap
import unicodedata

def ass_time(seconds):
    n=round(seconds*100)
    return f'{n//360000}:{n//6000%60:02}:{n//100%60:02}.{n%100:02}'

def width(text):
    return sum(1 if unicodedata.east_asian_width(c) in 'WF' else .55 for c in text)

def wrap_chinese(text):
    text=''.join(text.splitlines()).strip()
    if width(text)<=29:return text
    options=[i for i in range(1,len(text)) if max(width(text[:i]),width(text[i:]))<=34]
    if not options:raise ValueError('Split the long cue at a natural speech boundary first')
    def cost(i):
        value=abs(width(text[:i])-width(text[i:]))
        if text[i-1] in '，。；：？！、':value-=7
        if text[i] in '，。；：？！、”）':value+=20
        if text[i-1].isascii() and text[i].isascii() and text[i-1].isalnum() and text[i].isalnum():value+=25
        return value
    split=min(options,key=cost)
    return text[:split]+'\n'+text[split:]

def clean(text):
    return text.replace('{','｛').replace('}','｝').replace('\\','／')

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--captions',required=True,type=Path)
    parser.add_argument('--end',required=True,type=float)
    parser.add_argument('--output-dir',required=True,type=Path)
    args=parser.parse_args();folder=args.output_dir.resolve()
    if (folder/'bilibili-upload-state.json').exists():
        raise ValueError('Preserve historical submissions; choose a fresh output directory')
    source=json.loads(args.captions.read_text());assert source and args.end>0
    folder.mkdir(parents=True,exist_ok=True)
    header='''[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Bilingual,Heiti SC,48,&H00FFFFFF,&H00FFFFFF,&H00101010,&H80000000,0,0,0,0,100,100,0,0,1,2.8,0.6,2,90,90,66,1
Style: Watermark,Arial,30,&HA6FFFFFF,&HA6FFFFFF,&HA6000000,&HFF000000,0,0,0,0,100,100,0,0,1,0.6,0,5,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''
    lines=[];rows=[]
    for i,row in enumerate(source):
        start=float(row['start']);end=min(float(row['end']),float(source[i+1]['start']) if i+1<len(source) else args.end)
        assert 0<=start<end<=args.end
        chinese=wrap_chinese(clean(row['text']))
        english=' '.join(clean(row['en']).split())
        assert chinese and english
        en_lines=textwrap.wrap(english,width=86,break_long_words=False,break_on_hyphens=False)
        if len(en_lines)>2:raise ValueError(f'Cue {i} needs a shorter speech segment')
        # One bottom-anchored block keeps English below all Chinese lines.
        zh_ass=chinese.replace('\n',r'\N');en_ass=r'\N'.join(en_lines)
        content=r'{\fnHeiti SC\fs48}'+zh_ass+r'\N{\fnArial\fs34}'+en_ass
        lines.append(f'Dialogue: 3,{ass_time(start)},{ass_time(end)},Bilingual,,0,0,0,,{content}')
        rows.append({'id':row.get('id',i),'start':start,'end':end,'zh-Hans':chinese,'en':'\n'.join(en_lines)})
    lines.append(f'Dialogue: 0,0:00:00.00,{ass_time(args.end)},Watermark,,0,0,0,,{{\\pos(960,540)}}hujohnclip_')
    (folder/'subtitles.zh-en.ass').write_text(header+'\n'.join(lines)+'\n')
    (folder/'captions.zh-en.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
    def srt_time(t):
        n=round(t*1000)
        return f'{n//3600000:02}:{n//60000%60:02}:{n//1000%60:02},{n%1000:03}'
    for language in ['zh-Hans','en']:
        (folder/f'captions.{language}.srt').write_text('\n\n'.join(f'{i}\n{srt_time(row["start"])} --> {srt_time(row["end"])}\n{row[language]}' for i,row in enumerate(rows,1))+'\n')
    (folder/'subtitle-format.json').write_text(json.dumps({'version':'2026-10-18-zh-above-en','languages':['zh-Hans','en'],'order_top_to_bottom':['zh-Hans','en'],'chinese_font_size_at_1080p':48,'english_font_size_at_1080p':34,'scope':'spoken_dialogue_only','screen_text_translation':False,'caption_count':len(rows)},ensure_ascii=False,indent=2)+'\n')
    print(folder/'subtitles.zh-en.ass')

if __name__=='__main__':main()
