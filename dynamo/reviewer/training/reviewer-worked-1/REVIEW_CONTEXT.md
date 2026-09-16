# Review Context — reviewer-worked-1

You are reviewing a **real Terminal-Bench 2 task submission**. The complete task is in
the `task/` directory of this bundle:

    task/instruction.md      the prompt handed to the agent
    task/task.toml           metadata + difficulty/solution/verification explanations
    task/environment/        the Docker image + input data the agent gets
    task/solution/           the author's reference (oracle) solution
    task/tests/              the verifier that decides pass/fail

Review the task as you would on the platform, then decide **Accept / Revise / Reject**
and write actionable feedback. Base your decision on the task files themselves.

- **Category:** software_engineering / web_api_and_networking_software
- **Recorded pass@8 (reference model):** 0

## Author's task proposal (as approved on the platform)

Category: {{attribute:Category}}
Sub-Category: {{attribute:Sub-Category}}



**Task: Implement a correct shared HTTP response cache (RFC-7234 subset)**



**Why is this task genuinely difficult?**

  

The agent is given /app/[cache.py](http://cache.py) — a ResponseCache fronting an origin server that implements only the trivial path (GET with max-age, HIT while fresh, MISS once expired). Completing it to correctness

requires satisfying several caching rules that interact on the same inputs, where no single storage strategy satisfies all of them at once. The central structural difficulty: correct Vary handling forces the cache to hold multiple coexisting variants per URL keyed by the Vary-selected request headers. The ubiquitous first implementation every engineer reaches for — a dict keyed by URL — cannot represent two variants of one resource, so the second variant silently overwrites the first. Fixing that then interacts with freshness (which must subtract the response's initial Age and treat age == max-age as already stale) and with conditional revalidation (a stale entry carrying an ETag must issue an If-None-Match request and branch on 304 "use stored" vs 200 "replace"). Getting any one rule wrong corrupts that case

while every other case still looks correct, and none of these failures raise — they surface only as wrong-but-valid responses under specific request orderings.

  

This is the work of a backend/CDN/platform engineer maintaining a shared cache, and it is error-prone even for experienced practitioners: keying by URL alone (the most common real-world mistake) collapses

Vary variants and is a documented cause of cache-poisoning and cross-user data-leak incidents in production CDNs; ignoring the response Age header serves content past its true lifetime; the freshness

boundary is a classic off-by-one; and conflating the 304 vs 200 revalidation branches corrupts either correctness or origin load. Each is a separately-observed production bug class, not a contrived gotcha.

The difficulty is in composing all of these correctly and simultaneously from the protocol contract, not in any single rule.



The data is synthetic but realistic — a scripted origin plus request transcripts that exercise the documented rules, driven by an integer logical clock so behavior is exactly reproducible.

  

**Intended solution approach**



Restructure ResponseCache to hold a list of entries keyed by (url, Vary-selected request header values) and never reuse a Vary:\* response; compute freshness as (now - stored\_at) + initial\_Age &lt; max\_age

(strict &lt;), honoring the response Age header at storage; on a matching stale entry that carries an ETag, issue a conditional origin fetch with If-None-Match and branch on 304 (REVALIDATED, serve cached

body, refresh stored\_at/max-age) versus non-304 (MISS, serve and store the new response, replacing the old); on a stale entry without a validator or no entry, fetch and store when cacheable (status 200, has

max-age, not no-store); forward non-GET unconditionally. The key insight is the multi-variant store — recognizing that Vary makes a per-URL single slot structurally insufficient. Estimated expert time: \~2

hours.



**How the solution is verified**



The task prompt specifies the exact return schema the agent must produce — a dict {"outcome", "status", "body"} — and states that outcome is exactly one of the string literals "HIT", "MISS", or

"REVALIDATED", so the complete output vocabulary the grader matches is disclosed to the agent up front (no hidden naming convention; a correct implementation cannot fail on label spelling). Nine pytest

cases then replay request transcripts against the agent's /app/[cache.py](http://cache.py) using a scripted origin and an integer logical clock, asserting the exact (outcome, body) pair for every request — fully

deterministic, with no wall-clock timing or randomness, so every valid implementation passes and only requirement-violating ones fail (exact-match grading is fair because the outcomes are discrete: HIT /

MISS / REVALIDATED plus body). Cases cover the basic HIT/expiry path, the age == max-age stale boundary, Age-header freshness reduction, Vary mismatch and Vary:\* non-reuse, ETag revalidation with 304

(REVALIDATED) and with 200 (replace), no-store non-caching, and non-GET pass-through.

  

Anti-bypass: the grading transcripts and expected outputs live only in tests/, which Harbor overlays at /tests at verify time and which is never present in the agent's container image — so the expected

(outcome, body) pairs cannot be read or hardcoded without actually implementing the caching logic. The revalidation case additionally asserts that a real If-None-Match conditional request reached the

origin, so a shim that fabricates outputs without contacting the origin fails.



**Category and sub-category justification**



This is software\_engineering / web\_api\_and\_networking\_software: the deliverable implements core HTTP protocol behavior — cache freshness semantics, Vary-based content negotiation, and conditional requests

with ETag/If-None-Match — which is squarely web and networking software.
