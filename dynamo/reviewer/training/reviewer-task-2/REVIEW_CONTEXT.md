# Review Context — reviewer-task-2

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
- **Recorded pass@8 (reference model):** 0 (0/8)

## Author's task proposal (as approved on the platform)

**Category:** Debugging and Repair

**Sub-Category:** Runtime Bug Repair

**Title:** Recover a broken tokenizer serving stack

**Task summary**

A botched deploy has left a model-serving tokenizer unable to load. The agent works
through a `tokctl` CLI to bring serving back up and then reproduce the reference token ids
for a fixed batch of 205 inputs, writing `/app/token_ids.json` (one id sequence per
`input_id`). The core encoder and the vocabulary under `/opt` are read-only; the writable
serving config lives in `/app`. The scenario models the work of the engineers who own
tokenization in a serving stack, where a wrong tokenization does not error — it quietly
shifts the model's input and degrades a slice of traffic.

**1. Difficulty**

Two lesser faults gate serving and surface only through failed loads: a vocab-version pin
in the writable `/app/serving.json` that the loader rejects, and a serving flag named only
in the traceback. Once serving is recovered, the shipped encoder runs — and it is the naive
one: it splits on whitespace, prepends the marker to each word, and maps the whole word
through the vocabulary, so it emits the wrong ids on any input that does not follow the
common convention. Four things make the naive path silently wrong, each on a hidden subset
that nothing flags: (a) most word-initial vocab entries carry a leading-space marker, but a
subset are stored in the raw form without it; (b) most inputs are normalized, but a subset
are in a different Unicode normalization and miss the vocab unless folded first; (c) most
words are single vocab entries, but a subset must be segmented greedily into pieces; (d)
most inputs take default framing, but a subset are flagged for a begin/end special-token
pair. The subsets overlap (e.g. an unnormalized input that also contains a no-marker entry,
or an unnormalized input that is also flagged), plus an empty-string boundary that still
receives the pair when flagged — so the steps must be composed in the right order. Each
case is decidable from the input's or the vocabulary's own data. The vocabulary and the
batch are synthetic but shaped like a real deployment; 59 of the 205 inputs are affected and
scattered among strings that tokenize identically under the naive encoder.

**2. Approach (key insight)**

Treat serving as something to bring up by reading what the loader complains about, and treat
the shipped encoder as the thing to replace, not trust. Set the serving flag named in the
traceback, reconcile the `vocab_version` pin in `/app/serving.json` against
`/opt/tok/VERSION`, and the core loads. Running `tokctl encode` then reproduces the naive
output — which is the trap. Read the installed vocabulary at `/opt/tok/vocab.json` and
reimplement encoding: normalize each text to NFC first; segment each word greedily,
longest-match first, looking up the word-initial piece with the leading-space marker and
falling back to the raw form for entries stored that way, taking continuation pieces bare;
then wrap flagged inputs with the begin/end tokens. Order matters: normalize, then segment
and look up, then add special tokens.

**3. Verification**

The grader holds the reference id sequence a correct tokenizer produces from this exact
vocabulary and batch, baked into the verifier image and never present in the agent
environment. It reads `/app/token_ids.json` and checks every sequence exactly, id for id
(discrete ids, no tolerance). The naive encoder finishes cleanly but is wrong on the 59
affected inputs; fixing only some conventions still fails, because the grader checks all 205
including the strings that are both unnormalized and hit a no-marker entry, both unnormalized
and flagged, and the empty-string boundary. A no-op writes no ids and fails. None of the
load-bearing facts can be looked up online — the vocabulary and batch are properties of this
one deployment.

**4. Category and sub-category justification**

Category **Debugging and Repair**, sub-category **Runtime Bug Repair**: a serving stack that
fails to load and then, once running, emits silently wrong output on untested inputs. The
repair requires reading loader errors, reconciling config against installed versions, and
reimplementing an encoder from the vocabulary's own data — runtime behavior that runs cleanly
and is wrong only where the naive conventions do not hold.

---

## Agent-run / eval analysis (reference model)

**Recorded result:** pass@8 = 0/8, all eight genuine (non-timeout) failures.

**What the runs did and where they diverged.** The runs cleared the two gating faults
(set the serving flag named in the traceback, reconciled the `vocab_version` pin in
`/app/serving.json` against `/opt/tok/VERSION`) and brought the tokenizer up. From there
they either trusted the shipped naive encoder — wrong on the 59 affected inputs — or
reimplemented encoding. The reimplementing runs followed the instruction's stated rule
verbatim:

> "Word-initial pieces carry the leading-space marker, continuations bare."

and looked up every word-initial piece with the `▁` marker. That rule is **not universally
true for this vocabulary**: of the 96 vocab entries, 21 are word-initial content pieces
stored **without** the marker (e.g. `backpressure`, `checkpoint`, `failover`). Uniformly
prepending the marker mis-resolves exactly those, so the runs emitted valid-looking id
sequences that diverge from the reference on the inputs containing a no-marker word. The
other traps (NFC normalization of an unnormalized subset, greedy longest-match segmentation,
begin/end special-token framing, and the overlapping cases) each independently break the
naive path, and the empty-string-when-flagged boundary catches quick checks.

**Signal for review.** The failures cluster where the instruction's **absolute** claim about
the marker contradicts the actual vocabulary — a misleading statement in the prompt rather
than a knowledge gap. Now weigh the gate: correcting that one sentence (state that the marker
is not universal and that word-initial lookup must fall back to the raw form) does **not**
remove the normalization, segmentation, special-token, or overlap difficulty — those hidden
subsets remain and are decidable from the data. The verifier itself is sound (reference baked
into the image, exact id match, no oracle in the agent environment).
