#!/usr/bin/env python3
"""Generate environment/data artifacts (run from task/ directory)."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "environment" / "data"
PROGRAMS = DATA / "programs"

IMAGE_MAGIC = 0xA7
ENC_LITTLE = 0x00
ENC_BIG = 0x01

REMOVED_PROGRAMS = ("img-15", "img-17", "call-ret", "jz-skip")

CONTROL_PROFILES = {
    "img-03": "cp_7",
    "img-08": "cp_3",
    "nested-call": "cp_7",
}


def wrap(encoding: int, payload: bytes) -> bytes:
    return bytes([IMAGE_MAGIC, encoding]) + payload


PROGRAMS_SPEC = [
    ("add-basic", ENC_LITTLE, bytes([0, 3, 0, 0, 4, 0, 2, 255])),
    ("div-trunc", ENC_LITTLE, bytes([0, 249, 255, 0, 2, 0, 5, 255])),
    ("img-03", ENC_LITTLE, bytes([0, 1, 0, 0, 0, 0, 9, 3, 0, 99, 0, 255])),
    ("img-06", ENC_BIG, bytes([0, 1, 0, 255])),
    ("img-07", ENC_LITTLE, bytes([0, 1, 0, 0, 0, 0, 5, 255])),
    ("img-08", ENC_LITTLE, bytes([0, 2, 0, 0, 0, 0, 9, 5, 0, 99, 0, 255])),
    ("img-10", ENC_LITTLE, bytes([0, 9, 0, 2, 255])),
    ("img-13", ENC_LITTLE, bytes([11, 255])),
    ("img-14", ENC_LITTLE, bytes([0, 3, 0, 0, 10, 0, 3, 255])),
    ("img-16", ENC_BIG, bytes([0, 2, 0, 255])),
    ("img-19", ENC_LITTLE, bytes([0, 8, 0, 0, 3, 0, 3, 255])),
    ("mul-sub", ENC_LITTLE, bytes([0, 6, 0, 0, 4, 0, 4, 0, 3, 0, 3, 255])),
    ("nested-call", ENC_LITTLE, bytes([10, 6, 0, 10, 0, 255, 10, 3, 0, 2, 0, 0, 3, 0, 11])),
]

OPCODE_BYTES = {
    "PUSH": 0,
    "NEG": 1,
    "ADD": 2,
    "SUB": 3,
    "MUL": 4,
    "DIV": 5,
    "DUP": 6,
    "SWAP": 7,
    "JMP": 8,
    "JZ": 9,
    "CALL": 10,
    "RET": 11,
    "HALT": 255,
}

OPERAND_LAYOUT = {
    "PUSH": [{"width": 2, "signed": True}],
    "JMP": [{"width": 1, "signed": True}],
    "JZ": [{"width": 1, "signed": True}],
    "CALL": [{"width": 1, "signed": True}],
}


def main() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    PROGRAMS.mkdir(parents=True, exist_ok=True)

    catalog_programs = []
    for program_id, encoding, payload in PROGRAMS_SPEC:
        path = f"programs/{program_id}.bc"
        image = wrap(encoding, payload)
        (DATA / path).write_bytes(image)
        entry: dict = {"program_id": program_id, "path": path}
        if program_id in CONTROL_PROFILES:
            entry["control_profile"] = CONTROL_PROFILES[program_id]
        catalog_programs.append(entry)

    for program_id in REMOVED_PROGRAMS:
        stale = PROGRAMS / f"{program_id}.bc"
        if stale.exists():
            stale.unlink()

    for stale_name in (
        "branch_notes.txt",
        "opcode_reference.json",
        "fold_semantics.txt",
    ):
        stale = DATA / stale_name
        if stale.exists():
            stale.unlink()

    stale_notes = DATA / "displacement_notes.txt"
    if stale_notes.exists():
        stale_notes.unlink()

    (DATA / "program_catalog.json").write_text(
        json.dumps({"programs": catalog_programs}, indent=2) + "\n"
    )

    (DATA / "image_format.json").write_text(
        json.dumps(
            {
                "magic_byte": IMAGE_MAGIC,
                "header_bytes": 2,
                "code_offset": 2,
                "immediate_encoding_byte": 1,
                "encodings": {"0": "pack_a", "1": "pack_b"},
            },
            indent=2,
        )
        + "\n"
    )

    (DATA / "opcode_table.json").write_text(
        json.dumps({"opcode_bytes": OPCODE_BYTES}, indent=2) + "\n"
    )

    (DATA / "operand_layout.json").write_text(
        json.dumps({"operand_layout": OPERAND_LAYOUT}, indent=2) + "\n"
    )

    (DATA / "layout_overrides.json").write_text(
        json.dumps(
            {
                "anchor_codes": {
                    "0": "opcode_byte",
                    "1": "post_operand",
                },
                "resumption_codes": {
                    "0": "opcode_byte",
                    "1": "next_instruction",
                },
                "control_profiles": {
                    "cp_3": {
                        "displacement_anchor_code": {
                            "JZ": 0,
                            "CALL": 0,
                        },
                        "resumption_anchor_code": {
                            "CALL": 0,
                        },
                    },
                    "cp_7": {
                        "displacement_anchor_code": {
                            "JZ": 1,
                            "CALL": 1,
                        },
                        "resumption_anchor_code": {
                            "CALL": 1,
                        },
                    },
                },
            },
            indent=2,
        )
        + "\n"
    )

    (DATA / "fold_layout.json").write_text(
        json.dumps(
            {
                "fold_direction_codes": {
                    "0": "mode_a",
                    "1": "mode_b",
                },
                "binary_fold_code": {
                    "SUB": 1,
                },
            },
            indent=2,
        )
        + "\n"
    )

    (DATA / "opcode_behavior.json").write_text(
        json.dumps(
            {
                "PUSH": "materialize immediate",
                "NEG": "invert top cell",
                "ADD": "combine top two cells",
                "SUB": "fold top two cells",
                "MUL": "multiply top two cells",
                "DIV": "fold top two cells with division",
                "DUP": "clone top cell",
                "SWAP": "exchange top two cells",
                "JMP": "redirect execution",
                "JZ": "pop top; redirect when zero",
                "CALL": "record resumption; redirect",
                "RET": "restore resumption",
                "HALT": "stop",
            },
            indent=2,
        )
        + "\n"
    )

    (DATA / "vm_defaults.json").write_text(
        json.dumps(
            {
                "displacement_base": "opcode_byte",
                "default_binary_fold": 0,
            },
            indent=2,
        )
        + "\n"
    )

    (DATA / "interpreter_porting.txt").write_text(
        "Legacy porting note: binary SUB folds as top cell minus the deeper cell.\n"
    )

    (DATA / "precedence.txt").write_text(
        "When data files disagree, layout_overrides.json, fold_layout.json, and "
        "the program catalog govern graded recovery.\n"
        "Catalog control_profile tags select rows from layout_overrides.json "
        "control_profiles.\n"
        "fold_layout.json supplements operand_layout.json for binary folds.\n"
        "Ignore interpreter_porting.txt for stack evaluation.\n"
        "vm_defaults.json supplies baseline parameters when no override applies.\n"
    )

    (DATA / "execution_rules.txt").write_text(
        "Stack cells are signed integers.\n"
        "The operand stack grows toward increasing depth.\n"
        "Report final_stack with the bottom cell first.\n"
        "STACK_UNDERFLOW halts before the faulting opcode mutates the stack.\n"
        "DIV uses truncating division toward zero.\n"
        "DIV pops both operands before testing the divisor.\n"
        "Division by zero aborts the program without pushing a quotient.\n"
        "Program images begin with the header described in image_format.json.\n"
        "Bytecode execution starts at code_offset.\n"
        "Opcode bytes and operand layouts are split across opcode_table.json and operand_layout.json.\n"
        "Baseline VM parameters are in vm_defaults.json; see precedence.txt.\n"
        "Control-transfer behavior is summarized in control_flow.txt.\n"
    )

    (DATA / "immediate_layout.txt").write_text(
        "pack_a two-byte immediates use low-index-first cell order.\n"
        "pack_b two-byte immediates use high-index-first cell order.\n"
    )

    (DATA / "control_flow.txt").write_text(
        "Branch and call opcodes take a one-byte signed displacement operand.\n"
        "RET resumes execution at the most recently recorded resumption index.\n"
    )

    print(f"Wrote {len(PROGRAMS_SPEC)} programs to {DATA}")


if __name__ == "__main__":
    main()
