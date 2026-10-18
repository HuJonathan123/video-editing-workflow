"""Configure only the newly installed Linux uploader, without account data."""
import re
from pathlib import Path
from patchright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
path = root / 'automation/tools/social-auto-upload/conf.py'
with sync_playwright() as runtime:
    executable = runtime.chromium.executable_path
assert Path(executable).is_file(), 'Chromium is not installed'
text = path.read_text()
text = re.sub(r'^LOCAL_CHROME_PATH\s*=.*$',
              lambda _: f'LOCAL_CHROME_PATH = {executable!r}', text, flags=re.MULTILINE)
text = re.sub(r'^LOCAL_CHROME_HEADLESS\s*=.*$',
              'LOCAL_CHROME_HEADLESS = True', text, flags=re.MULTILINE)
path.write_text(text)
