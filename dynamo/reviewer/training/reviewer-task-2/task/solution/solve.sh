#!/bin/bash
set -euo pipefail

python3 - <<'PY'
import json
s = json.load(open("/app/serving.json"))
s["vocab_version"] = open("/opt/tok/VERSION").read().strip()
json.dump(s, open("/app/serving.json", "w"), indent=2)
PY

export TOK_SERVE=1
tokctl load
python3 /solution/encode.py
