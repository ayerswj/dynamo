<!-- dynamo-canary GUID a5plco3-inst-001 -->
Publish stack evaluation results for the bytecode corpus under `/app/data/`.

Write `/app/output/program_results.json` as a JSON array sorted by `program_id`. Each record must contain exactly:
- `program_id` (string)
- `final_stack` (array of integers, bottom-first)
- `instructions_executed` (integer count of opcodes dispatched, including the final HALT or faulting opcode)
- `halt_reason` (string; one of `HALT`, `STACK_UNDERFLOW`, `DIVISION_BY_ZERO`, `RET_UNDERFLOW`)

Write `/app/output/evaluation_report.json` with exactly:
- `total_programs` (integer)
- `halted_cleanly` (integer count where `halt_reason` is `HALT`)
- `stack_underflow_halts` (integer count where `halt_reason` is `STACK_UNDERFLOW`)
- `division_by_zero_halts` (integer count where `halt_reason` is `DIVISION_BY_ZERO`)
- `wide_immediate_programs` (integer count of programs whose image header uses pack_b immediate encoding)

Both outputs must be valid JSON and end with a trailing newline.

You have 900 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.
