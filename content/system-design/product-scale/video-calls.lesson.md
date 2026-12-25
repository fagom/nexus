---
title: Video calls
level: staff
minutes: 15
summary: From mouth to ear in under 200 milliseconds, around half the world. Why everything's different here from ordinary web traffic, right down to losing packets on purpose.
outcomes:
  - Explain why a server in the middle that only forwards wins
  - Say why media isn't sent by TCP
  - Give every participant the quality that suits them
key_points:
  - Above around 200 milliseconds, people begin to interrupt each other. This limit decides everything.
  - A packet that comes too late is worthless. So don't wait for it.
  - Each sends once, and the server passes on. It never unpacks the picture.
  - Send small and large at the same time, and the server chooses for each receiver.
references:
  - {kind: article, title: WebRTC for the curious, url: "https://webrtcforthecurious.com/", source: Sean DuBois and others, minutes: 90, why: "The free book on this. Explains the protocols by the problems they solve."}
  - {kind: article, title: How Discord handles 2.5 million concurrent voice users, url: "https://discord.com/blog/how-discord-handles-two-and-half-million-concurrent-voice-users-using-webrtc", source: Discord, minutes: 15, why: "A forwarding server of their own, 850 machines, and which standard parts they left out."}
  - {kind: docs, title: Jitsi architecture, url: "https://jitsi.github.io/handbook/docs/architecture/", source: Jitsi, minutes: 8, why: "An open-source system whose parts you can look at and run yourself."}
interview:
  - q: Why no TCP for sound and pictures?
    level: staff
    a: TCP guarantees that everything arrives in order. If a packet's missing, everything after it waits until it's been sent again, and that takes at least one round trip. In a conversation the packet is then too late, and all the following ones have been held up needlessly. So UDP is used, and the application decides for itself. A lost piece of sound is bridged. For an important picture, a repetition may be requested, but only if there's still time.
  - q: What limits a media server?
    level: staff
    a: Usually the outgoing bandwidth and the number of packets per second, not the computing power, because it doesn't unpack anything. With ten people, ten streams come in and up to ninety go out. So I count outgoing streams and distribute calls accordingly. Not sending pictures that nobody can see at the moment helps the most.
---
"Can you hear me?" – "Yes, you–" – "Sorry, you first." – "No, you."

Everybody knows this conversation. It isn't caused by bad manners. It's caused by **delay**. If more than about 200 milliseconds pass between the mouth and the ear, our feeling for when the other person has finished stops working.

200 milliseconds, for recording, compressing, sending across half the world, unpacking and playing. The light in the cable alone needs 40 of them from Berlin to New York. **There's no time for anything unnecessary.**

## Late is the same as lost

If a file has a hole, it's broken. So TCP is meticulous: if a packet's missing, it's sent again, and everything after it waits.

A conversation is the other way round. If 20 milliseconds of sound are missing, you don't even hear it. If everything *stands still* for 300 ms because of it, you do.

:::quiz
questions:
  - q: "A packet with 20 ms of sound is lost. What's best?"
    options: ["Send it again and wait until then", "End the call", "Bridge it with something similar to what was before, and carry on", "Repeat the last second"]
    answer: 3
    why: "Good methods guess the missing piece so well that nobody notices. Often a small copy of the previous sound is packed into the next packet as well."
:::

So media goes over **UDP**: send off packets, no guarantee. Everything else the application does itself. On the receiving side there's a small **jitter buffer**: packets don't come evenly, so they're collected for a few dozen milliseconds and then played evenly. If the network's calm, it shrinks. If it's restless, it grows. It's the constant trade-off between "smooth" and "immediate".

## Who sends to whom?

:::slides
title: Four people in a call
nodes:
  a: user 0,0 Mia
  b: user 0,3 Ben
  s: gateway 5.4,1.5 Media server
  c: user 10.8,0 Carla
  d: user 10.8,3 Dan
frames:
  - title: "Everybody to everybody"
    text: Mia sends her picture three times. With ten people it would be nine times. No home connection can bear that upload.
    links: ["a ~> b", "a ~> c", "a ~> d"]
  - title: "One mixes"
    text: A server unpacks everything, builds one picture from it and packs it again. Each gets only one stream. But it's **enormously** computing-intensive and costs time.
    links: ["a ~> s", "b ~> s", "s ~> c: 1 finished picture", "s ~> d"]
    hot: [s]
  - title: "One forwards"
    text: Mia sends **once**. The server copies the packets to the others without opening them. Hardly any computing, hardly any delay.
    links: ["a ~> s", "s ~> b", "s ~> c", "s ~> d"]
:::

The third is called an **SFU** (*selective forwarding unit*), and is the standard today. For two people, a direct line is often enough. Mixing is only used where a single finished picture is needed, such as for a recording or for people joining by telephone.

## To each their own

Carla has fibre and a big screen. Dan's on a train. Mia's sending. In which quality?

If she adapts to Dan, Carla suffers. If she adapts to Carla, Dan's picture freezes.

:::compare
title: One sender, different receivers
tabs:
  - label: Simulcast
    text: |
      Mia sends **three sizes at the same time**: small, medium and large.

      The server passes the large one to Carla and the small one to Dan. If Dan's reception gets better, it switches over.
  - label: Layers
    text: |
      One stream with a base and additions (SVC). Dan only gets the base, and Carla everything.

      More economical in upload, but not every device can do it.
  - label: And even smarter
    text: |
      Mia's picture is only a thumbnail for Carla at the moment, since Dan's talking. So the small one's enough for Carla as well.

      **Whoever isn't seen isn't sent at all.** In a call with 50 people, that saves nearly everything.
:::

:::sort
prompt: The network's getting tight. What's sacrificed first?
buckets: [Give up first, Protect]
items:
  - {text: "Resolution of the small pictures", into: Give up first, why: "Hardly noticeable."}
  - {text: "The sound", into: Protect, why: "Without a picture it's a phone call. Without sound it's a silent film. And it needs very little."}
  - {text: "Frames per second, with a shared screen", into: Give up first, why: "Text must be sharp and not smooth. 5 pictures a second are enough."}
  - {text: "Sharpness of a shared spreadsheet", into: Protect, why: "Blurred figures are useless."}
:::

## Across the oceans

Mia, Ben and Carla are in Berlin. Dan's in Sydney. Where should the server be?

If it's in Berlin, Dan has a long way over the open internet. Better: **two servers**, one in Berlin, one in Sydney. Mia's stream crosses the ocean *once*, over a good line of your own, and in Sydney it's distributed. That's called **cascading**, and it also helps if a call has more participants than one server can manage.

:::order
prompt: "What happens when Mia presses \"join\"?"
items:
  - "Log in and check whether she's allowed to"
  - "Find a media server nearby with room"
  - "The two agree on what they both understand"
  - "Look for a way through the home router"
  - "Agree on keys, and from now on everything's encrypted"
  - "Sound first, then the picture"
why: "The fourth is the notorious one. Sometimes a strict company network allows nothing except ordinary web traffic. Then a relay server helps out, which costs time, but it works."
:::

:::cards
title: The bad day
items:
  - {front: "A media server with 400 calls dies.", back: "It hadn't saved anything that would be missed. The apps notice it within seconds and connect to a new one. A short stutter, and on it goes."}
  - {front: "Monday, 9:00", back: "All of Europe is starting its weekly meeting. The peak is known, so be ready beforehand. A call that's already running is never moved, and only new ones go elsewhere."}
  - {front: "\"The sound was bad\"", back: "Without measurements you're blind. Record for each call the delay, loss and size of the buffer, on both sides. Then you'll see that it was Dan's Wi-Fi."}
  - {front: "Echo", back: "The microphone hears the loudspeaker. The device calculates it out before sending. The server can't do anything about it."}
:::

:::note
kind: insight
title: Truly encrypted?
text: "Ordinary WebRTC encrypts from you **to the server**. There it's briefly readable. For true end-to-end encryption, the devices encrypt the contents once more, with a key that the server doesn't know. Because it only forwards, it doesn't have to be able to read the picture. But recording on the server and automatic subtitles then don't work any more. Tell people honestly which one they have."
:::

:::think
prompt: |
  A practice of doctors wants video consultations, 40 a day, mostly two people. A developer wants to build a media server of their own, "because of data protection". What do you think?
answer: |
  The data protection concern is right, but the conclusion isn't compelling. For two people you often don't even need a media server: the devices connect **directly**, encrypted from one to the other. What you need is a small service that brings the two together, and a relay for difficult networks, which only sees encrypted packets.

  But building it yourself means looking after it yourself. New browser versions, old phones, echo, company networks, and at 9 in the morning a patient who can't hear anything. That's a permanent job for a practice with 40 calls a day. In many countries there are certified providers for precisely this, and sometimes the certificate is even a condition for being able to bill for the consultation. That's the first thing I'd check.

  If it has to be in your own house, take something finished, such as Jitsi, and run it on a server in your own country.

  What people really notice is something else anyway: a link that works without installation, a test beforehand ("Can you see and hear yourself?"), a waiting room, and a telephone number in case it doesn't work. For an 80-year-old patient, this decides more than any architecture.
:::
