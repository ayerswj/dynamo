# Reviewer 1 Instructions — Accept / Revise / Reject

Distilled from the Dynamo Reviewer Guidelines and calibrated against seven reviewed
submissions (two worked examples + five graded tasks). Use this as the working
playbook for future Review 1 passes.

Every task is reviewed twice before it moves to Pending Pass@ — Review 1 makes the
call, Review 2 is a second pass over that call. Reviews are entirely reading and
judgment: the automated layers already built the image, ran the oracle, and ran
pass@. You are the layer that catches what a machine can't reliably judge —
coherence across files, genuine difficulty, realism, ambiguity, verifier
robustness, and whether the task is solvable as packaged. You do not build, run,
or execute anything. Judge the task as the domain expert who would be paid to do
this work; the task being hard *for you* is fine — you're judging its design, not
your own ability to solve it.

Reviewer alignment with R2 drives the promotion ladder (Onboarding → Unthrottled
→ R2), so the verdict *and* the feedback both count.

---

## Agent delivery rule (mandatory)

When an AI agent assists with Review 1, **the review is a chat deliverable —
never a git or PR write.**

**Do not:**
- `git commit`, `git push`, `git amend`, or otherwise mutate any branch
  (submission branch, `main`, local clones under `reviewer/actual/`, etc.)
- Write review artifacts into the task repo (`R1_REVIEW.md`, notes files,
  patches, or any other commit-bound file)
- Open, update, or merge PRs; leave PR review comments / inline bubbles; or
  push feedback onto the fellow's branch unless the human **explicitly** asks
  for that separate action after the chat review is done

**Do:**
- Read the task at the recorded commit (clone/checkout is fine; leave the
  working tree clean of review commits)
- Output the full review **in the chat**, ready to copy into HAI, in **exact
  submission order** (form questions 1 → 6, then submit guidance):

  1. Issue checkboxes (§0.1)
  2. R1 Reviewed PR Commit Hash (§0.2) — full 40-char SHA
  3. Comments (§0.3) — or `N/A` when allowed
  4. Standard Quality Score 1–5 (§0.4)
  5. Review 1 Task Verdict (§0.5)
  6. Review 1 Fellow Verdict (§0.6)
  7. Submit note — Approve vs gray send-back (§0.5)

Optional: after the six form answers, a short rationale and suggested inline
bubble text may follow in chat for the human to paste into HAI/PR themselves.
Those extras still **must not** be committed.

The human pastes the chat answers into HAI and clicks Approve / send-back.
The agent does not submit on their behalf unless explicitly asked.

---

## 0. Review posture: hyper-critical by default

**Review as an adversary, not a proofreader.** Assume every submission is hiding
at least one defect and your job is to find it. Attempters iterate until the
checks go green, so the defects that survive to review are exactly the ones that
*look* fine — an unpinned convention, a tamperable input, a wrong golden value,
a rule stated as absolute that the data contradicts. A soft pass that R2 later
overturns costs alignment; a defect you found that R2 confirms builds it.

Concretely:

- **Try to break the verifier before you trust it.** Ask "how would I cheat
  this?" (overwrite an input, hardcode a value, exploit a fixture, look the
  answer up) and "what correct answer would this unfairly reject?" (a different
  sound method, a different-but-valid ordering/format).
- **Try to disprove every absolute claim in the instruction** against the actual
  data files. "Word-initial pieces carry the marker" — do they *all*? Count.
- **Recompute reference values by hand wherever cheap.** Never take the golden
  solution's correctness on faith — a wrong golden is the most damaging defect
  and the one automation flags least reliably.
- **Assume the eval analysis is spin until verified.** It's an LLM pass that can
  be fooled by the task's own (possibly wrong) difficulty explanation. Confirm
  its claims in the files before adopting them.
- **Do not round up.** "Mostly specified" is underspecified. "Probably fine" is
  a flagged uncertainty with your reasoning, not a silent pass. If you're
  debating whether something is blocking, write it down and flag it.
- **Being harsh ≠ rejecting everything.** Hyper-critique the *finding* phase;
  then apply the decision rule exactly. A clean task should still get a clean
  Accept — but only after it has survived a genuine attempt to break it.

## 0.1 The review form's first question

The first question on every review is:

> *"Please go through the whole task. This includes the proposal phase and the
> actual code blocks related to the task. What issue do you see with the tasks?"*
> — **pick any that apply:**
>
> - Instructions are overspecified
> - Instructions are underspecified
> - Verifiers too tight. Low tolerances fail the tasks unfairly
> - Verifiers too loose. Wrong answers pass through
> - Task is not realistic issue
> - Instruction contain incorrect or irrelevant info
> - This task is good. Send it forward
> - Other (add comments in next box)

How to answer it:

- **Review the whole task first** — proposal *and* repo — then map every finding
  onto the checkboxes. Select **every** box that applies, not just the worst one.
- **"This task is good. Send it forward"** is exclusive: select it only when
  zero other boxes apply and you'd ship the task as-is (Accept, 4–5).
- Checkbox mapping cheat sheet:
  - Method/tool handed over, steps walked through → **overspecified**
  - Sound expert approach would fail; arbitrary/undisclosed choice must be
    matched; hidden knowledge the agent was never given → **underspecified**
  - Correct answer from a different sound method rejected; exact serialization
    demanded that the spec never required; wrong golden rejecting valid answers
    → **too tight**
  - Wrong-but-close answers pass; cheat path / bypass / tamperable input the
    verifier trusts (Task 5's writable pcap) → **too loose**
  - Gimmick, toy puzzle, outputs no practitioner would want → **not realistic**
  - Wrong paths, contradictions, misleading statements, claims the repo
    contradicts (Task 2's absolute marker rule), undisclosed red herrings →
    **incorrect or irrelevant info**
  - Too easy, not novel, hardcoded solution, tests not matching the instruction,
    metadata/proposal drift, kitchen-sink difficulty, nondeterminism, answer
    leakage → **Other** + explain in the comment box (§0.3)
- One defect can legitimately tick two boxes (e.g. an undisclosed convention the
  verifier enforces is *underspecified* + *too tight*). Tick both and explain
  once.

## 0.2 The review form's second question

The second question on every review is:

> **"Please specify the exact commit hash (latest) that you will review."**

How to answer it:

- **Copy the hash before you start reading the task files** — open the PR on
  GitHub, go to the latest commit on the branch you're reviewing, and copy the
  full SHA (40 characters). Paste it into the HAI field **R1 Reviewed PR Commit
  Hash** *before* you begin your file-by-file review.
- **Review that exact commit.** Your verdict, score, and feedback must describe
  the task *as it exists at that hash*. If the fellow pushes new commits while
  you're reviewing, do not silently switch — either finish reviewing the hash
  you recorded, or stop, copy the new latest hash, and re-review from scratch.
- **Why it matters:** R2 reads your recorded hash and evaluates your review
  against that commit. It may not be the PR's latest commit by the time R2
  looks — that's expected. A wrong, truncated, or missing hash means your review
  can't be fairly checked and hurts your alignment score.
- **Do not guess or use a placeholder.** No `HEAD`, no branch name, no partial
  hash unless the form explicitly accepts it — use the full commit SHA from
  the PR.

**Workflow order:** record commit hash → read proposal + repo at that hash →
answer the issue checkboxes (§0.1) → write comments (§0.3) → set quality score
(§0.4) → **task verdict (§0.5 / §1)** → **fellow verdict (§0.6)** → deliver in
**chat in that order** (agent) / paste into HAI (§7). Never commit the review
to a branch.

## 0.3 The review form's third question

The third question on every review is:

> **"Please add comments if there are any from your review, else write N/A."**

How to answer it:

- **This is not optional fluff — it is your primary written feedback channel.**
  Everything you flagged in §0.1 should appear here (or in inline file bubbles —
  see §7). For **Revise** and **Reject**, this box must be actionable: file,
  defect, fix, and why the verdict holds. For **Accept**, either substantive
  non-blocking notes or a brief confirmation that the task is clean.
- **Write `N/A` only on a true Accept (4–5)** with zero issues flagged and
  nothing worth logging for the fellow or R2. If you ticked *any* checkbox other
  than "This task is good. Send it forward," do **not** write N/A — explain every
  flagged issue here.
- **If you selected "Other"** in §0.1, this box is where you spell out what
  "Other" means (too easy, metadata drift, hardcoded solution, proposal mismatch,
  nondeterminism, etc.).
- **Match the comment to the verdict:**
  - **Accept** — "No blocking issues. \<optional non-blocking notes\>."
  - **Revise** — blocking issue(s) with exact file/criterion/line, concrete fix,
    and why difficulty survives the fix.
  - **Reject** — root cause, evidence (what the runs did / what the verifier
    enforces), and why fixing it trivializes the task or requires a rebuild.
- **Use the §6 template** for Revise/Reject comments. Vague one-liners ("please
  fix verifier") fail grading the same way a wrong verdict does.
- **Humanify the prose.** Comments (form box *and* inline bubbles) should read
  like a careful human reviewer wrote them — natural voice, plain wording, short
  sentences. Avoid stiff LLM tells: stacked em-dashes, "It's worth noting…",
  "This ensures that…", bullet-farm padding, or template-speak that no reviewer
  would say out loud. Keep the §6 structure (file / defect / fix / why), but
  phrase it the way you'd tell a colleague what broke and what to change.
- **Duplicate key points in inline file bubbles** (§7) so the fellow sees them in
  the PR sidebar — but this comment box must still stand alone; don't assume they
  will read only the bubbles.

## 0.4 The review form's fourth question

The fourth question on every review is:

> **"Rate the quality of this task when you received it on a scale of 1–5."**
>
> - **5** — Perfect, no fixes needed
> - **4** — Good but could be better but still sendable to client
> - **3** — Not quite there, but can become sendable with fixes
> - **2** — Bad. Task needs to be rewritten from scratch (reject)
> - **1** — Clear spam or highly misaligned task

How to answer it:

- **Score quality on arrival** — before any fixes you suggested in §0.3. The
  score records how good the task was when it landed on your desk; the verdict
  (next question) records where it routes. They are related but **not locked
  together** — a fixable-but-poor task is a normal **Revise at 2**.
- **Map the form labels to your read:**

| Score | Form says | Typical verdict | When to pick it |
|-------|-----------|-----------------|-----------------|
| **5** | Perfect | ✅ Accept | Zero issues; you'd ship as-is. |
| **4** | Good, sendable | ✅ Accept | Minor non-blocking issues only (typos, one trivial untested requirement of many, audit burden). Still deliverable. |
| **3** | Not quite there, fixable | 🔄 Revise **or** ✅ Accept | **Revise:** blocking-but-fixable issue, difficulty survives the fix (Task 2). **Accept:** *only* when the sole issue is category/platform mismatch — task is deliverable, 3 logs the metadata drift. |
| **2** | Bad / rewrite | 🔄 Revise **or** ❌ Reject | **Revise:** major quality problem but salvageable once fixed (Task 5's tamperable pcap). **Reject:** fixing would flip difficulty or needs a rebuild (Task 3). The form says "reject" for 2 — use **Reject** only when the 2 is unsalvageable; a fixable 2 still gets **Revise**. |
| **1** | Spam / misaligned | ❌ Reject | Ignored prior required feedback, egregious LLM output, or task is wholly misaligned with the project. |

- **Don't agonize over 4 vs 5** — both are Accept territory. Pick 5 when you'd
  change nothing; pick 4 when you'd ship but logged non-blocking notes in §0.3.
- **The score must match your checkboxes and comments.** If you ticked anything
  other than "This task is good. Send it forward," you are not scoring 5. If you
  wrote substantive Revise/Reject feedback in §0.3, you are not scoring 4 or 5.
- **Calibrate against §8** — our casebook scores: Tasks 1 & 4 → 4–5 Accept;
  Task 2 & 5 → 3 Revise; Task 3 & FRTB → 2 Reject.

## 0.5 The review form's fifth question — task verdict & submit

The fifth question on every review is:

> **"Provide your task verdict. This verdict decides the correct routing for the
> task. Note that to submit the task in HAI, you will click 'Approve' to submit
> the task, but it does not mean the task is accepted."**

How to answer it:

- **Pick exactly one routing verdict** — the call that collapses everything you
  found in §§0.1–0.4 and §1:
  - **✅ Accept** — no blocking issues; task is deliverable as-is (or with only
    non-blocking notes). Score typically 4–5 (or 3 if category-only mismatch).
  - **🔄 Revise** — real, fixable issue(s); difficulty survives the fix. Score
    typically 3 (minor blocking) or 2 (major but salvageable). §0.3 must name
    file, defect, and fix.
  - **❌ Reject** — illegitimate difficulty that trivializes when fixed, rebuild
    required, or attempter ignored prior required feedback. Score typically 2
    (unsalvageable) or 1 (spam / bad faith).

- **The verdict must agree with your checkboxes, score, and comments.** If you
  ticked underspecified + wrote Revise feedback in §0.3 + scored 3, the verdict
  is **Revise** — not Accept because you "mostly liked it."

### Submitting in HAI — "Approve" is NOT "Accept"

This is the most common mechanical mistake:

| What you click | What it actually does |
|----------------|----------------------|
| **Approve** (submit button) | **Submits your review** to the platform. Required to finish the form. **Does not mean you accepted the task.** |
| **Accept** (task verdict field) | Records that the *task* should move forward. Only valid with **zero issue checkboxes** flagged. |
| **Gray send-back** (when available) | Routes a **Revise** or **Reject** back to the fellow. Use this instead of treating Approve as send-back. |

**Rules:**
- **Accept verdict** → flag zero issues → click **Approve** to submit. The task
  routes forward to R2.
- **Revise or Reject verdict** → flag every issue → leave §0.3 feedback → **do
  not** treat Approve as "I'm approving the task." Wait for the **gray send-back**
  option and use it so the task returns to the fellow. Clicking Approve on a
  Revise/Reject has mistakenly advanced tasks that were meant to go back.
- HAI may only treat an **Accept** verdict as valid when **zero issues** are
  flagged — align your checkboxes before you submit.

## 0.6 The review form's sixth question (final) — fellow verdict

The sixth and final rating on every review is **Review 1 Fellow Verdict**. This
rates the **fellow (attempter)**, not the task — separate from §0.5.

> Pick one:
>
> - **Excellent** — this fellow is already of exceptional value
> - **Trainable** — this fellow can be trained to successfully contribute to the
>   project
> - **Misaligned** — this fellow is misaligned with the project guidelines or
>   is not qualified

How to answer it:

- **Do not mirror the task verdict mechanically.** A **Reject** task can still
  be from a **Trainable** fellow (Task 3: good idea, fatal unpinned ordering).
  An **Accept** task can still be **Trainable** if quality was merely adequate.
  **Excellent** is reserved for fellows whose submission needed little or no
  coaching to be deliverable.
- **Typical mappings (calibrate, don't autopilot):**

| Fellow verdict | When to pick it |
|----------------|-----------------|
| **⭐ Excellent** | Task is Accept 4–5 with strong design (Tasks 1, 4, 5's difficulty craft). Fellow shows domain judgment, fair verifier design, and clean execution. Minor notes only. |
| **🎓 Trainable** | **Most common.** Task is Revise 2–3 with clear, fixable mistakes (Task 2's misleading sentence; Task 5's tamperable pcap). Fellow understood the bar but missed a review-critical detail — feedback in §0.3 should get them there. Also appropriate for Accept 4 where the task shipped but showed gaps you'd coach on. |
| **🛑 Misaligned** | Ignored or disputed prior required reviewer feedback; spam / wholly off-brief task; proposal and PR are unrelated with no plausible path; repeated patterns suggesting they don't read the guidelines (not a single honest mistake). **Not** for a first-time Revise on an otherwise serious attempt. |

- **Align with §0.5 task verdict + §0.4 score:**
  - Accept 5 + clean design → often **Excellent**
  - Revise 3 / fixable Revise 2 → usually **Trainable**
  - Reject 1 (ignored feedback, spam) → **Misaligned**
  - Reject 2 on illegitimate difficulty → usually **Trainable** (fixable craft
    lesson) unless the fellow manufactured difficulty (commit-history skim) →
    consider **Misaligned**

**After fellow verdict:** add inline file bubbles (§7) if not already done, then
submit per §0.5 (Approve vs send-back). Agent: include suggested bubble text in
chat after the six form answers; do not post or commit them unless asked.

**Full form workflow (questions 1–6):** §0.1 checkboxes → §0.2 commit hash →
§0.3 comments → §0.4 quality score → §0.5 task verdict → **§0.6 fellow
verdict** → submit in HAI (human) / emit that same order in chat (agent; no
branch commits).

---

## 1. The decision rule

One verdict per submission. The verdict drives routing.

| Verdict | When | Score |
|---------|------|-------|
| **Accept** | No blocking issues. A proposal/category mismatch **alone** is never blocking. Non-exploitable, theoretical notes don't require a send-back. | 5 (no issues) · 4 (minor, non-blocking) · 3 (only if a category mismatch is the sole issue — logs it) |
| **Revise** | A real, fixable issue that does **not** collapse the difficulty once fixed. Always send back with flagged issue(s) + actionable feedback. | 3 (minor blocking) · 2 (major but fixable) |
| **Reject** | The difficulty is illegitimate **and fixing it would trivialize the task**, or the task needs a rebuild from scratch, or the attempter ignored prior required fixes. | 2 (rebuild / difficulty flip) · 1 (bad faith: ignored feedback, spam) |

Score and verdict are set independently: the score records quality **on arrival**
(before any suggested fixes), the verdict records where the task goes. A
fixable-but-poor task is a normal "Revise at 2." Only a 1 is inherently
unsalvageable — it's reserved for bad faith, not merely poor work. Don't nitpick
4 vs 5.

### Score ↔ verdict quick reference

| Case | Verdict | Score |
|------|---------|-------|
| No issues | ✅ Accept | 5 |
| Minor issues that don't block delivery or flip difficulty | ✅ Accept | 4 |
| No issues, but the task belongs to a different category | ✅ Accept | 3 |
| Minor issues that block delivery but don't flip difficulty | 🔄 Revise | 3 |
| Major issues that block delivery but don't flip difficulty | 🔄 Revise | 2 |
| Any issue that would flip the difficulty or require a fresh start | ❌ Reject | 2 |
| Ignored valid feedback from previous reviewers | ❌ Reject | 1 |
| Egregious LLM output / spam | ❌ Reject | 1 |

### The hardest call — Reject vs Revise

When the failure comes from something missing or wrong in the task
(underspecification, incorrect info, misleading statement), ask one question:

> **If I fix it, is the task still genuinely hard?**

- **Yes → Revise.** Tell the attempter exactly what to change.
- **No (agents would then pass) → Reject.** The difficulty was never legitimate.

The eval analysis usually answers this: if the failing runs got *everything else
right* and failed only on the defect, disclosing the fix flips them to passing →
Reject. If the defect is one of several independent hard parts → Revise.

### Definite-reject triggers (verify the gate still holds)

- Undisclosed requirement enforced by the verifier, where disclosure trivializes.
- Correct results failing on an **unpinned ordering / naming / formatting**
  convention, where pinning it trivializes.
- Undisclosed **incorrect info** in instruction or inputs steering agents wrong
  (they had no reason to distrust it), where fixing trivializes.
- **All** failures caused by an over-strict verifier rejecting valid answers.
- Ambiguous term whose clarification yields a perfect answer.
- Undisclosed red herrings deliberately leading to a wrong answer.
  (A red herring the spec **explicitly tells you to ignore** is legitimate
  difficulty, not a defect — see Task 4.)
- **Manufactured difficulty** — e.g. commit history shows a clarifying
  instruction was *removed* so passing trials would start failing.
- Task needs a rebuild from scratch.
- Attempter ignored or disputed prior reviewer feedback without addressing it (score 1).

### Common non-rejects (traps in the other direction)

- **Wrong golden/reference solution** → usually **Revise** (fix the oracle; the
  task can stay hard). Only Reject if re-deriving the reference means a rebuild
  (worked example 2, FRTB).
- **Proposal or category mismatch alone** → **Accept** (score 3 if it's a
  category mismatch; plain proposal-narrative drift doesn't even force the 3).
- **Small verifier coverage gap**, task stays hard after adding the test → Revise
  (or Accept at 4 if one trivially-minor requirement of many).
- **Typos / grammar** → Accept at 4.
- **pass@N = 0/N with valid failures** → the *best* outcome, not a problem.

---

## 2. What the machine already did — and how far to trust it

**Ignore entirely (handled internally, not your scope):**
- Duplicate check against Terminal-Bench.
- Task validation (image builds, oracle passes, no-op fails) — assume it works;
  don't re-verify mechanically.
- The proposal gate (automated LLM rubric).
- **Pass@2** — an upstream *cost gate* only. Disregard it even when it failed; a
  task that missed pass@2 but sits in the 0–2/5 pass@5 band is fine and must not
  be sent back on that basis.

**Read, but verify (fallible LLM passes over the same things you judge):**
- Static checks on the PR (coherence, difficulty, realism, novelty, solvability,
  ambiguity, verifiability, cheat-resistance, mechanical hygiene).
- LLM rubric eval (often surfaces merged with static checks as one panel).

Always read their notes for leads, but treat green as a hint, not a verdict —
your own read of the files overrides theirs in both directions. What is **not**
pre-filtered for you: whether the pass@ failures are actually *valid* failures.
That call is yours (§5).

---

## 3. Before you judge — prep checklist

1. Read the approved proposal and the fellow's task notes. Open the full repo at
   the commit you will record (§0.2): `instruction.md`, `task.toml` (difficulty /
   solution / verification explanations), `environment/`, `solution/`, `tests/`,
   Dockerfile.
2. **Record the exact latest commit hash** in HAI *before* you judge (§0.2) —
   R2 evaluates your review against this commit.
3. Skim the PR's **commit history** for manufactured difficulty (e.g. a
   clarifying instruction removed so passing trials would start failing).
4. Check for **previous reviewer feedback**; if the task was reviewed before,
   first confirm the fellow implemented the required changes (ignoring them is a
   Reject at 1).
5. Open the **pass@ analysis** (PR comment) and note the recorded score.
6. Read the **static-check notes** for anything they flag.

---

## 4. Review workflow per bundle

Work these steps in order; each maps to a judgment area.

1. **`instruction.md`** — exactly what the agent was told. Note anything the grade
   could depend on that is *not stated* (ordering, formats, conventions,
   dedup semantics, marker rules…). Watch for absolute claims ("always", "carry",
   "must") — check each against the data.
2. **`tests/`** — the verifier decides pass/fail. Answer explicitly:
   - Does it **recompute** the reference from inputs, or **hardcode** expected values?
   - Does it read an input the **agent can overwrite**? Is there a SHA pin or a
     read-only copy? (Check the Dockerfile for `chmod a-w` and what gets COPYed.)
   - What is compared — exact match, list order, tolerance? Is every compared
     behavior actually stated in the instruction?
   - Is ground truth leaked into the agent image? (`tests/` and `solution/` must
     never be COPYed into `environment/Dockerfile`; Harbor overlays `tests/` at
     `/tests` only at verify time.)
3. **`solution/`** — the oracle. Confirm it solves the *stated* problem (not a
   narrower one) through real work — not echoing or hardcoding a precomputed
   result. Recompute a few reference values by hand when feasible.
4. **Eval analysis + pass@** — the fastest route to the real failure cause. Where
   did the runs diverge? Did failing runs get everything right except one thing?
5. **Classify the failure cause.** Legitimate = fully specified, fair recomputed
   verifier, no undisclosed rule. Illegitimate = any definite-reject trigger.
6. **Apply the gate**, then score to match, then write feedback.

### The judgment areas (what to test in each)

**The task as a whole**
- *Everything gels:* instruction, solution, tests, environment all serve the same
  task; environment provides what the solution needs; solve.sh produces exactly
  the artifacts the tests read; tests check what the instruction asks.
- *Genuinely solvable:* a real solution path exists, and the oracle solves the
  real task rather than sidestepping it.

**Difficulty & realism**
- *Genuinely hard for an expert* — real reasoning / design / methodological
  judgment, not tedium, volume, or obscure recall.
- *Not a kitchen-sink task* — difficulty from dozens of piled-on interacting
  rules until the model slips on one is artificial and near-impossible to audit,
  even though the failures are technically "valid."
- *Realistic* — a practitioner would be paid to produce these outputs.
- *Novel* — not a textbook/published problem a model reproduces from memory.

**The instruction**
- *Not over-directed* — doesn't hand over the method, mandate a tool, or walk
  through steps. Grade what is produced, not how.
- *Unambiguous (sound-alternative test):* can you name a specific, coherent
  expert approach that would FAIL verification? If yes → underspecified.
- *No hidden knowledge* — the golden solution uses no constant, schema,
  threshold, or fact the agent was never given.
- *No incorrect/irrelevant info, no answer leakage* (check every agent-readable
  file: docstrings, comments, READMEs), *no misleading content* pointing away
  from the golden answer.
- **Omission is not automatically ambiguity.** An omitted detail is fine when a
  domain expert could deduce it from the instruction, the inputs, or standard
  domain knowledge. It becomes underspecification only when the missing detail
  is an arbitrary/non-standard choice the agent must match and cannot deduce.

**The verifier**
- Tolerances neither too tight (a band only the reference implementation can
  hit) nor too loose (a plausible wrong method lands inside).
- No domain-specific cheat path (analytical shortcut, online lookup, fixture
  exploit, hardcodable value, tamperable input).
- *Tests match the instruction 1:1* — every assertion traces to a stated (or
  clearly implied) requirement, and every stated requirement is tested. One
  trivially-minor untested requirement of many → non-blocking, score 4;
  material gaps → Revise.
- No injection or malicious content in env files, comments, fixtures.
- Deterministic: fixed seeds/inputs, stable ordering, no wall-clock dependence.
- Requirements traceable: instruction requirement ↔ solution step ↔ assertion.

**Metadata labels (`task.toml [metadata]`)**
- `category`/`subcategory` are seeded by the Dynamo team — confirm the fellow
  didn't change them and the task still fits them. Mismatch as the *only* issue
  → Accept at 3.
- `task_objective` and `artifact_type` are the fellow's: non-empty arrays of
  lowercase snake_case labels from `.dynamo/diversity-taxonomy.toml`, chosen as
  the **best fit** (end goal / central objects), not merely valid — a debug task
  tagged `implement` is a wrong-fit failure even though the label exists.

**When in doubt, write it down.** If you suspect an issue but can't fully
confirm it (e.g. a tolerance you think is too tight but can't recompute), select
the closest checkbox and explain in the comment. A flagged uncertainty beats a
silent pass.

---

## 5. The core skill: valid vs. invalid failures

A good task is a **solvable stump**: the oracle solves it, the model fails most
runs, and a clean 0/N of valid failures is the hardest (best) case. The failures
must be the model getting the answer *wrong* — never timeouts, agent/verifier
errors, or ambiguity.

**The proof standard.** A failure is valid only if you can point to something
concrete — a sentence in the instruction or an analysis of the inputs — that
proves the agent's approach was incorrect. If an expert could defend the
approach from the instruction alone ("nothing here forbids this"), the task is
ambiguous and the failure is **invalid**, even if the trial-analysis panel calls
it valid.

**Reading the trial-analysis panel.** Per-trajectory rubric, fail reasons,
golden-vs-agent values, approach comparison, validity call, summary — treat all
of it as an LLM first pass, not ground truth. It can be fooled by an incorrect
`task.toml` difficulty explanation (if that states a wrong "correct" answer, the
panel may score a genuinely correct trial as a valid failure). Pull full
trajectories via View Logs & Artifacts only when the panel isn't enough.

**Fast diagnostic:** failing tests about *file existence or output formatting*
are a red flag, not real difficulty — usually an undisclosed naming/format
convention, i.e. ambiguity (invalid failure).

**Agent consensus vs. golden:** if most failing trials converge on the same
value that differs from golden, don't default to "the agents are wrong." Check
whether the golden solution is wrong, an undisclosed rule is unfair, or the
agents found a legitimate approach the golden disregards.

**Always send back regardless of how good the rest looks:**
- 0/N from invalid failures (timeout, ambiguity, brittle verifier, infra) →
  broken, not hard; fix the cause.
- Score above the difficulty bar (too easy) → raise the difficulty of getting
  the answer *right* — never lower the timeout or add busywork.
- Timeout must be justified, within the hard cap, and long enough to finish.

---

## 6. Feedback rules

Feedback is graded as heavily as the verdict. A Revise/Reject must let the
attempter fix it **in one pass**:

- **Point at the exact file / criterion / line.**
- **Name the defect** precisely.
- **State the fix** concretely — including what *not* to change (don't let the
  fix leak difficulty, e.g. "reword the rule, but don't enumerate the bare vocab
  entries").
- Explain **why the fix preserves (or can't preserve) difficulty** — that is the
  Revise/Reject justification.
- For an **Accept**, still note non-blocking items (metadata drift, dead code,
  audit burden) so the record is complete.
- **Always provide feedback, including on a Reject.** A rejected task is removed
  from the pipeline and unpaid — give solid reasoning; even an unsalvageable
  task is a chance to prevent the mistake next time.
- **Sound human.** Same bar as §0.3: natural phrasing over polished AI voice.
  Specific and blunt beats verbose and generic. Write as if the fellow will read
  it on Slack, not as a generated report.

Anti-patterns that fail: "has issues, please fix" (vague), "too hard for the
model" (wrong root cause), "Reject: not deliverable" (bare verdict), comments
that read like LLM boilerplate (stiff hedges, padded transitions, unnatural
parallelism).

**Template (Revise/Reject):**

> **\<Verdict\> — \<one-line reason\>.**
> **Issue:** `path/file.py` line N — \<defect\>, with evidence (specific records,
> values, or runs it broke).
> **Fix:** \<exact change\>; \<what to leave untouched\>.
> **Why this verdict:** fixing it \<leaves the task hard because X remains /
> collapses the difficulty because the runs already solved everything else\>.
> **Non-blocking notes:** \<metadata, style, secondary mismatches\>.

---

## 7. Recording the review in HAI

Fill the Review-1 form in this order (questions 1–6 map to §§0.1–0.6).
When an agent drafts the review, emit this same block **in chat** in this order
— do not commit it to any branch (see **Agent delivery rule** above).

1. **Issue checkboxes** — §0.1 ("What issue do you see with the tasks?").
2. **R1 Reviewed PR Commit Hash** — §0.2 (exact latest commit you reviewed).
3. **Review comments** — §0.3 ("Please add comments… else write N/A").
4. **Standard Quality Score (1–5)** — §0.4 ("Rate the quality… when you received it").
5. **Review 1 Task Verdict** — §0.5 ("Provide your task verdict…") / routing rule §1.
6. **Review 1 Fellow Verdict** — §0.6 (Excellent / Trainable / Misaligned).
7. **Submit** — click **Approve** to submit your review (§0.5: not the same as
   accepting the task). Add inline file bubbles; duplicate §0.3 substance.
   (Agent: put Approve vs send-back guidance in chat; human clicks in HAI.)

**Chat output shape (agent):** one labeled block per form question, in order 1–6,
then a one-line submit instruction. Copy-paste ready — no repo file, no PR
commit. Suggested inline bubbles (if any) come *after* the six answers, still
in chat only.

**Critical mechanics (see §0.5 for the Approve vs Accept table):**
- **Approve = submit your review**, not "the task is accepted." Match your click
  to your verdict: Accept → Approve forward; Revise/Reject → gray send-back.
- **Do NOT click Approve on a Revise or Reject** expecting it to send the task
  back — use the gray send-back option. Approve on Revise/Reject has advanced
  tasks that were meant to return to the fellow.
- An **Accept** verdict is only valid with **zero issues flagged**.
- Select **every** applicable issue checkbox (overspecified / underspecified /
  verifier too tight / too loose / not realistic / incorrect info / metadata /
  Other). Don't assign minor/major categories separately — flag everything as
  general feedback.
- Leave feedback in **both places**: the taxonomy comment field *and* inline
  text-bubble comments on the file. Practical pattern: one paragraph listing all
  issues, then each issue as its own bubble. (Agent drafts both in chat; human
  pastes.)
- Use R1 Other comments for notes that aren't feedback to the fellow.
- When the war room (Zoom office hour) is active, keep it open and ask instead
  of guessing.

---

## 8. Calibration casebook (what we actually decided and why)

| Case | Verdict · Score | Deciding fact |
|------|-----------------|---------------|
| **Worked 1 — HTTP cache repair** | Accept · 5 | Single-point difficulty is fine **when specified**; deterministic exact-match verifier, everything in the written contract. |
| **Worked 2 — FRTB capital charge** | Reject · 2 | Verifier asserts **hardcoded wrong numbers** from a wrong reference; correct answers fail; fixing means re-deriving the methodology (rebuild). |
| **Task 1 — pipeline silent bugs** | Accept · 4–5 | Both bugs trace to stated requirements; verifier recomputes on hidden input; oracle verified by hand. Proposal describes *different bugs* than shipped — but category and failure shape match, so it's non-blocking metadata drift. |
| **Task 2 — tokenizer recovery** | Revise · 3 | Instruction states an **absolute marker rule contradicted by the vocab** (17 bare word-initial entries); reimplementing runs followed it verbatim and failed. Fixing that one sentence leaves NFC, greedy segmentation, special tokens, and the empty-string boundary intact → stays hard → Revise, not Reject. |
| **Task 3 — manifest migration** | Reject · 2 | Verifier enforces `dependencies` **source order** via exact equality; instruction never pins it (and sorts everything else, misleading toward sorted). Failing runs had every value correct. Disclosing the order flips them to passing → difficulty collapses → Reject. Proposal mismatch was secondary. |
| **Task 4 — stack-VM port** | Accept · 4–5 | Eleven-file split spec, all load-bearing rules documented; the obsolete note is **explicitly flagged to ignore** in `precedence.txt`, so it's legitimate reconciliation work, not a red herring. Verifier recomputes; oracle 1.0 / no-op 0 / 0-of-8 valid. |
| **Task 5 — TCP forensics** | Revise · 3 | Superb difficulty design, but the verifier **recomputes ground truth from the agent-writable `capture.pcap`** with no SHA pin or read-only copy — a full cheat path. Fix (pin the hash or verify from `/tests` copy) leaves the difficulty untouched → Revise. |

### Patterns worth remembering

- **Tasks 3 vs 4 are the contrast to internalize.** Both are exact-match,
  multi-rule migrations at 0–2/8. Task 4 pins every graded behavior somewhere in
  the corpus → Accept. Task 3 leaves one graded behavior (array order) unpinned
  and that's where all the failures live → Reject. The question is never "is
  exact match strict?" but "is every compared behavior stated?"
- **Task 2 vs Task 3 is the Revise/Reject gate in action.** Both have a
  spec defect. Task 2's fix removes one of five traps → hard remains → Revise.
  Task 3's fix removes the *only* thing stumping the model → Reject.
- **Check the instruction's own conventions for misdirection.** Task 3's
  instruction sorted every list it mentioned, nudging agents to sort the one
  list the reference didn't sort. Task 2's stated rule mirrored the buggy
  encoder. A defect that *actively points away* from the reference is stronger
  evidence than mere omission.
- **Always open the Dockerfile.** It answers two review questions at once: is
  ground truth leaked in, and is the "do not modify" input actually protected
  (`chmod a-w` in Task 2's `/opt/tok` vs nothing in Task 5's `/app/data`).
- **Verify the reference/oracle by hand when cheap** (Task 1's hidden-input
  JSON, Task 4's `mul-sub = 21` under `mode_b`). A wrong golden solution is the
  FRTB failure mode and the eval analysis won't always flag it.
- **"Verifier recomputes from inputs" is necessary but not sufficient** — Task 5
  recomputed and was still broken, because it recomputed from a tamperable file.
  Recompute **from what, and can the agent write to it?**

### Known rejection archetypes (from platform audits)

The first four share one root cause — the verifier enforces a requirement the
instruction never states:

1. **Undisclosed string literal** (sqlite-job-queue): verifier demands an exact
   literal (`details = {"reason":"lease_expired"}`) that appears nowhere in the
   instruction or docstring. Fix: disclose the exact payload per event, or assert
   only on documented fields.
2. **Naming convention not specified** (billing-ledger-repair): `finding_id` is
   required output but its format is never defined; verifier hardcodes one
   sequential scheme (F001…) and rejects defensible alternatives. Fix: specify
   the scheme, or match on semantic keys instead of literal IDs.
3. **Aggregation semantics not specified** (retrieval-audit): a hidden priority
   cascade attributes each invalid candidate to exactly one reason; the
   instruction lists reasons but never states single-assignment or the tie-break
   order. Fix: state the rule explicitly, or accept multi-reason counting.
4. **Underspecified duplicate handling** (event-log-compaction): the hidden
   reference applies every line with no dedup; the instruction never describes
   redelivery/duplicates, so the textbook dedup guard fails. Fix: make the
   duplicate rule explicit either way.
5. **Over-strict or broken verifier** — demands exact serialization the
   instruction never required (byte-exact text, key order, float formatting,
   trailing newline), or grades against a wrong golden. *The single most common
   defect in audits.* Fix: compare parsed values, normalize formatting, justify
   every tolerance, re-verify the golden.
6. **Metadata & proposal/PR mismatch** — sound task sent back on integrity:
   PR doesn't match the approved proposal, `task.toml` edited (e.g.
   `model_tested`), wrong category, stale PR title. Growing share of flags
   (7% → 13%).

---

## 9. Quick answer key

- Real fixable problem, difficulty survives → **Revise** with flagged issue + actionable feedback.
- Excellent, sendable, no fixes → **Accept, 4–5**.
- Unstated rule enforced by verifier → **Reject only if stating it trivializes; otherwise Revise.**
- Feedback must point at the file/criterion, name the defect, state the fix — so the next revision passes in one pass.
- Category mismatch as the only issue → **Accept at 3** (the 3 logs the mismatch).
- Non-exploitable theoretical verifier note → **Accept**; don't send back.
- pass@ above the difficulty bar (too easy) → send back to raise real difficulty, never to shrink timeouts or add busywork.
- 0/N from timeouts / infra / verifier errors → broken, not hard; send back to fix the cause.
- Pass@2 failed but pass@5 in band → fine; **never send back on pass@2**.
- Failing tests are about file existence / formatting → suspect undisclosed convention (invalid failure), not difficulty.
- Suspect an issue you can't confirm → flag the closest checkbox + explain; never silently pass.
- First form question ("what issue do you see?") → select **every** box that applies; "This task is good. Send it forward" only with zero other boxes ticked.
- Second form question → paste the **full 40-char commit SHA** from the PR *before* you review; R2 grades your review against that hash.
- Third form question (comments) → **N/A only** on a true Accept with zero issues; otherwise use the §6 template (file, defect, fix). "Other" checkbox details go here. **Humanify** the wording — natural reviewer voice, not LLM boilerplate.
- Fourth form question (1–5 score) → quality **on arrival**; must align with checkboxes/comments. **2 ≠ always Reject** — fixable major issues are Revise at 2; unsalvageable/rebuild is Reject at 2. **3** can be Accept only for category-only mismatch.
- Fifth form question (task verdict) → **Accept / Revise / Reject** per §1; must match checkboxes, score, and §0.3 comments.
- Sixth form question (fellow verdict) → **Excellent / Trainable / Misaligned** per §0.6; rates the *person*, not the task. Most Revise submissions → **Trainable**. **Misaligned** only for ignored feedback, spam, or guideline disregard — not a single honest mistake.
- **Approve button** → submits your review in HAI; **does not mean the task is accepted.** Accept verdict + zero flags → Approve to submit forward. Revise/Reject → use gray send-back; do not Approve expecting send-back.
- **Agent delivery** → output the review **in chat** in form order (§0.1→§0.6 + submit note). **Never** commit, push, or write review files onto the submission / task branch. Human pastes into HAI.
- Default posture: try to break the verifier, disprove the instruction's claims, and recompute the golden **before** concluding a task is clean.
