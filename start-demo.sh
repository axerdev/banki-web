#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
export DATA_DIR="$PWD/data-demo"
exec bash start.sh --demo
