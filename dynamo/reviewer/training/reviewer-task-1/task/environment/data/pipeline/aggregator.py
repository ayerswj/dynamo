from collections import defaultdict
from datetime import timedelta


def aggregate(records):
    if not records:
        return {
            "total_events": 0,
            "total_amount": 0.0,
            "events_per_region": {},
            "amount_per_region": {},
            "hourly_counts": {},
        }

    total_events = len(records)
    total_amount = sum(r["amount"] for r in records)

    region_stats = defaultdict(lambda: {"count": 0, "amount": 0.0})
    for r in records:
        region_stats[r["region"]]["count"] += 1
        region_stats[r["region"]]["amount"] += r["amount"]

    events_per_region = {k: v["count"] for k, v in region_stats.items()}
    amount_per_region = {k: round(v["amount"], 10) for k, v in region_stats.items()}

    return {
        "total_events": total_events,
        "total_amount": total_amount,
        "events_per_region": events_per_region,
        "amount_per_region": amount_per_region,
        "hourly_counts": _hourly_counts(records),
    }


def _window_bounds(records):
    ts_list = [r["timestamp"] for r in records]
    t_min = min(ts_list).replace(minute=0, second=0, microsecond=0)
    t_max = max(ts_list).replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
    windows = []
    cur = t_min
    while cur < t_max:
        windows.append((cur, cur + timedelta(hours=1)))
        cur += timedelta(hours=1)
    return windows


def _count_in_window(records, start, end):
    return sum(1 for r in records if start <= r["timestamp"] < end)


def _hourly_counts(records):
    counts = {}
    for start, end in _window_bounds(records):
        key = start.strftime("%Y-%m-%dT%H")
        counts[key] = _count_in_window(records, start, end)
    return counts
