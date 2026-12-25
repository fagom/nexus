---
title: "Design: live sport for 50 million viewers"
level: staff
minutes: 30
summary: "A final, 50 million people at once, and the neighbours mustn't cheer before you do. Live video can't be prepared, can't be repeated and can't be postponed. How to build something that only gets one chance."
outcomes:
  - Calculate bandwidth and requests for a live event, and see that no single network is enough
  - Divide up the delay between the camera and the sofa
  - Protect the origin from millions of requests for something that doesn't exist yet
  - Prepare a day that can't be repeated, with stages for the emergency
key_points:
  - With films, the difficulty is choice. With live, it's simultaneity.
  - Everyone wants the same two seconds, and nobody has seen them before.
  - Delay is a budget that you spend on security. Decide who gets how much.
  - Keep two complete paths, and make sure that a viewer can change between them unnoticed.
  - What can be turned off during the match has to be decided before the match.
references:
  - {kind: article, title: Netflix Live Origin, url: "https://netflixtechblog.com/netflix-live-origin-41f1b0ad5371", source: Netflix TechBlog, minutes: 20, why: "The most important source for this lesson: two paths, held requests, priorities under load."}
  - {kind: article, title: "Netflix details its live streaming pipeline", url: "https://www.infoq.com/news/2025/12/netflix-live-streaming-pipeline/", source: InfoQ, minutes: 4, why: "The overview in four minutes, from the camera to the device."}
  - {kind: article, title: How Netflix scaled human operations for live events, url: "https://www.infoq.com/news/2026/04/netflix-live-human-ops-scale/", source: InfoQ, minutes: 4, why: "People, roles and practice. The part that's missing from most designs."}
  - {kind: article, title: "Netflix's live platform: what streaming engineers can learn", url: "https://streaminglearningcenter.com/blogs/netflixs-live-platform-what-streaming-engineers-can-learn-and-what-they-cant.html", source: Streaming Learning Center, minutes: 10, why: "A sober look from outside: what applies to you, and what only works at that size."}
  - {kind: video, title: "Why Did Netflix's Tyson-Paul Stream Fail at Scale—Or Did it Fail at All?", url: "https://www.youtube.com/watch?v=MLM7lkUqRRs", source: Streaming Media, minutes: 6, why: "Specialists discuss the bad day of this lesson, and don't all agree."}
interview:
  - q: How does live differ from films on demand?
    level: advanced
    a: With films I know the content beforehand, so I can calculate it for days and put it near the viewers at night. Live content is created two seconds ago, and everyone wants it at once. So the hit rate's excellent, but only if I manage the first moment, in which nobody's got the segment yet. In addition, the buffer is short, so I've less time to hide errors. And I can't try again tomorrow. That's why redundancy, rehearsals and prepared fallback stages weigh more here than any optimisation.
  - q: Where does the delay come from, and how would you reduce it?
    level: staff
    a: I'd write it down as a chain. Camera and contribution, encoding, packaging, distribution, and the buffer in the player. The buffer is nearly always the largest item, often three segments. So shorter segments or parts of segments help most, as the player can start before one's finished. But each second I take away is a second in which I could have hidden a hiccup. So I'd ask what the product needs. For betting it's a few seconds, for a concert 30 don't matter.
  - q: One of your CDNs is getting into trouble in the middle of the match. What happens?
    level: staff
    a: The players notice first, because they measure how quickly segments arrive. They have a list of several sources, and change over by themselves for the next segment. Beside that there's a central control that sees the errors by network and region, and shifts shares gradually. Not all at once, because otherwise I'd overload the second one with the crowd from the first. For this, the others need agreed reserves. If those aren't enough, I lower the top quality for everybody before anyone's picture freezes.
---
Final. 89th minute. You're watching the stream, and the neighbour's watching with an aerial.

From next door there's a shout. **Goal.** With you, the ball's still in midfield. Eleven seconds later you see it too, but the evening's spoilt.

And that's still the good case. In the bad one, a circle's turning on the screen, together with 50 million others.

A film can be prepared for days. A match happens **now**, exactly once, and everyone's watching at the same time. Ten minutes for you: what's the most expensive second of the whole evening, and what happens in it?

## 1. What are we building?

- One match, **50 million viewers at the same time**, worldwide
- Phones, televisions, browsers, on good and bad networks
- At most **20 seconds behind** the stadium
- The picture starts within 2 seconds
- Rewinding to the kick-off is possible
- There's no second attempt

We leave out commentary, advertising (it comes up again as a follow-up question) and rights.

Straight away, a question for the interviewer: **"What counts as failure?"** Slightly blurred for two minutes? Nobody will talk about that tomorrow. Frozen for ten seconds during the penalty? It'll be in the newspaper. That gives you the order for everything that follows: *better blurred than frozen.*

## 2. The calculation

**Bandwidth.** 50 million × 6 megabits per second = **300 terabits a second.** No single network has that lying around. This is why it always involves several, and boxes that are placed directly with the internet providers.

**Requests.** The video's cut into segments of 2 seconds. Every player fetches a piece of video and a piece of sound every two seconds: **50 million requests a second.**

**But**: how many *different* pieces are there? One match, ten quality levels, sound in 20 languages. Around 30 new files every two seconds. Fifteen a second.

:::bars
title: The strangest ratio in system design
unit: "/s"
caption: "Own calculation. Everyone wants the same thing. Nobody has it yet."
items:
  - {label: "Requests from viewers", value: 50000000}
  - {label: "New files", value: 15}
:::

:::note
kind: insight
title: The simplest load in the world, except in one moment
text: |
  Each file's requested millions of times. Any cache does wonders with that. But every two seconds, a new one's born, and in **that** moment, it's in no cache at all, and everyone wants it. The whole design is about this moment, 15 times a second, for three hours.
:::

And the **ramp**. Between ten minutes before kick-off and the kick-off, 30 million come. That's 50,000 new ones a second, and each logs in, checks their subscription and loads a start page. More evenings have failed there than with the video.

## 3. The simple design

:::slides
title: From the stadium to the sofa
nodes:
  s: client 0,1.6 Stadium
  e1: worker 4.6,0 Encoder A
  e2: worker 4.6,3.2 Encoder B
  o: blob 9.4,1.6 Origin
  c: cdn 14,1.6 CDNs | several
  v: crowd 18.4,1.6 50 million
frames:
  - title: Two paths, from the beginning
    text: "The picture leaves the stadium on two separate lines, to two separate regions. Not as a replacement. Both run all the time."
    links: ["s ~> e1", "s ~> e2"]
    hot: [e1, e2]
  - title: Ten sizes at once
    text: "Each encoder makes ten quality levels, cut into pieces of 2 seconds, **at exactly the same places**. Piece 1,042 from A fits after piece 1,041 from B."
    links: ["e1 ~> o", "e2 ~> o"]
    hot: [e1, e2]
  - title: The origin chooses
    text: "Has A delivered a damaged or empty piece? Then it takes the one from B. The viewer doesn't notice a thing."
    links: ["e2 ~> o"]
    hot: [o]
  - title: Spread out
    text: "Several networks fetch each piece once per region, and pass it on to millions."
    links: ["o ~> c", "c ~> v"]
    hot: [c]
  - title: The player decides
    text: "It measures how quickly the pieces come, and selects the next size itself. If a network's slow, it changes to another one."
    links: ["v ..> c"]
    hot: [v]
:::

The second picture hides the most important detail. Both encoders have to cut **in step**, with the same numbering. Netflix calls it *epoch locking*: both count from a common moment. Only then can you change between the paths for each single piece. Without it, a changeover is a jolt or a restart.

## 4. Deep dive 1: eleven seconds behind the neighbour

Where do they go?

:::bars
title: From the kick to your eye
unit: " s"
caption: "Typical orders of magnitude with 2-second segments, own assumptions. The buffer in the player's the largest item, and it's deliberate."
items:
  - {label: "Transport from the stadium", value: 2}
  - {label: "Encoding and cutting", value: 4}
  - {label: "Origin and CDN", value: 1}
  - {label: "Buffer in the player", value: 8}
:::

The buffer isn't sloppiness. It's your insurance. If the wifi drops out for three seconds, you've got eight in reserve, and nobody notices.

:::compare
title: How far behind may it be?
tabs:
  - label: 30 seconds
    text: |
      Very robust. Each error can be repaired twice before anyone sees it.

      Fine for a concert or a speech. With sport, your phone tells you about the goal before the picture does.
  - label: 10 seconds
    text: |
      About as quick as ordinary television by cable or satellite. A good goal for sport.

      Requires short segments, or segments that are sent in parts while they're still being created.
  - label: Under 1 second
    text: |
      For live betting, auctions and conversations. That needs a different technique, as with video calls, and nearly every advantage of the CDN is lost.

      With 50 million it's extremely expensive. Ask three times whether it's really needed.
:::

And a small thing with a large effect: **the notification**. If the goal is sent to the phone immediately, you spoil it for your own viewers. So hold it back by as much as the stream's behind.

:::quiz
questions:
  - q: "Why do both encoders have to cut at exactly the same places?"
    options: ["So that the files are the same size", "So that each single piece can be taken from either of the two paths", "Because the law requires it", "To save electricity"]
    answer: 2
    why: "Only then is a fault on one path a question of choosing the next piece, and not an interruption."
  - q: "What do you do first if the bandwidth in a country gets tight?"
    options: ["Take away the highest quality levels for everyone there", "Log out half of the viewers", "Make the segments longer", "Restart the players"]
    answer: 1
    why: "Better blurred than frozen. This costs a bit of sharpness, and saves the evening."
:::

## 5. Deep dive 2: the file that doesn't exist yet

Every two seconds. Piece 1,042 is about to be finished. A few million players are slightly early, and are already asking for it.

*"404, doesn't exist."* So they ask again. And again. And because nothing can be cached if nothing's there, it **all goes through** to the origin.

:::slides
title: The storm in front of a closed door
nodes:
  v: crowd 0,1.6 Players
  c: cdn 5.4,1.6 CDN
  o: server 11,1.6 Origin
  e: worker 16,1.6 Encoder
frames:
  - title: Too early
    text: "“1,042, please.” It isn't there yet. The answer's a no, everyone asks again after 100 ms, and the origin's working for nothing."
    links: ["v ~> c", "c ~> o: 1042?"]
    hot: [o]
  - title: One asks, the others wait
    text: "The CDN sends **one** request per region to the origin. The other million wait at the CDN."
    links: ["c ~> o"]
    hot: [c]
  - title: Hold instead of refuse
    text: "The origin knows the timetable: 1,042 comes in 300 ms. So it doesn't say no, but **keeps the request open**."
    links: ["o ..> c: a moment"]
    hot: [o]
  - title: There it is
    text: "The piece arrives, and all the waiting ones get it in the same moment. Not one question too many."
    links: ["e ~> o", "o ~> c", "c ~> v"]
    hot: [o, c]
:::

And for pieces that are far in the future or don't exist at all: the no is itself cached, exactly until the time at which it could change. Because each segment has the same length, this can be calculated. **A predictable timetable is worth its weight in gold here.**

The second protection: **paths and priorities**. Writing new pieces mustn't compete with reading. Netflix separates the two completely. And for reading: whoever wants the current picture comes before those who are rewinding to the first half. If it gets tight, rewinding waits.

Their experience with storage is instructive too. An ordinary object store kept its promises, but it wasn't built for *"every write within two seconds, always"*. So they moved to a replicated database with a cache in front of it. The mean value wasn't the problem. The rare outlier was, because here every single one is visible.

## 6. Deep dive 3: the ten minutes beforehand

30 million people come between 19:50 and 20:00. What does each one need?

:::sort
prompt: "The login service is groaning. What can you do without for a few hours?"
buckets: [Has to work, Can be switched off]
items:
  - {text: "Playing the video", into: Has to work, why: "Everything else serves this."}
  - {text: "Personal recommendations on the start page", into: Can be switched off, why: "Tonight, everybody gets the same large picture: the match."}
  - {text: "Checking the subscription", into: Has to work, why: "But if the check fails: let them in. A few free viewers are cheaper than a million furious ones."}
  - {text: "Saving the position in the film every ten seconds", into: Can be switched off, why: "Every five minutes is enough. This saves a large part of the writes."}
  - {text: "Changing the profile picture", into: Can be switched off, why: "Nobody does this during the final."}
:::

Two tricks for the ramp. **Early:** as soon as the app's opened, the permission to watch is fetched, even half an hour beforehand, and not only when Play is pressed. **Spread:** if the stream breaks off, all players mustn't reconnect in the same second. So each waits a random time, and longer with each attempt. Otherwise, your second outage is of your own making.

And everything that scales automatically has to be **scaled up already**. 50,000 new people a second are quicker than any new server.

## 7. The bad day

15 November 2024. Mike Tyson against Jake Paul, live on Netflix, at the time by far its largest live event. The company reported a peak of **65 million simultaneous streams**.

And a lot of people saw a circle turning, a blurred picture, or nothing at all. The complaints filled the social networks that same night. Netflix spoke of a success with weaknesses. Six weeks later, two football matches were due, on Christmas Day. They went considerably better.

What exactly went wrong was never published in detail. Specialists have discussed whether one should speak of failure at all: at that size, a small percentage is millions of people.

:::think
prompt: |
  You're responsible for the *next* event, in six weeks. You can't recreate 65 million viewers for a test. How do you find out all the same whether it'll hold? And what do you prepare for the case that it doesn't?
answer: |
  **Testing without 65 million.**

  1. *In pieces.* Each section on its own at double load: login, permission, origin, each CDN. Requests can be generated artificially, and 300 terabits can't. So test the networks with the partners and by calculation.
  2. *With real viewers.* Smaller events in the weeks before, each one deliberately a bit larger. Real devices behave in ways that no test thinks of: old televisions that ask five times after each error.
  3. *On ordinary film nights.* Have the ordinary players additionally carry out the live requests, without showing them. They're real devices in real living rooms.

  **For the emergency, a staircase**, written down beforehand, with a name beside each step:

  1. Take away the highest quality level.
  2. Switch off recommendations and secondary functions.
  3. Pause rewinding.
  4. Shift viewers between networks.
  5. Extend the buffer: ten seconds more delay for more peace.
  6. As a last step, a waiting room for new viewers, so that those already watching are left in peace.

  Every step has been tried out. Each has a threshold at which it's taken, and a person who's **allowed** to without asking. Nobody makes a good decision in the 89th minute if it's being thought about for the first time.

  And on the day itself: nobody rolls anything out. A day before, everything's frozen.
:::

## 8. What do you look at during the match?

:::order
prompt: "Six numbers on the big screen. Order them by how directly they say what viewers are experiencing."
items:
  - Share of viewers with a frozen picture right now
  - Time from pressing Play to the picture
  - Delay behind the stadium
  - Average picture quality
  - Hit rate of the CDN
  - Processor load of the origin
why: "The top ones come from the devices. The bottom ones are causes. If only the bottom two are red, you've got time. If the top one's red, you've got none."
:::

And always **by network and region**, never just in total. 2 percent errors worldwide sounds bearable. They can also be *everybody* with one provider in Brazil.

The measurements themselves have to be able to cope. If 50 million devices report every ten seconds, that's 5 million messages a second. So it's enough for one in a hundred to send everything, and the others only when something's wrong.

## 9. The interviewer changes the task

:::cards
title: Think first, then turn over
items:
  - {front: "\"Every viewer gets their own advertising.\"", back: "Now there's a moment in which 50 million people want **different** things, all in the same second. So decide well before the break who sees what, load the spots onto the device early, and spread that over minutes. If the decision isn't there in time, there's a default spot. The match mustn't wait for advertising."}
  - {front: "\"Not one final but 10,000 small matches at once.\"", back: "The opposite problem. Few viewers per match, so the hit rate is worse, and encoding dominates the costs. So fewer quality levels, only calculated once somebody asks for them, and a single path for matches with 200 viewers. The great redundancy is for the great matches."}
  - {front: "\"Somebody's re-streaming the match illegally.\"", back: "An invisible mark for each viewer: there are two versions of each piece, and the sequence in which someone gets them is their signature. After a few minutes, you know which account it is. But this doubles the files, and halves the hit rate. And decide beforehand what you do with it, during the match."}
  - {front: "\"Viewers in Africa on an expensive mobile network.\"", back: "Other levels at the bottom: 300 kilobits, or sound only with still pictures. Cheap phones can't handle the newest codec, so keep the old one. Boxes placed with the mobile providers. And show how much data it's using, as this is real money there."}
  - {front: "\"After the match, it should be available as a film.\"", back: "Immediately: the segments are still there, and a new list makes a recording out of them. Overnight it's encoded again, more slowly and better, at half the size for the same picture. Now you've got time, so use it. And let the title not say who's won."}
:::

## 10. What does each level sound like?

:::compare
title: "\"How do you make sure that the stream doesn't fail?\""
tabs:
  - label: Senior
    text: |
      "Two encoders, a replicated origin, two CDNs, adaptive bitrate and plenty of reserve."

      The right parts. How do you know that switching over works?
  - label: Staff
    text: |
      "Both paths are always active, and the origin chooses per segment, so changing isn't a special case but routine. Before the event, we switch off one part after another at half load. And there's a staircase of measures with thresholds, starting with taking away the highest quality."

      Redundancy that's constantly in use, and a plan for running short.
  - label: Principal
    text: |
      "The technology's half of it. For the evening, I need one person who decides, five who may act, a direct line to every partner and a rehearsal in which it really hurts. I'd have two smaller events beforehand, and only announce the big one if they went well. And I'd agree with management now what we say in the first ten minutes if something goes wrong."

      Builds the event as a whole, and not only the pipeline.
:::

:::quiz
questions:
  - q: "A player asks for a segment that'll be finished in 300 ms. What's the best answer?"
    options: ["404 straight away", "The previous segment again", "Keep the request open, and answer as soon as the segment's there", "Redirect to the other encoder"]
    answer: 3
    why: "A no creates more questions immediately. As the timetable is known, waiting is the cheapest answer."
  - q: "The subscription check fails 5 minutes before kick-off. What do you do?"
    options: ["Let everyone in, and check later", "Nobody gets in", "Postpone the match", "Only let in the oldest customers"]
    answer: 1
    why: "The damage from a few free viewers is small and known. The damage from locked-out paying customers is neither."
  - q: "What's typically the largest part of the delay?"
    options: ["The line from the stadium", "The CDN", "The speed of light", "The buffer in the player"]
    answer: 4
    why: "It's the insurance against hiccups. Whoever shortens the delay is buying less insurance."
:::

## 11. Now you

45 minutes, aloud. Then tick off:

- Did I calculate bandwidth and the number of *different* files?
- What happens in the half second in which a new piece is created?
- Can I switch between the two paths without anybody noticing?
- Where are the seconds of delay, and what do I get for them?
- What do I switch off first, and who's allowed to?
- How did I test it, although I can't recreate 50 million people?

:::video
youtube_id: MLM7lkUqRRs
title: "Why Did Netflix’s Tyson-Paul Stream Fail at Scale—Or Did it Fail at All?"
channel: Streaming Media
minutes: 6
why: "Short, and with different opinions. Which do you find most convincing?"
:::
