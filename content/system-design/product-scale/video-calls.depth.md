## Decisions and trade-offs

- **Mesh, forwarding unit or mixer:** forwarding scales to medium groups without re-encoding.
- **Several quality layers** from each sender cost upload bandwidth and let receivers choose.
- **Latency over completeness:** drop late packets.

## How it fails

Restrictive networks block UDP and calls fail without a relay. One participant's poor link degrades everyone if quality is not per receiver. A media server dies and the call must reconnect elsewhere. Relay traffic is expensive and grows unnoticed.

## In production

Measure join success, time to first frame, packet loss, jitter and freezes per participant. Keep relays in several regions, encrypt media, authorise who may join and record consent for recording.
