"""Verifier for the TCP-reassembly forensics task.

Ground truth is recomputed here, at verify time, directly from the same capture
the agent analyzed (/app/data/capture.pcap) - nothing is hardcoded, so the agent
cannot pass by fabricating values. Each test checks one stated success criterion
of /app/output.json against that independently computed reference.
"""
import json
import struct
import hashlib
from pathlib import Path

PCAP = "/app/data/capture.pcap"
OUTPUT = Path("/app/output.json")
SRV_PORT = 4444
SYN, ACK = 0x02, 0x10


# ---------------------------------------------------------------------------
# Independent reference reassembler (does not read the agent's solution):
# validate IPv4+TCP checksums, isolate the client->server direction of the
# port-4444 connection, resolve overlaps last-received-wins by capture order,
# compute offsets mod 2^32 (sequence wrap).
# ---------------------------------------------------------------------------
def _parse_pcap(path):
    with open(path, "rb") as f:
        gh = f.read(24)
        (magic,) = struct.unpack("<I", gh[:4])
        endian = "<" if magic == 0xA1B2C3D4 else ">"
        (linktype,) = struct.unpack(endian + "I", gh[20:24])
        while True:
            rh = f.read(16)
            if len(rh) < 16:
                return
            _, _, incl, _ = struct.unpack(endian + "IIII", rh)
            yield f.read(incl), linktype


def _ones(data):
    if len(data) % 2:
        data += b"\x00"
    s = sum(struct.unpack("!%dH" % (len(data) // 2), data))
    s = (s & 0xFFFF) + (s >> 16)
    s = (s & 0xFFFF) + (s >> 16)
    return s & 0xFFFF


def _ip_tcp(frame, linktype):
    if linktype != 1 or len(frame) < 14:
        return None
    if struct.unpack("!H", frame[12:14])[0] != 0x0800:
        return None
    o = 14
    ihl = (frame[o] & 0x0F) * 4
    if frame[o + 9] != 6:
        return None
    ip_hdr = frame[o:o + ihl]
    src = ".".join(str(b) for b in frame[o + 12:o + 16])
    dst = ".".join(str(b) for b in frame[o + 16:o + 20])
    total_len = struct.unpack("!H", frame[o + 2:o + 4])[0]
    seg = frame[o + ihl:o + total_len]
    if len(seg) < 20:
        return None
    sport, dport, seq, _ack = struct.unpack("!HHII", seg[:12])
    data_off = (seg[12] >> 4) * 4
    flags = seg[13]
    payload = seg[data_off:]
    ip_ok = _ones(ip_hdr) == 0xFFFF
    pseudo = frame[o + 12:o + 20] + b"\x00\x06" + struct.pack("!H", len(seg))
    tcp_ok = _ones(pseudo + seg) == 0xFFFF
    return dict(src=src, dst=dst, sport=sport, dport=dport, seq=seq, flags=flags,
                payload=payload, valid=(ip_ok and tcp_ok))


def _reference():
    pkts = [p for p in (_ip_tcp(fr, lt) for fr, lt in _parse_pcap(PCAP)) if p]
    client = server = isn = None
    for p in pkts:
        if (p["dport"] == SRV_PORT and (p["flags"] & SYN) and not (p["flags"] & ACK)
                and p["valid"]):
            client, server, isn = (p["src"], p["sport"]), (p["dst"], p["dport"]), p["seq"]
            break
    assert client is not None, "reference could not find a valid exfil SYN"
    base = (isn + 1) & 0xFFFFFFFF
    buf = {}
    for p in pkts:
        if (p["src"], p["sport"]) != client or (p["dst"], p["dport"]) != server:
            continue
        if not p["payload"] or not p["valid"]:
            continue
        off = (p["seq"] - base) & 0xFFFFFFFF
        for i, b in enumerate(p["payload"]):
            buf[off + i] = b  # last-received-wins, capture order
    hi = max(buf)
    assert all(i in buf for i in range(hi + 1)), "reference stream has a gap"
    stream = bytes(buf[i] for i in range(hi + 1))
    marker = b"SESSION-KEY: "
    idx = stream.find(marker)
    key = stream[idx + len(marker):idx + len(marker) + 32].decode("ascii")
    return {
        "connection": "%s:%d -> %s:%d" % (client[0], client[1], server[0], server[1]),
        "stream_length": len(stream),
        "stream_sha256": hashlib.sha256(stream).hexdigest(),
        "session_key": key,
    }


REF = _reference()


def _load():
    assert OUTPUT.exists(), "/app/output.json was not created"
    return json.loads(OUTPUT.read_text())


def _norm_conn(s):
    # tolerate arrow/whitespace variation: "a:1 -> b:2", "a:1->b:2", etc.
    return " ".join(str(s).replace("->", " ").split())


# ---------------------------------------------------------------------------
# One test per success criterion.
# ---------------------------------------------------------------------------
def test_output_schema():
    """/app/output.json exists, is valid JSON, and has the four required keys."""
    data = _load()
    assert {"connection", "stream_length", "stream_sha256", "session_key"} <= set(data)


def test_connection_identified():
    """`connection` is the exfil 4-tuple (correct flow + active-opener direction)."""
    data = _load()
    assert _norm_conn(data["connection"]) == _norm_conn(REF["connection"]), (
        f"expected {REF['connection']!r}, got {data['connection']!r}"
    )


def test_stream_length():
    """`stream_length` equals the reassembled client->server byte count."""
    data = _load()
    assert int(data["stream_length"]) == REF["stream_length"]


def test_session_key():
    """`session_key` is the delivered last-received-wins value (valid segments only)."""
    data = _load()
    assert str(data["session_key"]).lower() == REF["session_key"].lower(), (
        f"expected delivered key {REF['session_key']!r}, got {data['session_key']!r}"
    )


def test_stream_sha256():
    """`stream_sha256` matches the SHA-256 of the correctly reassembled stream."""
    data = _load()
    assert str(data["stream_sha256"]).lower() == REF["stream_sha256"].lower()
