#!/usr/bin/env bash
set -euo pipefail
TASK_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$TASK_ROOT"
if [[ "$(uname -s)" != Linux ]]; then
  echo 'This installer is for the Linux cloud environment.' >&2
  exit 1
fi
# Use the cloud image's compiler, Node, FFmpeg and fonts; install all additional
# tools, caches and configuration under this checkout, without sudo.
for tool in python3.12 node ffmpeg ffprobe gcc g++ make git fc-match; do
  command -v "$tool" >/dev/null || { echo "Cloud image prerequisite missing: $tool" >&2; exit 1; }
done
mkdir -p automation/{inbox,outputs,logs,models,tools} .cloud-build/{bin,cache}
source cloud/env.sh
python3.12 - <<'FONTCONFIG'
from pathlib import Path
from xml.sax.saxutils import escape
root = Path.cwd()
(root / '.cloud-build/fonts.conf').write_text(
    '<?xml version="1.0"?><!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd">'
    '<fontconfig><include>/etc/fonts/fonts.conf</include><include>'
    + escape(str(root / 'cloud/fonts.conf')) + '</include><cachedir>'
    + escape(str(root / '.cloud-build/cache/fontconfig')) + '</cachedir></fontconfig>')
FONTCONFIG
python3.12 -m venv automation/.venv
automation/.venv/bin/python -m pip install -r cloud/requirements.txt
automation/.venv/bin/python -m pip install cmake==4.4.4
TASK_WHISPER_REF=d2a764c648779feb36d44363f212a29b00aad1af
if [[ ! -d .cloud-build/whisper.cpp/.git ]]; then
  git clone https://github.com/ggml-org/whisper.cpp.git .cloud-build/whisper.cpp
fi
git -C .cloud-build/whisper.cpp checkout "$TASK_WHISPER_REF"
cmake -S .cloud-build/whisper.cpp -B .cloud-build/whisper.cpp/build -DCMAKE_BUILD_TYPE=Release -DGGML_CUDA=OFF -DBUILD_SHARED_LIBS=OFF
cmake --build .cloud-build/whisper.cpp/build -j 2 --target whisper-cli
install .cloud-build/whisper.cpp/build/bin/whisper-cli .cloud-build/bin/whisper-cli
TASK_SAU=automation/tools/social-auto-upload
if [[ ! -d "$TASK_SAU/.git" ]]; then
  git clone https://github.com/dreammis/social-auto-upload.git "$TASK_SAU"
fi
git -C "$TASK_SAU" checkout 0012d2c355f88f683cc38dde2a2db209e14091bc
if git -C "$TASK_SAU" apply --check "$TASK_ROOT/cloud/social-auto-upload.patch"; then
  git -C "$TASK_SAU" apply "$TASK_ROOT/cloud/social-auto-upload.patch"
else
  git -C "$TASK_SAU" apply --reverse --check "$TASK_ROOT/cloud/social-auto-upload.patch"
fi
python3.12 -m venv "$TASK_SAU/.venv"
"$TASK_SAU/.venv/bin/python" -m pip install -e "$TASK_SAU"
"$TASK_SAU/.venv/bin/python" -m patchright install chromium
# The existing uploader reads these constants. Keep the local Mac copy untouched.
"$TASK_SAU/.venv/bin/python" cloud/configure_browser.py
fc-cache -f
automation/.venv/bin/python cloud/download_models.py
bash cloud/check.sh
