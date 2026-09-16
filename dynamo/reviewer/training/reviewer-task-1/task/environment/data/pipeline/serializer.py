import json
from pathlib import Path


def serialize(data, path):
    Path(path).write_text(json.dumps(data, indent=2))
