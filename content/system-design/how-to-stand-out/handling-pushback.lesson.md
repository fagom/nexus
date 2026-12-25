---
title: "Handling pushback"
level: staff
minutes: 24
summary: "\"I don't believe that'll scale.\" Now it's getting interesting. Six kinds of pushback, what's behind each, and answers that show you're thinking rather than defending yourself."
outcomes:
  - Recognise within seconds whether it's a hole, a test, a hint or a different opinion
  - Answer each kind in the right way, out loud and with a number
  - Admit a mistake so that it counts in your favour
  - Say "I don't know" and still get further
key_points:
  - Pushback is the point at which the interview really begins.
  - First repeat what you've understood. That buys time and prevents half of all misunderstandings.
  - Change your mind because of an argument and not because of a tone.
  - A mistake that you find yourself is worth more than none at all.
  - '"I don''t know" is a beginning. What comes after it is what counts.'
references:
  - {kind: article, title: Amazon Leadership Principles, url: "https://www.aboutamazon.com/about-us/leadership-principles", source: Amazon, minutes: 10, why: "Read \"Have backbone; disagree and commit\" and \"Are right, a lot\". Both describe exactly what this is about."}
  - {kind: article, title: System Design Interview Guide for Senior Engineers, url: "https://interviewing.io/guides/system-design-interview", source: interviewing.io, minutes: 24, why: "Has a good passage on why admitting a gap is better than avoiding it."}
  - {kind: article, title: Staff engineering guides, url: "https://staffeng.com/guides/", source: StaffEng, why: "Several essays on how to be right without winning. Useful far beyond interviews."}
  - {kind: video, title: "System Design Interview – BIGGEST Mistakes to Avoid", url: "https://www.youtube.com/watch?v=OvufRkoD-D0", source: ByteByteGo, minutes: 7, why: "Short. Several of the mistakes only become expensive once somebody asks about them."}
interview:
  - q: I don't think your design works. (And then silence.)
    level: staff
    a: I ask for the point without becoming defensive. "Which part are you worried about, the writes or what happens when it fails?" If nothing comes, I take over the search myself and go through the design where I'd attack it. "If I had to break it, I'd start with the hot key. Let's calculate that." Either I find a hole and repair it, or I show with a number that it holds. Both are better than defending the whole thing or tearing everything down.
  - q: What do you do if you notice in minute 30 that your basic decision was wrong?
    level: staff
    a: I say so at once and in one sentence, including what I overlooked. Then I say what changes and what can stay, because usually it's one part and not everything. "I assumed that everybody writes to their own data. With shared folders that isn't true. So the partitioning has to be by folder. The queue and the storage stay as they are." After that I carry on. I don't apologise for long, and I certainly don't try to talk the mistake away.
---
Minute 22. Your design is up on the board, and you're happy with it. Then the interviewer leans back:

*"Hm. I don't believe that'll work."*

And that's all.

Your pulse goes up. Two reflexes are ready and waiting. One says *"you're right, sorry"*. The other says *"yes it will"*. Both are wrong. And both are entirely human.

Imagine a doctor to whom you say: *"I don't think it's the knee."* A bad one gives in immediately, or is insulted. A good one says: *"Interesting. Where does it hurt when you climb stairs?"* You've given them **information**. They're working with it.

*Putting trade-offs into words* showed you the three basic reactions. Now it's about the finer points: what's behind the objection?

## 1. Six kinds of pushback

:::cards
title: What do they really mean?
items:
  - {front: "The hole", back: "They've seen a real mistake. \"What if two people do this at the same time?\" Go there at once, with interest. Holes that you close while thinking aloud bring more points than a design without one."}
  - {front: "The test", back: "Your design's fine, and they want to know whether you know why. \"Are you sure?\" Give the reason in two sentences, and stay friendly."}
  - {front: "The hint", back: "You're going the wrong way, and they'd like to help. \"How large does this table get, actually?\" Nobody asks this for no reason. Calculate, and you'll see it."}
  - {front: "The different opinion", back: "They'd build it differently, and both would work. \"We do that with events.\" Name what speaks for theirs and when you'd switch. Then choose."}
  - {front: "The new requirement", back: "\"And now ten times as many.\" Not criticism but the next level. Say first what still holds, and then what breaks first."}
  - {front: "The pressure", back: "Curt, sceptical, perhaps on purpose. The tone's not an argument. Look for the technical core, and answer only that."}
:::

:::sort
prompt: Which kind is it?
buckets: [Hole or hint, Test, New requirement]
items:
  - {text: "\"Walk me through what happens if the worker dies right after sending.\"", into: Hole or hint, why: "Such a precise moment isn't chosen by chance. Something happens twice there, or not at all."}
  - {text: "\"Why not simply Postgres?\"", into: Test, why: "Perhaps Postgres really is enough. If you had a number for your choice, say it now."}
  - {text: "\"Good. Now it has to run in Europe and the USA.\"", into: New requirement, why: "They said \"good\". They're moving on."}
  - {text: "\"How many partitions would that be?\"", into: Hole or hint, why: "Work it out. Probably it's either 3 or 3 million."}
  - {text: "\"Is that necessary?\"", into: Test, why: "Either give a reason, or take it out. Taking it out is an excellent answer."}
:::

## 2. One answer in four steps

It works for all six, and takes under a minute:

:::slides
title: From the objection to the decision
nodes:
  o: user 0,0 Objection
  a: note 5,0 Understood?
  b: note 10,0 Checked aloud
  c: note 15,0 Decided
  d: doc 20,0 On the board
frames:
  - title: Repeat it
    text: "“You mean: if the cache is empty, all the requests go to the database?” You're buying five seconds, and checking whether you're talking about the same thing."
    links: ["o ~> a"]
    hot: [a]
  - title: Check, with a number
    text: "“Let me calculate. 60,000 views a second, the database can do 10,000. So yes, that'd be too much by a factor of six.”"
    links: ["a ~> b"]
    hot: [b]
  - title: Decide
    text: "“So only one request per product may go through, and the others wait briefly. The price is a slower first view.”"
    links: ["b ~> c"]
    hot: [c]
  - title: Put it in writing
    text: "Change it on the board. An improvement that's only been spoken is forgotten after five minutes. Then carry on, without another word about it."
    links: ["c ~> d"]
    hot: [d]
:::

The second step makes the difference. An objection is a **claim**, and claims can be checked. Calculate, or play through an example with two requests. Then it's no longer "you against them", but both of you against the question.

:::quiz
questions:
  - q: "\"This doesn't scale.\" What's the best first sentence?"
    options: ["\"Yes it does, Netflix does it too.\"", "\"You're right, I'll take Cassandra.\"", "\"In which direction, more reads or more data? With reads, I'd be at the limit at around 10,000 a second.\"", "\"What would you do?\""]
    answer: 3
    why: "It turns a vague sentence into a question that can be checked, and offers a limit of your own straight away."
  - q: "Why put the change on the board?"
    options: ["Otherwise it's lost, for both of you and for the report", "So that there's more on it", "It's polite", "To gain time"]
    answer: 1
    why: "At the end, what's on the board is what counts. An improvement that isn't there didn't happen."
:::

## 3. Standing firm

You've checked it, and your design still holds. Now stay with it, but do it in such a way that people would like to go on working with you.

:::compare
title: "\"I'd use microservices for this.\""
tabs:
  - label: Give in
    text: |
      "Good idea, then I'll split it up into five services."

      So why wasn't it like that before? You've just shown that your decisions can be had for one sentence.
  - label: Lecture
    text: |
      "That's a common misconception. Microservices are overrated."

      Maybe you're even right. But nobody will write "I'd like to have them on my team".
  - label: Stand firm
    text: |
      "What speaks for it is that teams can deploy independently. Here it's one team with six people, so we'd be paying the price without getting anything for it. I'd stay with one service, but separate payment inside it cleanly. If a second team comes along, that's the first piece we'd take out."

      Acknowledged what's good about it, gave the reason, and said what would change your mind.
:::

The last half-sentence is the key. **"I'd change it if …"** turns stubbornness into judgement. If nothing occurs to you that'd change your mind, then you're no longer defending a decision, but yourself.

## 4. Being wrong, and winning by it

Perhaps the most valuable moment of an interview: you notice that you've made a mistake.

:::order
prompt: "Your partitioning turns out to be wrong. Put the sentences in order."
items:
  - "\"Stop. That's wrong, what I've got here.\""
  - "\"I assumed that everyone only writes to their own data.\""
  - "\"With shared folders, half of the requests would go to all the partitions.\""
  - "\"So I'll partition by folder. The rest can stay.\""
  - "\"The price is that a gigantic folder ends up in one place. I'll come to that.\""
why: "Name it, find the cause, show the effect, repair it, name the new price. 30 seconds. After that, not another word about it."
:::

Why's that so valuable? Because the interviewer sees something there that they otherwise can't: how you behave when something goes wrong at work. Do you hide it? Do you look for somebody to blame? Or do you put it right and move on?

You can even **look** for it. After the simple design, say: *"Before I go on, let me try to break this myself."* Then run through your three questions: slow, gone, twice. Whatever you find yourself, nobody else can hold against you.

## 5. "I don't know"

It'll come. A question about something you've never heard of. There are two bad ways: making something up, and stopping.

:::compare
title: "\"How does Spanner manage consistent reads worldwide?\""
tabs:
  - label: Make it up
    text: |
      "Er, it uses a kind of blockchain algorithm between the regions …"

      Anyone who knows it notices immediately. From then on they'll doubt everything else too.
  - label: Stop
    text: |
      "I don't know."

      Honest. But the conversation's over, and nothing's been won.
  - label: Work it out
    text: |
      "I don't know the details. I can say what the problem must be: two regions don't agree on what time it is. So they either have to ask one another, or know how wrong their clocks can be, and wait for that long. I suspect the second, since asking would be too slow. Is that the right direction?"

      Clearly separated: this I know, this I infer, this I don't know. And the derivation's even right.
:::

Useful words that cost nothing: *"I'd guess"*, *"I'd check that before building it"*, *"I've read about it, but never used it"*. Use them honestly. People who mark their uncertainty are **believed** when they're sure.

## 6. The unpleasant ones

:::think
prompt: |
  The interviewer interrupts you all the time, sighs and says: "That's really not what I'd expect at this level." You're in minute 25. What do you say? And what do you do about the feeling?
answer: |
  First the feeling, as it won't go away through being ignored. Take one breath, look at the board, take a sip of water. Two seconds of silence seem like a minute to you. Nobody else notices.

  Then assume that there's something useful in the sentence, and get it out:

  *"Then I'd like to go where you're missing something. Is it the depth on the failure cases, or the direction as a whole?"*

  That's neither submissive nor offended. It brings you what you need: a direction. If you get an answer, follow it at once.

  If you don't, choose yourself: *"I'll take the failure cases, since I've been vague there so far."*

  Some interviewers do this deliberately, some are having a bad day, and some are right. You can't find out which. Luckily you don't have to, because the best answer is the same in all three cases.

  And one thing for afterwards: an interview goes both ways. If somebody is being disrespectful, and not just strict, that's information about what it's like to work there. You're allowed to take that into account.
:::

There's also the opposite: they agree with **everything**. *"Sounds good. Sounds good."* Then you're not getting any help. So supply the objection yourself: *"I'd have asked here what happens if the queue fills up. Let me answer that."*

## 7. When the requirements change

*"And now with a hundred times as many users."* The reflex is to rebuild everything. Don't.

1. **What still holds?** "The interface and the storage don't change."
2. **What breaks first?** "The database for the counters, at around ten times the load."
3. **What do I do about that, and only about that?** "I'd partition it by customer."
4. **When would I really do it?** "From five times on. Before that, it'd be wasted."

The fourth sentence is hardly ever said. It shows that you know the difference between a design for the board and a plan for a company.

:::bars
title: "What breaks first, as a multiple of today's load"
unit: " ×"
caption: "Assumed figures. A small table like this on the board answers every question that begins with \"and what if ten times\"."
items:
  - {label: "Counters in the database", value: 8}
  - {label: "Cache in one node", value: 20}
  - {label: "Queue", value: 60}
  - {label: "Object storage", value: 1000}
:::

## 8. What does it look like from outside?

:::compare
title: "The same objection: \"What if this service fails?\""
tabs:
  - label: Senior
    text: |
      "Then the second instance takes over. We've got three of them."

      Right. The question's been answered, and it's back in the interviewer's court.
  - label: Staff
    text: |
      "One of them: nobody notices. All three, say because of a bad release: then nobody can pay, and that's too much for me. I'd store orders and collect the payment later. The price is that a few payments fail afterwards. Let's say half a percent."

      Followed through to the customer, with a way out and its price.
  - label: Principal
    text: |
      "Honestly, that's the question I should have started with. With us, the most frequent cause isn't a machine but our own changes. So I'd rather put the effort into going back within a minute than into a fourth instance."

      Uses the objection to improve the whole direction.
:::

:::quiz
questions:
  - q: "You're convinced, but the interviewer still isn't. You've explained it twice. What now?"
    options: ["Explain it a third time, louder", "Give in, so that there's peace", "Ask for somebody else", "\"We see this differently. I'd stay with it, and measure X after a week. If it's over Y, we take yours. Shall we go on?\""]
    answer: 4
    why: "Not every difference of opinion has to be resolved. Agreeing on how it'd be decided is how it works in a good team too."
  - q: "Which sentence after \"I don't know\" helps you most?"
    options: ["\"But I learn fast.\"", "\"What I can work out from what I do know is the following …\"", "\"We never needed that.\"", "\"Can we skip it?\""]
    answer: 2
    why: "It shows how you deal with unknown things. That's more valuable than the fact itself, which you can look up."
  - q: "The load rises to ten times as much. What do you say first?"
    options: ["What stays as it is, and what breaks first", "\"Then I'd need Kubernetes.\"", "That you'd start again from the beginning", "That it'll scale automatically"]
    answer: 1
    why: "A good design breaks in one place, and not everywhere. Whoever knows the place has understood it."
:::

## 9. Now you

Find somebody who's annoying. It really works. Explain a design to them for ten minutes, and their only job is to say one of these sentences every 90 seconds:

- "Why not simpler?"
- "I don't believe that."
- "What if it fails at exactly this moment?"
- "Company X does it differently."
- "Is that necessary?"

If you don't have anybody, take the mock interviews in this app, or write the sentences on cards and draw one at random while you're speaking.

After five rounds, something changes. You start looking forward to the objections.

:::video
youtube_id: OvufRkoD-D0
title: "System Design Interview – BIGGEST Mistakes to Avoid"
channel: ByteByteGo
minutes: 7
why: "For each mistake, think of the question with which an interviewer would expose it."
:::
