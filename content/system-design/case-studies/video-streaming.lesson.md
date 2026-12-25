---
title: "Design: video streaming"
level: advanced
minutes: 16
summary: One upload, a hundred versions, a million viewers with a million different connections. Why videos are cut into little pieces, and why storage isn't the expensive part.
outcomes:
  - Follow a video from the upload to the screen
  - Explain how the player adapts to a bad connection
  - Estimate where the costs arise
key_points:
  - A video is cut into pieces of a few seconds. Everything else follows from that.
  - The player decides on the quality, anew for each piece.
  - A few videos get nearly all the views. They belong close to the people.
  - Sending costs more than storing. Every percent saved in file size is real money.
references:
  - {kind: article, title: How video works, url: "https://howvideo.works/", source: Mux, minutes: 30, why: "The whole path of a video, interactive and without previous knowledge."}
  - {kind: docs, title: HTTP Live Streaming, url: "https://developer.apple.com/streaming/", source: Apple, minutes: 15, why: "The most widespread method, with sample streams to look at."}
  - {kind: paper, title: Open Connect overview, url: "https://openconnect.netflix.com/Open-Connect-Overview.pdf", source: Netflix, minutes: 15, why: "How Netflix places its own servers directly with internet providers."}
interview:
  - q: Why are videos cut into segments?
    level: advanced
    a: For three reasons. The conversion can run in parallel, so that a one-hour film is finished in minutes. The player can switch to a different quality at each boundary when the connection changes. And each piece is an ordinary small file that any CDN can store. Jumping to the middle works as well, by fetching the piece from there. The length is a trade-off, usually between two and six seconds. Short ones react faster, and long ones compress better.
  - q: How do you save money when 95% of the videos are hardly ever watched?
    level: advanced
    a: I don't produce all the versions beforehand. At first there are only two or three common qualities, and more expensive ones are only created once a video gets enough views. In addition, rarely watched ones move to a cheaper storage class, and they aren't distributed to all the edges of the CDN. For the popular ones I do the opposite. There, a more thorough compression is worth it, because it saves on every single one of millions of views.
---
Someone films their cat. 4K, three minutes, 1.2 gigabytes.

Two hours later, two million people want to see the cat. One on a huge television, one on an old phone in the underground, where the signal comes and goes. **Everybody should just be able to press play.**

You can't simply send them the 1.2 gigabytes. How it's done instead is one of the most beautiful pieces of engineering on the web.

## The idea: cut it up

You cut the video into **pieces of a few seconds**, and create every piece in several qualities. In addition there's a table of contents, the *manifest*, which says where everything is.

:::slides
title: From the upload to the cinema
nodes:
  u: user 0,1.5 Cat person
  o: blob 3.6,1.5 Original
  w: worker 7.2,1.5 Converters | hundreds
  s: blob 10.8,0 Pieces | 240p to 4K
  m: doc 10.8,3 Manifest
frames:
  - title: "Upload"
    text: In parts, straight to storage. You know this from the lesson on large files.
    links: ["u ~> o: 1.2 GB"]
  - title: "Cut and distribute"
    text: "The video becomes 45 pieces of 4 seconds each. Many computers convert at the same time. That's how an hour-long film is finished in minutes."
    links: ["o ~> w: 45 pieces"]
  - title: "Several qualities"
    text: Each piece in, say, six sizes and two methods of compression. In addition there are previews, subtitles and checks for prohibited content.
    links: ["w ~> s", "w -> m"]
  - title: "Release"
    text: As soon as the first qualities are finished, people can watch. The best ones follow.
    links: ["s -> m", "m ~> u: online"]
:::

The conversion is called **transcoding**, and it's computing-intensive. If one of the hundred computers crashes, only its piece is repeated. That's the second benefit of cutting it up.

## The player is in charge

Now the clever part. The server doesn't decide what quality is sent. **The player does**, anew for each piece.

:::slides
title: Mia rides the underground
nodes:
  p: client 0,1.5 Player | 20 s in reserve
  c: cdn 9.6,1.5 CDN nearby
frames:
  - title: "The start"
    text: The player fetches the table of contents, and starts carefully with a small quality so that the picture's there quickly.
    links: ["p ~> c: manifest", "c ~> p: piece 1, 480p"]
  - title: "Good reception"
    text: "Piece 1 arrived in a quarter of the time it plays. So there's room. The next one's fetched in 1080p, and a reserve builds up."
    links: ["p ~> c: piece 2, 1080p", "c ~> p"]
  - title: "Tunnel"
    text: The reserve is shrinking. The player switches to 240p. Mia sees a less sharp picture, but **it doesn't stop**.
    links: ["p ~> c: piece 7, 240p", "c ..> p"]
    hot: [p]
  - title: "Out again"
    text: The reserve is growing, and quality goes up again. Mia hasn't touched anything.
    links: ["p ~> c: piece 9, 1080p", "c ~> p"]
:::

This is called **adaptive streaming**, and the well-known formats are HLS and DASH. The remarkable thing: as far as the server's concerned, these are ordinary small files over ordinary HTTP. So any CDN can store them, and no special server is needed.

:::quiz
questions:
  - q: "What do you make the pieces: 1 second or 10 seconds?"
    options: ["1 second, the shorter the better", "10 seconds, the longer the better", "It's a trade-off. Short ones react faster to changes, and long ones compress better and mean fewer requests", "It doesn't matter"]
    answer: 3
    why: "Usual values are 2 to 6 seconds. For live broadcasts people tend towards shorter ones, because each piece must be finished before it can be sent."
  - q: "What annoys viewers most?"
    options: ["A slightly blurred picture", "The picture stopping in the middle", "A small logo", "The colours"]
    answer: 2
    why: "That's why the player would rather lower the quality than let the reserve run out. Measure the time to the first picture and the share of standstill, and not the average resolution."
:::

## Where the money goes

Let's do the sums. 100 million hours watched per day, at 2 gigabytes per hour. That's 200 petabytes a day, or **around 19 terabits per second** on average.

No data centre could or should send that. Nearly everything comes from the edge. And because sending is the largest item, three things are worth the effort:

:::cards
title: Three levers
items:
  - {front: "Compress better", back: "Newer methods such as AV1 need noticeably less data for the same picture. But they need more computing. **So only for videos that many people watch.**"}
  - {front: "Move closer", back: "Netflix places its own computers with internet providers and fills them at night with what will probably be watched tomorrow. The provider saves too, so both win."}
  - {front: "Adapt to the content", back: "A cartoon with flat areas needs less data than a football match. So choose the settings per video and not for everything alike."}
:::

:::sort
prompt: What effort is worth it?
buckets: [Full effort, Minimum]
items:
  - {text: "Video with 40 million views", into: Full effort, why: "Every percent is saved 40 million times."}
  - {text: "Holiday video with 3 views", into: Minimum, why: "Two qualities are enough, and cheap storage."}
  - {text: "Final of a World Cup, tomorrow at 8 p.m.", into: Full effort, why: "You know beforehand that everybody will come. Distribute as early as possible."}
:::

Views are distributed extremely unevenly. A tiny part of the videos gets nearly all of them, and the great mass is hardly ever seen. The popular ones lie at the edge everywhere, and the rest are fetched from the middle when someone asks for them.

## Live is different

With a film, everything's ready. With a football match, the pieces are created **while** they're being watched. Every stage costs time: recording, compressing, distributing, reserve in the player. With ordinary methods, that quickly makes 20 to 30 seconds. The neighbour with cable television is already cheering.

With shorter pieces, which are sent on while they're being created, you get down to a few seconds. For less than one second, such as a conversation with viewers, you need a different technique (WebRTC), and that's much more expensive with a million viewers.

:::note
kind: warning
title: Everybody at the same time
text: "With live events, a million players ask for the same new piece at the same moment, and it isn't at the edge yet. Without precautions, all go through to the origin. That's the stampede from the lesson on caching. The remedy is the same: one fetches, the others wait, and there's a middle layer in between."
:::

:::think
prompt: |
  An online school with 5,000 course videos and 20,000 pupils a day would like to "have its own Netflix". Which parts of this design does it need, and which would you buy?
answer: |
  Do the sums: 20,000 pupils × half an hour × 1 GB per hour are 10 TB a day. That's a lot for one server and nothing for a CDN. At a few cents per gigabyte, it's a few hundred euros a day at list prices, noticeably less with a contract. So there's nothing to be gained from building a distribution network.

  I'd buy the conversion, storage of the pieces, player and CDN as a finished service. There are several, billed by the minute. Building the pipeline yourself is instructive, takes months and is never finished, because every year brings new devices and formats.

  What I'd build myself is what makes it a school: courses, progress, "carry on where I stopped", questions at certain points in the video, and permissions. For protected videos, signed addresses are enough, with a few hours' validity. Genuine copy protection is only needed if contracts demand it.

  And two things in which a school differs from Netflix: subtitles aren't optional, because many people learn with them. And a small, sharp picture is more important than motion, since on slides with text, 480p with too much compression is unreadable. So check the settings with your own slides.
:::
