"""Configure only the newly installed Linux uploader, without account data."""
from pathlib import Path
from patchright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
path = root / 'automation/tools/social-auto-upload/conf.py'
with sync_playwright() as runtime:
    executable = runtime.chromium.executable_path
assert Path(executable).is_file(), 'Chromium is not installed'
text = path.read_text()
text = text.replace('LOCAL_CHROME_PATH = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"',
                    f'LOCAL_CHROME_PATH = {executable!r}')
text = text.replace('LOCAL_CHROME_HEADLESS = False', 'LOCAL_CHROME_HEADLESS = True')
path.write_text(text)
