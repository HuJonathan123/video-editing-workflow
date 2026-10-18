#!/usr/bin/env bash
# Run both readiness checks even if one fails; never launch a workflow/scheduler.
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
source cloud/env.sh
TASK_STATUS=0
automation/.venv/bin/python -m pip check || TASK_STATUS=1
automation/tools/social-auto-upload/.venv/bin/python -m pip check || TASK_STATUS=1
automation/.venv/bin/python cloud/smoke.py || TASK_STATUS=1
automation/tools/social-auto-upload/.venv/bin/python cloud/browser_smoke.py || TASK_STATUS=1
exit "$TASK_STATUS"
