"""Exercise offline speech, bilingual rendering and the approved outro in scratch space."""
import importlib.util
import json
from pathlib import Path
import platform
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PYTHON = ROOT / 'automation/.venv/bin/python'

def run(args, **kwargs):
    return subprocess.run([str(value) for value in args], check=True,
                          capture_output=True, text=True, **kwargs)

def main():
    for command in ['ffmpeg', 'ffprobe', 'whisper-cli', 'node']:
        assert shutil.which(command), f'Missing {command}'
    if platform.system() == 'Linux':
        for family, expected in [('Heiti SC','Noto Sans CJK SC'),('Heiti TC','Noto Sans CJK TC'),('Arial','Liberation Sans')]:
            matched = run(['fc-match', '-f', '%{family}', family]).stdout
            assert expected in matched, f'Unexpected font for {family}: {matched}'
    run([PYTHON, '-m', 'unittest', 'discover', '-s', ROOT/'automation/tests', '-v'], cwd=ROOT)
    with tempfile.TemporaryDirectory(prefix='video-cloud-smoke-') as temporary:
        folder = Path(temporary)
        (folder/'speech.txt').write_text('The cloud editing workflow is ready for a rendering check.')
        run([PYTHON, ROOT/'automation/voice.py', '--text-file', folder/'speech.txt', '--output', folder/'voice.wav'])
        run(['ffmpeg','-v','error','-y','-i',folder/'voice.wav','-ar','16000','-ac','1',folder/'asr.wav'])
        run(['whisper-cli','-m',ROOT/'automation/models/ggml-small.bin','-f',folder/'asr.wav',
             '-l','en','-t','2','-oj','-of',folder/'asr'])
        assert json.loads((folder/'asr.json').read_text())['transcription'], 'No ASR output'
        (folder/'captions.json').write_text(json.dumps([{'start':0,'end':1,'text':'雲端剪輯檢查','en':'Cloud rendering check'}]))
        run([PYTHON,ROOT/'automation/world-forgotten/build_subtitles.py','--captions',folder/'captions.json',
             '--end','1','--output-dir',folder])
        (folder/'profile.json').write_text(json.dumps({'visually_reviewed':True,'regions':[]}))
        run(['ffmpeg','-v','error','-y','-f','lavfi','-i','color=c=darkblue:s=1920x1080:r=30:d=1',
             '-f','lavfi','-i','sine=frequency=440:sample_rate=48000:duration=1','-c:v','libx264',
             '-pix_fmt','yuv420p','-ac','2','-c:a','aac','-shortest',folder/'source.mp4'])
        run([PYTHON,ROOT/'automation/variety/render_episode.py','--source',folder/'source.mp4','--end','1',
             '--ass',folder/'subtitles.zh-en.ass','--logo-profile',folder/'profile.json',
             '--encoder','libx264','--output',folder/'preview.mp4'])
        info = json.loads(run(['ffprobe','-v','error','-show_streams','-show_format','-of','json',folder/'preview.mp4']).stdout)
        video = next(row for row in info['streams'] if row['codec_type']=='video')
        assert (video['width'],video['height'])==(1920,1080)
        assert abs(float(info['format']['duration'])-9.066667)<.25
        run(['ffmpeg','-v','error','-i',folder/'preview.mp4','-f','null','-'])
    print('PASS: unit checks, Kokoro, Whisper, CPU H.264, bilingual ASS, approved outro, full decode.')
    print('Publishing credentials and cloud scheduling still require a separate verified cutover.')

if __name__ == '__main__':
    main()
