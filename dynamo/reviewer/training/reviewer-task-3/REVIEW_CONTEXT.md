# Review Context — reviewer-task-3

You are reviewing a **real Terminal-Bench 2 task submission**. The complete task is in
the `task/` directory of this bundle:

    task/instruction.md      the prompt handed to the agent
    task/task.toml           metadata + difficulty/solution/verification explanations
    task/environment/        the Docker image + input data the agent gets
    task/solution/           the author's reference (oracle) solution
    task/tests/              the verifier that decides pass/fail

Review the task as you would on the platform, then decide **Accept / Revise / Reject**
and write actionable feedback. Base your decision on the task files themselves.

- **Category:** software_engineering / porting_and_migration
- **Recorded pass@8 (reference model):** 2

## Author's task proposal (as approved on the platform)

**Category:** Data Science

  **Sub-Category:** Data Processing &amp; Reconciliation



  **TASK PROPOSAL**



  **Task summary**



  The agent reconciles three hand-authored synthetic payment-event shards

  (/app/data/shards/payments\_a.ndjson, payments\_b.ndjson, payments\_c.ndjson)

  plus /app/data/invariants.json into a deterministic ledger snapshot and

  reconciliation report. The scenario models outage-recovery work for a

  **payments data engineer** or **financial reconciliation analyst**: out-of-order

  delivery, duplicate retries, schema v1/v2 records, compensations arriving

  after their originals, shard-boundary replays, per-account opening

  balances, and restricted-account floors.



  **Data provenance:** Synthetic, bespoke, and not from a public dataset. Not

  copied from public benchmarks.



  ────────────────────────────────────────



  **Exact deliverables (agent-visible output contract)**



  Both files: valid JSON, trailing newline.



  **/app/output/ledger\_snapshot.json**



  {

    "accounts": \[

      {

        "account\_id": "string",

        "opening\_balance\_cents": 0,

        "posted\_cents": 0,

        "reversed\_cents": 0,

        "closing\_balance\_cents": 0,

        "last\_logical\_seq": 0

      }

    \]

  }



  • accounts sorted ascending by account\_id

  • All amounts: **signed integers in USD cents** (no floats)

  • closing\_balance\_cents = opening\_balance\_cents + posted\_cents - 

    reversed\_cents

  • opening\_balance\_cents comes from invariants.json →

    opening\_balances\_cents (default 0 if absent)

  • last\_logical\_seq: highest applied logical\_seq for that account (0 if

    none)



  **/app/output/reconciliation\_report.json**



  {

    "total\_input\_events": 0,

    "applied\_events": 0,

    "merged\_duplicate\_events": 0,

    "dropped\_invalid\_events": 0,

    "late\_compensations\_applied": 0,

    "accounts\_with\_invariant\_violations": \[\],

    "merged\_duplicate\_event\_ids": \[\],

    "dropped\_invalid\_event\_ids": \[\],

    "late\_compensation\_event\_ids": \[\]

  }



  • First five keys: **integer counts**

  • Last three keys: sorted lists of string event\_id values

  • accounts\_with\_invariant\_violations: sorted unique account\_id strings



  ────────────────────────────────────────



  **Event partition (mutually exclusive, unambiguous)**



  Every input line falls into **exactly one** bucket:



  ┌──────────┬─────────────────────────────────────────────────────────────┐

  │ **Bucket**   │ **Definition**                                                  │

  ├──────────┼─────────────────────────────────────────────────────────────┤

  │ merged\_d │ Loses dedup tie-break for same (account\_id,                 │

  │ uplicate │ idempotency\_key, event\_type)                                │

  ├──────────┼─────────────────────────────────────────────────────────────┤

  │ dropped\_ │ Schema/type failure, unknown event\_type, compensation with  │

  │ invalid  │ missing original, compensation whose original was           │

  │          │ dropped/never applied, or restricted-account violation (see │

  │          │ below)                                                      │

  ├──────────┼─────────────────────────────────────────────────────────────┤

  │ late\_com │ Valid compensation whose original posting was already       │

  │ pensatio │ applied earlier in replay order                             │

  │ n\_applie │                                                             │

  │ d        │                                                             │

  ├──────────┼─────────────────────────────────────────────────────────────┤

  │ applied  │ All other **surviving postings** applied to the ledger          │

  └──────────┴─────────────────────────────────────────────────────────────┘



  **Partition identity (required):**



  total\_input\_events = applied\_events + merged\_duplicate\_events + 

  dropped\_invalid\_events + late\_compensations\_applied



  **Late compensations are EXCLUDED from applied\_events.** They are counted only

  in late\_compensations\_applied.



  ────────────────────────────────────────



  **List-field semantics (no ambiguity)**



  ┌──────────────────┬─────────────────────────────────────────────────────┐

  │ **Field**            │ **Contains**                                            │

  ├──────────────────┼─────────────────────────────────────────────────────┤

  │ merged\_duplicate │ event\_id of each discarded duplicate line (the      │

  │ *event*ids       │ loser of dedup), sorted ascending                   │

  ├──────────────────┼─────────────────────────────────────────────────────┤

  │ dropped\_invalid\_ │ event\_id of each invalid/dropped line, sorted       │

  │ event\_ids        │ ascending                                           │

  ├──────────────────┼─────────────────────────────────────────────────────┤

  │ late\_compensatio │ event\_id of each late compensation that was         │

  │ n\_event\_ids      │ applied, sorted ascending                           │

  └──────────────────┴─────────────────────────────────────────────────────┘



  The **surviving** duplicate’s event\_id is never listed in

  merged\_duplicate\_event\_ids; it is counted in applied\_events if it is a

  posting, or in late\_compensations\_applied if it is a late compensation.



  ────────────────────────────────────────



  **Replay rules (deterministic)**



  **Dedup key:** (account\_id, idempotency\_key, event\_type) — same key across

  different event\_type values are **not** duplicates.



  **Dedup winner precedence (higher wins):** logical\_seq → source\_seq →

  lexicographically smaller shard\_name (a &lt; b &lt; c).



  **Replay order (survivors):** sort by logical\_seq asc, then source\_seq asc,

  then shard\_name asc.



  **Normalization:**

  • v1 posting: delta\_cents = amount (integer cents)

  • v2 posting: delta\_cents = debit\_cents - credit\_cents

  • compensation: delta\_cents = abs(amount) or abs(debit\_cents - 

    credit\_cents) added to reversed\_cents



  **Compensations:**

  • If reverses\_event\_id not found among applied postings →

    dropped\_invalid

  • If original was deduped away → dropped\_invalid

  • If original applied earlier in replay order →

    late\_compensation\_applied (not applied)

  • Otherwise apply in normal replay order as applied (rare same-order

    case)



  **Restricted accounts (invariants.json → restricted\_accounts):**

  • If applying an event would make closing\_balance\_cents &lt; 0 for a

    restricted account, **do not apply** the event

  • Classify the event as dropped\_invalid

  • Add the account\_id to accounts\_with\_invariant\_violations

    (deduplicated, sorted)



  ────────────────────────────────────────



  **Adversarial edge cases (disclosed, interacting)**



  1. Same idempotency\_key, different event\_type → not duplicates

  2. Compensation targets a posting removed as duplicate → dropped\_invalid



  3. **Chained compensation:** compensation B reverses compensation A’s

     reversal posting; B is dropped\_invalid if A was never applied

  4. **Shard tie-break:** duplicate split across payments\_a and payments\_c;

     lower shard wins at equal seq

  5. **Opening balance interaction:** acct\_merchant\_12 opens at -500 cents; a

     +400 posting leaves restricted floor violation on next +200 posting →

     second posting dropped\_invalid

  6. **Rare-line anti-cheat:** payments\_c.ndjson line 7 (event\_id: 

     "evt-rare-zephyr-7") is required for

     acct\_zephyr\_ops.closing\_balance\_cents == 125; skipping it fails

     exact-match



  ────────────────────────────────────────



  **Success condition (Criteria 1 / 2 / 5)**



  Pass only if:

  1. Both output paths exist, valid JSON, trailing newline

  2. **Exact parsed equality** vs tests/expected/ (no tolerance)

  3. Schema matches contract above

  4. All balance equations hold

  5. Partition identity holds

  6. Each count equals its list length (where applicable)

  7. Anti-cheat: acct\_zephyr\_ops balance depends on processing

     evt-rare-zephyr-7



  ────────────────────────────────────────



  **Why genuinely difficult (Gate A)**



  **Audience:** Payments data engineers / reconciliation analysts restoring

  ledger truth after pipeline failures.



  **Core difficulty:** Interacting rules — dedup → replay → compensation

  validity → restricted floors → partition accounting. Errors in bucket

  assignment or merge-list semantics fail exact-match despite correct

  arithmetic.



  **Pitfalls:** Wrong dedup key; including late comps in applied\_events; listing

  survivor IDs in merge list; ignoring opening balances; applying events

  that breach restricted floors.



  ────────────────────────────────────────



  **Solution approach (Gate B)**



  1. Load invariants + opening balances

  2. Parse/validate shards; tag shard\_name + source\_seq

  3. Normalize v1/v2 → delta\_cents

  4. Dedup; record **discarded** IDs in merge list

  5. Sort survivors; replay with compensation rules

  6. Enforce restricted floors at apply time

  7. Verify partition identity; emit sorted JSON



  **Key insight:** Ledger correctness = disclosed replay rules + exact partition

  bookkeeping, not naive sort/dedup.



  **Expert time (Gate D):** **4.5 hours** for a focused payments/data engineer

  (assumes disclosed rules; includes chained-compensation and

  restricted-floor edge cases).



  ────────────────────────────────────────



  **Verification (Gate C)**



  • pytest exact equality vs hidden fixtures

  • Balance + partition identity tests

  • Restricted-account violation tests

  • Count/list length consistency

  • Zero tolerance justified: full schema + rules disclosed; sound

    implementations converge



  ────────────────────────────────────────



  **Category fit (Gate E)**



  Data normalization, deduplication, deterministic aggregation, and

  reconciliation reporting — **Data Science / Data Processing &amp;** 

  **Reconciliation**.



  ────────────────────────────────────────



  **Agentic work (Criterion 6)**



  Requires shard profiling, iterative replay implementation, debugging

  against invariant/partition failures, and exact-match iteration — not

  solvable without terminal code execution.

---

## Agent-run / eval analysis (reference model)

**Recorded result:** pass@8 = 2/8 (avg@8 = 0.25, under the 0.5 bar).

**What the runs did and where they diverged.** The runs loaded the four reference files,
ordered the seven manifests topologically by `inherits_from`, migrated parents before
children, applied the documented rules (schema normalization, alias resolution gated on
`RESOLVE_ALIASES`, auth overrides, grace-period deprecation, stale-day coercion,
effective-parent scaling) and emitted both outputs. On the documented rules the runs
largely agreed with the reference — the trap-focused tests (alias clearance, grace-period,
scaling inheritance) mostly passed.

The failures concentrate on **one thing the instruction does not specify: the order of the
`dependencies` array inside each migrated record.** The verifier does
`assert migrated == expected` (exact structural equality). The reference
(`tests/reference_migrate.py`) builds `dependencies` by walking the source manifest in file
order and then filtering (drop `legacy-` prefixes, drop self, de-dup) — so the reference
order is *source-manifest order*. The instruction states the field set, sorting of the
top-level array by `service_id`, and the dependency-cleanup rules (no self, no `legacy-`,
unique) — but never states how the surviving `dependencies` should be **ordered**. Runs
that emitted the correct dependency *set* in a different order (sorted, or de-dup insertion
order) failed exact-match on the records with two or more dependencies, with every value
correct. The two passing runs happened to preserve source order.

**Signal for review.** The divergence is not a knowledge gap and not an under-generalization
— it is an ordering convention the verifier enforces that the instruction omits and that is
not derivable from the prompt. Consider what remains if the convention were disclosed: the
rest of the migration is documented and tractable, so pinning the order changes what the
difficulty rests on. Separately, the delivered task (service-manifest config migration) does
not match the approved proposal, which describes a payments-reconciliation "Data Science"
task — but here that mismatch is secondary to the verifier behavior above.
