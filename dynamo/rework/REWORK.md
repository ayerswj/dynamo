Rework pipeline
Some tasks come back. When a task is sent back for rework, you don't start over and you don't have to work out what went wrong on your own — the specific problems are already written up as a checklist inside a single GitHub Issue on your task repo, in the repo's Issues tab.

You don't write up what's wrong
Every finding from review is logged as a checklist item inside a single open GitHub Issue on your task repo (one issue per review round, not one issue per finding). Your job is to read them, fix them, and clear them — not to re-diagnose the task from scratch.

Where this fits
1
Flagged for rework
The findings are already logged as a checklist in one GitHub Issue.

2
Review issues
Read every open issue.

3
Fix the code
Address each one in the repo.

4
Validate & resubmit
Oracle passes, nop fails, push.

5
Resubmit
Checks that ran are green, then comment on Platform.

Grey is the trigger, blue is the rework pipeline itself, green is done.

Start with 1. Review issues.

Same bar as the first submission
Rework isn't a lighter review. Whichever checks run against your fix have to clear the exact same bar as a first submission — see Ship it.

1 · Review your assigned rework task and its github issues
Every problem the reviewer found is logged as a checklist item inside a single open issue on your task repo. Your job in this step is to read it properly before you change a line of code.

Find the issue
Open your task repo under handshake-project-dynamo and go to the Issues tab. There's one open issue per review round, titled like [Task Feedback] <rating> — <task-id>.

The Issues tab of a task repo in the handshake-project-dynamo organization, showing one open issue titled "[Task Feedback] Major — 0890a25-tile-ink-budget"
The Issues tab on your task repo — this is where every rework item lives.
Click into the issue to see the full breakdown: each unchecked finding under Findings to address, and the criteria you must not break under Passed criteria (keep these passing).

The opened task feedback issue, showing the overall rating and summary, a "Findings to address" checklist with unchecked items for coherent_contract, correct_reference_solution, sound_verifier and runnable_realistic_task — each with a severity, description and file:line links — and a "Passed criteria (keep these passing)" section listing protected_ground_truth and deterministic_execution
Inside the issue — every unchecked finding, plus the criteria your fix must not break.
Read the issue end to end
Read all of it before you touch any code. Each unchecked finding names a specific defect — the criterion it's filed under, a severity, a description, and links to specific file:line ranges. Findings and passed criteria are drawn from the same pool of six review criteria — coherent_contract, correct_reference_solution, sound_verifier, protected_ground_truth, deterministic_execution, runnable_realistic_task — and which one lands where varies task to task. Any of the six can be flagged; for why these fail in practice, see Why tasks get rejected. Reading them all first tells you whether they're independent fixes or symptoms of one underlying problem.

Fix what it says, not what you assume it says
Each finding is written against the actual state of your repo. If a finding is genuinely unclear or you disagree with it, say so in a comment on the issue rather than silently doing something else.

Two things to remember
Paste the whole issue on the platform, not a summary
When you record the submission on the platform, you'll see a field: "Please paste the content you see in issues. This is to check whether you are actually fixing the issue that was flagged."

Copy the full content of the GitHub issue — the findings, criteria names, and descriptions — and paste it there. This is how the platform verifies you actually addressed what was flagged, not just that you made some change. A one-line summary won't cut it.

Don't regress the passed criteria
The issue ends with a Passed criteria (keep these passing) section — tags like protected_ground_truth and deterministic_execution that already cleared review.

Your fix PR has to clear every unchecked finding without breaking any of those. Re-check them before you push.

Before you start fixing
Work through each item.

Checklist
0 of 4 complete


Read every unchecked finding on the task repo issue, top to bottom

Noted which findings share a root cause and can be fixed together

For each finding, know which file it touches (solve.sh, tests, Dockerfile, instruction.md, task.toml)

Commented on any finding you can't act on as written, instead of guessing
Once you know what has to change, move to 2. Fix the code.

2 · Fix the code
Work the issues on a branch in your fork, exactly as you did when you built the task. The conventions haven't changed — the build steps (3. Fork & set up through 7. Write instruction.md and task.toml) are still the source of truth for how each file should look.

cd <your-task-repo>/task
git checkout submission   # or: git checkout -b rework

Copy
Deciding whether to fix or flag
Fix or flag
If a flagged finding is simple, fix it — most rework is. If fixing one would mean rewriting solution/, tests/, or instruction.md from scratch, mark the rework unsuccessful, explain your reasoning against each flagged finding, and submit as-is. The goal is still a fully green resubmission. The expectation for every rework is still that the issues get fixed and the task is resubmitted fully green.— this exception is for genuine redesigns, not routine difficulty.

The two most common findings
Below are real reviewer write-ups for the two criteria that account for most rework, with the file you'd change to clear them.

Sound verifier — the tests can be passed without doing the work
Fix in tests/test_outputs.py / tests/test.sh — see Write the tests.

Hardcoded precedence never mutated — a candidate can echo the harness with the shipped timestamp precedence, timezone, collision order, and device offsets baked in; the mutation test never changes precedence or checks behavioral effects.
Only two collapse cases covered — a cold max-age=60 result and a preseeded 304, so relookup-only implementations pass without ever reusing a result.
Hidden case dirs are writable — a shortcut precreates them, swaps each generated input mid-run, emits empty artifacts, and the oracle derives expectations from the altered input.
Interactions never tested together — delay and unmount are tested separately with no owner override, and pointer tests never change the top layer mid-sequence, so the reference defects pass.
Coherent contract — the prompt doesn't pin down one answer
Fix in instruction.md (and any spec under environment/data/) — see Write instruction.md and task.toml.

Undefined sort order — the exact-byte report sort key omits tombstone revision, so distinct tombstones on one target can be ordered either way and both are "correct".
Rule given only by example — the proprietary check is specified through 37 examples and exclusions with no algorithm family or constants; infinitely many functions fit and disagree on hidden blocks.
Unspecified math — the normalization function, dual-mode coefficient formula, and intermediate rounding are never defined, despite the claim that short samples determine them.
These two cover most rework. For the full list of what review checks for, see Why tasks get rejected.

Keep the task hard for the right reason
If an issue is about difficulty, fix the core reasoning the task demands. Don't pad the runtime, add busywork, or raise the timeout to make the agent fail — that gets caught downstream.

Before you validate
Work through each item.

Checklist
0 of 4 complete


Every open issue has a concrete change in the repo behind it

instruction.md, solution/, and tests/ still describe the same task — paths, schemas, and limits agree

The Dockerfile still never COPYs solution/ or tests/, and ground truth isn't readable from an agent-writable path

instruction.md still ends with the "You have N seconds…" line, and N matches [agent].timeout_sec
Then run it through 3. Validate & resubmit.

3 · Validate and resubmit
Rework clears the same bar as a first submission. Validate locally, push, and let the GitHub checks confirm it.

Validate locally first
harbor run -p . --agent oracle   # must score reward 1.0
harbor run -p . --agent nop      # must score reward < 1.0

Copy
The two hard gates
The oracle must score reward 1.0 and the nop agent must score reward < 1.0. If either is off, the fix isn't done — don't push yet.

Not every check reruns
Which checks actually run on your rework PR depends on which finding you fixed — the pipeline skips checks your fix doesn't touch.

No
Yes
Does your fix change the task's difficulty?
pass@ skipped — targeted fix
Full run — changed solution or clarified instructions
Every check that ran must be green
Push and open a new pr
Your original PR is closed. Rework goes out as a brand new PR — there is no "update the old one" path.

git add -A
git commit -m "Fix sound_verifier finding from #2: tighten verifier tolerance on rounding"

# If you're back on the original submission branch (already tracked upstream):
git push

# If you branched to a new rework branch:
git push -u origin rework

gh pr create --repo handshake-project-dynamo/<your-task-repo> --fill

Copy
Name the finding in the commit message, not just the PR description — Fix <criterion> finding from #<issue number>: <short description>. There's one issue per review round, so the PR description references that single issue number (for example, Fixes #2) and lists which findings you addressed by criterion name. A single PR must clear every unchecked finding on that issue.

Confirm it's green
Work through each item.

Checklist
0 of 5 complete


Oracle passes (reward 1.0) and nop fails (reward < 1.0) locally

Every check that actually ran on your PR is green (which ones run depends on your fix — see above)

If pass@ ran for your fix, its bot comment lands in the accept band (see /submit/pass-at) — the same accept-band bar as a first-time submission applies

Every finding on the linked issue is checked off and the issue itself is closed

Recorded the resubmission on the platform (see /submit/platform)
The rework is done when every check that ran is green, pass@ (if it ran) is in the accept band, and no open issues remain on the repo.