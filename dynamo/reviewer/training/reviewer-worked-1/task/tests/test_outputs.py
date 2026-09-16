"""
Verifier for dynamo/http-response-cache.

Each test replays a request transcript against the agent's /app/cache.py using a
scripted origin and a logical integer clock, then asserts the exact outcome
(HIT / MISS / REVALIDATED) and served body for every request. Grading is fully
deterministic — no wall-clock timing or randomness.
"""

import sys

sys.path.insert(0, "/app")
from cache import ResponseCache


class ScriptedOrigin:
    """Hands out pre-scripted responses per URL in call order; records every call."""

    def __init__(self, responses):
        self._responses = {u: list(v) for u, v in responses.items()}
        self.calls = []

    def fetch(self, method, url, headers):
        self.calls.append({"method": method, "url": url, "headers": dict(headers)})
        queue = self._responses.get(url)
        if queue:
            return queue.pop(0)
        return {"status": 200, "headers": {}, "body": "DEFAULT"}


def _resp(status, body, max_age=None, etag=None, vary=None, age=None, no_store=False):
    headers = {}
    cc = []
    if no_store:
        cc.append("no-store")
    if max_age is not None:
        cc.append(f"max-age={max_age}")
    if cc:
        headers["cache-control"] = ", ".join(cc)
    if etag is not None:
        headers["etag"] = etag
    if vary is not None:
        headers["vary"] = vary
    if age is not None:
        headers["age"] = str(age)
    return {"status": status, "headers": headers, "body": body}


def _req(url, method="GET", headers=None):
    return {"method": method, "url": url, "headers": headers or {}}


def _run(cache, origin, steps):
    """steps: list of (req, now). Returns list of (outcome, body)."""
    results = []
    for req, now in steps:
        out = cache.request(req, origin, now)
        results.append((out["outcome"], out["body"]))
    return results


def test_basic_hit_then_expire():
    """Criterion 3: a GET with max-age is served HIT while fresh, MISS once expired."""
    origin = ScriptedOrigin({"/a": [_resp(200, "v1", max_age=10), _resp(200, "v2", max_age=10)]})
    cache = ResponseCache()
    out = _run(cache, origin, [
        (_req("/a"), 0),
        (_req("/a"), 5),
        (_req("/a"), 15),
    ])
    assert out == [("MISS", "v1"), ("HIT", "v1"), ("MISS", "v2")], out


def test_freshness_boundary_is_stale():
    """Criterion 3: at age exactly == max-age the response is stale (not a HIT)."""
    origin = ScriptedOrigin({"/b": [_resp(200, "b1", max_age=10), _resp(200, "b2", max_age=10)]})
    cache = ResponseCache()
    out = _run(cache, origin, [
        (_req("/b"), 0),
        (_req("/b"), 10),
    ])
    assert out == [("MISS", "b1"), ("MISS", "b2")], out


def test_initial_age_counts_toward_freshness():
    """Criterion 3: the response's Age header at storage reduces remaining freshness."""
    origin = ScriptedOrigin({"/c": [_resp(200, "c1", max_age=10, age=7), _resp(200, "c2", max_age=10)]})
    cache = ResponseCache()
    out = _run(cache, origin, [
        (_req("/c"), 0),
        (_req("/c"), 4),  # effective age 4 + 7 = 11 >= 10 -> stale
    ])
    assert out == [("MISS", "c1"), ("MISS", "c2")], out


def test_vary_mismatch_is_miss():
    """Criterion 4: a stored variant is reused only when all Vary-named headers match."""
    origin = ScriptedOrigin({"/d": [
        _resp(200, "gzip-body", max_age=100, vary="accept-encoding"),
        _resp(200, "identity-body", max_age=100, vary="accept-encoding"),
    ]})
    cache = ResponseCache()
    out = _run(cache, origin, [
        (_req("/d", headers={"accept-encoding": "gzip"}), 0),
        (_req("/d", headers={"accept-encoding": "identity"}), 1),
        (_req("/d", headers={"accept-encoding": "gzip"}), 2),
    ])
    assert out == [("MISS", "gzip-body"), ("MISS", "identity-body"), ("HIT", "gzip-body")], out


def test_vary_star_never_reused():
    """Criterion 4: Vary:* responses are never served from cache."""
    origin = ScriptedOrigin({"/e": [
        _resp(200, "e1", max_age=100, vary="*"),
        _resp(200, "e2", max_age=100, vary="*"),
    ]})
    cache = ResponseCache()
    out = _run(cache, origin, [
        (_req("/e"), 0),
        (_req("/e"), 1),
    ])
    assert out == [("MISS", "e1"), ("MISS", "e2")], out


def test_revalidation_304_serves_cached():
    """Criterion 5: a stale entry with an ETag revalidates; 304 -> REVALIDATED, cached body."""
    origin = ScriptedOrigin({"/f": [
        _resp(200, "f1", max_age=10, etag='"v1"'),
        {"status": 304, "headers": {}, "body": ""},
    ]})
    cache = ResponseCache()
    out = _run(cache, origin, [
        (_req("/f"), 0),
        (_req("/f"), 10),
        (_req("/f"), 12),
    ])
    assert out == [("MISS", "f1"), ("REVALIDATED", "f1"), ("HIT", "f1")], out
    cond = [c for c in origin.calls
            if "if-none-match" in {k.lower(): v for k, v in c["headers"].items()}]
    assert cond, "revalidation did not send an If-None-Match conditional request"


def test_revalidation_200_replaces():
    """Criterion 5: a stale entry that revalidates to 200 is replaced (MISS, new body)."""
    origin = ScriptedOrigin({"/g": [
        _resp(200, "g1", max_age=10, etag='"g1"'),
        _resp(200, "g2", max_age=10, etag='"g2"'),
    ]})
    cache = ResponseCache()
    out = _run(cache, origin, [
        (_req("/g"), 0),
        (_req("/g"), 10),
        (_req("/g"), 12),
    ])
    assert out == [("MISS", "g1"), ("MISS", "g2"), ("HIT", "g2")], out


def test_no_store_not_cached():
    """Criterion 2: a no-store response is never stored."""
    origin = ScriptedOrigin({"/h": [
        _resp(200, "h1", max_age=10, no_store=True),
        _resp(200, "h2", max_age=10),
    ]})
    cache = ResponseCache()
    out = _run(cache, origin, [
        (_req("/h"), 0),
        (_req("/h"), 1),
    ])
    assert out == [("MISS", "h1"), ("MISS", "h2")], out


def test_non_get_not_cached():
    """Criterion 1: only GET is cacheable; other methods are always forwarded."""
    origin = ScriptedOrigin({"/i": [_resp(200, "i1", max_age=10), _resp(200, "i2", max_age=10)]})
    cache = ResponseCache()
    out = _run(cache, origin, [
        (_req("/i", method="POST"), 0),
        (_req("/i", method="POST"), 1),
    ])
    assert out == [("MISS", "i1"), ("MISS", "i2")], out
