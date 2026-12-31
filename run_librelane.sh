#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
librelane_bin="$(pwd -P)/../.venv-librelane/bin/librelane"

if [[ ! -x "$librelane_bin" ]]; then
    echo "ERROR: LibreLane binary not found at $librelane_bin" >&2
    exit 1
fi

"$librelane_bin" --version
"$librelane_bin" \
    --docker-no-tty --dockerized \
    --pdk sky130A \
    librelane/config.json 2>&1 | tee librelane/librelane_run.log
