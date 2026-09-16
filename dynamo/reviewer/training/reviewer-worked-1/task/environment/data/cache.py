"""A small HTTP response cache. Handles GET caching with max-age freshness."""


def _parse_directives(cache_control):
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


def _max_age(headers):
    d = _parse_directives(headers.get("cache-control", ""))
    if "max-age" in d and d["max-age"] is not True:
        try:
            return int(d["max-age"])
        except ValueError:
            return None
    return None


class ResponseCache:
    def __init__(self):
        self._store_map = {}

    def _store(self, url, resp, now):
        if resp["status"] != 200:
            return
        cc = _parse_directives(resp["headers"].get("cache-control", ""))
        if "no-store" in cc:
            return
        ma = _max_age(resp["headers"])
        if ma is None:
            return
        self._store_map[url] = {
            "body": resp["body"],
            "stored_at": now,
            "max_age": ma,
            "etag": resp["headers"].get("etag"),
        }

    def request(self, req, origin, now):
        method = req["method"].upper()
        url = req["url"]
        headers = {k.lower(): v for k, v in req.get("headers", {}).items()}

        if method != "GET":
            r = origin.fetch(method, url, headers)
            return {"outcome": "MISS", "status": r["status"], "body": r["body"]}

        entry = self._store_map.get(url)
        if entry is not None:
            age = now - entry["stored_at"]
            if age <= entry["max_age"]:
                return {"outcome": "HIT", "status": 200, "body": entry["body"]}
            r = origin.fetch("GET", url, headers)
            self._store(url, r, now)
            return {"outcome": "MISS", "status": r["status"], "body": r["body"]}

        r = origin.fetch("GET", url, headers)
        self._store(url, r, now)
        return {"outcome": "MISS", "status": r["status"], "body": r["body"]}
