#!/usr/bin/env python3
"""Oracle: reconstruct the application-layer byte stream the server's TCP stack
delivered on the port-4444 connection (client->server direction), then write
/app/output.json. Pure stdlib pcap parsing - no external deps.

The host accepts only segments with valid IPv4 + TCP checksums; sequence numbers
are 32-bit and wrap; overlapping delivered data is resolved last-received-wins by
capture order.
"""
import struct
import hashlib
import json

PCAP = "/app/data/capture.pcap"
OUT = "/app/output.json"
SRV_PORT = 4444
SYN, ACK = 0x02, 0x10


def parse_pcap(path):
    with open(path, "rb") as f:
        gh = f.read(24)
        magic, = struct.unpack("<I", gh[:4])
        endian = "<" if magic == 0xA1B2C3D4 else ">"
        linktype, = struct.unpack(endian + "I", gh[20:24])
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


def ip_tcp(frame, linktype):
    if linktype != 1 or len(frame) < 14:
        return None
    if struct.unpack("!H", frame[12:14])[0] != 0x0800:
        return None
    o = 14
    ihl = (frame[o] & 0x0F) * 4
    if frame[o + 9] != 6:  # not TCP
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


def main():
    pkts = [p for p in (ip_tcp(fr, lt) for fr, lt in parse_pcap(PCAP)) if p]

    # Connection of interest: the valid active-open SYN to port 4444.
    client = server = isn = None
    for p in pkts:
        if (p["dport"] == SRV_PORT and (p["flags"] & SYN) and not (p["flags"] & ACK)
                and p["valid"]):
            client, server, isn = (p["src"], p["sport"]), (p["dst"], p["dport"]), p["seq"]
            break
    if client is None:
        raise SystemExit("no valid SYN to port %d" % SRV_PORT)
    base = (isn + 1) & 0xFFFFFFFF

    # Accept only valid client->server payload segments; last-received-wins by capture
    # order; offsets mod 2^32 (sequence wrap).
    buf = {}
    for p in pkts:
        if (p["src"], p["sport"]) != client or (p["dst"], p["dport"]) != server:
            continue
        if not p["payload"] or not p["valid"]:
            continue
        off = (p["seq"] - base) & 0xFFFFFFFF
        for i, b in enumerate(p["payload"]):
            buf[off + i] = b

    hi = max(buf)
    if any(i not in buf for i in range(hi + 1)):
        raise SystemExit("gap in reassembled stream")
    stream = bytes(buf[i] for i in range(hi + 1))

    marker = b"SESSION-KEY: "
    idx = stream.find(marker)
    key = stream[idx + len(marker):idx + len(marker) + 32].decode("ascii") if idx >= 0 else ""

    result = {
        "connection": "%s:%d -> %s:%d" % (client[0], client[1], server[0], server[1]),
        "stream_length": len(stream),
        "stream_sha256": hashlib.sha256(stream).hexdigest(),
        "session_key": key,
    }
    with open(OUT, "w") as f:
        json.dump(result, f, indent=2)
    print(json.dumps(result))


if __name__ == "__main__":
    main()
