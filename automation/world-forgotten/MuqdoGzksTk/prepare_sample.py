from pathlib import Path
import subprocess,json,datetime,sys
ROOT=Path.cwd();HERE=Path(__file__).resolve().parent;REVIEW=HERE/'review'
START=8.466;END=35.566
rows=[
(8.466,15.433,'俄勒冈州的太平洋海岸，景观丰富多样：从林木覆盖的悬崖，到奇特的岩石，',"Oregon's Pacific coast is home to many things. From tree-topped cliffs to striking rock formations,"),
(15.433,18.866,'这片风景如画的地方，总有适合每个人的景色。','this scenic wonderland has something for everyone.'),
(18.866,22.733,'不过曾经，这里还藏着另一番天地。','But once upon a time, it was home to something more.'),
(22.733,27.466,'那是一个充满欢乐与笑声，留下终生回忆的地方。','A place of fun and laughter, where lifelong memories were formed.'),
(27.466,30.4,'如今，已经找不到它曾存在过的痕迹。',"There's no evidence of it left today."),
(30.4,35.566,'但有人说，只要知道该去哪里找，仍能寻到精灵尘埃的踪迹。','But some say you can still find traces of pixie dust if you know where to look.'),
]
captions=[{'id':i,'start':a-START,'end':b-START,'text':zh,'en':en} for i,(a,b,zh,en) in enumerate(rows)]
(REVIEW/'captions-reviewed-input.json').write_text(json.dumps(captions,ensure_ascii=False,indent=2)+'\n')
(REVIEW/'logo-profile.json').write_text(json.dumps({'visually_reviewed':True,'regions':[],'scope':'Sample only: source 8.466–35.566 seconds','review_notes':'Viewed source frames9/20/33.5s. Landscape footage has no corner program logos. Reinspect remaining source before any later full render.'},ensure_ascii=False,indent=2)+'\n')
plan={'episode':2,'source_video_id':'MuqdoGzksTk','start':START,'end':END,'sample_duration_seconds':END-START,'full_source_duration_seconds':3422,'outro_duration_seconds':8.066667,'mode':'short_review_sample_only','full_render_started':False}
(REVIEW/'plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n')
meta={'episode':2,'series_name':'世界遗忘角落','title':'［中文字幕］Pixieland：俄勒冈海岸游乐园被遗忘的故事｜世界遗忘角落 EP2','source_id':'MuqdoGzksTk','source_url':'https://www.youtube.com/watch?v=MuqdoGzksTk','source_title':'The Forgotten Story of Pixieland: The Oregon Coast Amusement Park','source_channel':'Peter Dibble','source_upload_date':'2022-08-12','source_duration_seconds':3422,'description':'Peter Dibble于2022年发布的历史调查，讲述俄勒冈海岸Pixieland游乐园从兴起到衰落的故事。原片的“如今”等时态按原作者拍摄调查语境理解，不代表2026年现状。\n原作者：Peter Dibble\n原片：https://www.youtube.com/watch?v=MuqdoGzksTk\n原声保留；人声配简体中文字幕与英文字幕，画面文字保留原样。\n目前仅为短样片、封面与标题核查稿，尚未制作整片或上传。','cover_file':str((REVIEW/'cover-original-zh-EP2.png').relative_to(ROOT)),'subtitle_languages':['zh-Hans','en'],'subtitle_order_top_to_bottom':['zh-Hans','en'],'translation_scope':'spoken_dialogue_only','screen_translation_count':0,'rights_status':'not_verified','creator_authorization_asserted':False,'user_approval':{'sample':False,'cover':False,'title':False,'record':None},'publication_status':'awaiting_user_review','bvid':None}
(REVIEW/'metadata.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n')
subprocess.run([str(ROOT/'automation/.venv/bin/python'),str(ROOT/'automation/world-forgotten/build_subtitles.py'),'--captions',str(REVIEW/'captions-reviewed-input.json'),'--end',str(END-START),'--output-dir',str(REVIEW)],check=True)
subprocess.run([str(ROOT/'automation/.venv/bin/python'),str(ROOT/'automation/variety/render_episode.py'),'--source',str(HERE/'intro-source.mp4'),'--start',str(START),'--end',str(END),'--ass',str(REVIEW/'subtitles.zh-en.ass'),'--logo-profile',str(REVIEW/'logo-profile.json'),'--output',str(REVIEW/'sample.mp4')],check=True)
