#!/usr/bin/env bash
set -euo pipefail
# shellcheck disable=SC2164
cd "$(dirname "$0")/.."
export TZ=America/New_York
if [[ -d .venv ]]; then
  # shellcheck source=/dev/null
  source .venv/bin/activate
fi
export PYTHONPATH=src
python -m app.jobs.daily_run
