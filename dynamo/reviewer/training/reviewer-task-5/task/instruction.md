A packet capture is at `/app/data/capture.pcap`. On the single TCP connection whose
server side is port 4444, reconstruct the application-layer byte stream that the
server's TCP stack delivered to the listening application from the client (the peer
that opened the connection with the initial SYN). Consider only data flowing from the
client to that server, from the first client data byte through the last, with no gaps.
Reconstruct the bytes the server's TCP stack actually delivered to the application.
Write your result to `/app/output.json`.

Where the same position in the delivered stream is covered by more than one segment
carrying different bytes, the application receives the bytes from the segment that
appears latest in the capture.

Write `/app/output.json` as a single JSON object with exactly these keys:

- `connection`: the connection four-tuple as the string
  `"<client_ip>:<client_port> -> <server_ip>:<server_port>"`, where the client is the
  peer that sent the initial SYN.
- `stream_length`: integer number of bytes in the reconstructed client-to-server stream.
- `stream_sha256`: lowercase hex SHA-256 of the reconstructed client-to-server stream bytes.
- `session_key`: the 32 characters that immediately follow the literal text
  `SESSION-KEY: ` in the reconstructed client-to-server stream.

Do not modify `/app/data/capture.pcap`.

You have 3600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.
