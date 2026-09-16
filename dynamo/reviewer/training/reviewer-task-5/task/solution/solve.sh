#!/bin/bash
# Reference (Oracle) solution. Harbor mounts solution/ at /solution/ and runs this script.
# Real logic lives in solve.py; it writes /app/output.json.
set -euo pipefail
python3 /solution/solve.py
