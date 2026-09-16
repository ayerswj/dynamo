"""Grade the encoded batch against the reference token-id sequences a correct
tokenizer produces from this exact vocabulary and batch. The reference is baked
into the verifier image and never visible to the agent. Each input is keyed by
its input_id; each value is the flat list of ids, with the begin/end special
tokens inline when the input is flagged. The match is exact, id for id, with no
tolerance."""

import json
from pathlib import Path

PRODUCED = Path("/app/token_ids.json")
EXPECTED = Path(__file__).parent / "data" / "expected_token_ids.json"


def _produced():
    return json.loads(PRODUCED.read_text())


def _expected():
    return json.loads(EXPECTED.read_text())


def test_output_exists():
    """The run produced /app/token_ids.json as a JSON object."""
    assert PRODUCED.exists(), "/app/token_ids.json was not written"
    assert isinstance(_produced(), dict), "/app/token_ids.json must be a JSON object"


def test_keys_match():
    """One id sequence per input_id, exactly the ids in the batch."""
    got = set(_produced().keys())
    want = set(_expected().keys())
    missing = sorted(want - got)
    extra = sorted(got - want)
    assert not missing and not extra, f"missing={missing[:5]} extra={extra[:5]}"


def test_sequences_match():
    """Every id sequence matches the reference exactly, in order."""
    got = _produced()
    want = _expected()
    wrong = [k for k in want if got.get(k) != want[k]]
    assert not wrong, f"{len(wrong)} id sequences are wrong, e.g. " + "; ".join(
        f"{k}: got {got.get(k)!r} want {want[k]!r}" for k in sorted(wrong)[:5]
    )
