The file `/app/cache.py` holds a `ResponseCache` class — an HTTP response cache that
sits in front of an origin server. It handles the simplest cases but does not fully
implement the caching contract below, so it serves wrong results on several inputs it
runs through without error. Make it satisfy the contract exactly. Your corrected file
must remain at `/app/cache.py` and must keep this interface:

    class ResponseCache:
        def request(self, req, origin, now): ...

- `req` is `{"method": str, "url": str, "headers": dict}`. Header names are
  case-insensitive.
- `origin` is supplied by the caller and exposes
  `origin.fetch(method, url, headers) -> {"status": int, "headers": dict, "body": str}`.
  Response header names are lowercase. Call it only when the contract requires
  contacting the origin.
- `now` is an integer logical clock in seconds (non-decreasing across calls).
- Return `{"outcome": <str>, "status": int, "body": str}` where `outcome` is exactly
  one of `"HIT"`, `"MISS"`, or `"REVALIDATED"`.

Contract:

1. Only `GET` is cacheable. Any other method is forwarded to the origin every time,
   is never stored, and returns `"MISS"`.

2. A fetched response is stored only when its status is `200`, its `Cache-Control`
   contains a `max-age`, and it does not contain `no-store`. A response whose `Vary`
   header is `*` is never reusable (do not serve it from cache).

3. Freshness: a stored response is fresh at time `now` when
   `(now - stored_at) + initial_age < max_age`, where `stored_at` is the clock value
   when it was stored, `initial_age` is the value of the response's `Age` header at
   storage time (0 if absent), and `max_age` comes from `Cache-Control`. If that sum
   equals or exceeds `max_age`, the response is stale.

4. Reuse requires a `Vary` match: for every header name listed in the stored
   response's `Vary`, the new request's value for that header must equal the value the
   original (stored) request sent (a missing header counts as the empty string). A
   fresh, matching entry is served as `"HIT"` with the cached body, without contacting
   the origin.

5. When a matching entry is stale: if it carried an `ETag`, revalidate by calling the
   origin with the request plus `If-None-Match: <etag>`. A `304` response returns
   `"REVALIDATED"` with the cached body and refreshes the entry (reset `stored_at` to
   `now`, and update `max_age`/`Age` from the `304` if present). A non-304 response is
   treated as a fresh fetch: return `"MISS"` with the new body and store it, replacing
   the old entry. If the stale entry had no `ETag`, fetch fresh: `"MISS"`, store.

6. With no usable entry, fetch from the origin, return `"MISS"` with that body, and
   store it if it is cacheable.

Worked example: a `GET /p` returning `200` with `Cache-Control: max-age=10` yields
`MISS` (origin fetched, body stored). A `GET /p` at `now+5` yields `HIT` with the same
body. A `GET /p` at `now+30` yields `MISS` (re-fetched).

You have 900 seconds to complete this task.
