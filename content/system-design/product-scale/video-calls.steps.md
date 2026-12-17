## 1
### "No, sorry, you go"

You know this moment from a bad call:

> **Ana:** So I think we should—
> **Bo:** Yeah, the other thing is—
> *(both stop)*
> **Ana:** Sorry, go ahead.
> **Bo:** No, you go.

Nobody was being rude. **Their connection had about half a second of delay.** Ana paused to let Bo speak, Bo's first word took 500 ms to reach her, she heard silence and carried on. Each of them behaved perfectly, on information that was half a second old.

That is the problem of this lesson. **In a video call, delay is the enemy**, far more than picture quality.

### How much delay is too much?

Human conversation runs on very fine timing. The gap between one person finishing and the other starting is typically **about 200 ms.**

| One-way delay, mouth to ear | How it feels |
|---:|---|
| Under 150 ms | **Natural.** Like being in the room |
| 150 to 300 ms | Fine |
| 300 to 500 ms | **People start talking over each other** |
| Over 800 ms | Walkie-talkie. *"…over."* |

Telephone engineers settled on **150 ms as the target** decades ago. Keep that number.

### Where the milliseconds go

Ana speaks in Bengaluru. Before Bo hears her in Berlin, all of this happens:

```
microphone captures a chunk of sound       20 ms
encode it (compress)                       10 ms
network, Bengaluru → Berlin               120 ms
wait in Bo's jitter buffer                 30 ms
decode, and play it                        15 ms
                                          ───────
                                          195 ms
```

The largest line is **the speed of light in glass and the route the cable takes**, and no amount of engineering removes it. **That leaves almost no budget for anything else.** A server that "just" adds 100 ms of queueing has moved the call from fine to irritating.

### How this differs from YouTube

You have designed video streaming. It is tempting to reuse it, and it would not work at all. Compare:

| | YouTube | **A video call** |
|---|---|---|
| The video exists | Already, as files | **It is being created as you watch** |
| Acceptable delay | Seconds | **Under a fifth of a second** |
| Buffer ahead | 30 seconds | **You can't. The future hasn't been said yet** |
| Caching, CDN | The whole solution | **Useless.** Nothing is watched twice |
| A lost packet | Re-download it | **Often better to skip it.** By the time it is resent, its moment has passed |
| Protocol | HTTP over TCP | **RTP over UDP** |

The fifth row is the one that reverses normal instincts. In almost every other system in this track, **losing data is unthinkable. Here, late is worse than lost.** A 20 ms fragment of audio that arrives a second late is of no use to anybody.

### Requirements

- **Delay**: under about 200 ms where geography allows
- **Audio above all.** A call with frozen video and clear audio is a phone call. **A call with perfect video and choppy audio is over**
- **Group calls**: from 2 people to dozens
- **Bad networks**: home Wi-Fi, 4G on a train and office firewalls must all work

### The problems, in order

| Problem | Step |
|---|---|
| Ten people, each needing to see the other nine | 2 |
| Nobody's home connection can upload nine videos | 3 |
| One viewer is on fibre and another on 4G | 4 |
| Packets get lost and arrive unevenly | 5 |
| The office firewall blocks all of it | 6 |
| Participants are on different continents | 7 |
| A server dies mid-meeting | 8 |

### Reading the diagram

Two boxes: **Ana** and **Bo**, and not even an arrow yet. It is the only lesson in this track that starts with the two end users and no infrastructure at all. **For a call between two people, that is nearly enough**, and the next step is what happens when a third joins.

### What an interviewer will push on

*"Design Zoom."* Start with the latency budget, about 150 to 200 ms mouth to ear, and what follows from it: UDP, no deep buffering and audio prioritised over video. Contrast with video on demand, where buffering and CDNs solve everything. Then take group topology.

> **New words**
> - **Latency (mouth to ear):** the time from a sound being made by one person to it being heard by another.
> - **UDP:** a network protocol that sends packets without guaranteeing delivery or order, and without waiting for retransmissions.

### Check yourself

**1. The network path contributes 140 ms one way and the target is 200 ms. How much is left for capture, encoding, buffering and playback?**
About 60 ms.

**2. Why can't a video call use a 10-second buffer to smooth over network problems?**
The buffer would add 10 seconds of delay, making conversation impossible. Live media has to be played almost as soon as it is produced.

## 2
### Everyone sends to everyone

The most direct design needs no servers at all. **Each participant sends their video directly to each of the others.** It is called a **mesh.**

### Count the arrows

With two people, it is perfect:

```
   Ana  ◀════════▶  Bo          each uploads 1 stream
```

Shortest possible path, no infrastructure and no cost to us. **This is how many one-to-one calls really work.**

Add Chen:

```
         Ana
        ╱   ╲                   each uploads 2 streams
       ╱     ╲
     Bo ───── Chen
```

Still fine. Add a fourth, and then keep going. **Each person must upload a separate copy of their video for every other person in the call.**

### Put the bandwidth on it

A decent video stream is about **1.5 Mbps.** And home internet connections are lopsided: they download quickly and **upload slowly**, often 5 to 10 Mbps.

| People in the call | Copies each person uploads | **Upload needed** | Download needed | Connections in total |
|---:|---:|---:|---:|---:|
| 2 | 1 | 1.5 Mbps ✓ | 1.5 Mbps | 1 |
| 4 | 3 | **4.5 Mbps** ⚠ | 4.5 Mbps | 6 |
| 6 | 5 | **7.5 Mbps** ✗ | 7.5 Mbps | 15 |
| **10** | **9** | **13.5 Mbps** ✗ | 13.5 Mbps | 45 |
| 25 | 24 | 36 Mbps ✗ | 36 Mbps | **300** |

Read the row for ten. **Every person is uploading the same video nine times over**, needing 13.5 Mbps on a connection that offers 5. That is the line in the step's summary.

The number of connections grows as `n × (n − 1) / 2`, **with the square of the group size.** Doubling the people roughly quadruples the connections.

### It is worse than bandwidth

Two further costs, which people tend to forget:

- **Encoding.** If each recipient has a different connection quality, **each copy may need to be compressed separately.** A laptop encoding nine video streams at once runs its fan at full speed and then drops frames. A phone gets hot and empties its battery
- **The weakest link.** When Bo's upload saturates, his video is bad **for all nine of the others**, and the queue building up on his router adds delay to his audio as well

### State the underlying problem

Look closely at what is wasteful. **Ana's face is the same face, whoever is watching.** She is transmitting identical information nine times, **over the scarcest resource in the whole system: her home upload.**

Phrased that way, the fix suggests itself. **She should send it once, to something with a fat connection, and let that something make the copies.** That is the next step.

### When a mesh is the right answer

It should not be dismissed, and saying when you would use it is a good sign:

| | Mesh |
|---|---|
| **One-to-one** | **Excellent.** Lowest possible delay, no server cost, media can be encrypted end to end |
| Three or four people, good connections | Workable |
| Larger groups | Not viable |

Many products do both: **peer to peer while there are two people, and switch to a server when a third joins.**

### Even a mesh needs a little server

One detail to be accurate about. Before Ana and Bo can send each other anything, **they must find each other**: exchange network addresses and agree on codecs. That happens through a **signalling server**, a small service that passes setup messages between them over an ordinary WebSocket.

```
Ana ──"here is how to reach me, and what I can decode"──▶  signalling
                                                              │
Bo  ◀─────────────────────────────────────────────────────────┘
Bo  ──"and here is how to reach me"──▶  signalling ──▶  Ana

Ana ◀════════════ media flows directly ════════════▶ Bo
```

It carries a few kilobytes at the start and **none of the media.** In WebRTC, the standard for this in browsers, those messages are called the *offer* and the *answer.*

### Reading the diagram

Still just **Ana** and **Bo.** Draw eight more people around them and connect everybody to everybody, with a pencil. **You will give up before you finish drawing the lines, which is a fair summary.** Then count the lines that leave Ana alone.

### What an interviewer will push on

*"Why not just connect participants peer to peer?"* For two people that's ideal. In a mesh of n, each participant uploads n−1 copies, so ten people need about 13 Mbps of upload each plus several encodes, which home connections and laptops can't sustain. That's what motivates a forwarding server.

> **New words**
> - **Mesh:** a topology in which every participant connects directly to every other.
> - **Signalling:** exchanging the setup information that two endpoints need before media can flow.
> - **WebRTC:** the standard set of protocols and browser APIs for real-time audio and video.

### Check yourself

**1. In a mesh call with 7 people and 2 Mbps streams, how much upload does each person need?**
12 Mbps, for six copies.

**2. How many direct connections exist in a mesh of 8 people?**
28.

## 3
### Upload once

Put a server in the middle, in a data centre, with a connection a thousand times fatter than anybody's home. **Ana sends her video to it once. It sends a copy to each of the other nine.**

```
        MESH                              WITH A SERVER

  Ana ══▶ Bo                              ┌──────────┐ ══▶ Bo
  Ana ══▶ Chen                            │          │ ══▶ Chen
  Ana ══▶ Dev        Ana ════ 1 stream ══▶│  server  │ ══▶ Dev
  Ana ══▶ ...                             │          │ ══▶ ...
  Ana ══▶ Jo                              └──────────┘ ══▶ Jo

  Ana uploads 9                           Ana uploads 1
```

The copying has moved **from the place where bandwidth is scarce to the place where it is plentiful.**

### What the server does, and does not do

The server is called an **SFU**, a *selective forwarding unit*, and the name is a precise description. **It forwards packets.** It receives a packet of Ana's video and sends that same packet to Bo, Chen and the others.

It does **not** decode the video. It never looks at the picture.

That choice deserves attention, because there is an older design that does.

| | **SFU**: forward | MCU: mix |
|---|---|---|
| What it does with the video | **Passes packets on untouched** | Decodes all ten, **composes one grid picture** and re-encodes it |
| What Bo receives | Nine separate streams | One stream |
| Added delay | **A few milliseconds** | **100 ms or more**, for decoding and encoding |
| Server CPU per call | **Small** | **Enormous** |
| Layout | **Each client draws its own** | Baked in by the server |
| Cost to Bo's download | Higher | Lower |

Against the 150 ms budget from step 1, **the third row nearly decides it by itself.** And forwarding is so cheap that one server handles hundreds of streams. **Zoom, Google Meet, Teams and nearly every modern product are built around forwarding.**

### The core loop

Conceptually, the data path of an SFU is very short:

```python
def on_packet(sender, packet):
    for receiver in room.participants:
        if receiver is sender:
            continue
        if not receiver.wants(sender, packet.kind):
            continue
        receiver.send(packet)
```

The interesting word is in the third condition: **wants.** Deciding what each receiver should get is the *selective* part, and is the next step.

### The numbers, again

Ten people, 1.5 Mbps each:

| | Mesh | **SFU** |
|---|---:|---:|
| Ana uploads | 13.5 Mbps | **1.5 Mbps** |
| Ana downloads | 13.5 Mbps | 13.5 Mbps, for now |
| Ana encodes | Up to 9 times | **Once** |
| Server sends | nothing | 10 × 9 × 1.5 = **135 Mbps** |

The upload problem is gone. **The download has not improved yet**, which step 4 fixes, **and we now have a bandwidth bill**: 135 Mbps for one ten-person call. For a video product, egress bandwidth is a major cost line, and it is worth saying so.

### Getting Ana to the right server

Which server? **One that is close to the participants**, since every kilometre is delay. The **signalling** service makes that choice when the call starts.

```
1. Ana → signalling:  "join call 8812"           (WebSocket)
2. signalling:        "call 8812 is on sfu-fra-07, Frankfurt.
                       here is its address and a token"
3. Ana → sfu-fra-07:  media                      (UDP)
4. Bo joins → same answer → same server
```

So there are **two separate paths**, and keeping them distinct in your head helps with everything that follows:

- **The control path**: who is in the call, who muted, which server to use. Small messages, over TCP, through signalling
- **The media path**: audio and video packets. Large, over UDP, through the SFU. **Nothing slow may ever sit on it**

All participants in one room are placed on the same SFU, at least until step 7. Rooms are independent of each other, **so the fleet scales by adding servers and assigning new rooms to them.**

### A note on encryption

A question that is likely to come. **Can this be end-to-end encrypted, if it goes through our server?** The hop to the server is encrypted by default. Because an SFU only forwards and never needs the picture, **the payloads can additionally be encrypted with keys that only the participants hold**, with the server reading just the headers it needs for routing. The price is that server-side features such as recording and transcription stop working.

### Reading the diagram

The infrastructure has arrived: **signalling** and an **SFU in Europe**, with the change marked **+ selective forwarding unit.** Notice that Ana has two different arrows, one labelled *join* and one carrying media. **Trace her first word of the meeting along the correct one.**

### What an interviewer will push on

*"How do you support a 10-person call?"* An SFU: each client uploads one stream to a nearby media server, which forwards packets to the others without decoding them. It removes the upload bottleneck and adds only milliseconds, unlike an MCU that mixes and re-encodes. Signalling assigns the room to a server and stays off the media path.

> **New words**
> - **SFU:** selective forwarding unit. A media server that forwards each participant's packets to the others without decoding them.
> - **MCU:** multipoint control unit. A media server that decodes and mixes streams into one.

### Check yourself

**1. In an 8-person call through an SFU, how many video streams does each participant upload?**
One.

**2. Why does an SFU add much less delay than an MCU?**
It forwards packets as they arrive. An MCU has to decode, compose and re-encode video before it can send anything.

## 4
### Dev is on a train

The call has ten people. **Ana is on office fibre at 300 Mbps. Dev is on 4G, on a train, with about 2 Mbps.**

The SFU is forwarding nine streams of 1.5 Mbps to each of them. That is **13.5 Mbps down Dev's 2 Mbps connection.** His router's queue fills, packets are dropped at random, **and his call is destroyed: including the audio.**

### The bad fixes

**Send everyone low quality.** Now Dev is fine and Ana, on fibre, is watching a smear. **The whole call has been degraded to the level of its worst connection.**

**Have the server re-encode a smaller version for Dev.** It works, and it throws away the main virtue of an SFU, which was never touching the video. Encoding per receiver would cost enormous CPU and add delay.

### Let the sender offer a choice

The solution is pleasing. **Ana's device encodes her camera two or three times, at different sizes, and uploads all of them.** This is called **simulcast.**

```
Ana's camera
   │
   ├──▶  high     720p   1.5 Mbps   ┐
   ├──▶  medium   360p   0.5 Mbps   ├──▶  SFU
   └──▶  low      180p   0.15 Mbps  ┘
```

It costs her about 40% more upload than the high layer alone. **In return, the SFU has a menu**, and for each receiver it simply **chooses which packets to forward.**

```
                       ┌──▶  Ana     fibre      HIGH     1.5 Mbps
Bo's three layers ──▶ SFU ──▶  Chen    home wifi  MEDIUM   0.5 Mbps
                       └──▶  Dev     4G         LOW      0.15 Mbps
```

No re-encoding anywhere. **Selecting is as cheap as forwarding.** (There is a variant, SVC, in which the layers are nested inside one stream, so that dropping the top layer gives a valid smaller video. Same idea.)

### Then ask what is actually on the screen

The second half of the step is even more effective. Look at what Dev's phone is displaying:

```
┌─────────────────────┐
│                     │
│      ANA            │   speaking. large
│     (speaking)      │
│                     │
├──────┬──────┬───────┤
│  Bo  │ Chen │  Jo   │   thumbnails, 100 px wide
└──────┴──────┴───────┘
   five other people: not on screen at all
```

- **Ana fills most of the screen.** She deserves the best layer his connection allows
- **Bo, Chen and Jo are thumbnails 100 pixels wide.** Sending them in 720p would be pointless. **Low layer**
- **Five people are not visible at all.** Why send their video? **Send nothing**

So the client tells the server what it is showing, and the server forwards accordingly:

```python
def video_for(receiver, sender):
    tile = receiver.layout.get(sender)
    if tile is None:
        return None                     # not on screen. send nothing
    if tile.width < 200:
        return LOW
    if receiver.bandwidth.available < 1.0:
        return LOW
    if tile.width < 500:
        return MEDIUM
    return HIGH
```

Add up Dev's download now:

```
before   9 streams × 1.5 Mbps                       13.5  Mbps
after    Ana medium 0.5 + 3 thumbnails × 0.15        0.95 Mbps
```

**It fits in his 2 Mbps with room to spare**, and he would not describe the call as looking any worse.

**Audio is separate from all of this.** It is tiny, about 30 kbps, and it is delivered for everyone who is speaking, whether or not their tile is visible.

### Knowing how much fits

The code above used `bandwidth.available`, which has to come from somewhere. **It is estimated continuously**, from feedback: the receiver reports how packets are arriving, and if delay is creeping upward or losses appear, the estimate is cut, in a fraction of a second. As conditions improve, it probes upward again.

So as Dev's train enters a cutting, the SFU steps Ana down to the low layer, **then drops video altogether and keeps the audio**, and brings it back as the train emerges. He hears every word.

### A detail about switching

One technical note if the interviewer goes deep. **A decoder can only start on a keyframe**, a complete picture, since other frames describe changes from the previous one. So when the SFU moves Dev from low to medium, it keeps sending low **until it has requested and received a keyframe on the medium layer**, and switches there. Switching mid-stream would show him garbage.

### Reading the diagram

No new boxes, because all of it happens inside the **SFU**, on the question of what to put on each outgoing arrow. Add Dev to the diagram on 4G **and write, on the arrow to him, which layer of which person he is getting.** Then close all his thumbnails and write it again.

### What an interviewer will push on

*"Participants have very different bandwidth. How does the SFU handle that?"* Senders use simulcast, uploading two or three resolutions, and the SFU picks a layer per receiver from its bandwidth estimate and tile size, forwards nothing for tiles that aren't visible and always protects audio. No server-side transcoding is needed.

> **New words**
> - **Simulcast:** encoding and sending the same video at several resolutions simultaneously.
> - **Keyframe:** a video frame that can be decoded on its own, without earlier frames.

### Check yourself

**1. A receiver is showing one speaker large and four others as small thumbnails, out of 12 participants. How many video streams should be forwarded to them?**
Five: one at a higher layer and four at a low layer. The rest are not visible.

**2. Why is simulcast preferable to having the server re-encode per receiver?**
Choosing between existing layers costs almost nothing, while re-encoding for each receiver needs a great deal of CPU and adds delay.

## 5
### The network is not a pipe

Ana says *"let's ship on Friday."* Her voice leaves her laptop as a series of small packets, one every 20 ms. **Here is what arrives at Bo's:**

```
sent       1    2    3    4    5    6    7    8
           │    │    │    │    │    │    │    │
arrived    1    2         5    4       6 7    8
           on   on   ✗    out of       bunched
           time time lost  order       together
```

Packet 3 never arrived. 4 and 5 are swapped. 6 was late and then arrived in a clump with 7. **This is an ordinary, decent internet connection.** This step is about turning that back into a smooth sentence.

### Why not TCP?

TCP exists to fix exactly this: it retransmits lost packets and delivers everything in order. **Watch what that does to a conversation.**

Packet 3 is lost. TCP notices, asks for it again and waits a round trip, say 250 ms. Meanwhile **packets 4 to 15 have arrived, and TCP will not hand any of them over**, because they come after 3.

Bo hears: *"let's…"* — a quarter of a second of silence — *"shiponFriday".*

**A 20 ms fragment was lost, and TCP turned it into a 250 ms freeze.** This is called head-of-line blocking. So media runs over **UDP**, which delivers whatever arrives, when it arrives, and leaves the decisions to us. There are three tools.

### Tool 1: a jitter buffer

First, the uneven arrival. If Bo's device played each packet the instant it arrived, the audio would stutter with every variation in network delay, which is called **jitter.**

So it **waits a little before playing**, and uses that wait to put packets back in order.

```
arrive   1  2     5  4      6 7  8        uneven
         │  │     │  │      │ │  │
         ▼  ▼     ▼  ▼      ▼ ▼  ▼
       ┌────────────────────────────┐
       │  jitter buffer   ~40 ms    │     hold, sort by number
       └────────────────────────────┘
         │   │   │   │   │   │   │
play     1   2   _   4   5   6   7        one every 20 ms, in order
                 ▲
                 3 never came
```

Packets 4 and 5 were swapped, and come out in the right order. 6 was late and still made it. **The size of the buffer is a direct trade**: bigger tolerates more jitter and adds more delay. So it is **adaptive**, small on a good connection and growing when the network gets rough.

### Tool 2: forward error correction

The buffer cannot produce packet 3, which never came. One option is to have **sent some redundancy in advance.**

The simplest form is one you saw in the object store lesson: parity. **For every few packets, also send one that is the XOR of them.**

```
send:   P1   P2   P3   P4   and   F = P1 ⊕ P2 ⊕ P3 ⊕ P4

P3 is lost. the receiver computes:
        P1 ⊕ P2 ⊕ P4 ⊕ F   =   P3     ✓ recovered. no waiting
```

**The lost packet is rebuilt locally, instantly, with no round trip.** It costs extra bandwidth all the time, here 25%, so it is turned up when loss is observed and down when it is not. For audio, the Opus codec has a built-in version: each packet carries a low-quality copy of the previous one.

### Tool 3: retransmit, if there is time

The other option is to ask again after all, **but selectively, and only when the answer can still arrive in time.** The receiver sends a small message called a NACK: *I am missing packet 3.*

```python
def on_missing(seq):
    time_left = playout_time(seq) - now()
    if time_left > rtt * 1.2:
        send_nack(seq)          # it can get here before we need it
    else:
        conceal(seq)            # too late. don't bother
```

With a nearby SFU and a 30 ms round trip, there is often time. Across an ocean, there is not. **The deadline decides**, which is exactly the judgement that TCP cannot make.

And if all three fail, there is **concealment**: the audio decoder synthesises a plausible 20 ms from what came before. One missing fragment of speech is practically inaudible.

### Protect audio first

The last line of the step is a product decision expressed in packets. When the connection is bad, **audio and video compete for the same bits, and audio must win.**

| | Audio | Video |
|---|---|---|
| Bandwidth | **~30 kbps** | ~500 to 1,500 kbps |
| A 2% loss feels like | Words go missing. **Very bad** | A slight blockiness. Tolerable |
| Error correction | **Generous.** It is cheap, being small | Lighter |
| Priority when congested | **Sent first, dropped last** | Reduced, then frozen, then stopped |

Doubling the protection on a 30 kbps stream costs 30 kbps. **It is the best bargain in the system.** A call that degrades well goes: sharp video, soft video, frozen video, no video, **and clear speech the whole way down.**

### Which tool when

| Problem | Tool | Costs |
|---|---|---|
| Uneven arrival, reordering | **Jitter buffer** | Delay |
| Occasional loss, long round trip | **Forward error correction** | Bandwidth |
| Occasional loss, short round trip | **Selective retransmission** | A round trip |
| Loss that beat all of them | **Concealment** | A slight artefact |
| Not enough bandwidth | **Lower the video layer** | Picture quality |

### Reading the diagram

The boxes do not change: all of this lives **on the arrows.** Pick the arrow from Bo to the SFU, lose one packet on it and decide what to do **if the round trip is 30 ms, and again if it is 300.**

### What an interviewer will push on

*"Why UDP for video calls, and how do you handle packet loss?"* TCP's in-order delivery turns a single loss into a freeze of a round trip or more. Over UDP, a jitter buffer handles reordering, forward error correction and deadline-aware retransmission handle loss and the codec conceals the rest. Audio gets priority and the most protection.

> **New words**
> - **Jitter buffer:** a short receive buffer that reorders packets and smooths out variation in arrival times.
> - **Forward error correction (FEC):** sending redundant data so the receiver can rebuild lost packets without asking for them.
> - **Head-of-line blocking:** later data being held up because earlier data hasn't arrived.

### Check yourself

**1. A packet is missing, it is needed for playback in 40 ms and the round trip to the server is 200 ms. Should the client request a retransmission?**
No. It would arrive far too late. Use error correction data if available, or conceal the gap.

**2. Why is audio given more error correction than video?**
Lost audio damages a conversation much more, and audio is so small that protecting it heavily costs very little bandwidth.

## 6
### It works at home and not at the office

The product launches, and support starts receiving a particular ticket:

> *"I can join the meeting and see the participant list, but there's no video or audio. Works fine from home. Only happens at work."*

**Read it carefully, because it contains the diagnosis.** The participant list loads, so the signalling connection, over ordinary HTTPS, works. **It is the media path, over UDP, that is failing.**

### Two different obstacles

**Obstacle 1: NAT.** Bo's laptop does not have an address on the internet. It has a private one, `192.168.1.23`, that means something only inside his building. His router shares one public address among everybody, rewriting addresses as packets pass. That is **network address translation.**

So if Bo tells the other side *"send media to 192.168.1.23"*, nothing can ever reach him. **He does not even know his own public address.**

**Obstacle 2: firewalls.** Many companies allow employees out to the web, ports 80 and 443 over TCP, **and block UDP entirely.** Our media is UDP. It never leaves the building.

### ICE: try several ways

WebRTC deals with both using a procedure called **ICE.** The idea is simple: **gather every possible way of being reached, try them all and use the best one that works.** Three kinds of candidate:

**1. My own address.** Works if both sides are on the same network.

**2. My public address, as seen from outside.** To learn it, the client asks a server on the internet a very simple question: *what address do you see this packet coming from?* That server is a **STUN** server.

```
Bo ──▶  STUN:  "who do you think I am?"
Bo ◀──  STUN:  "49.207.18.4, port 51932"
```

Sending outward also opens a mapping in Bo's router, through which replies can come back. **This solves obstacle 1 for most home networks, and it is nearly free**: a couple of tiny packets. In our design it is especially easy, because the SFU has a public address and Bo is the one who speaks first.

**3. An address on a relay.** For when UDP is blocked outright. The relay is a **TURN** server: **Bo connects to it, over TCP on port 443 with TLS, which looks to the firewall like any HTTPS traffic, and it passes his media on to the SFU.**

```
         office firewall
              ┃
  Bo ════ TLS, port 443 ═══▶  TURN relay  ════ UDP ═══▶  SFU
              ┃
  Bo ──── UDP ──✗
              ┃
```

### Order of preference

The client tries them more or less in parallel and picks by quality:

| Path | Works for | Delay added | **Costs us** |
|---|---|---|---|
| Direct UDP to the SFU | Most homes, mobile | None | **Nothing extra** |
| TURN over UDP | Unusual NATs | One hop | **All of the media's bandwidth** |
| **TURN over TLS 443** | **Locked-down offices**, hotels | One hop, **plus TCP's head-of-line blocking** | **All of the media's bandwidth** |

The last row is the worst experience and the most reliable connection. **A call with slightly worse delay is infinitely better than no call.**

### Why it is a last resort

The second half of the step. **Every byte of a relayed call passes through our TURN servers, in and out.** Unlike STUN, which answers one question, TURN is in the media path for the entire meeting. Do the arithmetic:

```
concurrent participants               1,000,000
share that need a relay                     10%     =  100,000
bandwidth per relayed participant         2 Mbps
                                        ────────
relay traffic                          200 Gbps
at, say, ₹1.5 per GB  →  90 TB an hour    ≈  ₹1.35 lakh per hour
```

It is real money, **which is why the client uses a relay only when the direct paths fail**, and why relays are placed in the same regions as the SFUs, so that the extra hop is short.

### Operational notes

Three, any of which is a good sign if it comes up:

- **TURN servers must require short-lived credentials**, issued by signalling for each call. **An open relay is free bandwidth for the whole internet**, and it will be found
- **Watch the relay percentage.** If it jumps from 10% to 40% overnight, something is broken on the direct path, **and the product will keep working while the bill quadruples**
- **Test from hostile networks**: hotel Wi-Fi, corporate VPNs and mobile carriers abroad. These bugs do not reproduce at your desk

### Reading the diagram

A new box: **TURN relay**, with an arrow from Bo labelled *blocked UDP* and another onward to the SFU. Ana has no such arrow. **Both of them are in the same call.** Trace one of Ana's packets and one of Bo's to the SFU and count the hops.

### What an interviewer will push on

*"Some users can join but get no audio or video. Why?"* NAT or a firewall blocking UDP on the media path, while signalling over HTTPS works. ICE gathers candidates: STUN to discover a public address and a TURN relay, including TLS on 443, as fallback. TURN carries all the media, so it costs bandwidth and is used only when needed.

> **New words**
> - **NAT:** network address translation. A router sharing one public IP address among devices with private addresses.
> - **STUN:** a protocol by which a client learns its public address and port.
> - **TURN:** a protocol for relaying media through a server when a direct path is not possible.
> - **ICE:** the procedure that gathers candidate paths and selects one that works.

### Check yourself

**1. A corporate network blocks all UDP. Which path can a participant there use?**
A TURN relay over TCP with TLS on port 443.

**2. Why is TURN much more expensive to run than STUN?**
STUN answers a small query once. TURN forwards all of the call's media for its whole duration.

## 7
### And now Chen joins from San Francisco

The meeting is running on an SFU in Frankfurt. Ana and Bo are in Europe and it is excellent. **Then three colleagues join from San Francisco.**

### One server, wherever it is, is wrong

With everyone on the Frankfurt server, look at what happens when **two of the Americans talk to each other.** They sit in the same office.

```
Chen (San Francisco) ──── 75 ms ────▶  SFU Frankfurt
                                            │
Dan  (San Francisco) ◀─── 75 ms ────────────┘

Chen to Dan: 150 ms of network. across the Atlantic and back,
             to reach the next desk
```

And there is a second waste. **Ana's video is being sent across the ocean three times**, once to each American, identical each time.

Moving the server to San Francisco just swaps who suffers. Putting it in New York makes it mediocre for everybody.

### Two servers, connected

So each person connects to **an SFU near them, and the SFUs forward to each other.** This is called **cascading.**

```
         EUROPE                                  US WEST

   Ana ══╗                                  ╔══ Chen
         ║    ┌────────────┐  ┌──────────┐  ║
   Bo  ══╬═══▶│ SFU        │══│ SFU      │◀═╬══ Dan
         ║    │ Frankfurt  │  │ San Fran │  ║
   Jo  ══╝    └────────────┘  └──────────┘  ╚══ Eve
                        ▲ one copy of
                          each stream
                          crosses
```

Look at both problems again:

- **Chen to Dan**: Chen → San Francisco SFU → Dan. **Perhaps 10 ms.** It never leaves California
- **Ana's video to the three Americans**: **one copy crosses the ocean**, to the San Francisco SFU, which makes the three copies locally
- **Ana to Chen**: unavoidably transatlantic. But it travels **between our two data centres, on a good backbone**, and not over the public internet from someone's flat

It is the same shape as the two-level fan-out in live comments: **send once to each place that has an audience, and copy locally.**

### How it is coordinated

Signalling now does slightly more. It assigns **each participant** to the nearest SFU, and tells the SFUs which of them are in the same room.

```python
def join(user, room):
    sfu = nearest_healthy_sfu(user.location)
    for peer in room.sfus:
        if peer is not sfu:
            link(sfu, peer, room)
    room.sfus.add(sfu)
    return sfu.address, token_for(user, room)
```

The selection logic from step 4 extends naturally: **the Frankfurt SFU forwards a stream across only if somebody in San Francisco wants it**, and at the best layer that anybody there needs. If nobody in California has Jo on screen, Jo's video does not cross at all. Audio from active speakers always does.

One more refinement is needed for retransmission and keyframe requests, which should be answered by the nearest SFU where possible and not forwarded to the other side of the world.

### Now change the question: a thousand viewers

The callout poses the follow-up that interviewers love. **"What if it's an all-hands, with a thousand people?"**

Start by noticing that the requirement has changed. In that meeting, **four people talk and 996 listen.** And ask who needs 150 ms latency:

- **The four speakers.** They are having a conversation with each other
- **The 996 listeners do not.** If the CEO's words reach them **three seconds late, nobody will ever know**

So split the audience:

```
speakers (4)                        listeners (996)

  ┌─────────────────┐               ┌─────────────────┐
  │  SFU, low delay │───▶ packager ─▶│  CDN            │──▶ 996 players
  │  ~150 ms        │               │  HLS, ~3–10 s   │
  └─────────────────┘               └─────────────────┘

  interactive                        this is just video streaming
```

The speakers stay on the real-time path. **Their combined output is packaged into an ordinary live stream and served from a CDN**, which is the video streaming lesson and scales to millions for very little money. When a listener asks a question, **they are moved onto the real-time path for as long as they are speaking.**

That is the line in the callout: **only speakers stay on the low-delay path.**

| Meeting | Architecture | Delay |
|---|---|---:|
| 2 people | Peer to peer | ~100 ms |
| 3 to 50, one region | **One SFU** | ~150 ms |
| 3 to 300, several regions | **Cascaded SFUs** | ~150 to 250 ms |
| 1,000+, few speakers | **SFU for speakers, CDN for listeners** | 150 ms for them, seconds for the rest |

Being able to produce this table, with the reason for each boundary, is a strong answer to "how does it scale?"

### Reading the diagram

New boxes: **SFU · US** and **Chen**, with an arrow between the two SFUs labelled *cascade.* Send Ana's voice to Chen and count how many times it crosses that arrow. **Then add two more Americans and count again. It should not change.**

### What an interviewer will push on

*"Participants are in Europe and the US. Where do you put the media server?"* Both. Each participant connects to a nearby SFU and the SFUs cascade, so local conversations stay local and only one copy of each needed stream crosses the ocean. For a thousand-person event, I'd keep speakers on the SFU path and serve listeners over a CDN with a few seconds' delay.

> **New words**
> - **Cascading:** connecting media servers in different locations so each serves nearby participants and they exchange streams with each other.

### Check yourself

**1. Five participants in Tokyo all watch one speaker in London through cascaded SFUs. How many copies of the speaker's video cross between the two regions?**
One.

**2. In a 5,000-person webinar with two presenters, which participants need the low-delay path?**
The two presenters, plus anyone temporarily invited to speak. Everyone else can receive a CDN stream a few seconds behind.

## 8
### The server in Frankfurt has died

Twenty-five minutes into the board meeting, **the SFU hosting it loses power.** For Ana and Bo, every face freezes at once.

### What is actually lost?

Ask this first, because the answer shapes the recovery. An SFU **forwards packets.** It holds:

- Who is connected to it, and their network paths
- Encryption session keys for each connection
- Which layer it is sending to whom
- Sequence numbers, bandwidth estimates

**None of it is data that anybody will miss.** There is nothing to recover from disk. And all of it can be **established again from scratch in a second or two**, which is much simpler than trying to replicate it to a standby in real time.

### So: reconnect

The recovery is to do again what happened when the meeting started.

```
t = 0.0 s   SFU dies. media stops arriving
t = 1.0 s   clients notice: no packets for 1 s
            UI: "Reconnecting…"
t = 1.1 s   client → signalling:  "my media server is silent"
t = 1.2 s   signalling: confirms it is dead, assigns sfu-fra-12
t = 1.3 s   clients ⇄ sfu-fra-12: ICE, keys, subscriptions
t = 2.5 s   keyframes arrive. faces reappear
```

About two or three seconds. Somebody says *"sorry, did we lose you?"* and the meeting continues. The step's word for the middle part is **renegotiate**: the client and the new server agree afresh on paths, keys and streams.

Three details make it work in practice:

- **Signalling is separate from media.** It survived, so there is something to ask. **If they had been one process, there would be nobody to ring**
- **One decision for the whole room.** All participants must be sent to the *same* replacement. If each client chose for itself, the meeting would split across servers that don't know about each other
- **The meeting's state lives in signalling**: who is in it, who is host, who is muted. **A participant who was muted must still be muted after reconnecting.** Unmuting somebody by accident in a board meeting is a memorable bug

### Detect it from the client

A small point. The fastest detector of a dead media server is **the client**, which notices within a second that packets have stopped. A health checker polling every ten seconds would add ten seconds of frozen faces. So clients report, and signalling verifies, **since one client with bad Wi-Fi must not be able to get a healthy server declared dead.**

### The far more common cause: us

Hardware fails occasionally. **Deploys happen every week.** If releasing new SFU code means restarting servers, **and a restart drops every meeting on the box, then we are causing this incident ourselves, on a schedule.**

So a server is **drained** before it is touched:

```
1. mark sfu-fra-07 as draining
   → signalling assigns NO NEW meetings to it
2. wait
   → meetings on it end naturally. most are under an hour
3. for any still running after a few hours
   → move them at a quiet moment, or with a warning
4. it is empty. now restart it
5. put it back into rotation
```

```python
def pick_sfu(region):
    candidates = [s for s in sfus[region] if s.healthy and not s.draining]
    return min(candidates, key=lambda s: s.load)
```

One condition in a list comprehension, **and deploys stop interrupting meetings.** This is the callout, and the same technique applies to anything that holds long-lived connections: chat gateways, game servers, database proxies.

It also implies a capacity rule: **there must be enough spare servers that some can be draining at any time**, and enough headroom in a region to absorb the meetings from one that dies.

### And recording

The last box in the diagram. Somebody pressed **Record.** Where does that happen?

The tempting place is on the SFU, since the packets are already passing through it. But recording means **decoding, composing a layout and encoding a video file**, which is exactly the heavy work that the SFU was designed never to do. It would add load and jitter to a live meeting.

So the recorder is **a separate process that joins the call as one more participant who only listens.**

```
                ┌──▶  Bo
Ana ══▶  SFU  ──┼──▶  Chen
                └──▶  recorder     a subscriber like any other
                         │
                         ▼
                   decode, compose, encode  ──▶  object storage
```

It subscribes to the streams it wants and does its expensive work on its own machine. **If the recorder crashes, the meeting does not notice.** It can be scaled separately, and the same pattern gives you live transcription, captions and the CDN packager from step 7: **each is another subscriber.**

(And everyone in the call must be told that it is being recorded. That is a legal requirement in many places.)

### The whole answer, in one minute

> "The budget is about 150 ms mouth to ear, so media goes over UDP. Signalling assigns each participant to a nearby SFU, which forwards packets without decoding them. Senders use simulcast and the SFU picks a layer per receiver from bandwidth and tile size. Loss is handled with a jitter buffer, FEC and deadline-aware retransmission, audio first. TURN covers networks that block UDP. Multi-region calls cascade SFUs, and huge events put listeners on a CDN. Servers are stateless enough to reconnect from, are drained before deploys and recording is just another subscriber."

### Reading the diagram

The complete system, with the last box: **recorder.** Cross out **SFU · Europe** and narrate three seconds, naming which arrows are re-established and in what order. **Then cross out the recorder instead, and narrate again. The second story should be very short.**

### What an interviewer will push on

*"A media server dies mid-call. What happens?"* Clients notice missing packets within about a second and ask signalling, which assigns the whole room to another server, and they renegotiate in a couple of seconds, since an SFU holds no durable state. For planned work, servers are drained first. Recording runs as a separate subscriber so it can't affect the call.

> **New words**
> - **Draining:** stopping new work from being assigned to a server and waiting for existing work to finish before taking it down.
> - **Renegotiation:** re-establishing connection parameters such as paths, keys and streams.

### Check yourself

**1. Why isn't an SFU's state replicated to a standby server?**
It consists of connections and transient counters that can be re-established in a second or two. Reconnecting is much simpler than keeping a hot copy.

**2. An SFU has to be restarted for a security patch and has 40 live meetings. What is the normal procedure?**
Mark it as draining so no new meetings are assigned, let existing ones finish or move them and restart it once it is empty.

**3. Why record by adding a recorder as a participant instead of on the SFU?**
Recording needs decoding and encoding, which is CPU-heavy. Keeping it in a separate process protects the live media path from that load and from recorder failures.
