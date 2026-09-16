"""Reference solution: a correct RFC-7234-subset HTTP response cache."""


def _parse_directives(cache_control: str) -> dict:
    out = {}
    for part in cache_control.split(","):
        part = part.strip().lower()
        if not part:
            continue
        if "=" in part:
            k, v = part.split("=", 1)
            out[k.strip()] = v.strip()
        else:
            out[part] = True
    return out


def _parse_max_age(headers: dict):
    cc = headers.get("cache-control", "")
    d = _parse_directives(cc)
    if "max-age" in d and d["max-age"] is not True:
        try:
            return int(d["max-age"])
        except ValueError:
            return None
    return None


def _parse_vary(headers: dict):
    raw = headers.get("vary", "")
    names = [p.strip().lower() for p in raw.split(",") if p.strip()]
    if "*" in names:
        return ["*"]
    return names


def _initial_age(headers: dict) -> int:
    try:
        return max(0, int(headers.get("age", "0")))
    except ValueError:
        return 0


class ResponseCache:
    def __init__(self):
        self._entries = []  # each: dict with url, body, stored_at, max_age, init_age, etag, vary, vary_values

    def _lookup(self, url, req_headers):
        for e in self._entries:
            if e["url"] != url:
                continue
            ok = True
            for h in e["vary"]:
                if req_headers.get(h, "") != e["vary_values"].get(h, ""):
                    ok = False
                    break
            if ok:
                return e
        return None

    def _evict_matching(self, url, vary_values):
        self._entries = [
            e for e in self._entries
            if not (e["url"] == url and e["vary_values"] == vary_values)
        ]

    def _store(self, url, req_headers, resp, now):
        if resp["status"] != 200:
            return
        cc = _parse_directives(resp["headers"].get("cache-control", ""))
        if "no-store" in cc:
            return
        max_age = _parse_max_age(resp["headers"])
        if max_age is None:
            return
        vary = _parse_vary(resp["headers"])
        if vary == ["*"]:
            return  # never reusable
        vary_values = {h: req_headers.get(h, "") for h in vary}
        self._evict_matching(url, vary_values)
        self._entries.append({
            "url": url,
            "body": resp["body"],
            "stored_at": now,
            "max_age": max_age,
            "init_age": _initial_age(resp["headers"]),
            "etag": resp["headers"].get("etag"),
            "vary": vary,
            "vary_values": vary_values,
        })

    def request(self, req, origin, now):
        method = req["method"].upper()
        url = req["url"]
        headers = {k.lower(): v for k, v in req.get("headers", {}).items()}

        if method != "GET":
            r = origin.fetch(method, url, headers)
            return {"outcome": "MISS", "status": r["status"], "body": r["body"]}

        entry = self._lookup(url, headers)
        if entry is not None:
            current_age = (now - entry["stored_at"]) + entry["init_age"]
            if current_age < entry["max_age"]:
                return {"outcome": "HIT", "status": 200, "body": entry["body"]}
            # stale
            if entry["etag"]:
                cond = dict(headers)
                cond["if-none-match"] = entry["etag"]
                r = origin.fetch("GET", url, cond)
                if r["status"] == 304:
                    entry["stored_at"] = now
                    entry["init_age"] = _initial_age(r["headers"])
                    ma = _parse_max_age(r["headers"])
                    if ma is not None:
                        entry["max_age"] = ma
                    return {"outcome": "REVALIDATED", "status": 200, "body": entry["body"]}
                self._store(url, headers, r, now)
                return {"outcome": "MISS", "status": r["status"], "body": r["body"]}
            r = origin.fetch("GET", url, headers)
            self._store(url, headers, r, now)
            return {"outcome": "MISS", "status": r["status"], "body": r["body"]}

        r = origin.fetch("GET", url, headers)
        self._store(url, headers, r, now)
        return {"outcome": "MISS", "status": r["status"], "body": r["body"]}
