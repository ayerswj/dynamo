import subprocess
from pathlib import Path

ing = Path("/app/pipeline/ingestion.py").read_text()
ing = ing.replace(
    "        key = (r[\"user_id\"], r[\"timestamp\"])",
    "        key = (r[\"user_id\"], r[\"timestamp\"], r[\"event_type\"])",
)
Path("/app/pipeline/ingestion.py").write_text(ing)

norm = Path("/app/pipeline/normalizer.py").read_text()
norm = norm.replace(
    "    if event_type == \"purchase\":\n        amount = round(amount * _LEDGER_FACTOR, 6)\n",
    "",
)
Path("/app/pipeline/normalizer.py").write_text(norm)

subprocess.run(["python3", "/app/pipeline/main.py"], check=True)
