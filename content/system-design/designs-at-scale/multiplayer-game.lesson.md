---
title: "Design: the backend of a multiplayer game"
level: staff
minutes: 30
summary: "Ten players, one truth, 128 decisions a second. Everybody sees a world that's already past, and still it has to feel fair. How game servers calculate, how players are brought together, and why a game with 50 million players doesn't come back by pressing a button."
outcomes:
  - Calculate the budget per tick, and derive the number of servers from it
  - Explain prediction, rewinding and interpolation with a single example
  - Distribute matches across regions, and update servers without interrupting any
  - Plan the return after an outage, when everyone wants in at once
key_points:
  - The server decides, the client guesses. The art lies in the client nearly always guessing right.
  - Nobody sees the present. You can only choose who bears the disadvantage.
  - A match is short and lives in one place. That makes many hard things easy.
  - Around the match lies an ordinary platform, and that's the one that fails most often.
  - A cold cache is a different system. Whoever's never started it empty doesn't know it.
references:
  - {kind: article, title: "VALORANT's 128-tick servers", url: "https://www.riotgames.com/en/news/valorants-128-tick-servers", source: Riot Games, minutes: 15, why: "How a frame went from 50 to under 2 milliseconds. A model for every performance budget."}
  - {kind: article, title: "Peeking into VALORANT's netcode", url: "https://www.riotgames.com/en/news/peeking-valorants-netcode", source: Riot Games, minutes: 18, why: "Delay, prediction and fairness, with real numbers and honest trade-offs."}
  - {kind: article, title: "Roblox return to service, 28 to 31 October 2021", url: "https://about.roblox.com/newsroom/2022/01/roblox-return-to-service-10-28-10-31-2021", source: Roblox, minutes: 25, why: "The bad day of this lesson. 73 hours, very openly described."}
  - {kind: video, title: "Developer Update: Let's Talk Netcode", url: "https://www.youtube.com/watch?v=vTH2ZPgYujQ", source: PlayOverwatch, minutes: 18, why: "The makers of Overwatch show delay and prediction in pictures. Understandable without any previous knowledge."}
interview:
  - q: Why does the server decide who's hit, and not the player's own computer?
    level: advanced
    a: Because the computer belongs to the player, and so does everything that's running on it. If the client says "I've hit them", then a manipulated client says it always. So the client only sends intentions, like "I'm moving forwards" and "I shot in this direction at this moment". The server calculates the world and decides. So that it doesn't feel sluggish, the client shows the likely result of its own movement immediately, and corrects itself if the server disagrees. In addition, the server only sends each player what they may see, otherwise somebody will read enemies through walls from memory.
  - q: How do you update the game servers without interrupting matches?
    level: staff
    a: A match lasts for perhaps 40 minutes, and so I never have to move one. New matches are started on servers with the new version, and the old ones don't get any new ones and are switched off when they're empty. After an hour, everything's changed over. Client and server have to fit together, so matchmaking only brings together players with a matching version. For an urgent error I can stop new matches with the old version, but I'd only break off running ones if they were being damaged anyway.
  - q: Matchmaking takes too long at night in Brazil. What do you do?
    level: staff
    a: There are too few players at that time, so no algorithm can be good at everything. I'd loosen the criteria step by step while someone's waiting. First, a wider range of skill, then a neighbouring region with a higher delay, but only up to a limit at which it's still fun. And I'd reduce the number of separate queues at night, because five game modes divide a small crowd into five even smaller ones. I'd measure waiting time, balance of the matches and delay together, as improving one always costs the others.
---
You step round the corner. Your opponent sees you, shoots, hits.

On your screen, you were already **behind the wall again**. "That can't be!"

And yet it can. You're looking at a world that's about a tenth of a second old. So's your opponent, but at a *different* one. And somewhere, there's a server that has to decide between the two. 128 times a second. In such a way that both of you think it's fair.

It can't be entirely fair, since the speed of light is what it is. Today's design is about who bears the disadvantage. Ten minutes for you: who would **you** let have it?

## 1. What are we building?

The backend for a competitive shooter, five against five.

- **3 million players at once**, 50 million registered
- A match lasts for around 40 minutes
- Most should have a delay of less than **35 ms**
- Matches of similar strength, found in under a minute
- Friends, groups, items, statistics
- Cheating should be hard

We leave out graphics, sound and payment.

You notice that these are **two systems**. One calculates matches, in milliseconds, with 10 participants. The other is an ordinary large platform with logins and lists. They've got hardly anything in common, and you should separate them immediately.

## 2. The calculation

The server calculates the world anew 128 times a second. One such step is called a **tick**, and it may take **7.8 ms**.

But if one match has a whole processor core to itself, that's far too expensive: 300,000 matches, 300,000 cores. Riot wanted three matches per core. So divide by three, take off some for the operating system, and what's left is **2.34 ms** per tick.

They started at **50 ms**.

:::bars
title: Time per tick, before and after
unit: " ms"
caption: "According to Riot. In the end it was under 2 ms. Every subsystem got its own small budget."
items:
  - {label: "At the beginning", value: 50}
  - {label: "Permitted per tick", value: 7.8}
  - {label: "Permitted with three matches per core", value: 2.34}
:::

And the servers? 36 cores × 3 = **108 matches** per machine, so 1,080 players. For 3 million players, around **2,800 machines**, spread over the world.

:::note
kind: insight
title: One number that carries the whole business
text: |
  Without this work, it'd be 20 times as many machines, and the game wouldn't pay. That's rare, by the way: in most systems, a faster programme is nice. Here, **CPU time per tick is the product**. That's why it's worthwhile optimising individual animations here.
:::

The network's harmless by comparison: some 100 bytes per tick and player, so perhaps 100 to 200 kilobits a second. It's not about the quantity, but the **punctuality**.

## 3. The simple design

:::slides
title: Two worlds, one player
nodes:
  p: client 0,1.6 Player
  l: gateway 4.8,0 Platform | login, friends
  m: service 9.6,0 Matchmaking
  f: service 14.4,0 Fleet
  g: server 17.4,3.4 Game server
  d: db 8,3.4 Profiles
frames:
  - title: Log in
    text: "Ordinary web technology. Friends, groups, items. Half a second doesn't hurt anyone here."
    links: ["p ~> l", "l ~> d"]
    hot: [l]
  - title: Look for a match
    text: "Matchmaking looks for ten people of similar strength who can all reach the same data centre quickly."
    links: ["l ~> m"]
    hot: [m]
  - title: Get a place
    text: "The fleet knows where there's a free slot. It gives an address and a one-time key."
    links: ["m ~> f", "f ~> g: reserve"]
    hot: [f]
  - title: Play
    text: "From now on, the player talks **directly** to the game server. The whole platform could fail, and the match would carry on."
    links: ["p ~> g"]
    hot: [g]
  - title: Finished
    text: "The result's written once, durably, with an ID for the match. Then the memory's emptied. The next one, please."
    links: ["g ~> d: result"]
    hot: [d]
:::

The fourth picture is the most valuable decision in the whole design. **A running match depends on nothing.** Make a note of this for section 8.

And between player and server, UDP is used and not TCP. If a packet with a position from 50 ms ago gets lost, nobody wants it any more. TCP would stop everything until it had been delivered again.

## 4. Deep dive 1: the present doesn't exist

Your click needs 17 ms to the server, and the answer 17 back. If your character only moved when the server said so, it'd feel like controlling a puppet through treacle.

Three tricks together solve this:

:::slides
title: How one shot is decided
nodes:
  a: client 0,1.6 You
  s: server 8,1.6 Server
  b: client 16,1.6 Opponent
frames:
  - title: Guess yourself
    text: "You press “forwards”. Your computer moves you **immediately**, and sends it to the server. It nearly always comes to the same result."
    links: ["a ~> s: forwards"]
    hot: [a]
  - title: See others in the past
    text: "Positions of the opponent arrive irregularly. So your computer shows them slightly delayed, and draws a smooth line between two known points."
    links: ["b ~> s", "s ~> a: positions"]
    hot: [a]
  - title: The shot
    text: "You shoot at what you **see**. That's an opponent from about 60 ms ago. You send: “I shot at tick 5,120, in this direction.”"
    links: ["a ~> s: tick 5120"]
    hot: [a]
  - title: The server rewinds
    text: "It keeps the last few hundred milliseconds. It puts the opponent back where they were at tick 5,120, and checks. Hit."
    links: ["s ~> b: hit"]
    hot: [s]
  - title: And the opponent?
    text: "They'd already been behind the wall for 60 ms. For them it feels wrong. Yet somebody **has** to bear the difference."
    links: ["s -> b"]
    hot: [b]
:::

Why does the shooter get their way? Because otherwise everyone would have to aim **in front of** their opponent, depending on their own line. That would feel far worse, and for everybody.

But there's a limit. Someone with a delay of 400 ms would be able to hit people who've long since been in another room. So it's only rewound by a fixed maximum. Whoever has a worse line than that bears the rest themselves.

That's also where *peeker's advantage* comes from: whoever comes round the corner sees the other person sooner than they're seen. It can't be removed, only made smaller. Riot did so with quicker ticks, closer servers and smaller buffers, and names a reduction of around 40 ms, 28 percent.

:::quiz
questions:
  - q: "Your computer shows you moving immediately, before the server's agreed. What happens if the server disagrees?"
    options: ["The game breaks off", "Your computer's always right", "Your position is corrected to the server's, and your inputs since then are applied again", "The opponent's asked"]
    answer: 3
    why: "The server has the truth. Because prediction is almost always right, you rarely notice. If you do, it's called rubber banding."
  - q: "Why is the server only allowed to rewind for a limited time?"
    options: ["Its memory's full", "Otherwise players with a bad line would hit opponents who've been in safety for ages", "Because UDP demands it", "It isn't limited"]
    answer: 2
    why: "Rewinding shifts the disadvantage from the shooter to the target. The limit prevents bad lines from becoming an advantage."
:::

## 5. Deep dive 2: 2.34 milliseconds

What does one do with such a budget? You can apply the method anywhere:

:::order
prompt: "From 50 to 2 ms. What order makes sense?"
items:
  - Measure where the time goes, by subsystem
  - Give each subsystem a budget and a person responsible
  - Leave out what doesn't affect the result
  - Calculate the rest less often, or only if something's changed
  - Set up the operating system and the hardware for it
  - Make every change in the automatic test prove that it stays within the budget
why: "Most of the gain comes from leaving things out. The last step ensures that it isn't used up again in a year."
:::

Two examples from Riot's report. Animations are calculated on the server so that hits are right, but only every fourth frame, with an estimate in between. And in the phase in which everybody's shopping and nobody can shoot, they're switched off altogether.

And the **operating system**: it occasionally moved a programme to another core. That cost half a millisecond, a fifth of the entire budget. So the matches are tied to their cores.

What's a good sign that you've understood this? You don't talk about the average. **A tick that takes 20 ms every ten seconds** ruins the match, even if the average's excellent.

## 6. Deep dive 3: ten people who suit one another

:::compare
title: What does the matchmaking look for?
tabs:
  - label: Close
    text: |
      All ten have to reach the same data centre with a good delay. Their devices measure that beforehand, regularly, to all of them.

      It isn't the place on the map that counts. Some lines take strange detours.
  - label: Evenly matched
    text: |
      Each player has an estimated skill and an **uncertainty**. After three matches, one hardly knows anything about them.

      And a group of five friends who can hear each other is stronger than five strangers.
  - label: Quick
    text: |
      Nobody waits for five minutes for the perfect match. So the net gets wider with every ten seconds.

      Exception: the very best. There are few of them, and they know that they have to wait.
:::

All three together don't work. You can have two at any time, and all three only with a very large number of players. That's the real reason why games are reluctant to introduce new modes: **each mode divides the crowd.**

Technically it's surprisingly small. 3 million players with 40-minute matches are 1,250 players a second who are looking. That's fine **on one machine per region**, entirely in memory. If it dies? Then the players press again. The search needn't be durable, and that saves you a lot of trouble.

The result has to be, however. *"I won and it doesn't count"* is the worst mail that support can get. So the result of the match is delivered with an ID until it's been confirmed, and counted exactly once.

## 7. Cheating, and being attacked

:::sort
prompt: Where do you stop it?
buckets: [Through the design of the server, Only through observation]
items:
  - {text: "Running faster than is possible", into: Through the design of the server, why: "The server calculates the movement itself. A wish for more is simply ignored."}
  - {text: "Seeing opponents through walls", into: Through the design of the server, why: "Don't send the position if it isn't visible. What isn't on the computer can't be read out."}
  - {text: "A programme that aims for the player", into: Only through observation, why: "To the server it looks like a very good player. You need statistics, checks on the computer and reports."}
  - {text: "Deliberately losing for money", into: Only through observation, why: "Every move is permitted. Only the pattern over many matches gives it away."}
:::

And the classic: somebody's about to lose, and floods the game server with traffic until it gives up. So players never learn each other's addresses. And the server's own address is hidden behind a network of relays, which throws away everything that doesn't carry a valid key, long before it reaches the match.

## 8. The bad day

28 October 2021. **Roblox**, at that time with around 50 million players a day, is down. Not for an hour. For **73 hours**.

At the bottom of the platform there was a small service with which all the others found each other: *where is the friends list running?* Without it, nobody knew where anything was. A single cluster of it supported several tasks at the same time.

A newer feature that was supposed to save load did the opposite under this particular load. Beneath that, a second problem was hidden, in the storage library. Both looked the same. The team swapped hardware, went back to an earlier state, reduced the load. Nothing helped for long.

And the most bitter part: **the monitoring needed the very same service**. When it was ill, they were blind.

:::think
prompt: |
  After two and a half days, the cause has been found and repaired. The databases are intact. Now everyone's waiting, and 50 million players are waiting too. Why don't you just switch it back on? Write down what you'd do in the next twelve hours.
answer: |
  Because the platform's **cold**. Roblox's caches normally handle a billion requests a second. Now they're empty. If everyone comes back at once, every one of these requests goes to the databases. They've never seen that load, and would fall over within seconds. You'd have a second outage, and one of your own making.

  In this state, it's a different system from the one you know: the same parts, a different behaviour.

  **How they did it, and how you should do it:**

  1. Roll out the caches anew, empty and healthy.
  2. Fill them **before** the players come: the most popular content, the most active players.
  3. Let in a small share. Roblox controlled this through DNS, in steps of about ten percent.
  4. After each step, wait and look: database load, hit rate, errors. Only then the next one.
  5. Be prepared to go back one step.

  **What you'd change in the design:**

  - *The door has to exist beforehand.* A limit for logins which one person can set with a number. Not something you invent on the third night.
  - *Monitoring mustn't depend on what it's monitoring.* Roblox has resolved this circular dependency.
  - *One cluster for everything is one point for everything.* Split it up, by task and by location.
  - *Practise starting empty.* Once a quarter, one region from zero, with real load. Very few companies can do it, and all of them believe they can.

  Now also think back to the fourth picture in section 3. In a design in which a running match depends on nothing, the matches would at least have been played to the end.
:::

## 9. The interviewer changes the task

:::cards
title: Think first, then turn over
items:
  - {front: "\"Not 10 but 100 players in one match.\"", back: "Everybody has to know about everybody: 100 times 100 instead of 10 times 10. So send each player only what's near and important. The enemy 20 metres away 60 times a second, the one a kilometre away twice. And calculate less often: 30 ticks instead of 128. It's a different game with a different promise."}
  - {front: "\"A large world without end, thousands in one place.\"", back: "Divide the world into areas, each on one server, and hand over players at the border, with a strip that both know about. The hard case is a festival in the village square: a thousand in one spot. Then you can only divide the crowd (several copies of the square), or slow down time. Some games really do that."}
  - {front: "\"A release day with 20 times the players.\"", back: "Game servers are simple: rent more of them, they don't depend on each other. The danger's the platform around them, with its friends lists and shops. So have a queue at login, deliberately with a visible place in it. A queue is annoying for a day. A game that breaks off matches will be known for that."}
  - {front: "\"A player loses the connection for 20 seconds.\"", back: "The match carries on, and their character stands still or is taken over by a bot. The server keeps their place for a few minutes. When they come back, they don't get the missed ticks but the current state in one piece. Whoever leaves deliberately gets a waiting time. The two look the same at first, so be mild the first time."}
  - {front: "\"Records of all the matches, to watch again.\"", back: "Don't record a video but the inputs and the states. A match is then a few megabytes, and you can watch it from every angle. The catch: it only runs with the version of the game with which it was recorded. So either keep old versions, or delete recordings after a few weeks."}
:::

## 10. What does each level sound like?

:::compare
title: "\"How do you reduce the delay?\""
tabs:
  - label: Senior
    text: |
      "More data centres closer to the players, UDP and small packets."

      Right, and without locations nothing else works.
  - label: Staff
    text: |
      "I write down the chain: input, network, waiting for the next tick, calculating, network, buffer, screen. The network's only two of seven items. A quicker tick saves half a tick on average, twice. And with a better route through our own network I often gain more than with another location, as the outliers disappear."

      Breaks it down, and knows where it's cheapest.
  - label: Principal
    text: |
      "What do we want to promise? 'Under 35 ms for 70 percent of players' is something we can plan locations and routes for. And for the remaining 30 percent, we need an honest answer: do they play with a disadvantage, separately, or not at all? For me, that's part of the design and not an excuse. Otherwise somebody decides it by accident, with a constant in the code."

      Turns a wish into a promise, and looks after those it doesn't apply to.
:::

:::quiz
questions:
  - q: "Why is TCP unsuitable for positions in a shooter?"
    options: ["A lost packet holds up all the later ones, although they'd be more important", "TCP is unencrypted", "TCP can only send text", "TCP is too expensive"]
    answer: 1
    why: "Old positions are worthless. Better to lose one than to wait for it."
  - q: "The matchmaking service crashes. What's been lost?"
    options: ["All running matches", "The skill ratings", "The items", "Only the current searches, and players simply press again"]
    answer: 4
    why: "Matches run independently, and results are stored durably. That's why this service may live in memory."
  - q: "After a long outage, the platform's repaired. What's the greatest danger?"
    options: ["Players have forgotten their password", "Empty caches, and all the players at once", "The game servers are too warm", "Too few matches"]
    answer: 2
    why: "Without a cache, the databases get a load they've never seen. So fill first, and then open up in steps."
:::

## 11. Now you

45 minutes, aloud. Then tick off:

- Did I separate the match from the platform?
- What's my budget per tick, and how many machines does that make?
- Who bears the disadvantage of the delay, and up to what limit?
- What does the server send the player, and what does it deliberately not send?
- Does a match carry on if everything around it fails?
- How do I get 50 million players back in after an outage?

:::video
youtube_id: vTH2ZPgYujQ
title: "Developer Update | Let's Talk Netcode | Overwatch"
channel: PlayOverwatch
minutes: 18
why: "Shows prediction, delay and rewinding in pictures. After that, section 4 is quite clear."
:::
