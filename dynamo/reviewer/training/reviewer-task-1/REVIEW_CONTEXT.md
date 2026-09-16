# Review Context — reviewer-task-1

You are reviewing a **real Terminal-Bench 2 task submission**. The complete task is in
the `task/` directory of this bundle:

    task/instruction.md      the prompt handed to the agent
    task/task.toml           metadata + difficulty/solution/verification explanations
    task/environment/        the Docker image + input data the agent gets
    task/solution/           the author's reference (oracle) solution
    task/tests/              the verifier that decides pass/fail

Review the task as you would on the platform, then decide **Accept / Revise / Reject**
and write actionable feedback. Base your decision on the task files themselves.

- **Category:** debugging_and_repair / runtime_bug_repair
- **Recorded pass@8 (reference model):** 0

## Author's task proposal (as approved on the platform)

Category: {{attribute:Category}}

Sub-Category: {{attribute:Sub-Category}}

**Task:** Fix two interacting silent bugs in a four-module Python data pipeline processing timestamped event records, where the provided sample input runs clean and produces a plausible report.json, and the bugs only surface on a hidden test input.

**1. Difficulty**

Both bugs are invisible during normal testing because the sample is engineered to avoid the exact conditions that trigger them. The first is a boundary condition error in the aggregation layer where a closed interval is applied where the docstring specifies a half-open one, silently misassigning edge records. The second is a contract violation between the normalization and aggregation layers where the normalization layer outputs a form the aggregation layer's stated precondition does not expect, which the sample never exercises. The two bugs compound through a derived metric chain, so fixing one without the other still fails. This is the daily reality of production ETL work where green CI on a limited sample set gives false confidence and the failure only appears in real traffic. The event records are synthetic and authored for this task, with a schema of timestamped events with user IDs, event types, numeric amounts, and categorical region fields. These failure modes reflect patterns that appear regularly in production clickstream and transaction pipelines.

**2. Approach (key insight)**

Running the pipeline is not a correctness check here because it passes the sample perfectly. The only reliable strategy is to treat each module's docstring as a formal specification, walk every adjacent interface to find contract violations, construct minimal synthetic inputs targeting window boundary records and the diverging record category, and trace the full derived metric dependency chain to understand propagation. An engineer who jumps straight to running the code against the sample will finish with a green result on a wrong answer. The task rewards specification reading over execution. A senior data engineer who understands module contract tracing should expect 3 to 4 focused hours to locate both bugs with confidence and verify the fix holds across edge cases.

**3. Verification**

The repaired pipeline runs against a hidden input not available to the agent. The report.json is compared field by field with exact matching on integers and a 1e-6 absolute epsilon on floats. The bugs shift affected metrics by at least 0.05 in absolute terms, which is far above the epsilon and makes partial fixes clearly distinguishable from correct ones. Hardcoding is not viable because the hidden input differs from the sample. A solution that fixes only one bug fails because the derived metric chain propagates the remaining error into the final output.

**4. Category and sub-category justification**

Category: Debugging and Repair

Sub-Category: Runtime Bug Repair

The pipeline executes without error on the provided input and produces wrong output only on inputs that reveal a runtime behavioral divergence the sample never demonstrates. The repair requires reading module contracts, tracing runtime data flow across interfaces, and building targeted inputs to expose silent semantic errors. That is runtime bug repair: code that runs cleanly and fails silently on untested inputs.

---

## Agent-run / eval analysis (reference model)

**Recorded result:** pass@8 = 0/8, all eight classified as genuine (non-timeout) failures.

**What the runs did and where they diverged.** The pipeline already runs clean on the
provided sample, so runs that "verified by running it" saw green and stopped. There are
two independent defects, and they corrupt **disjoint** output fields:

- **Ingestion dedup key.** `_clean_records` deduplicates on `(user_id, timestamp)` only,
  so a valid record is silently dropped whenever two distinct events share a user and
  timestamp — a collision the sample never contains. This corrupts the **count** fields
  (`total_events`, `events_per_region`, `hourly_counts`). Fix: add `event_type` to the key.
- **Normalizer amount contract.** `_coerce_amount` multiplies `purchase` amounts by
  `_LEDGER_FACTOR`, but the spec requires raw amounts; the sample has no purchase records.
  This corrupts the **amount** fields (`total_amount`, `amount_per_region`). Fix: remove
  the branch.

Because the two defects touch different fields, runs that found and fixed one still failed
on the other — the recurring divergence in the failing runs was a single-bug fix that left
the complementary field set wrong. The verifier re-runs the repaired pipeline on a hidden
input (records at exact hour boundaries + purchase records) and compares field-by-field
(exact on integers, 1e-6 on floats); the bug-induced deltas exceed 0.05.

**Signal for review.** No failure traces to anything the instruction leaves unspecified —
both required behaviors are stated (`total_events` = count of all processed records,
`total_amount` = sum of raw amounts) and the oracle reproduces the reference. The one thing
that does **not** line up is the approved proposal: it describes the two bugs as a
half-open/closed interval error in aggregation and a normalization↔aggregation contract
violation, whereas the delivered bugs are the dedup-key narrowing and the purchase-amount
ledger factor. The failure *shape* (silent bugs invisible on the sample, both required,
disjoint fields) matches the proposal and category; the specific bugs do not.
