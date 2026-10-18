from pathlib import Path
import json,datetime,subprocess,sys
ROOT=Path.cwd();F=Path(__file__).resolve().parent;OUT=F/'ep02'
en=json.loads((F/'transcript.en.json').read_text());translated={}
for file in sorted(OUT.glob('translation-*.txt')):
 for line in file.read_text().splitlines():
  if not line.strip():continue
  i,text=line.split('|',1);i=int(i);assert i not in translated
  translated[i]=text
assert set(translated)==set(range(len(en)))
rows=[]
for x in en:
 text=x['en'].replace('US amd British navies','US and British navies').replace('the train right and the restaurant','the train ride and the restaurant')
 rows.append({'id':x['id'],'start':x['start'],'end':x['end'],'text':translated[x['id']],'en':text})
(OUT/'captions-reviewed-input.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
(OUT/'translation-review.json').write_text(json.dumps({'reviewed_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'caption_count':len(rows),'review_scope':'逐条根据原作者英文字幕翻译799条人声，复核人物、地名、金额和年代；只翻译人声，未新增画面文字译注。','proper_names':{'Jerry and Lu Parks':'杰里和露·帕克斯','Pixieland':'精灵乐园','Pixie Kitchen':'精灵厨房','Howard Walters':'霍华德·沃尔特斯','George Bruns':'乔治·布伦斯','Lincoln City':'林肯城','Salmon River Estuary':'萨蒙河河口湿地','Cascade Head':'喀斯喀特角'},'source_time_context':'2022-08-12原片中的当时／如今表述，不冒充2026年调查。','english_spelling_corrections':['US amd → US and','train right → train ride'],'audio_listening':'not_full_human_audition','screen_translation_events':0},ensure_ascii=False,indent=2)+'\n')
subprocess.run([str(ROOT/'automation/.venv/bin/python'),str(ROOT/'automation/world-forgotten/build_subtitles.py'),'--captions',str(OUT/'captions-reviewed-input.json'),'--end','3422','--output-dir',str(OUT)],check=True)
print({'caption_count':len(rows),'zh_characters':sum(len(x['text']) for x in rows)})
