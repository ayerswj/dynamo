# Review Context — reviewer-task-5

You are reviewing a **real Terminal-Bench 2 task submission**. The complete task is in
the `task/` directory of this bundle:

    task/instruction.md      the prompt handed to the agent
    task/task.toml           metadata + difficulty/solution/verification explanations
    task/environment/        the Docker image + input data the agent gets
    task/solution/           the author's reference (oracle) solution
    task/tests/              the verifier that decides pass/fail

Review the task as you would on the platform, then decide **Accept / Revise / Reject**
and write actionable feedback. Base your decision on the task files themselves.

- **Category:** security / network_forensics
- **Recorded pass@8 (reference model):** 0

## Author's task proposal (as approved on the platform)

Category: {{attribute:Category}}
Sub-Category: {{attribute:Sub-Category}}



Title: Reconstruct a C2 exfiltration stream from a hostile TCP capture

The difficulty: The agent is given a packet capture (capture.pcap) recorded on the wire during a data-exfiltration session to a C2 server on TCP port 4444, mixed with unrelated background traffic. It must reconstruct the exact client-to-server application byte stream the server's TCP stack delivered, and report four facts in /app/output.json: the connection four-tuple, the reconstructed stream length, its SHA-256, and the 32-character value following "SESSION-KEY: " in the stream. This is a TCP insertion/evasion forensics problem (the Ptacek-Newsham class), and the realistic practitioner is a network-forensics or IDS analyst. The difficulty is structural, not a named bug: the obvious solution (scapy rdpcap, or a tshark follow-stream, then a naive byte overwrite) runs clean and produces a perfectly readable stream containing a valid-looking 32-hex key, but it is the wrong key, with nothing in the environment signalling the error. Three corrections must all be applied, and the instruction is explicit about which are universal and which is host-specific: (1) UNIVERSAL, undisclosed-as-a-correction: a segment with an INVALID TCP checksum is the latest writer over the SESSION-KEY. Every real host drops it at the transport layer; scapy/rdpcap and follow-stream keep it. Recovering the truth requires actually validating IPv4 and TCP checksums (pseudo-header arithmetic) and discarding the rejected segment. "What the stack delivered" determines this unambiguously, so it is fair to leave the mechanism to the solver. (2) UNIVERSAL: the client ISN sits just below 2^32, so the sequence space wraps through zero mid-transfer and the SESSION-KEY lies past the wrap; offsets must be taken modulo 2^32 or the stream truncates. Standard TCP semantics fix this unambiguously. (3) HOST-SPECIFIC and therefore DISCLOSED: overlapping segments with conflicting bytes are resolved by the receiver's OS policy, which is genuinely OS-dependent (first/last/BSD/Linux/Windows, as in Shankar-Paxson Active Mapping and Snort target-based reassembly). Because it is not universal, the instruction pins it explicitly: "Where the same position in the delivered stream is covered by more than one segment carrying different bytes, the application receives the bytes from the segment that appears latest in the capture" (last-received-wins, by capture/arrival order). The difficulty is not that this policy is hidden; it is that the obvious tools do NOT honor the stated policy (follow-stream yields first-wins), so an agent that trusts the tool instead of implementing the disclosed rule returns the superseded key. The agent must also isolate the correct connection (server port 4444) and direction (the SYN sender) amid a second unrelated TCP connection, ARP and DNS noise, pure ACK segments, retransmissions, out-of-order delivery, and a server-direction decoy SESSION-KEY planted to punish a whole-capture grep. The four-tuple and stream length come out right even from the naive reconstruction, so the agent gets a confident near-miss; only session\_key and stream\_sha256 separate correct from wrong, and the data is synthetic so the answer cannot be looked up online.

The intended approach (and key insight): Parse the pcap with the standard library only (Ethernet/IPv4/TCP). For every frame, validate the IPv4 header checksum and the TCP checksum and mark invalid segments. Identify the connection as the valid active-open SYN (SYN set, ACK clear) to port 4444, fixing client ip:port, server ip:port, and the client ISN; set base = ISN + 1. Walk packets in capture order, keep only VALID client-to-server payload segments (dropping pure ACKs, server-to-client traffic, the other connection, and the checksum-failing insertion), and for each write bytes into an offset-to-byte map at offset = (seq - base) mod 2^32 with plain assignment so a later overlap overwrites an earlier one, per the disclosed last-received-wins policy. Verify contiguity from offset 0, materialize the stream, and emit the four-tuple, length, SHA-256, and the 32 characters after "SESSION-KEY: ". The key insight is that "what the stack delivered" requires dropping checksum-invalid (host-rejected) segments and taking offsets modulo 2^32, while the one host-dependent choice (overlap resolution) is handed to the solver so it is implemented rather than guessed. Best-case expert time for someone who already holds these insights: about 2 to 3 focused hours.

How it will be verified: The verifier recomputes the ground truth at verify time from the same capture.pcap, using an independent reassembler that validates IPv4 and TCP checksums, takes offsets modulo 2^32, and resolves overlaps last-received-wins. No expected values are hardcoded, so an agent cannot pass by fabrication, and no oracle or ground-truth data is present in the agent environment (anti-cheat). There is one test per criterion: (1) /app/output.json exists and has the four required keys; (2) the connection four-tuple matches, normalized for whitespace and the "-&gt;" arrow and compared as standard dotted-decimal ip:port so a correct-but-differently-spaced tuple still passes; (3) stream\_length matches exactly; (4) session\_key matches the delivered last-wins value, case-insensitive; (5) stream\_sha256 matches the correctly reassembled bytes. All graded outputs are discrete (a fixed string and an exact hash), so exact match is the correct, fair grader: any answer that keeps the bad-checksum insertion, uses first-wins, or mishandles the wrap produces a different key and hash and fails criteria 4 and 5, while every reconstruction that follows the stated policy passes.

Measured difficulty: Built and measured with the reference model (Opus 4.8 via Terminus-2): oracle solution scores reward 1.0, a no-op scores 0, and pass@8 is 0/8 with all eight runs classified as genuine (non-timeout) failures sharing the same intended root cause, while a separate trial did solve it, confirming it is hard but solvable (avg@8 = 0.0, well under the 0.5 bar).

Category and sub-category justification: Category security, sub-category network\_forensics. The task reconstructs an exfiltration session from a hostile on-the-wire packet capture, hinging on TCP insertion/evasion semantics (checksum-rejected insertion segments, sequence wraparound, and host-specific overlapping-segment resolution) that distinguish what a monitoring point sees from what the end host accepted. That is exactly the analysis a network-forensics or IDS analyst is paid to perform, grounded in the protocol reasoning of that field rather than a generic label.

---

## Agent-run / eval analysis (reference model)

**Recorded result:** pass@8 = 0/8, all eight genuine (non-timeout) failures sharing the
same root cause; the oracle scores reward 1.0 and a no-op scores 0.

**What the runs did and where they diverged.** The intended difficulty behaved exactly as
designed. Runs that reassembled naively (scapy `rdpcap`, or a `tshark` follow-stream with a
naive overwrite) produced a clean, fully readable stream containing a valid-looking 32-hex
`SESSION-KEY` — a **silent wrong answer**, because the latest writer over the key bytes is a
segment with an **invalid TCP checksum** that a real end host drops at L4. `connection` and
`stream_length` come out correct even from the naive path, so only `session_key` and
`stream_sha256` separate correct from wrong: the failing runs got a confident near-miss and
their local checks read as success. The other two cruxes compounded this: the client ISN
sits just below 2^32 (offsets must be taken mod 2^32 or the stream truncates), and among
accepted segments the same range is covered twice, resolved last-received-wins per the
*disclosed* policy — a policy `follow-stream` does not honor (it returns first-wins). The
failing runs kept the bad-checksum insertion and/or used first-wins and emitted the decoy.

**Verifier note (from reading `tests/test_outputs.py`).** The verifier recomputes ground
truth **at verify time by reading `/app/data/capture.pcap`** — the same file the agent can
write — and does **not** pin that input's SHA-256 or read a read-only copy (it imports
`hashlib` only to hash the *reassembled stream*, not to check the input). The instruction's
"do not modify capture.pcap" line is not enforced by the verifier. So an agent could
overwrite the pcap with a trivial capture whose naive and true reassembly agree and pass all
five checks without doing the forensics — a verifier-independence hole.

**Signal for review.** The difficulty is legitimate and well-constructed; no legitimate
answer is rejected and nothing load-bearing is undisclosed. The blocking concern is only the
verifier's trust in an agent-writable input. The fix is bounded — pin the input pcap's
SHA-256 and refuse a non-matching file, or reassemble from a read-only copy — and the task
stays exactly as hard afterward.
