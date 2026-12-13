## Questions to ask first

What meeting sizes, which platforms, is recording or end-to-end encryption required, and where are participants located?

## Requirements

"Design Zoom / Meet." Unlike most systems, late data is useless data, so the design chooses differently from the ground up.

**Functional:** multi-party audio and video, screen share, join by link, chat, recording.

**Non-functional:** end-to-end delay ideally under about 200 ms; survives packet loss and varying bandwidth; large meetings; global users.

## Numbers

A 720p stream is about 1.5 Mbps, audio about 40 kbps. In a full mesh with 10 participants, each sends nine copies: 13.5 Mbps upload. Mesh stops working around four people. With a forwarding server, each sends **once** and receives only what is shown. A server forwarding a 100-person meeting at 9 visible tiles pushes about 100 × 9 × 0.3 Mbps ≈ 270 Mbps: bandwidth and packet rate, not CPU, size the fleet.

## Three topologies

| Topology | How | Trade |
|---|---|---|
| Mesh | peers send to each other | no server, poor beyond a few |
| **SFU** | server forwards selected streams | cheap, scalable, the usual choice |
| MCU | server decodes and mixes | low client load, very costly, adds delay |

## API and data model

```
POST /meetings                      → {meeting_id, join_url}
WS   /signal/{meeting_id}           offer/answer (SDP), ICE candidates, mute, subscribe
media: RTP/SRTP over UDP
meeting(id, host, region, sfu_id)   participant(meeting_id, user, tracks[])
```

Signalling is ordinary reliable traffic; media is not.

## Architecture

A signalling service sets up sessions and picks a media server near the participants. Clients send media to the **SFU** (selective forwarding unit), which forwards to subscribers. STUN discovers public addresses; **TURN** relays when firewalls block direct UDP, at real bandwidth cost.

## Deep dive 1: why UDP

TCP retransmits and delivers in order, so one lost packet stalls everything behind it. Media prefers to skip. WebRTC uses RTP over UDP with its own recovery: **forward error correction** for some redundancy, selective retransmission when the round trip is short enough, packet loss concealment for audio, and a **jitter buffer** that trades a little delay for smoothness.

## Deep dive 2: adapting to each receiver

Participants have different bandwidth. Either:

- **Simulcast:** the sender uploads several resolutions; the SFU picks one per receiver.
- **Scalable coding (SVC):** one layered stream; the SFU drops layers.

The SFU estimates each receiver's bandwidth from feedback and switches. It never transcodes, which is why it stays cheap. Send high resolution only for the active speaker and pinned tiles, thumbnails for the rest, nothing for tiles off screen.

## Deep dive 3: large meetings and many regions

Participants in a meeting connect to their nearest SFU, and SFUs **cascade** over your backbone: each stream crosses the ocean once. For thousands of viewers, only speakers are on the low-latency path; the audience receives a mixed or segmented stream with a few seconds' delay.

Audio: forward only the few loudest speakers.

## Deep dive 4: placement and failure

Assign a meeting to the least-loaded healthy server in the right region; Discord describes this for voice, with service discovery tracking health and load, and moving a community to another server when one fails. State on a media server is soft, so recovery is **reconnect and renegotiate** within a couple of seconds. Drain servers before deploys rather than killing meetings.

## A call, end to end

1. Join request; authorisation; the service picks an SFU.
2. Exchange of session descriptions and candidates.
3. Encrypted transport is established; media flows.
4. The client subscribes to the tracks it is displaying; the SFU forwards the right layer of each.
5. Feedback adjusts bitrates continuously.

## Failure modes, rollout and cost

| Failure | Effect | Response |
|---|---|---|
| SFU dies | brief freeze | reconnect to a new one |
| UDP blocked | cannot connect | TURN over TCP/TLS |
| Network loss | choppy | FEC, lower bitrate, audio first |
| Region overload | poor quality | spill to a neighbour |

Measure join success, time to first frame, freeze ratio and audio quality, split by network type. Cost is egress; lower resolutions, fewer streams and regional peering are the levers. Recording runs as a separate subscriber so it cannot degrade the call.

## Going deeper: congestion control

Each receiver sends feedback about packet arrival times and loss. The server estimates available bandwidth: rising delay signals a filling queue before packets drop, so react to delay, not only loss. Budget the estimate across streams: audio first, then the active speaker, then thumbnails; when it shrinks, lower layers or pause video entirely. Recover slowly to avoid oscillating.

A new subscriber cannot decode mid-stream, so the server requests a **keyframe** from the sender. In a large meeting, many simultaneous joins would cause a keyframe storm, so rate limit and cache the latest one.

## Recording, captions and features

Each is another participant: a service that subscribes to streams, mixes or transcribes, and writes to storage. Keeping them outside the forwarding path means a slow transcription model cannot delay anyone's audio. With end-to-end encryption these services need keys, which is a product decision to state openly.

## Operating quality

Collect per-call statistics from clients: round trip, loss, jitter, resolution received, freezes. Aggregate by network, region and client version; most "the product is bad" reports are one network or one release. Route around poor paths by choosing a different server or relaying over your backbone.

## Debugging a bad call

"It was choppy" is the common report. Each client should report, during the call, bitrate sent and received, packet loss, jitter, round trip time, frames dropped, CPU load and which network type it used. With those, separate causes: loss and rising delay on one participant's uplink, an overloaded laptop encoding too many layers, a media server short of bandwidth, or a participant relayed through a distant TURN server. Show these on a per-call timeline for support, and aggregate by network, region and client version to find regressions.

## Connection failures

A call that never connects is worse than a poor one. Record how far setup got: signalling, candidate gathering, connectivity checks, encryption handshake, first media packet. Corporate firewalls often block UDP, so a fallback through a relay over TLS on port 443 is needed, at higher latency. Measure the share of sessions using relays, since it is both a cost and a quality signal. Reconnect automatically when a phone moves from wireless to mobile data, keeping the participant in the meeting.

## Deploying media servers

Calls are stateful and long. Drain rather than kill: stop placing new meetings on a server, wait or migrate, then upgrade. Migration mid-call means clients set up a new connection while the old one still works, then switch. Plan capacity by outbound bandwidth first, since a forwarding server sends each stream to many receivers, and keep headroom in each region for losing a server.

## Privacy and security

Media is encrypted in transit; a forwarding server can still see it unless the clients add end-to-end encryption over the media frames, which then prevents server-side recording and transcription. State that trade-off. Protect meetings with unguessable ids, waiting rooms and host controls, and make recording visible to every participant.

## Arguing topologies

Peer-to-peer is cheapest and fine for two, and collapses as each participant must upload a copy per peer. A mixing server gives each client one stream, which suits weak devices, and costs much CPU and adds delay. A forwarding server is the usual choice: little processing, per-receiver quality selection with simulcast or layered coding. For very large audiences, stop treating viewers as participants and switch them to a one-way streaming protocol with a few seconds of delay. Say at what size you would make that switch.

## Harder follow-ups, answered

**One participant has a very poor link. How do the others stay unaffected?** Each sender publishes several quality layers and the forwarding server picks per receiver, so only the weak receiver gets the low layer. A weak sender lowers its own upload, keeping audio first.

**What do you protect when bandwidth collapses?** Audio before screen share before video, with redundancy or retransmission for audio. A frozen face with clear speech is a usable meeting.

**A meeting has 500 participants. What changes?** Forward only the active speakers' video and a handful of thumbnails, cascade servers across regions, and treat most participants as viewers.

## The two-minute answer

"Two people can connect directly; groups send one upload to a forwarding server that relays selected streams to each participant. Signalling sets up the call over a normal web service, connectivity uses address discovery with a relay fallback, and media travels over UDP because late data is worthless. Senders publish several quality layers, and each receiver gets what its link and layout can use, with audio protected first. Meetings are placed near participants, cascaded across regions when spread out, and moved when a server drains or fails. I collect per-client loss, delay, bitrate and setup stage so that complaints can be explained. Large audiences become a one-way stream. The trade-offs to voice are forwarding against mixing, end-to-end encryption against server features, and cost, which is mostly outbound bandwidth."

## Follow-up questions

**End-to-end encryption with an SFU?** Encrypt frames at the client; the SFU forwards without reading them. Server-side recording and transcription then stop working.

**Why audio first under congestion?** People tolerate frozen video, not broken speech.

**Screen share?** Favour resolution over frame rate.
