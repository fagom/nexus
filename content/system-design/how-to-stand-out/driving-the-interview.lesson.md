---
title: "Driving the interview"
level: staff
minutes: 25
summary: "At senior level you answer well. Above that, you lead: you choose what's worth talking about, keep an eye on the clock and make it easy for the interviewer to write down good things about you. How to do it, minute by minute."
outcomes:
  - Open with questions that change the design, and turn the answers into decisions
  - Choose the two deep dives yourself, and give a reason
  - Hand over at the right moments, so that leading doesn't become a lecture
  - Close with a summary that the interviewer can almost copy out
key_points:
  - The interviewer has to write a report afterwards. Give them sentences for it.
  - You suggest the way, and they may change it at any time.
  - Look for the one number that decides on the design, and say it out loud.
  - Go deep where it's hard, not where you know the most.
  - The last three minutes are the ones that are remembered best. Don't leave them to chance.
references:
  - {kind: article, title: System Design Delivery Framework, url: "https://www.hellointerview.com/learn/system-design/in-a-hurry/delivery", source: Hello Interview, minutes: 15, why: "One tried and tested timetable. Compare it with the one in this lesson, and make your own from both."}
  - {kind: article, title: System Design Interview Guide for Senior Engineers, url: "https://interviewing.io/guides/system-design-interview", source: interviewing.io, minutes: 24, why: "Written from the interviewer's side, with good and bad signals."}
  - {kind: article, title: Staff archetypes, url: "https://staffeng.com/guides/staff-archetypes/", source: StaffEng, minutes: 10, why: "What people at this level really do every day. That's what the interview's trying to find out."}
  - {kind: video, title: "System Design Interview: TikTok architecture with @sudocode", url: "https://www.youtube.com/watch?v=07BVxmVFDGY", source: Gaurav Sen, minutes: 46, why: "A whole interview. Watch only who's leading at each moment."}
interview:
  - q: You have 45 minutes. How do you divide them?
    level: staff
    a: Five minutes for questions, three for the numbers, then about ten for one simple, complete design. After that I name the two hardest places and suggest going into those, with about ten minutes each. The rest goes on operation, on the way there from today, and on a summary. I say this plan out loud at the beginning and ask whether it suits the interviewer. If they want to go somewhere else, that has priority, because they know what they still have to find out.
  - q: The interviewer says nothing at all. What do you do?
    level: staff
    a: I carry on leading, but I build in short stops with a real choice in them, such as "I could look at the hot key or at the region failure next. I'd take the hot key, because it breaks first. All right?" Then a nod is enough. Silence usually means that they're writing, and not that something's wrong. What I don't do is keep asking whether it's correct, since that hands over the lead and makes me seem unsure.
---
Two people get the same task. Both know the same things. One's told *"solid senior"*, and the other gets the staff offer.

What was the difference? Often it isn't in the drawing. It's in **who was driving**.

Think of a taxi and a mountain guide. The taxi driver asks where to go and takes you there. The guide says: *"There are two routes. The left one's shorter, but it's icy at midday. I'd take the right one. We'll have a break at the hut, and decide there whether the summit's still possible."* You feel in good hands, although you could object at any time.

This lesson assumes that you know the basic structure from *The design interview, step by step*. Here it's about steering.

## 1. Who you're really talking to

After the 45 minutes, somebody sits down and writes a report. Often from memory and half a page of notes. A group that has never seen you then decides with the help of this text.

So there's a simple question that you can ask yourself at any time: **what could they write down right now?**

:::sort
prompt: Would this sentence end up in the report?
buckets: [Worth writing down, Blows over]
items:
  - {text: "\"The writes aren't the problem, 200 a second is nothing. The one popular key is.\"", into: Worth writing down, why: "An assessment with a number, and it sets the direction."}
  - {text: "\"Then we'll put a load balancer here.\"", into: Blows over, why: "Everybody says this. It doesn't distinguish anyone."}
  - {text: "\"I'd leave out the queue. It'd only help from ten times the load.\"", into: Worth writing down, why: "Deliberately leaving something out, with the point at which that changes."}
  - {text: "\"We could use Kafka or RabbitMQ or SQS.\"", into: Blows over, why: "A list isn't a decision."}
  - {text: "\"If this fails at night, the person on duty sees X and does Y.\"", into: Worth writing down, why: "Somebody who has thought about operating it."}
:::

This isn't a trick. You only say what you're thinking anyway, but in a form that survives.

## 2. The first five minutes

Most people ask questions in order to have asked some. *"How many users?"* is noted down and never used again.

A good question has **two answers that lead to two different designs**. You can even say that:

> "May a message be shown twice? If so, this gets a lot simpler. If not, I'll need to remember what's been sent."

:::compare
title: The same question, three ways
tabs:
  - label: Obligatory
    text: |
      "What are the non-functional requirements?"

      You're giving your work to the interviewer. They'll say "you tell me".
  - label: Good
    text: |
      "How fresh does the data have to be?"

      Useful. But the answer "as fresh as possible" doesn't get you anywhere.
  - label: Leading
    text: |
      "I'd accept the figures being a minute old. Then a single job is enough instead of a stream. Does anything speak against that?"

      A suggestion with a consequence. They only have to say yes or no, and either answer moves you forward.
:::

The third form is the most powerful tool in this lesson: **suggest instead of asking.** Three or four of these, then write what's been agreed in the corner of the board. Including what you're **leaving out**.

And then the road map, in one breath:

> "I'll first calculate briefly what's large here. Then a simple design that works from end to end. After that I'd go into the two hardest places, and at the end I'd like five minutes for operation. If you'd rather go somewhere else, just say so."

20 seconds. From now on, you're driving.

:::quiz
questions:
  - q: "Which question changes the design the most?"
    options: ["\"Should I use the cloud?\"", "\"Is it a web app or a mobile app?\"", "\"May a booking be lost if a region fails, or do we rather wait 30 ms longer each time?\"", "\"Which language does the team use?\""]
    answer: 3
    why: "Both answers are conceivable, and they lead to different systems. That's the test for a good question."
  - q: "What's the advantage of a suggestion over an open question?"
    options: ["It shows judgement, and can be confirmed with a nod", "It's more polite", "The interviewer isn't allowed to contradict", "It saves the calculation"]
    answer: 1
    why: "You're doing the thinking, and they're correcting. That's exactly how it is at work at this level."
:::

## 3. The one number

Every system has a number that decides everything. Look for it **out loud**.

- A chat: not the messages, but the open connections.
- A bank: not the bookings per second, but those on **one** account.
- A video service: not the storage, but the bandwidth.
- An AI assistant: not the requests, but the tokens per answer.

:::bars
title: What does one number tell you? A shop with 100 million products
unit: "/s"
caption: "Assumed figures. Two of them are harmless for a single database. The design's about the third."
items:
  - {label: "Orders", value: 100}
  - {label: "Price changes", value: 500}
  - {label: "Product page views", value: 60000}
:::

Then say the sentence that separates the calculators from the thinkers: *"**So** this is a reading problem. I'll look after orders with an ordinary database, and spend the time on the views."*

You've just decided what the next 30 minutes are going to be about. Nobody asked you to.

## 4. Simple first, and then you choose

Ten minutes for a design that works from end to end. Four to six boxes. Resist the urge to improve it straight away. Say it instead: *"This breaks in two places. I'm coming to those."*

Now comes the most important moment. The weaker candidate waits for a question. You say:

:::slides
title: Choosing a deep dive in four sentences
frames:
  - title: Collect
    text: "Name what's hard. Three or four things, in half a sentence each."
    viz:
      - {type: table, title: On the board, cols: ["What's hard?"], cells: [["The popular product"], ["Payment twice"], ["Search"], ["Loss of a region"]]}
  - title: Assess
    text: "Say for each how bad it is and how certain. That's a small risk analysis, and it takes 30 seconds."
    viz:
      - {type: table, title: On the board, cols: ["What's hard?", If it goes wrong, How likely], cells: [["The popular product", "all of it's down", "every week"], ["Payment twice", "money and trust", "daily"], ["Search", "annoying", "rarely"], ["Loss of a region", "all of it's down", "every few years"]], tones: {"0,1": bad, "0,2": bad, "1,1": bad, "1,2": bad, "2,1": dim, "2,2": dim, "3,2": amber}}
  - title: Choose
    text: "“I'd take the first two. The search is solved elsewhere, and a region only every few years.”"
    viz:
      - {type: table, title: On the board, cols: ["What's hard?", Decision], cells: [["The popular product", "now"], ["Payment twice", "after that"], ["Search", "buy it"], ["Loss of a region", "if there's time"]], tones: {"0,1": found, "1,1": found, "2,1": dim, "3,1": dim}}
  - title: Hand over
    text: "“Does that suit you, or is something else more interesting to you?” They'll almost always say yes. If not, you've just learned what they're looking for."
    viz:
      - {type: table, title: On the board, cols: ["What's hard?", Decision], cells: [["The popular product", "now"], ["Payment twice", "after that"], ["Search", "buy it"], ["Loss of a region", "if there's time"]], tones: {"0,0": active, "0,1": active}}
:::

One temptation: choosing what you know best. If you've been building search engines for five years, you'll want to go into the search. But if it isn't hard **here**, you've shown that you prefer solving your favourite problem to the real one.

The honest alternative works splendidly: *"I know a lot about search, but it isn't the risk here. Only if you're interested."*

## 5. In the deep dive: three storeys down

What's "deep"? Not more boxes. **Each answer leads to the next question**, and you ask it yourself.

:::order
prompt: "Deep dive into \"the popular product\". Put the storeys in order, from the surface down."
items:
  - "\"We cache the product page.\""
  - "\"When the entry expires, 5,000 requests hit the database at once.\""
  - "\"So one fetches it, and the others get the old version in the meantime.\""
  - "\"And if the one that's fetching dies? Then its lock expires after two seconds.\""
  - "\"I'd notice that from the age of the oldest delivered page, and not from the hit rate.\""
why: "Most stop after the first. From the third on, it's getting interesting. The fifth is operation, and hardly anybody gets that far."
:::

A rule of thumb for each part of the design: **what happens if it's slow, if it's gone, and if it's there twice?**

And when's it enough? After around ten minutes, or once you're only talking about details that wouldn't change any decision. Then you close it yourself: *"I'd leave it at that. The rest is fine tuning. On to the payment?"*

## 6. Handing over without letting go

Leading isn't a monologue. Whoever talks for eight minutes without a break misses all the hints.

:::sort
prompt: What's the interviewer telling you?
buckets: [Go there straight away, Note it and carry on, Finish up]
items:
  - {text: "\"What happens if this cache fails?\"", into: Go there straight away, why: "A real question. They still need something for the report."}
  - {text: "\"Interesting. And how would you do it with ten times as many?\"", into: Go there straight away, why: "They're looking for your limit. That's a compliment."}
  - {text: "\"We needn't go into the login.\"", into: Finish up, why: "They've got what they need there. Stop in the middle of the sentence if necessary."}
  - {text: "They look at the clock, and nod at everything", into: Finish up, why: "This topic's been ticked off. Suggest the next one."}
  - {text: "\"At some point we'd have to talk about costs.\"", into: Note it and carry on, why: "Write \"costs\" visibly on the board, and come back to it by yourself. Do it, though!"}
:::

A visible list called *"later"* in the corner is worth gold. It shows that nothing's getting lost, and gives you a natural path through the last part.

## 7. When the clock's against you

:::think
prompt: |
  Minute 33. You've got stuck in the first deep dive, and it went too deep. The second one hasn't been touched, nor operation or the summary. What do you do in the next 30 seconds, word for word?
answer: |
  Say it openly, and decide:

  *"I've got twelve minutes left and I've gone very deep here. I'm going to stop, because I still owe you the payment. I'll do the short version of that: four minutes for how we prevent double bookings, then operation, then a summary."*

  Three things happen. You show that you notice what's going on around you. You show that you can cut. And the interviewer relaxes, since they were already worried about not getting everything.

  What you shouldn't do: talk faster. Or hope that they'll extend the time. Or ask *"do we still have time?"* You can see the clock yourself.

  The short version of a deep dive has three sentences: the problem, the choice, the price. *"The app sends an ID, and we store it with the booking in the same transaction. If it comes a second time, we send the old answer. The price is one more index."* That's often as good as ten minutes.
:::

## 8. The last three minutes

Most interviews just stop. *"Okay, I think we're out of time."* What a waste: that's the part that's remembered best.

Prepare a closing with **four sentences**:

1. **What it is.** "A reading system with a cache in front of an ordinary database."
2. **The decision that carries it.** "We accept prices that are up to a minute old, except at the checkout. That makes everything else simple."
3. **The weakest point.** "What I'm least happy with is the cache failing. We'd survive that only with reduced functions."
4. **What I'd do first.** "Before building anything, I'd measure for a week how the views are really distributed."

The third sentence takes courage, and it's the best one. Anyone who can name the weakest point of their own design has understood it.

:::compare
title: How does it sound?
tabs:
  - label: Senior
    text: |
      Answers each question well and completely. The design's right. The interviewer had to say four times what to go on to.

      *"Strong technically. Needed some guidance."*
  - label: Staff
    text: |
      Suggests the way, chooses the hard places and explains why. Notices when it's enough.

      *"Led the conversation. Went into the right topics without being asked."*
  - label: Principal
    text: |
      Does all that, and questions the task on the way: does this have to be built at all, who's going to run it, what would be the first step within two weeks?

      *"I'd have liked to go on talking. We'd have changed our real project afterwards."*
:::

:::quiz
questions:
  - q: "You've finished the simple design. What's the best next sentence?"
    options: ["\"What would you like to see?\"", "\"Is that right so far?\"", "\"I think that's it.\"", "\"The two hardest places are X and Y. I'd start with X because it breaks first. All right?\""]
    answer: 4
    why: "Assessment, choice, reason, and an open door. In a single sentence."
  - q: "The interviewer says: \"We can skip the database.\" You had a brilliant idea about it. What now?"
    options: ["Quickly explain it anyway", "Leave it, and take the next topic", "Ask why", "Say it at the end"]
    answer: 2
    why: "They've already ticked it off. Every further minute there doesn't bring any more points, and is missing elsewhere."
  - q: "What belongs in the closing?"
    options: ["The weakest point of your own design", "All the technologies again", "An apology for what's missing", "Your experience in earlier projects"]
    answer: 1
    why: "It shows an honest judgement. Together with the carrying decision and the first step, it's what remains."
:::

## 9. Now you

Take any design from this course, and practise **only the steering**:

- Three suggestions instead of questions, each with a consequence
- The road map in 20 seconds
- The one number, with a "so"
- Four hard places, assessed, two chosen
- The closing in four sentences

Record yourself on your phone. Listen to it, and count how often you say *"we could"*. Each of those should have been an *"I'd do"*.

:::video
youtube_id: 07BVxmVFDGY
title: "System Design Interview: TikTok architecture with @sudocode"
channel: Gaurav Sen
minutes: 46
why: "Pause at every change of topic. Who decided on it? What would you have said?"
:::
