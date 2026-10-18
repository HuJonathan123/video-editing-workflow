"""Append an eleven-minute original instrumental CTA section locally only."""
from pathlib import Path
import datetime as dt
import hashlib
import json
import subprocess

HERE=Path(__file__).resolve().parent
BASE=HERE.parent/'preview.mp4'
TAIL=HERE/'music-cta-11min.mp4'
OUTPUT=HERE/'ep03-local-11min-music.mp4'
EXPECTED_BASE_SHA='29a23cceceb98b336c7b95c284f973e0adcef4017c9048fe7b9aceb6ac3ae634'

def run(args,name):
    with (HERE/name).open('w') as log:
        subprocess.run(args,cwd=HERE,stdout=log,stderr=subprocess.STDOUT,check=True)

assert hashlib.sha256(BASE.read_bytes()).hexdigest()==EXPECTED_BASE_SHA
assert not OUTPUT.exists(),'Preserve existing local export'
(HERE/'cta.ass').write_text('''[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: CTA,Heiti SC,150,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,1,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1
Style: Brand,Arial,40,&HA6FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,0:00:00.00,0:11:00.00,CTA,,0,0,0,,{\\pos(960,410)}一键三连
Dialogue: 0,0:00:00.00,0:11:00.00,Brand,,0,0,0,,{\\pos(960,540)}hujohnclip_
''')
run(['ffmpeg','-hide_banner','-y','-i',str(HERE/'original-instrumental-raw.wav'),
     '-af','loudnorm=I=-19:TP=-2:LRA=9:print_format=json','-ar','48000','-ac','2',
     '-c:a','pcm_s24le',str(HERE/'original-instrumental-11min.wav')],'music-mastering.log')
run(['ffmpeg','-hide_banner','-y','-f','lavfi','-i','color=c=black:s=1920x1080:r=30:d=660',
     '-i',str(HERE/'original-instrumental-11min.wav'),'-vf','ass=cta.ass','-t','660',
     '-map','0:v:0','-map','1:a:0','-c:v','h264_videotoolbox','-profile:v','high','-level:v','4.0',
     '-b:v','1200k','-maxrate','2000k','-bufsize','4000k','-bf','0','-pix_fmt','yuv420p',
     '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-color_range','tv',
     '-c:a','aac','-b:a','192k','-ar','48000','-ac','2','-movflags','+faststart',str(TAIL)],'tail-render.log')
(HERE/'concat.txt').write_text(f"file '{BASE}'\nfile '{TAIL}'\n")
run(['ffmpeg','-hide_banner','-y','-f','concat','-safe','0','-i',str(HERE/'concat.txt'),
     '-c:v','copy','-c:a','aac','-b:a','192k','-ar','48000','-ac','2','-movflags','+faststart',str(OUTPUT)],'concat-render.log')
info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(OUTPUT)]))
base_info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_format','-of','json',str(BASE)]))
actual=float(info['format']['duration']);expected=float(base_info['format']['duration'])+660
assert abs(actual-expected)<.2,(actual,expected)
manifest={
    'created_at':dt.datetime.now(dt.timezone.utc).isoformat(),
    'user_request':'现有修改版后追加11分钟生成音乐，黑底简体一键三连；本轮不上传',
    'base_video':str(BASE),'base_sha256':EXPECTED_BASE_SHA,
    'appended_music_seconds':660,'music_method':'AI-composed score with local procedural synthesis, no external audio model',
    'tail_background':'black','tail_text':'一键三连','own_brand':'hujohnclip_',
    'video_dimensions':[1920,1080],'original_video_stream_copied':True,
    'base_duration_seconds':float(base_info['format']['duration']),
    'expected_seconds':expected,'actual_seconds':actual,'output':str(OUTPUT),
    'output_sha256':hashlib.sha256(OUTPUT.read_bytes()).hexdigest(),
    'uploaded':False,'publishing_authorized_this_turn':False,
    'external_service_calls':0,'status':'exported_pending_checks',
}
(HERE/'edit-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(manifest,ensure_ascii=False),flush=True)
