import csv
from datetime import datetime


def _clean_records(records):
    out = []
    seen_keys = set()
    for r in records:
        if not all(k in r for k in ("timestamp", "user_id", "event_type", "amount", "region")):
            continue
        if r["amount"] < 0:
            continue
        key = (r["user_id"], r["timestamp"])
        if key in seen_keys:
            continue
        seen_keys.add(key)
        out.append(r)
    return out


def load_events(path):
    records = []
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            records.append({
                "timestamp": datetime.fromisoformat(row["timestamp"]),
                "user_id": row["user_id"],
                "event_type": row["event_type"],
                "amount": float(row["amount"]),
                "region": row["region"],
            })
    return _clean_records(records)
