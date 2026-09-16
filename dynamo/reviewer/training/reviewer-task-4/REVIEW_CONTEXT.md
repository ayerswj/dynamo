# Review Context — reviewer-task-4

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
- **Recorded pass@8 (reference model):** 0 (0/8)

## Author's task proposal (as approved on the platform)

**Category:** Software Engineering

**Sub-Category:** Porting and Migration

**Title:** Stack VM Porting

**Task summary**

Port and evaluate a corpus of stack-machine bytecode images against a split legacy
specification, then publish two JSON artifacts:
`/app/output/program_results.json` (per-program execution results, sorted) and
`/app/output/evaluation_report.json` (aggregate counters). The scenario models real legacy
VM porting work, where the semantics you must reproduce are scattered across many small,
partly overlapping spec files and one obsolete note that must be ignored.

**1. Difficulty**

The VM semantics are split across eleven files — `image_format.json`, `opcode_table.json`,
`operand_layout.json`, `layout_overrides.json`, `fold_layout.json`, `opcode_behavior.json`,
`vm_defaults.json`, `precedence.txt`, `execution_rules.txt`, `immediate_layout.txt`, and
`control_flow.txt`. Getting a program right requires *joining* them correctly: parse each
image per `image_format.json`; join `opcode_table` with `operand_layout` and
`opcode_behavior`; apply the catalog `control_profile` tags against `layout_overrides`
control-profiles and `fold_layout` mode codes **per `precedence.txt`** (cp_3 uses an
opcode-byte JZ/CALL with resumption; cp_7 uses a post-operand JZ/CALL with next-instruction
return; mode_b applies a SUB fold; DIV truncates); and execute a 13-program `pack_b` corpus
including nested CALL/RET, truncating division, and fault halts. A legacy porting note in the
data is deliberately obsolete and must be ignored in favor of `vm_defaults`. Errors are easy
to introduce because the correct behavior for any one program depends on resolving several
files in the right precedence, and every graded field is exact.

**2. Approach (key insight)**

Do not guess the VM; assemble it from the spec. Build the opcode/operand/behavior join once,
resolve each program's `control_profile` through `layout_overrides` and `fold_layout` under
the `precedence.txt` ordering, and honor the two distinct JZ/CALL profiles (cp_3 vs cp_7),
the `mode_b` SUB fold sign, `pack_b` endianness, truncating DIV, and fault-halt semantics.
Then execute each image and emit sorted `program_results` plus the `evaluation_report`
counters. The insight is that every behavior is documented somewhere in the corpus — the work
is composing the split spec correctly and ignoring the obsolete porting note, not inventing
semantics.

**3. Verification**

`pytest` **recomputes** the reference evaluation from `/app/data` at verify time via
`tests/reference_evaluate.py` and compares exact JSON equality on both outputs — nothing is
hardcoded, so fabrication cannot pass and there is no oracle data in the agent environment.
On top of the equality checks there are per-program and per-report-field trap tests (dual JZ
profiles, SUB fold sign, `pack_b` endianness, fault halts — e.g. `add-basic.final_stack ==
[7]`, `div-trunc == [-3]`).

**4. Category and sub-category justification**

Category **Software Engineering**, sub-category **Porting and Migration**: the task ports a
legacy VM's execution semantics from a fragmented specification corpus into a working
evaluator and reconciles conflicting/obsolete spec sources — exactly the reconciliation work
of porting a legacy interpreter to a new host.

---

## Agent-run / eval analysis (reference model)

**Recorded result:** pass@8 = 0/8, all eight genuine (non-timeout) failures; the oracle
scores reward 1.0 and a no-op scores 0.

**What the runs did and where they diverged.** The runs parsed the bytecode images and
assembled a VM by joining the split spec files. The failing runs diverged on
**documented-but-easily-missed** joins: the two control-profile JZ/CALL variants (cp_3's
opcode-byte form with resumption vs cp_7's post-operand form with next-instruction return),
the `mode_b` SUB fold sign, `pack_b` endianness, and truncating-DIV / fault-halt handling.
Every one of those divergences maps to a specific spec file the run under-applied or resolved
against the wrong precedence (`precedence.txt`), or to the obsolete porting note it failed to
ignore — **not** to anything the corpus leaves unstated. The verifier recomputes the
reference from `/app/data` at verify time (`reference_evaluate.compute_reference`) and does
exact JSON equality plus per-program trap assertions, so partial ports fail on the specific
programs they mishandle.

**Signal for review.** This is high, *legitimate* difficulty from correctly composing a large
split specification: instruction, environment, and verifier are aligned, the reference is
recomputed (not hardcoded), no legitimate answer is rejected, and no load-bearing rule is
hidden. The only non-blocking observation is reviewer burden — eleven interlocking spec files
plus a deliberately obsolete note make the task slow to *audit*, but that does not affect the
agent's fairness or the verifier's soundness.
