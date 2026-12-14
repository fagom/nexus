## Decisions and trade-offs

- **Where to terminate TLS:** at the edge for short handshakes and caching, with traffic re-encrypted inwards if the internal network is not trusted.
- **New connection or reuse:** keeping connections alive and pooling them removes handshake round trips, at the cost of idle memory and uneven load across servers.
- **How much at the edge:** caching and redirects near the user cut latency; logic there is harder to deploy and debug.

## How it fails

Each hop has its own failure. DNS records with long expiry keep sending users to a dead address. An expired certificate stops everything at once, though nothing in the application changed. A full connection queue shows up as timeouts rather than errors. A slow database makes the web servers look broken, because their threads are all waiting. Debug by finding the hop where time stops, not by restarting the layer that complained.

## In production

Give every hop a timeout shorter than the one outside it, and pass a request id through all of them so one slow page can be traced. Automate certificate renewal and alert well before expiry. Measure latency at the client too: server timings omit DNS, connection setup and the network, which for a distant mobile user can be most of the wait. For cost, watch bytes leaving your network, which providers usually charge for.
