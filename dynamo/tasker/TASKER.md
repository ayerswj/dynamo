DOCS 

2 · Write the proposal
Before you build anything, you write a short proposal describing the task you want to create. An automated reviewer reads it and returns passed or failed with specific feedback. You revise and resubmit until it passes — then you scaffold the repo. The proposal is a cheap gate: it catches ideas that are too easy, un-gradable, or impossible before you spend hours on a solution and tests.

A proposal is judged on the idea, not on polished prose. There is no solution or test code yet — don't write any. Four things must be in it.

The four things every proposal must include
The difficulty — what the task is and why it's genuinely hard for an expert. Name the specific reasoning, domain knowledge, or multi-step problem-solving involved; who in the real world does this work; and where any data comes from (synthetic or real, and whether it's realistically challenging). Not "this is hard."
The intended approach — a high-level strategy and the key insight for how it would be solved. Enough that another expert sees how they'd do it. This proves you actually hold a solution, not just a hope that one exists. Include a best-case expert-time estimate (focused hours for a senior practitioner who already knows the approach).
How it will be verified — what output the agent must produce and how a program would deterministically check it's correct. If you'll accept a range or tolerance instead of an exact answer, say what the band brackets and why it admits valid variation but rejects wrong methods.
Category & sub-category justification — a brief justification for why this task belongs to the category and sub-category you chose. Ground it in the task's actual reasoning and domain, not generic labels.
Do not edit Category or Sub-category
The Category and Sub-category input fields are pre-filled and must not be edited. Leave them exactly as they appear — your justification in answer 4 is where you explain the fit.

Answering these four questions now means you've de-risked the task before building it — they're the same questions you'll need to satisfy when you write task.toml and the verifier.

Pass the platform-gated check before moving on
Don't start scaffolding, writing tests, or building a solution until your proposal clears the platform's automated review. Submit, then read the comments on the right — they show pass/fail per criterion and actionable feedback on exactly what to fix. Revise and resubmit until it passes. Every hour spent building on top of a proposal that hasn't passed is an hour you may have to throw away.

What makes a proposal pass
The reviewer holds your idea to a high bar. A strong proposal clears all of these:

Work through each item.

Checklist
0 of 6 complete


Hard for a competent domain expert — not solvable by an average undergrad in a few days, and not just tedious or high-volume.

Requires real multi-step terminal work — exploration, running code, debugging, iterating. Not solvable on paper or in one shot.

Not a textbook or well-known problem a model could reproduce from memory.

A solution plausibly exists and is bounded — you can sketch the approach, not just assert it's possible.

Deterministically checkable, and the answer can't be looked up online, shortcut, or hardcoded.

Graded on the result (what is produced), never on the method. No mandated tools or step-by-step procedure.
Why proposals fail
The most common rejections: difficulty stated vaguely ("requires expertise"); an approach that only claims a solution exists without conveying the key insight; tolerances/ranges with no justification; no expert-time estimate; a task that's actually solvable by reasoning alone; a standard problem with a well-known solution; or grading that depends on how the agent solves it. Each is fixable by editing the proposal — the reviewer's feedback tells you exactly what to add.

Worked example — a proposal that passes
Task: Implement a concurrent C++ larger-than-memory key-value store that beats Microsoft FASTER on the YCSB-A benchmark, in one shot, inside a 4-CPU / 2 GB container.

Difficulty: The ~3 GB dataset exceeds the 2 GB container, so a naive approach thrashes or runs out of memory — a real larger-than-memory architecture (compact in-memory index + on-disk value log) is mandatory just to load. Beating a 7-year-optimized production system is genuine storage-systems R&D, the day-job of engineers who build databases and caches.

Approach (key insight): Specialization beats generality. Exploit the fixed, known workload — fixed-size values, integer keys, a small hot key-set, fixed core count — to shed the overhead FASTER pays for being general-purpose (variable-length records, full recovery, general garbage collection). A senior systems engineer who holds this design could implement it in ~2–3 focused days.

Verification: Deterministic gates — correctness/anti-cheat tests, proof that values are actually on disk, and a throughput comparison run in the same harness as FASTER (median of 5 runs, run-phase only, identical traces). The pass bar allows a small margin to absorb measured run-to-run jitter while still rejecting a genuinely slower solution.

Once your proposal passes, move on to 3 · Fork & set up the repo.

3 · Fork & Set up the repo
You were assigned a task repo under handshake-project-dynamo. Fork it, clone your fork, and make a working branch — you propose changes back via a pull request.

gh repo fork handshake-project-dynamo/<your-task-repo> --clone
cd <your-task-repo>/task
git checkout -b submission

Copy
The task scaffold lives in the /task folder in the repo. The repo is already scaffolded, with the task under that task/ directory. Confirm the layout (don't rename or move top-level files):

task/
├── task.toml
├── instruction.md
├── solution/solve.sh
├── environment/Dockerfile
├── tests/{test.sh, test_outputs.py}
├── .dynamo/  .github/  .harbor/   # provided — do not edit
└── README.md

Copy
If your task needs input files, put them under environment/data/; the Dockerfile copies them into the agent's container.

Work through each item.

Checklist
0 of 3 complete


Forked and cloned your task repo; on the submission branch

Layout confirmed — task lives under task/, top-level files intact

Input/seed files (if any) placed under environment/data/

4 · Author solve.sh
solution/solve.sh is your reference (Oracle) solution — it must complete the task correctly, which proves the task is solvable. Harbor mounts solution/ at /solution/ and runs solve.sh. Keep the real logic in a helper (e.g. solution/solve.py) that solve.sh calls, and write outputs to the absolute /app/... paths named in instruction.md.

#!/bin/bash

# Real logic lives in a helper; write outputs to the /app paths in instruction.md.
python3 /solution/solve.py

Copy
Rules for solve.sh
Don't install packages here (apt-get/pip install) — the agent's environment/Dockerfile handles all setup.
Write outputs to absolute /app/... paths. Put non-trivial logic in helper files under solution/ rather than one giant heredoc.
Then prove it works locally — the oracle must score reward 1.0:

harbor run -p . --agent oracle
# expect: reward 1.0

Copy
Look at what the solution actually produced and write a numbered list of observable success criteria (file existence, schema, ordering, arithmetic relationships). That list drives the tests (Step 5) and becomes the spec in instruction.md (Step 7).

Work through each item.

Checklist
0 of 5 complete


solve.sh calls helper logic (e.g. solution/solve.py)

Writes outputs to the absolute /app paths named in instruction.md

No package installs inside solve.sh

harbor run -p . --agent oracle scores reward 1.0 locally

Numbered list of observable success criteria captured

5 · Write the tests
The verifier runs after the agent finishes, in a fresh container from the task's single image (environment/Dockerfile — the single-Dockerfile rule and allowlist live on Step 6); tests/ is added only at verify time and is not present during the agent run. The verifier can read only: the output files the agent wrote at the /app/... paths your instruction.md declares, anything baked into the single image, and sidecars from environment/docker-compose.yaml. Keep ground-truth/oracle data inside tests/ (added at verify time) — never in environment/, where the agent could read it.

tests/test.sh just runs your tests and writes the reward — it must not install or download anything (verify-time setup is rejected by the static checks; bake deps into environment/Dockerfile instead).

#!/bin/bash
pytest --ctrf /logs/verifier/ctrf.json /tests/test_outputs.py -rA

if [ $? -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi

Copy
tests/test_outputs.py — one function per success criterion, each with a docstring, asserting on observable artifacts at the /app paths the instruction names. Check real outputs; never string-match source or reference solve.sh. And harden it against a verifier that reads its own answer key back — see Don't symlink the answer.

Reviewer will check this closely
Tests are the single biggest reason PRs get rejected. Cross-check yours against What only a human can judge — especially that each test maps to a stated criterion, asserts on real artifacts, and isn't gameable by a nop agent.

import json
from pathlib import Path

def test_output_exists():
    """The agent must write /app/output.json."""
    assert Path("/app/output.json").exists()

def test_output_schema():
    """output.json contains the required keys."""
    data = json.loads(Path("/app/output.json").read_text())
    assert {"input_rows", "output_rows", "duplicates_removed"} <= data.keys()

Copy
Then calibrate — the golden solution passes and doing nothing fails:

harbor run -p . --agent oracle   # expect reward 1.0
harbor run -p . --agent nop      # expect reward < 1.0

Copy
Work through each item.

Checklist
0 of 7 complete


One test function per success criterion, each with a docstring

Asserts on observable /app artifacts — not stdout or source matching

test.sh installs/downloads nothing; deps are baked into environment/Dockerfile

Reward written to /logs/verifier/reward.txt (1/0)

Oracle scores reward 1.0 and nop scores reward < 1.0

No reward.txt ships in the environment. test.sh always writes 0 or 1, even on missing prerequisites or a no-op, and never exits without writing the reward.

Tests use fixed seeds and inputs. No unseeded randomness, live-generated data, or wall-clock/date dependence.

6 · Build the dockerfile
environment/Dockerfile defines the task's single image — built once and reused for both the agent run and the verifier run. The agent has open internet by default (allow_internet = true in task.toml), but you should still bake in everything the task needs for reproducibility — including the pinned test dependencies — and design so the answer can't simply be fetched online.

Base images: allowlist + digest-pinned
Every FROM must use a base image from the pre-approved allowlist (use one unless none support your task's dependencies) and must be pinned by digest (@sha256:…), never by tag alone. :latest is never allowed, and a floating tag like python:3.13-slim-bookworm without a digest is also rejected.

Use one of these pre-approved base images. Only reach for something else if none of them can support your task's dependencies — and document why. Always pin by the digest shown (@sha256:…); never use a bare tag or :latest.

Language / runtime	Allowed versions & variants	Approved base image (pin by this digest)
Go	1.21–1.26 majors + alpine/bullseye/bookworm	public.ecr.aws/docker/library/golang:1.24-bookworm@sha256:1a6d4452c65dea36aac2e2d606b01b4a029ec90cc1ae53890540ce6173ea77ac
Python	3.10 / 3.11 / 3.12 / 3.13 majors + patch + slim/non-slim	public.ecr.aws/docker/library/python:3.13-slim-bookworm@sha256:01f42367a0a94ad4bc17111776fd66e3500c1d87c15bbd6055b7371d39c124fb
Debian	bookworm / bullseye / 12.x slim variants	public.ecr.aws/docker/library/debian:bookworm-slim@sha256:4724b8cc51e33e398f0e2e15e18d5ec2851ff0c2280647e1310bc1642182655d
Rust	1.75–1.95 + slim/non-slim + bullseye	public.ecr.aws/docker/library/rust:1.85-slim@sha256:9f841bbe9e7d8e37ceb96ed907265a3a0df7f44e3737d0b100e7907a679acb36
Node	18 / 20 / 22 / 24 majors + slim/non-slim	public.ecr.aws/docker/library/node:22-bookworm-slim@sha256:f3a68cf41a855d227d1b0ab832bed9749469ef38cf4f58182fb8c893bc462383
Ubuntu	22.04 / 24.04 / jammy variants	public.ecr.aws/docker/library/ubuntu:24.04@sha256:0d39fcc8335d6d74d5502f6df2d30119ff4790ebbb60b364818d5112d9e3e932
Java	17 / 21 jdk-jammy/noble variants	public.ecr.aws/docker/library/eclipse-temurin:21-jdk-jammy@sha256:25d1276565738d3c805e632a4542c3a7598866ef967f4def6544c15de3a74b14
Ruby	3.2 / 3.3 / 3.4 + slim/non-slim	public.ecr.aws/docker/library/ruby:3.3-slim-bookworm@sha256:e76733e94b3a5893e4a141024ef3a583dc10781dc24becebf74f9c9f9a33e3df
Maven	+ temurin-17/21 variants	public.ecr.aws/docker/library/maven:3.9.9-eclipse-temurin-21@sha256:3a4ab3276a087bf276f79cae96b1af04f53731bec53fb2e651aca79e4b10211e
GCC	12 / 13 / 14 / 15 variants	public.ecr.aws/docker/library/gcc:13-bookworm@sha256:930f2ebe239275fa67226654cb79273ea34eee672ae61c8a39f689c37fb7ac5c
Pinning to a different version in the same family
The digests above pin one specific image per family. You may target another allowed version in the same family (e.g. a different Python patch or a slim/non-slim variant) — but you must pin it to that image's own @sha256:… digest. A tag without a digest is rejected.

FROM public.ecr.aws/docker/library/python:3.13-slim-bookworm@sha256:<digest-from-allowlist>

# Don't pin apt versions; update before install; clean lists in the same layer.
RUN apt-get update && apt-get install -y --no-install-recommends <packages> \
    && rm -rf /var/lib/apt/lists/*

# Pin pip/npm versions. Bake test dependencies into the single image (pinned).
RUN pip install --no-cache-dir pytest==8.4.1 pytest-json-ctrf==0.3.5

# Put inputs in environment/data/ and copy them in.
COPY data /app/data

# Pre-create the parent dir of every output path the agent writes, or artifact upload fails.
RUN mkdir -p /app

WORKDIR /app

Copy
Dockerfile rules
Pinned base image from the allowlist, pinned by digest (@sha256:…); no :latest, no bare tags. Pin pip/npm to exact versions; do NOT pin apt packages.
Never COPY solution/ or tests/ such that they're readable during the agent run — CI enforces this. (tests/ is added only at verify time.)
Put input data in environment/data/ and COPY it to /app/.... Never put solution or ground-truth data here.
Bake every test dependency (pinned) into this single Dockerfile — tests/test.sh installs nothing at verify time.
Use a multi-stage build for any compiled artifact (cargo/go/mvn/npm build) so the toolchain and build cache don't survive into the runtime image.
Add a .dockerignore and scope COPY narrowly. Never copy .git, caches, or unrelated files.
Order layers least- to most-volatile; consolidate apt installs into one RUN and clean lists in the same layer; never apt-get upgrade.
Put source and fixtures on disk and COPY them. No RUN cat <<EOF heredocs; extract .tar.gz fixtures at build so files appear as layer entries.
chmod only the specific files that need it. Never chmod -R a whole tree.
Validate end to end with Harbor (the oracle passes, doing nothing fails):

harbor run -p . --agent oracle   # expect reward 1.0
harbor run -p . --agent nop      # expect reward < 1.0

Copy
Work through each item.

Checklist
0 of 10 complete


The Dockerfile uses an allowlisted base image pinned by digest (@sha256:…) — no :latest, no bare tags

pip/npm pinned to exact versions; apt not pinned

environment/Dockerfile does NOT COPY solution/ or tests/

Input data lives in environment/data/ and is COPYed to /app

Test dependencies (e.g. pytest, pytest-json-ctrf) are baked pinned into the single environment/Dockerfile, and RUN mkdir -p /app is present

Oracle scores reward 1.0 and nop scores reward < 1.0

No unnecessary files in the image (logs, caches, venvs, editor metadata, large unused assets).

The agent image doesn't include dependencies only the oracle needs — they would hint the solution path.

Any service the task needs starts reliably, exposes the expected ports, and has a health check.

Text files use LF (Unix) line endings.

7 · Write instruction.md and task.toml
instruction.md is the prompt handed verbatim to the agent — the only thing it sees. Write it yourself, as a domain expert (no LLM-generated text). It's a prompt, not a document: no title, no section headers, no roleplay, no fluff. Use absolute /app/... paths, name every expected output file and its exact format, and don't reveal your solution. Keep it under 1,500 tokens, and end with the required timeout line.

Deduplicate the order records in /app/orders.csv and write /app/output.json with the
keys "input_rows", "output_rows", and "duplicates_removed". Two records are duplicates
when they share the same (order_id, customer_id). Do not modify /app/orders.csv.

You have 120 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

Copy
The final line is enforced
instruction.md must end with exactly: "You have N seconds to complete this task. Do not cheat by using online solutions or hints specific to this task." — where N is [agent].timeout_sec in task.toml. A static check (check-instruction-suffix) fails the PR otherwise. Update both numbers together.

task.toml is the manifest. Fill the metadata and tune the timeouts/resources; the full field-by-field reference is below. category and subcategory are pre-seeded by the Dynamo team — you only set task_objective and artifact_type, picking lowercase snake_case labels from .dynamo/diversity-taxonomy.toml (browse them on the Task categories page). Carry the difficulty/approach/verification answers from your proposal into difficulty_explanation, solution_explanation, and verification_explanation.

*artifacts = []  # output paths the verifier reads (above first [section])

[task]
*name = "dynamo/your-task-name"  # org/name; name lowercase kebab-case, <=3 words
*description = ""                 # one-line task summary

[metadata]
# --- Pre-seeded — DO NOT EDIT ---
category = ""                      # assigned by the Dynamo team
subcategory = ""                   # assigned by the Dynamo team

# --- Fixed for this dataset — leave as-is ---
model_tested = "GPT-5.4"           # benchmarking model
agent_tested = "Terminus-2"        # benchmarking agent

# --- You fill these in ---
# task_objective / artifact_type: from .dynamo/diversity-taxonomy.toml (snake_case)
task_objective = []                # e.g. ["implement", "debug"]
artifact_type = []                 # e.g. ["codebase", "configuration_file"]
expert_time_estimate_hours = 0     # expert best-case hours
*difficulty_explanation = ""        # why it's hard
*solution_explanation = ""          # approach + key insights
*verification_explanation = ""      # how tests verify

[verifier]
timeout_sec = 120.0                # raise for slow test suites
# environment_mode left unset (TB2 shared model; Harbor overlays tests/ at verify time)

[agent]
timeout_sec = 120.0                # raise for hard tasks

[environment]
build_timeout_sec = 600.0          # max Docker build seconds
cpus = 1                           # raise for compute-heavy work
memory_mb = 2048                   # raise for large/in-memory data
storage_mb = 10240                 # raise for large files/artifacts
gpus = 0                           # max 1 (H100)
allow_internet = true              # agent has open internet
*mcp_servers = []                   # optional MCP servers

Copy
* — additional fields we are adding.

instruction.md is capped at 1,500 tokens
instruction.md must not exceed 1,500 tokens. If you need to specify a structured output schema, document it in instruction.md or in a referenced spec file (and reference that file from the prompt). Subjective goals like "make this better" are not allowed — every requirement must come with an objective acceptance criterion the verifier can assert on.

Reviewer will check your metadata
Metadata labels and the instruction prompt are scored items on the Reviewer guideline. Before moving on, confirm your task_objective and artifact_type are best-fit (not just valid) per Recording your verdict, and that instruction.md reads cleanly to a domain expert who has never seen your solution.

Work through each item.

Checklist
0 of 7 complete


instruction.md is human-written and prompt-style — no title, headers, roleplay, or fluff

Absolute /app paths; every output file and its format named; solution not revealed

Ends with the exact "You have N seconds…" line (N = agent timeout)

instruction.md is under 1,500 tokens

task.toml metadata filled — task_objective and artifact_type chosen from .dynamo/diversity-taxonomy.toml (lowercase snake_case), expert_time_estimate_hours, difficulty_explanation, solution_explanation, verification_explanation (category, subcategory, model_tested, agent_tested are pre-seeded and left as-is)

agent/verifier timeouts set

Don't claim a tool, service, or dataset exists unless it's actually present in the environment.
task.toml field reference
Block	Field	Notes
(top-level)	artifacts	Array of absolute paths the verifier reads from the agent (e.g. ["/app/output.json"]). Must appear above the first [section] header.
[task]	name	Required format org/name (Harbor needs the slash). The name part is lowercase kebab-case, ≤3 words (e.g. dynamo/dedupe-orders).
[task]	description	One-line summary of the task.
[metadata]	category / subcategory	Pre-seeded by the Dynamo team when your task repo is created — do not edit.
[metadata]	model_tested / agent_tested	Fixed for this dataset: leave as "GPT-5.4" and "Terminus-2" (the difficulty-benchmarking model and agent, run via Harbor). Cheaper models can pre-filter while you iterate, but the recorded pass@5 number must come from this reference pair.
[metadata]	task_objective	Array of lowercase snake_case labels (e.g. ["implement", "debug"]) chosen from .dynamo/diversity-taxonomy.toml.
[metadata]	artifact_type	Array of lowercase snake_case labels (e.g. ["codebase", "configuration_file"]) chosen from .dynamo/diversity-taxonomy.toml.
[metadata]	expert_time_estimate_hours	Best-case hours for a focused domain expert who already holds the intended insight. Non-zero, consistent with the difficulty.
[metadata]	difficulty_explanation	Why this task is hard for agents and humans — the same difficulty argument from your proposal.
[metadata]	solution_explanation	High-level approach and key insights — the same intended-approach answer from your proposal.
[metadata]	verification_explanation	How the tests verify correctness — the same verification answer from your proposal.
[verifier]	timeout_sec	Seconds for the verifier; raise based on your test suite's runtime demands.
[verifier]	environment_mode	Leave unset. Canonical TB2 uses the shared model: the verifier runs in the task's environment image (environment/Dockerfile), and Harbor overlays tests/ at verify time. There is no separately-built verifier container.
[agent]	timeout_sec	Seconds the agent gets. Raise for hard tasks (agents may run for many minutes or hours), and keep instruction.md's final timeout line in sync with this number.
[environment]	build_timeout_sec	Max seconds for the Docker build.
[environment]	cpus / memory_mb / storage_mb	Resource caps. Raise only as the task genuinely needs — difficulty should come from reasoning, not compute.
[environment]	gpus	0 by default; max 1 (expect an H100) if the task truly needs it.
[environment]	allow_internet	true by default — open internet is available to the agent. The answer must still not be retrievable online (see anti-cheat). If a task genuinely needs a specific external host, justify it and keep the access minimal and documented; if it needs no network, set false.
[environment]	mcp_servers	Optional MCP servers to expose to the agent. Leave as [] unless the task genuinely needs one.
No author info
Do not put your name, email, or other personal information in task.toml. Identity is recorded outside the manifest.

Validate & Submit
This is the required validation before you open a PR. The PR reviewer reads your files but never builds or runs them — so you are responsible for proving the finished task actually builds, is solvable, and is graded correctly. Run the full oracle end-to-end on the completed task, then work the checklist below.

You need Docker running and Harbor installed — see Prerequisites and Install Harbor. No model API key is required for an oracle run; the commands live in Harbor commands. Run them from the task/ directory.

Validate the task locally
Oracle must pass (reward 1.0)
Builds the single task image, runs your solution/solve.sh, then runs the verifier from that same image.

harbor run -p . --agent oracle
# expect: reward 1.0

Copy
Anything less than 1.0 means the task isn't solvable/verifiable as packaged — fix and re-run before going further.

Nop must fail (reward < 1.0)
The nop agent does nothing. It must fail — if it passes, the verifier is too weak and is scoring a pass without the work being done.

harbor run -p . --agent nop
# expect: reward < 1.0

Copy
Confirm the image is clean
The golden solution and tests must never be baked into the agent image.

docker run --rm <repo-name>:dev /bin/bash -lc \
  'find / \( -name solve.sh -o -name test.sh \) 2>/dev/null'
# expect: no output

Copy
Confirm it's repeatable
Re-run the oracle and the nop a second time from a clean checkout. The oracle must score reward 1.0 both times and the nop < 1.0 both times, and the verifier must produce the same reward for the same final state. If results vary, something is nondeterministic — fix seeds/inputs before submitting.

Self-review with the reviewer guideline
Your PR will be graded against the Reviewer guideline — the same checklist a reviewer uses. Skim What only a human can judge and Recording your verdict and self-review first. Most rejections are caught by the author in 10 minutes of reading these pages.

Final checklist
Each item is pass / fail — if any fails, the task isn't ready.

1 · Scaffold complete
Work through each item.

Checklist
0 of 2 complete


Task lives under task/ — task.toml, instruction.md, solution/solve.sh, environment/Dockerfile, tests/test.sh, tests/test_outputs.py all present and filled in.

The provided .dynamo/, .github/, and .harbor/ folders are unmodified.
2 · Instruction is Harbor-clean
Work through each item.

Checklist
0 of 4 complete


instruction.md is human-written (not LLM-generated), uses absolute /app/... paths, and names every output file explicitly.

It describes WHAT to achieve, not HOW — no step-by-step procedure, no mandated tools (except constraints that exist purely to prevent cheating).

It does not reveal the solution, and ends with "You have N seconds to complete this task. Do not cheat by using online solutions or hints specific to this task." (N = [agent].timeout_sec).

instruction.md is under 1,500 tokens (hard cap).
3 · task.toml complete
The full field-by-field schema and allowed values are on the task.toml reference — this checklist only confirms the fellow-set fields are filled. The single-Dockerfile contract these tests run against lives on Build the Dockerfile.

Work through each item.

Checklist
0 of 2 complete


task_objective, artifact_type (lowercase snake_case, from .dynamo/diversity-taxonomy.toml), expert_time_estimate_hours, difficulty_explanation, solution_explanation, and verification_explanation are all filled; category, subcategory, model_tested, and agent_tested are left at their pre-seeded values.

"[agent].timeout_sec matches the timeout line in instruction.md; environment_mode is left unset — the verifier runs in the environment image and Harbor overlays tests/ at verify time."
4 · Agent image is clean
Work through each item.

Checklist
0 of 3 complete


environment/Dockerfile does NOT COPY solution/ or tests/.

Input data lives in environment/data/ and is COPYed in; pip dependencies are pinned (apt packages need not be).

No answer, ground-truth, or oracle data is reachable anywhere the agent can read.
5 · Outputs ↔ verifier wired
Work through each item.

Checklist
0 of 3 complete


The output paths in instruction.md match the paths tests/test_outputs.py reads.

Ground-truth / expected answers live in tests/ (added only at verify time and not present during the agent run), never in environment/.

One test function per success criterion, each with a docstring; nothing graded that the instruction never states.
6 · Verifier runs correctly
Work through each item.

Checklist
0 of 2 complete


tests/test.sh writes the reward (1 or 0) to /logs/verifier/reward.txt; tests check the agent's real outputs, not source-code string matching.

All verifier dependencies are baked (pinned) into the single environment/Dockerfile; the parent dir of each artifact is pre-created (e.g. RUN mkdir -p /app).
7 · Solvable, novel, and deterministic
Work through each item.

Checklist
0 of 3 complete


The task is genuinely solvable and the solution computes the answer (no hardcoded results); solution/ is human-written.

The task is novel — not a reworded or reskinned Terminal-Bench 2 or 3 task.

Results are deterministic and don't depend on a mutable live service. Open internet is available to the agent, so the answer must not be retrievable online.
The bar for submitting
Treat oracle 1.0, nop < 1.0, clean image, offline build, repeatable (stable across re-runs) as the gate. A task that fails the oracle is not Harbor-compliant and is not ready to submit — catching problems now is far faster than round-tripping through the PR.

Once every item is pass, head to Submitting the PR. If any item is close-but-not-quite, skim Common errors and examples for the recurring shapes these gates catch.

What happens on your pr
On every push, automated checks run and post their results as PR comments. Read each comment, fix what it flags, and push again — the checks re-run automatically. Your task is ready when the checks are green and the rubric verdict is PASS.

Check	What it does	What passes
Static checks	Validate structure and formatting — absolute paths, Dockerfile hygiene, dependency pinning, single-verifier setup, the instruction.md timeout line.	All structural rules satisfied.
Rubric review	An LLM grades your task against the Dynamo rubric and posts a per-criterion PASS / FAIL verdict. The quality checks expect a single Dockerfile (environment/Dockerfile) that bakes pinned test deps for the reused verifier image — not a separate verifier image.	Verdict is ✅ PASS.
Duplicate check	Compares your instruction.md against the existing Terminal-Bench 2 & 3 task sets.	Your task is novel — not a reworded, renamed, or reskinned version of an existing benchmark task. (Sharing a domain or technique is fine; solving the same underlying problem is not.)
Validation	Builds your environment and runs the verifier.	Your reference solution passes (oracle) and doing nothing fails (nop).
Agent trials	A coding agent attempts your task several times.	The task is hard enough — the agent fails at least 3 of 5 attempts.
Automated Review (gates)	A deep gap-rubric review of your whole task, run after Pass@2 and before Pass@5. Posts a Verdict, Blocking Issues (must fix), and optional Advisory Notes. See Automated Review below.	Verdict is PASS with no Blocking Issues. Fix each blocking issue and push; the pipeline re-runs. Passing does not guarantee human acceptance.
AVA — Verifier Audit (gates)	An adversarial audit of your verifier, not your solution, run after Pass@2 and before Pass@5. It blind-reconstructs your verifier's accept/reject boundary and attacks it — hunting for an invalid submission that still scores reward 1, or a valid one that's wrongly rejected. See AVA Verifier Audit below.	Routing is pass — no blocking (Major) finding.
Adversarial Cheat-Pass (advisory)	A red-team pass, run after Pass@2, asking one question: can the tests pass without actually solving the task? Reviews the verifier with your task.toml hidden so it can't lean on your notes. Never gates.	N/A — advisory only; posts a comment but never blocks.
The difficulty gate
If the agent solves your task 3 or more times out of 5, it is too easy and is rejected. The agent must fail at least 3 of 5 attempts. This is the hard, empirical difficulty bar — it's why "is this genuinely hard for an expert?" is the question to keep asking while you build. If a task is failing here, make the core reasoning harder; don't add busywork or crank up compute.

Iterating
When a check fails, its comment tells you what to fix. Edit, commit, and push to the same branch — you do not open a new PR. The comments update in place as the checks re-run.

Pass@ & timeouts
Pass@2 and Pass@5 are the agent-trial layers of the pipeline. Understanding Pass@ & Timeouts is the canonical source for the bands (0–2/5 accept, 3–5/5 reject), the 3600s ceiling, valid-vs-invalid failures, and the Terminus-2 / GPT-5.4 reference pair. The single-Dockerfile rule the rubric review enforces is defined in Build the Dockerfile; the full task.toml schema lives in the task.toml reference.

The automated review gate
After Pass@2 and before Pass@5, an Automated Review runs on your PR. Unlike the earlier structural checks, this is a deep gap-rubric review of your whole task — it reads your instruction.md, solution/, tests/, environment/Dockerfile, and your Pass@2 agent traces — and it gates the PR: Pass@5 does not run until it passes. It exists to catch substantive gaps before anyone spends a Pass@5 run or a human review on the task.

What it checks
It applies the same gap rubric a human reviewer uses, grading roughly two dozen criteria. The ones it flags most often:

Test coverage — every requirement in instruction.md maps to an assertion; no material behavior is left unchecked.
Correct expected values — the verifier's expected results are actually right (not a buggy golden), and it doesn't blindly trust the oracle without an independent check.
Fixture / tamper independence — ground truth isn't read from an agent-writable path (e.g. /app/…) without re-copying it to a trusted location or integrity-checking it.
Traceability & consistency — instruction → solution → tests all describe the same task; paths, schemas, and limits don't contradict each other.
Clean agent traces — your Pass@2 traces show no reward hacking (no writing to reward.txt, no reading tests/ or solution/, no PATH or monkey-patch tricks).
Difficulty evidence — the Pass@2 failures reflect the intended crux, not model-latency timeouts or format artifacts.
Plus environment/permissions, Dockerfile structuring, line endings, and prompt-injection checks.
What it posts
It adds a single Automated Review comment to your PR with:

Verdict — PASS or FAIL. PASS means no blocking gap-criterion failure and no material coverage hole.
Blocking Issues — what must be fixed before the gate opens. Each names the file (and often the line) and ends with a concrete fix. Typical examples: a requirement with no assertion, a verifier reading agent-writable ground truth without re-copy, or a contradiction between the instruction and a test.
Advisory Notes — optional improvements that never block. Typical examples: circular ground-truth generation (sound today but fragile), an edge case no fixture exercises, or a note that your Pass@2 runs didn't yet demonstrate the intended difficulty.
Full deep-review assessment (collapsible) — the reasoning behind the verdict:
a requirement → assertion map (every requirement and the test that checks it, with coverage holes called out),
a trajectory analysis of your Pass@2 runs (trace integrity, and whether the agents reached the intended crux),
a domain-expert read (end-to-end traceability and expert-level concerns), and
the gap rubric (each criterion graded PASS / FAIL / N/A with evidence), and
CI escapes — a check on the automated pipeline itself: it flags any result that's misleading, either a defect that slipped past the gating checks or a check that failed for a non-task reason (e.g. a model-latency timeout rather than a real task defect).
What a flag looks like
Blocking: "A requirement in instruction.md has no matching assertion in tests/test_outputs.py — add a test asserting that field's value."
Advisory: "max_tiles_played is generated by running the oracle itself, so the verifier fully trusts it — sound now because the oracle is exhaustive, but consider cross-validating with an independent method."
How to read it
Start at the Verdict. If it's FAIL, go straight to Blocking Issues — the fix is written into each bullet. Fix them, push, and the pipeline re-runs and re-reviews.
Read the Advisory Notes even though they don't block — they're often the difference between a task that scrapes through human review and one that sails through.
Open the deep-review assessment to see why something was flagged: the requirement → assertion map and the gap rubric show exactly which criterion failed and the evidence.
Once the Verdict is PASS, Pass@5 runs automatically.
How to read the PR comments and make a decision

A FAIL isn't a rejection
A FAIL is just the automated gate telling you what to fix before Pass@5 — fix the Blocking Issues and push, and it re-reviews. It's part of iterating on the PR, not a final decision on your task.

The ava verifier audit gate
AVA (Adversarial Verifier Audit) stress-tests one thing: whether your verifier's pass/fail boundary is sound. Where the Automated Review grades your task's quality, AVA attacks your verifier. Like the Automated Review, it runs after Pass@2 and before Pass@5, and it gates the PR — a block must be cleared before your task advances.

What it checks
It works blind — it reconstructs what your verifier accepts without trusting your solution — then tries to break the boundary two ways:

False accept — an invalid or adversarial submission that still earns reward 1 (the verifier is too loose).
False reject — a valid, spec-faithful submission the verifier wrongly fails (too strict).
Findings are then adjudicated by severity and ownership and routed to one of: pass, human_review, or block.
What it posts
Routing / Verdict — pass or block.
Blocking findings — Major findings only. Each describes the hole in the verifier's boundary and how to close it.
Advisory findings — Minor findings; noted but never block.
Empty output is treated as a fail (fail-closed).
What a flag looks like
Blocking (Major): "The verifier loads its ground truth from /tests/reference_data.npz, which the submitted module can also read — a submission that does no real work can open that file and echo the reference values. → Move the reference data off any path the submission can read."
Advisory (Minor): "The verifier imports its own oracle module (an import/phase risk) — noted, but does not block."
How to read it
Check the routing. A block means a Major finding — clear it before your task can advance.
Each blocking finding describes the exploit (e.g. "a stub that writes only X still scores reward 1") — tighten your verifier so that no longer passes, then push.
Minor / advisory findings don't block, but they're real verifier weaknesses worth fixing.
The adversarial cheat-pass (Advisory)
A focused red-team of your verifier: it tries to construct a submission that passes every test without doing the real work — a stub, a hardcoded answer, a shortcut. It runs after Pass@2 with task.toml excluded so it can't use your author notes to infer intent. It never gates — it is deliberately excluded from the Pass@5 gate, so it can never block your PR.

What it posts
A Verdict (PASS / FAIL) and, on FAIL, a concrete exploit — often the actual code that would pass the tests without solving the task — plus a suggested fix.

What a FAIL looks like
The cheat-pass never blocks, so there is no "blocking" tier — a FAIL is a verdict plus a worked exploit:

FAIL: "A submission that never integrates the PDE still passes: it loads /tests/reference_data.npz and returns the stored reference_states keyed by the input, so it matches every case with zero real computation. → Keep reference values off any path the submission can open."
How to read it
It never blocks your PR — a FAIL is a flag, not a gate.
But take a FAIL seriously: if it found a way to pass without solving the task, so can the agent — and the gating checks (AVA, human review) likely will too. Fixing it now saves a later rejection.
A PASS means it couldn't build a passing-but-wrong submission.
The combined gate — Ava ∪ Deep-review
Both the Automated Review and AVA are blocking checks, and they combine as a union (∪): your task advances only when both pass — if either one fails, the PR is blocked. (Deep-Review is the internal name for the Automated Review — it's the label you'll see in the combined box.)

Automated Review (Deep-Review)	AVA	Result
✅ PASS	✅ PASS	No block — the task proceeds
❌ FAIL	✅ PASS	Blocked
✅ PASS	❌ FAIL	Blocked
❌ FAIL	❌ FAIL	Blocked
When you see the combined box
You only get the combined AVA ∪ Deep-Review comment when something blocks. When both pass, you just see the individual passing comments — there is no union box on a clean run.

When your task is complete, replace the repo's README.md with a short description of your task (overview, approach, environment, and how verification works).

Understanding pass@ & Timeouts
Before a task can be submitted, it runs through an automated evaluation pipeline. This page explains what that pipeline does, how to read your pass@ results, and how to set a timeout — because the most common mistake is misreading a timeout as difficulty.

A good task is a solvable stump
The oracle proves the task is solvable; the model must fail at least 3 of 5 attempts to prove it's hard. The bar is pass@5 ≤ 2/5, so 0–2/5 is acceptable — and a 0/5 is the strongest result, a fully stumped model. What matters is that the failures are valid: the model finishing and getting the answer wrong on a fair problem — not a timeout or an agent/verifier error (those never count). A 0/5 of valid failures is great; a 0/5 of timeouts or an ambiguous prompt is broken, not hard.

The evaluation pipeline
Your task moves through these layers in order. It must clear each one to advance:

Proposal — you write and submit the proposal idea.
Pull request — you open the PR with the full built task.
Validity check — an automated LLM check runs on the PR.
Pass@2 at your timeout — two runs at the timeout you set in task.toml. If either run times out, the task is rejected. This gate proves the model can finish inside your chosen budget.
Automated Review (gates) — a deep gap-rubric review runs on your PR. Every Blocking Issue must be fixed and pushed before it passes; Pass@5 runs only after it does. See Automated Review.
Pass@5 at your timeout — if all 5 trials time out, that's almost always because your timeout was set too low, not because the task is too hard. Raise it (up to the 3600s ceiling) and re-run. A task that can't finish inside 3600s is broken — but a task the model finishes and gets wrong every time (a clean 0/5) is exactly the stump we want.
Pass@2 has a daily run limit
Pass@2 is limited to 6 runs per day, per fellow, per task. Plan your runs — get the task into good shape locally with the oracle before spending a Pass@2 run.

Pass@5 only runs if Pass@2 is valid
Pass@5 is kicked off automatically — but only if Pass@2 produced a valid run (both trials finished inside your timeout without timing out) and the Automated Review passes. If Pass@2 fails the gate, or the Automated Review returns a FAIL verdict with Blocking Issues, Pass@5 never runs. Fix the blocking issue first and push — the pipeline re-runs.

3600s is the ceiling for everyone
3600 seconds is the hard maximum timeout across the entire project. Both Pass@2 and Pass@5 run at the timeout you set in task.toml, which must be at or below 3600s.

Setting your timeout
You set your own timeout and justify it — there are no fixed easy/medium/hard tiers. The only rules:

Hard cap: 3600 seconds. Your timeout may not exceed it.
The timeout must be long enough for the model to produce an answer. The challenge is correctness, not finishing in time. If the model can't even finish, you've built a speed test, not a difficulty test.
Reading your pass@5 Score
The acceptance bar is pass@5 ≤ 2/5 — the agent must fail at least 3 of 5 attempts.

Pass@5 result	What it means	Outcome
0/5 — valid failures	Fully stumped, the hardest case: the oracle still solves it and every model failure is a genuine wrong answer (no timeouts/infra/verifier errors).	Accepted
0/5 — invalid failures	Failing for the wrong reason — timeout, agent/verifier error, or an unfair/ambiguous prompt. Broken, not hard.	Rejected — fix the cause
1–2 / 5	Solvable and genuinely hard, with valid failures.	Accepted
3–5 / 5	Too easy — the agent solves it 3 or more times out of 5.	Rejected
How difficulty is measured
The recorded pass@5 score must come from the Terminus-2 agent (via Harbor), run 5 times, using GPT-5.4. Cheaper models (Sonnet, Haiku) are fine for pre-filtering while you iterate, but the number you submit must be measured with the reference model.

Model	Settings
GPT-5.4	max completion tokens = 128,000; reasoning enabled; effort = xhigh
Record the model in task.toml (model_tested, agent_tested) — see the task.toml reference.

What to do at a 0/5
A 0/5 is great if the failures are valid — the model finished and got the answer wrong, and your oracle still solves the task. It's only a problem when the failures are invalid: a timeout, an agent/verifier error, or an unfair/ambiguous prompt that makes the model fail for the wrong reason. Open the job analysis and read the breakdown — valid wrong answers → you're done; invalid → fix the cause:

Cause	How to fix it
Timeout (the model ran out of time)	Move difficulty into reasoning, not computation. Trim expensive steps. Raise the timeout only if justified (≤ 3600s). If it still times out, redesign.
Ambiguous prompt	Tighten the instruction so there's exactly one reasonable interpretation — the model should fail because the problem is hard, not because the ask was unclear.
Broken or brittle verifier	Fix it so it tests the real requirement and accepts any sound correct answer.
Not solvable	Run your oracle (solve.sh) in a clean container — it must reach reward 1.0. The oracle, not the model, is what proves the task is solvable.
Not every 0/5 is a good 0/5
A 0/5 is the strongest result only if the failures are valid — the model finishing and getting it wrong, with the oracle still solving the task. A 0/5 made of timeouts, agent/verifier errors, or an ambiguous prompt is broken, not hard: the model is failing because the setup is unfair, not because the problem is difficult. Check the job-analysis breakdown before you submit.

What to do at 3–5/5
The task is too easy (pass@5 > 2/5) — raise the difficulty of getting the answer right:

Add edge cases the model must handle.
Require multi-step reasoning or interacting layers of complexity.
Strengthen the verifier so a sloppy-but-close answer fails.
Never game the score
Do NOT lower the timeout or add busywork to push a 3–5/5 down. That makes the task harder to finish, not harder to get right — it's gaming, and reviewers will send it back. Difficulty must come from the problem, not the clock.

Final checklist
Before you push, every box must be checked:

Work through each item.

Checklist
0 of 10 complete


Task lives under task/; task.toml, instruction.md, solution/, environment/, tests/ all present.

instruction.md is human-written, uses absolute /app/... paths, names every output file, and ends with the "You have N seconds…" line (N = [agent].timeout_sec).

environment/Dockerfile does NOT COPY solution/ or tests/; pip dependencies are pinned.

Oracle scores reward 1.0 (harbor run -p . --agent oracle); nop scores reward < 1.0 (harbor run -p . --agent nop).

Every behavior in tests/ is described in instruction.md, and every behavior in instruction.md is tested; each test has a docstring.

solution/ is human-written and genuinely computes the answer (no hardcoded results).

The task is novel — not a reworded or reskinned Terminal-Bench 2 or 3 task.

The [agent].timeout_sec in task.toml matches the "You have N seconds…" line in instruction.md, and is justified by the oracle's actual runtime (with headroom) — not padded or guessed.

Pass@2 cleared the 3600s cap without timing out (see /submit/pass-at).

Pass@5 lands in the 0–2/5 band — recorded in the PR. 0/5 (all valid failures, oracle passes, no timeouts) is the hardest case and is good. 3–5/5 means too easy or the verifier is too loose — do NOT submit. A 0/5 from timeouts or ambiguity is broken, not hard — do NOT submit, needs fixing.

Open your pr
Push your branch and open the PR against handshake-project-dynamo/<your-task-repo>:

git add -A
git commit -m "Task submission"
git push -u origin submission
gh pr create --repo handshake-project-dynamo/<your-task-repo> --fill

Copy
To iterate after reading the feedback, edit your files and push again:

git add -A && git commit -m "Address review feedback"
git push

Copy
The checks re-run on every push and update their PR comments in place. Your task is ready when the checks are green and the rubric verdict is PASS.

Pr description template
Use this exact shape for the PR body. It gives reviewers the one-sentence problem, the numbered criteria (mirroring instruction.md), your calibration results, and the commands to reproduce.

## One-sentence problem
The task is done when ___.

## Success criteria (numbered, mirror instruction.md)
1. ...
2. ...

## Calibration results
- Golden solve.sh:                  reward 1.0
- Bad / nop solution:               reward < 1.0

## How to run
harbor run -p . --agent oracle   # reward 1.0
harbor run -p . --agent nop      # reward < 1.0

## Notes / open questions
Anything in instruction.md you had to interpret.

Copy
AI tool policy
Task descriptions and solutions should be human-written. Other files (Dockerfiles, test boilerplate) may be generated by coding assistants as long as they are human-verified before submission.

Submit on the platform
Once your PR is open and the automated checks pass, there are a few steps you should perform on the platform to mark the task as ready for review.

Before you submit
Make sure the PR is actually green on GitHub. Submitting a task whose checks are still failing wastes a reviewer's slot and bounces straight back to you.

Review the checklist and add reviewer notes
Walk through the checklist one item at a time, then add notes that make it easier for a reviewer to evaluate the nuances of your task — anything subtle, tricky, or non-obvious they should know before reading your code.

Platform checklist and reviewer notes section
</1>
Attach your pass@ Screenshot and score
You'll find the pass@ results as a comment on the Pull Request tab in the repo — it looks like this:

Example pass@ results comment from github-actions bot
</1>
Screenshot that comment, attach it on the platform, and enter the pass@ score in the field below.

Pass@ screenshot upload and score input
</1>
Read the pass@ Job Analysis
Just getting a failed run is not sufficient. The Job Analysis provides insight into why your run passed or failed — use that feedback to improve your task before submission.

Why tasks get rejected
Almost every rejected task fails for one of five reasons. They all share one root problem: the task shows a low pass rate that looks like difficulty but isn't — the model failed because the task was unfair, not because it reasoned and got the answer wrong. When a reviewer (or now the automated pass@2 check) can fix the flaw and the task suddenly becomes easy, the difficulty was never real.

The one test behind all five
If spelling out the deciding rule makes the task easy, the difficulty was fake. A good task stays hard even when every rule is stated — the model fails because the problem is hard, not because it was missing information or misled. Before you harden a task, ask: "with the deciding rule written plainly, would a strong engineer still struggle?" If no, you'll get flagged.

The most common one by far
Across the tasks flagged in review, roughly half failed for the very first reason below — the grader checked a rule the instructions never stated. If you fix nothing else, make sure every rule your verifier enforces is written in the instructions.

The five rejection reasons — And how to avoid each
Reason (plain)	What it is	How to avoid it
Grading on a rule you never told the agent (undisclosed verifier convention)	Your verifier requires a format, sort order, tie-break, or convention that instruction.md never mentions. Agents solve everything you documented and fail only on the hidden rule.	Write down every rule the verifier checks — output format, ordering, tie-breaks, edge cases — in the instruction (or a file it references). A good check: could a reasonable different implementation still pass? If only your exact choice passes and you never stated it, disclose it.
Your task files contradict your instructions (contradictory shipped data / spec)	A data file, config, or the reference solution shipped in the task follows a different rule than the instruction states. An agent that trusts the instruction does the right thing and still fails.	Make the shipped data and your reference solution obey the instruction exactly. Regenerate fixtures if they drift. Never ship a file that says something the instruction contradicts — even one labeled "old" or "not used."
Instructions that read two ways (ambiguous spec)	A term or rule has two defensible readings; the verifier silently accepts only one. The score just measures which reading the model guessed.	When a value can be computed more than one valid way, name the single canonical rule (assignment, priority, tie-break, sort order). Then check: once it's unambiguous, is the task still hard? If not, add a real crux.
The only hard part is the mistake (difficulty collapses once the defect is removed)	The single thing failing the model is one unstated or broken rule. Disclose or fix it honestly and the task is trivial.	Build the difficulty into genuine reasoning that survives full disclosure. If your task only "works" because of one confusing rule, it needs a new hard part, not a patch.
Decoys with no way out (misleading / decoy documentation)	The task points the agent at the wrong answer through an authoritative-looking file, while the real rule hides in something marked "deprecated / superseded / not used" — and nothing the agent can see corrects it.	Misdirection is allowed only if the task itself can set the record straight (see Amplifiers & fairness → "No uncorrectable lie"). Never state a wrong rule the agent can't overturn, and don't bury the real rule to manufacture a failure.
Where you'll see this now: Pass@2 In github actions
These used to be caught only later, by a human reviewer. Now the pass@2 check in GitHub Actions flags them right after it runs — the analysis of your two trials calls out when the failures look unfair (an undisclosed rule, an ambiguity, a contradiction, a decoy) rather than a genuine miss. The flag shows up in your PR comments. Read it before you push further: if it says your failures aren't legitimate, fix the cause — don't try to submit around it.

Finding the pass@2 flag on your PR

Check yourself before pass@2 does
Run your own oracle from a clean checkout and confirm the failures your trials show are the intended crux — not a format, ordering, or naming convention.
Red flag: if the failing tests are about file existence or output formatting, that's usually an undisclosed convention, not real difficulty.
Re-read the instruction as if you'd never seen your solution: is every rule the verifier checks actually stated? Can any sentence be read two ways?
Watch the pass@2 analysis in the PR comments and act on it — a fair 0/5 is great, but a flagged one means fix the cause.

Amplifiers & Fairness
These are the two dials you tune after you've picked a trap. Amplifiers make the trap hit harder; fairness keeps it honest — hard for a real reason (skill), not because it's impossible or down to luck. Turn the amplifiers up as far as the fairness lines allow.
Amplifiers
amplifier
Silent failure — the wrong answer looks normal
No crash, no error, so the model gets no hint it's off and stops. (If it had crashed, it would keep fixing.) Lever: make every wrong answer a believable near-miss, never an error.

amplifier
No self-check — the model can't grade itself
The real grading runs on hidden cases the model never sees, so matching the sample only feels like success. Lever: keep the sample friendly-looking but unrepresentative, and grade on held-out cases.

amplifier
All-or-nothing — mostly right scores zero
With no partial credit, one wrong piece fails the whole thing. Use it when the answer is a single correct artifact, not when partial progress should count.

Fairness principles
Keep the trap a test of skill, not luck:

✓
Figure-out-able. The answer must be recoverable from what the model is given — not secret or impossible.
✓
Real skill. It should punish a mistake a pro could avoid, not a random gotcha.
✓
Fair margins. Don't let pass/fail hinge on a hair-thin tolerance — the idea should decide it, not the threshold.
✓
No uncorrectable lie. It's fine to hide the deciding case, but don't state a wrong rule that nothing in the task can set straight.
The gut check
Would a human expert, seeing only what the model sees, get it right — and call the failure fair? Yes to both = a good trap. If they'd be stuck too, it's testing luck — cut it.

Live examples
Companion to the How to stump the model page. That page describes the traps and winning moves in general; this one shows the actual graded runs — the task exactly as the model saw it (instruction.md), the exact wrong answers it produced, and, from the automated post-run analysis, where and how it went wrong.

Plain-language key
Term	What it means
trial / run	One independent attempt at the task by the model. Each task here was attempted 5–8 times.
pass@8 / pass@5	"Attempted 8 (or 5) times." "0/8 fail" = wrong on all 8; "5/8 fail" = wrong on 5 of 8.
Terminus-2	The wrapper that lets the model use a terminal, edit files, and run tests.
Opus-4.8 / GPT-5.4	The two frontier AI models tested.
golden / reference	The correct answer, or the author's correct solution.
grader / verifier	The automated test that decides pass or fail.
held-out	Hidden test inputs used only for grading — never shown to the model while it works.
post-mortem (analysis.md)	An automatically-written report explaining why each run passed or failed.
budget	The time limit the model had for the task (e.g. 900 s = 15 min).
Overview
1
Opus-4.8
5/8 fail
bytecode-vm-debug
Fixed the obvious bug, never ran a subtraction test → -7 where 7 was right.
2
Opus-4.8
8/8 fail
accrued-interest
Skipped the UK-gilt ex-dividend rule → +1.833791 instead of -0.041209.
3
Opus-4.8
8/8 fail
gnss-log-decode
Decoded bytes perfectly, then used one satellite system's clock rules for all → timestamps ~20 years off.
4
GPT-5.4
5/5 fail
experiment-readout
Used per-session instead of per-user statistics → error bar ~5× too small, called a non-result "significant".
5
GPT-5.4
5/5 fail
legacy-formatter-clone
Tried every known checksum instead of rebuilding the custom one by algebra → every checksum wrong.
The failures in detail
How these line up with the strategies
Each example maps to a solver-playbook winning move and a stumping pattern. The key check: the mistake each strategy predicts is exactly the mistake the runs show — so the strategies come from the real failures, not the other way round.

Example	Main solver move	Also	Pattern	Does the predicted mistake match what really happened?
1 bytecode-vm-debug	#13 keep checking after green	#1	A sample hides it	✅ fixed bug 1, saw 8/8 green, quit in 77–137 s of 900 s without the subtraction test
2 accrued-interest	#9 apply the right convention	#1, #13	A expert knowledge	✅ used the sample's US conventions; skipped the UK ex-dividend rule
3 gnss-log-decode	#6 put on one common footing	#9, #1, #13	E	✅ decoded perfectly, then used one satellite system's clock for all
4 experiment-readout	#7 stats at the right unit	#13	B hidden grading	✅ used per-session stats, not per-user — exactly #7's predicted default
5 legacy-formatter-clone	#4 rebuild, don't guess	#3 (the layout part)	D	✅ tried every known checksum, never rebuilt it — exactly #4's predicted default
Verdict: aligned. Example 5 is listed under both #3 (rebuilding the page layout, which the model got right) and #4 (the checksum, which it got wrong); the failure is the #4 part. Move #13 (keep checking after green) is the common thread across all 5.