_REGION_ALIASES = {
    "n": "north", "s": "south", "e": "east", "w": "west",
    "north": "north", "south": "south", "east": "east", "west": "west",
}

_VALID_EVENT_TYPES = {"click", "view", "purchase", "share", "login", "logout"}

_LEDGER_FACTOR = 1.12


def _canon_region(raw):
    key = raw.strip().lower()
    return _REGION_ALIASES.get(key, key)


def _canon_user(raw):
    return raw.strip().lower()


def _canon_event_type(raw):
    et = raw.strip().lower()
    return et if et in _VALID_EVENT_TYPES else "unknown"


def _coerce_amount(amount, event_type):
    amount = round(amount, 6)
    if event_type == "purchase":
        amount = round(amount * _LEDGER_FACTOR, 6)
    return amount


def normalize(records):
    out = []
    for r in records:
        region = _canon_region(r["region"])
        user_id = _canon_user(r["user_id"])
        event_type = _canon_event_type(r["event_type"])
        amount = _coerce_amount(r["amount"], event_type)
        out.append({
            "timestamp": r["timestamp"],
            "user_id": user_id,
            "event_type": event_type,
            "amount": amount,
            "region": region,
        })
    return out
