from pathlib import Path
from difflib import SequenceMatcher
import json,re
HERE=Path(__file__).resolve().parent
rows=[json.loads(l) for l in (HERE/'ocr.jsonl').read_text().splitlines()]
groups=[]
def norm(s):return re.sub(r'[^가-힣A-Za-z0-9]','',s).lower()
for row in rows:
    if row['time']>=1197.663:continue
    texts=[]
    for t in row['texts']:
        # The original programme and broadcaster logos are preserved and separately identified.
        if t['y']<.20 and (t['x']<.15 or t['x']>.78):continue
        if t['confidence']<.2 or t['h']<.024 or len(norm(t['text']))<2:continue
        texts.append(t)
    texts.sort(key=lambda t:(round(t['y']/.065),t['x']))
    text=' / '.join(t['text'] for t in texts)
    if not text:continue
    prev=groups[-1] if groups else None
    if prev and row['time']-prev['end']<=1.1 and SequenceMatcher(None,norm(prev['text']),norm(text)).ratio()>.65:
        prev['end']=row['time']+1
        if len(text)>len(prev['text']):prev['text']=text;prev['texts']=texts
    else:
        groups.append({'id':len(groups),'start':row['time'],'end':row['time']+1,'text':text,'texts':texts})
(HERE/'ocr-groups.json').write_text(json.dumps(groups,ensure_ascii=False,indent=2))
(HERE/'ocr-review.txt').write_text('\n'.join(f"{g['id']}|{g['start']:.0f}-{g['end']:.0f}|{g['text']}" for g in groups))
print(len(rows),len(groups))
