#!/usr/bin/env bash
set -euo pipefail
TASK_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$TASK_ROOT"
if [[ "$(uname -s)" != Linux ]]; then
  echo 'This installer is for the Linux cloud environment.' >&2
  exit 1
fi
TASK_SUDO=()
if [[ "$(id -u)" != 0 ]]; then TASK_SUDO=(sudo); fi
"${TASK_SUDO[@]}" apt-get update
"${TASK_SUDO[@]}" apt-get install -y ffmpeg fontconfig fonts-noto-cjk fonts-liberation \
  espeak-ng libsndfile1 cmake build-essential git curl python3-venv
command -v python3.12 >/dev/null || { echo 'Python 3.12 is required for social-auto-upload.' >&2; exit 1; }
python3.12 -m venv automation/.venv
automation/.venv/bin/python -m pip install -r cloud/requirements.txt
mkdir -p automation/{inbox,outputs,logs,models,tools} .cloud-build
TASK_WHISPER_REF=d2a764c648779feb36d44363f212a29b00aad1af
if [[ ! -d .cloud-build/whisper.cpp/.git ]]; then
  git clone https://github.com/ggml-org/whisper.cpp.git .cloud-build/whisper.cpp
fi
git -C .cloud-build/whisper.cpp checkout "$TASK_WHISPER_REF"
cmake -S .cloud-build/whisper.cpp -B .cloud-build/whisper.cpp/build -DCMAKE_BUILD_TYPE=Release -DGGML_CUDA=OFF -DBUILD_SHARED_LIBS=OFF
cmake --build .cloud-build/whisper.cpp/build -j 2 --target whisper-cli
"${TASK_SUDO[@]}" install .cloud-build/whisper.cpp/build/bin/whisper-cli /usr/local/bin/whisper-cli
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
"$TASK_SAU/.venv/bin/python" -m patchright install --with-deps chromium
# The existing uploader reads these constants. Keep the local Mac copy untouched.
"$TASK_SAU/.venv/bin/python" cloud/configure_browser.py
mkdir -p "$HOME/.config/fontconfig/conf.d"
cp cloud/fonts.conf "$HOME/.config/fontconfig/conf.d/99-video-workflow.conf"
fc-cache -f
automation/.venv/bin/python cloud/download_models.py
automation/.venv/bin/python cloud/smoke.py
