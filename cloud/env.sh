#!/usr/bin/env bash
# Source this file in every installation/check shell. No system writes or services.
VIDEO_WORKFLOW_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
export VIDEO_WORKFLOW_ROOT
export PATH="$VIDEO_WORKFLOW_ROOT/.cloud-build/bin:$VIDEO_WORKFLOW_ROOT/automation/.venv/bin:$PATH"
export XDG_CACHE_HOME="$VIDEO_WORKFLOW_ROOT/.cloud-build/cache"
export PLAYWRIGHT_BROWSERS_PATH="$VIDEO_WORKFLOW_ROOT/.cloud-build/browsers"
export FONTCONFIG_FILE="$VIDEO_WORKFLOW_ROOT/.cloud-build/fonts.conf"
