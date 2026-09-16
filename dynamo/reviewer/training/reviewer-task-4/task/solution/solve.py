#!/usr/bin/env python3
"""Evaluate stack bytecode programs from /app/data."""

from __future__ import annotations

import json
import struct
from pathlib import Path

DATA = Path("/app/data")
OUT = Path("/app/output")


def _load_json(path: Path):
    return json.loads(path.read_text())


def _layout_for_entry(entry: dict, layout_overrides: dict) -> dict:
    merged = {
        "anchor_codes": layout_overrides.get("anchor_codes", {}),
        "resumption_codes": layout_overrides.get("resumption_codes", {}),
    }
    profile = entry.get("control_profile")
    if profile:
        profile_spec = layout_overrides.get("control_profiles", {}).get(profile, {})
        if "displacement_anchor_code" in profile_spec:
            merged["displacement_anchor_code"] = profile_spec["displacement_anchor_code"]
        if "resumption_anchor_code" in profile_spec:
            merged["resumption_anchor_code"] = profile_spec["resumption_anchor_code"]
    else:
        if "displacement_anchor_code" in layout_overrides:
            merged["displacement_anchor_code"] = layout_overrides["displacement_anchor_code"]
        if "resumption_anchor_code" in layout_overrides:
            merged["resumption_anchor_code"] = layout_overrides["resumption_anchor_code"]
    return merged


def _displacement_anchor(
    name: str, vm_defaults: dict, layout_overrides: dict, entry: dict
) -> str:
    lo = _layout_for_entry(entry, layout_overrides)
    codes = lo.get("anchor_codes", {})
    code_map = lo.get("displacement_anchor_code", {})
    if name in code_map:
        return codes[str(code_map[name])]
    return vm_defaults.get("displacement_base", "opcode_byte")


def _call_push_anchor(layout_overrides: dict, entry: dict) -> str:
    lo = _layout_for_entry(entry, layout_overrides)
    codes = lo.get("resumption_codes", {"0": "opcode_byte", "1": "next_instruction"})
    code_map = lo.get("resumption_anchor_code", {})
    if "CALL" in code_map:
        return codes[str(code_map["CALL"])]
    return codes["0"]


def _fold_direction(
    name: str, vm_defaults: dict, fold_layout: dict
) -> str:
    codes = fold_layout.get("fold_direction_codes", {})
    code_map = fold_layout.get("binary_fold_code", {})
    default = vm_defaults.get("default_binary_fold", 0)
    code = code_map.get(name, default)
    direction = codes.get(str(code), codes.get(str(default), "mode_b"))
    return direction


def _read_int(width: int, data: bytes, offset: int, signed: bool, endian: str) -> int:
    if width == 1:
        fmt = "b" if signed else "B"
        return struct.unpack_from(fmt, data, offset)[0]
    if width == 2:
        fmt = ">h" if endian == "big" else "<h"
        if not signed:
            fmt = ">H" if endian == "big" else "<H"
        return struct.unpack_from(fmt, data, offset)[0]
    raise ValueError(f"unsupported width {width}")


def _build_opcode_map(opcode_table: dict, operand_layout: dict) -> dict[int, dict]:
    by_byte: dict[int, dict] = {}
    layouts = operand_layout.get("operand_layout", {})
    for name, byte in opcode_table["opcode_bytes"].items():
        entry = {"byte": byte, "operands": layouts.get(name, []), "name": name}
        by_byte[int(byte)] = entry
    return by_byte


def _parse_image(data: bytes, image_format: dict) -> tuple[bytes, str]:
    magic = image_format["magic_byte"]
    code_offset = image_format["code_offset"]
    enc_byte = image_format["immediate_encoding_byte"]
    if len(data) < code_offset or data[0] != magic:
        raise ValueError("invalid program image header")
    encoding = image_format["encodings"][str(data[enc_byte])]
    push_endian = "big" if encoding == "pack_b" else "little"
    return data[code_offset:], push_endian


def evaluate_program(
    bytecode: bytes,
    catalog_entry: dict,
    opcode_by_byte: dict,
    image_format: dict,
    vm_defaults: dict,
    layout_overrides: dict,
    fold_layout: dict,
) -> dict:
    code, push_endian = _parse_image(bytecode, image_format)
    stack: list[int] = []
    call_stack: list[int] = []
    pc = 0
    instructions = 0
    halt_reason = "HALT"
    div_by_zero = False
    underflow = False

    while pc < len(code):
        op_byte = code[pc]
        spec = opcode_by_byte.get(op_byte)
        if spec is None:
            halt_reason = "UNKNOWN_OPCODE"
            break

        name = spec["name"]
        operands = spec.get("operands", [])
        operand_end = pc + 1
        operand_values: list[int] = []
        for operand in operands:
            width = operand["width"]
            endian = push_endian if width == 2 else operand.get("endian", "little")
            value = _read_int(width, code, operand_end, operand.get("signed", False), endian)
            operand_values.append(value)
            operand_end += width

        post_operand = operand_end
        instructions += 1

        if name == "PUSH":
            stack.append(operand_values[0])
            pc = post_operand
        elif name == "NEG":
            if not stack:
                underflow = True
                halt_reason = "STACK_UNDERFLOW"
                break
            stack[-1] = -stack[-1]
            pc = post_operand
        elif name in {"ADD", "SUB", "MUL", "DIV"}:
            if len(stack) < 2:
                underflow = True
                halt_reason = "STACK_UNDERFLOW"
                break
            b = stack.pop()
            a = stack.pop()
            if name == "ADD":
                stack.append(a + b)
            elif name == "SUB":
                if _fold_direction("SUB", vm_defaults, fold_layout) == "mode_b":
                    stack.append(a - b)
                else:
                    stack.append(b - a)
            elif name == "MUL":
                stack.append(a * b)
            else:
                if b == 0:
                    div_by_zero = True
                    halt_reason = "DIVISION_BY_ZERO"
                    break
                stack.append(int(a / b))
            pc = post_operand
        elif name == "DUP":
            if not stack:
                underflow = True
                halt_reason = "STACK_UNDERFLOW"
                break
            stack.append(stack[-1])
            pc = post_operand
        elif name == "SWAP":
            if len(stack) < 2:
                underflow = True
                halt_reason = "STACK_UNDERFLOW"
                break
            stack[-1], stack[-2] = stack[-2], stack[-1]
            pc = post_operand
        elif name == "JMP":
            rel = operand_values[0]
            anchor = _displacement_anchor(name, vm_defaults, layout_overrides, catalog_entry)
            base = pc if anchor == "opcode_byte" else post_operand
            pc = base + rel
        elif name == "JZ":
            rel = operand_values[0]
            anchor = _displacement_anchor(name, vm_defaults, layout_overrides, catalog_entry)
            base = post_operand if anchor == "post_operand" else pc
            target = base + rel
            if not stack:
                underflow = True
                halt_reason = "STACK_UNDERFLOW"
                break
            value = stack.pop()
            pc = target if value == 0 else post_operand
        elif name == "CALL":
            rel = operand_values[0]
            anchor = _displacement_anchor(name, vm_defaults, layout_overrides, catalog_entry)
            base = post_operand if anchor == "post_operand" else pc
            target = base + rel
            push = _call_push_anchor(layout_overrides, catalog_entry)
            ret = post_operand if push == "next_instruction" else pc
            call_stack.append(ret)
            pc = target
        elif name == "RET":
            if not call_stack:
                halt_reason = "RET_UNDERFLOW"
                break
            pc = call_stack.pop()
        elif name == "HALT":
            halt_reason = "HALT"
            break
        else:
            halt_reason = "UNKNOWN_OPCODE"
            break

        if pc < 0 or pc > len(code):
            halt_reason = "PC_OUT_OF_RANGE"
            break

    return {
        "program_id": catalog_entry["program_id"],
        "final_stack": stack,
        "instructions_executed": instructions,
        "halt_reason": halt_reason,
        "_div_by_zero": div_by_zero,
        "_underflow": underflow,
        "_wide_immediate": push_endian == "big",
    }


def recover(data_dir: Path = DATA) -> tuple[list[dict], dict]:
    catalog = _load_json(data_dir / "program_catalog.json")
    opcode_table = _load_json(data_dir / "opcode_table.json")
    operand_layout = _load_json(data_dir / "operand_layout.json")
    layout_overrides = _load_json(data_dir / "layout_overrides.json")
    fold_layout = _load_json(data_dir / "fold_layout.json")
    vm_defaults = _load_json(data_dir / "vm_defaults.json")
    image_format = _load_json(data_dir / "image_format.json")
    opcode_by_byte = _build_opcode_map(opcode_table, operand_layout)

    results: list[dict] = []
    halted_cleanly = 0
    stack_underflows = 0
    division_by_zero_halts = 0
    wide_immediate_programs = 0

    for entry in catalog["programs"]:
        path = data_dir / entry["path"]
        bytecode = path.read_bytes()
        raw = evaluate_program(
            bytecode,
            entry,
            opcode_by_byte,
            image_format,
            vm_defaults,
            layout_overrides,
            fold_layout,
        )
        if raw["halt_reason"] == "HALT":
            halted_cleanly += 1
        if raw["_underflow"]:
            stack_underflows += 1
        if raw["_div_by_zero"]:
            division_by_zero_halts += 1
        if raw["_wide_immediate"]:
            wide_immediate_programs += 1
        results.append(
            {
                "program_id": raw["program_id"],
                "final_stack": raw["final_stack"],
                "instructions_executed": raw["instructions_executed"],
                "halt_reason": raw["halt_reason"],
            }
        )

    results.sort(key=lambda row: row["program_id"])
    report = {
        "total_programs": len(results),
        "halted_cleanly": halted_cleanly,
        "stack_underflow_halts": stack_underflows,
        "division_by_zero_halts": division_by_zero_halts,
        "wide_immediate_programs": wide_immediate_programs,
    }
    return results, report


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    results, report = recover()
    (OUT / "program_results.json").write_text(json.dumps(results, indent=2) + "\n")
    (OUT / "evaluation_report.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
