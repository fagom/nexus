## Decisions and trade-offs

- **TCP or UDP:** TCP gives ordering and retransmission and stalls the stream on a lost packet; UDP leaves reliability to you, which suits live media where a late packet is useless.
- **HTTP/2 or HTTP/3:** multiplexing over one TCP connection still blocks on packet loss; QUIC separates streams and sets up faster, and some networks block UDP.
- **Binary or text formats:** compact schemas save bytes and CPU and need tooling to read.

## How it fails

Idle connections are dropped silently by load balancers and NAT devices, and the next request on them hangs until a timeout. Clients that cache a DNS answer for the life of the process keep calling a removed server. A new connection per request can exhaust the client's available ports under load. Retransmissions on a lossy link look like random slowness.

## In production

Set connect, read and idle timeouts explicitly, and make keep-alive intervals shorter than those of the devices in between. Re-resolve names periodically. Encrypt everything in transit. Monitor new connections per second, handshake time and retransmission rate; a sudden rise in new connections often means pooling has broken. Test with added latency and packet loss, because behaviour on a perfect local network proves little.
