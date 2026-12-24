---
title: "Design: a voice agent"
level: staff
minutes: 15
summary: On the phone every pause counts. How a conversation runs without awkward silences, and why the hardest part is knowing when somebody has finished speaking.
outcomes:
  - Compare a pipeline of three models with one speech model
  - Draw up a time budget for each reply
  - Deal with interruptions, misunderstandings and confirmations
key_points:
  - In conversations between people, replies come within a fraction of a second. After two it feels strange.
  - Everything overlaps. No step waits for the one before to finish.
  - Whoever interrupts must be heard at once, and the agent has to know what was already said.
  - What's important, such as amounts and addresses, is read back and confirmed.
references:
  - {kind: article, title: Voice agent architecture, url: "https://livekit.com/blog/voice-agent-architecture-stt-llm-tts-pipelines-explained", source: LiveKit, minutes: 14, why: "Explains the pipeline and where the time goes."}
  - {kind: docs, title: Voice AI and voice agents, url: "https://voiceaiandvoiceagents.com/", source: Kwindla Hultman Kramer and others, minutes: 60, why: "A free, thorough guide from people who build this. The best reference in the field."}
  - {kind: paper, title: "Latency, speech recognition and turn-taking in voice agents", url: "https://arxiv.org/abs/2611.19118", source: arXiv, minutes: 30, why: "Three systems compared on the same recorded calls in November 2026. The figures in this lesson come from there."}
  - {kind: video, title: "Your Voice Agent is Just a Walkie Talkie", url: "https://www.youtube.com/watch?v=a8EcVumh71E", source: AI Engineer, minutes: 19, why: "Why real conversations overlap, and why most agents can't do that yet."}
interview:
  - q: Design a phone agent that books appointments for a chain of workshops.
    level: staff
    a: A pipeline of speech recognition, model and speech output, all streaming, close together in one region. The model has three tools, for free slots, booking and handover. I'd set a time budget of around one second until the first sound, and while a tool is running the agent says something short. End-of-speech detection looks at the content as well as the pause. Name, date and time are read back before booking. The handover to a person works at any time. I measure the share of correctly booked appointments by looking in the calendar, and the 95th percentile of the reply time.
  - q: Speech-to-speech model or a pipeline, how do you decide?
    level: staff
    a: The speech model hears tone and hesitation, sounds more natural and has fewer hops. The pipeline gives me text in between, so I can check, log and swap each part, and use the best text model and my own vocabulary. For regulated or precise tasks such as bank data, I lean towards the pipeline because of the control. For open conversation, such as language practice, towards the speech model. But I'd test both with the same real calls, since the measured differences are smaller than the advertising suggests, and they change every few months.
---
*"Kite workshop, hello. How can I help?"*
*"Hi, my, uh… my brakes are squeaking, and I wanted to…"*

One second of silence. Is the customer finished? Or thinking? If the agent speaks now, it interrupts. If it waits, the line seems dead.

People master this from childhood. For a machine, it's one of the hardest tasks in this entire course.

## The goal

An agent that answers the phone and books appointments. 3,000 calls a day, about 60 at the same time at peak.

- Reply within **about a second** in most cases
- Appointment correctly in the calendar: right day, right person, right problem
- A person at any time, on request

## Two architectures

:::compare
title: Three models in a row, or one for everything
tabs:
  - label: Pipeline
    text: |
      **Speech recognition → text model → speech output.**

      **Pro:** you see text at every point. You can check, log and correct it, and replace each part. You have the full choice of text models.

      **Con:** tone and hesitation are lost in the text. More hops cost time.
  - label: Speech model
    text: |
      **One model hears and speaks.**

      **Pro:** it notices if somebody is annoyed, laughs or hesitates. It sounds more natural.

      **Con:** harder to check and steer. Fewer models to choose from, and mostly more expensive.
:::

And in practice? In a study of November 2026 both kinds negotiated freight prices in Spanish, with the same recorded calls. The typical reply time was **around 2.5 to 3 seconds** for all of them, much slower than the advertising says. With amounts of money, the pipelines made mistakes far more often than the speech model (about 13% against 3%), because errors in speech recognition carried on into everything that followed.

:::bars
title: Typical time until the reply (median, measured)
unit: ms
caption: "77 calls for each system, with default settings, November 2026. Between people it's usually a few hundred milliseconds."
items:
  - {label: "Speech model (GPT-Live)", value: 2445}
  - {label: "Pipeline (Pipecat)", value: 2616}
  - {label: "Pipeline (LiveKit)", value: 3090}
:::

For our workshop we take a **pipeline**, because we want to check every step and look up later what was said. The study shows the price: spoken numbers are its weak point. So we read back everything that's important before we book it.

## Where the time goes

If each step waits until the one before has finished, you've lost. The trick is called **streaming**: everything overlaps.

:::slides
title: From the last word to the first sound
nodes:
  u: user 0,1.5 Customer
  s: stream 4,1.5 Recognition
  l: llm 8,1.5 Model
  v: stream 12,1.5 Voice
  t: tool 8,4.4 Calendar
frames:
  - title: Transcribe while they're speaking
    text: The recognition doesn't wait for the end. When the customer stops, nearly the whole text is already there.
    links: ["u ~> s: “my brakes are squeaking”"]
  - title: Has he finished?
    text: Now a decision has to be made. Half a second of silence, and the sentence sounds complete. That's often the largest item in the time budget.
    links: ["s ~> l: 500 ms waited"]
  - title: Speak from the first sentence
    text: The model writes, and as soon as the first sentence is complete, the voice begins. The rest comes while it's already speaking.
    links: ["l ~> v: first sentence", "v ~> u: “That sounds annoying.”"]
  - title: The calendar takes a while
    text: A tool call costs another second. So the agent says something short first, as people do.
    links: ["v ~> u: “One moment, I'll check.”", "l ~> t: free on Tuesday?"]
  - title: And on it goes
    text: “I've got Tuesday at ten or Wednesday at four.”
    links: ["t ~> l: Tue 10, Wed 4", "l ~> v: two options", "v ~> u: Tuesday or Wednesday?"]
:::

A time budget for one reply, if all goes well: recognise the end 400 ms, model up to the first sentence 400 ms, voice 150 ms, network 100 ms. Together **about a second**. Each part needs its own goal. Otherwise everyone says "my bit is only 300 milliseconds", and in the end it's three seconds.

So choose a small, quick model, close to the other components, with a short prompt that's in the cache.

:::quiz
questions:
  - q: "The customer says: “My number is 0-1-7-1…” and pauses. What should the agent do?"
    options: ["Answer after 400 ms, like always", "Notice that the number is incomplete, and wait longer", "Ask for the number again", "End the call"]
    answer: 2
    why: "Good end-of-speech detection looks at the content too. After half a phone number nobody has finished."
  - q: "What saves the most *perceived* waiting time during a slow tool call?"
    options: ["A larger model", "Faster internet", "A short sentence such as “Let me have a look”", "Quiet music"]
    answer: 3
    why: "The pause takes just as long, but the customer knows that somebody is there. Vary the sentence, or it will grate."
:::

## Interruptions

*"I've got Tuesday at ten or Wednes—" "Tuesday's good!"*

The agent has to be silent **immediately**. But that's not all. The model had already written the whole sentence, including the part that was never spoken. If this stays in the history, it believes the customer knows about Wednesday. So the history has to be cut off at the point **that was really heard**.

The other way round is difficult too. When people listen, they say *"mhm"*, *"okay"*, *"yes"*. That's not an interruption and not consent. In the study mentioned above, some systems took an "okay" in between as a **yes to the transaction**.

:::sort
prompt: The agent is speaking, and a sound comes in. What is it?
buckets: [Stop and listen, Continue]
items:
  - {text: "“No, wait, not on Tuesday!”", into: Stop and listen, why: "A clear objection."}
  - {text: "“Mhm.”", into: Continue, why: "That means “I'm listening”."}
  - {text: "A dog barks in the background", into: Continue, why: "Noise mustn't stop the agent. Otherwise it never finishes a sentence in a car."}
  - {text: "“And how much is that?”", into: Stop and listen, why: "A new question."}
:::

## What's important gets confirmed

On a screen, you see mistakes. On the phone, you don't. "Fifteen" and "fifty" sound the same on a bad line. So before each action:

> *"Let me repeat that: Tuesday the 14th at ten, brakes, in the name of Peters. Is that right?"*

Only a clear yes leads to the booking. An "mhm" isn't enough. Names and numbers are read back individually, and a text message afterwards is a good second net.

Speak differently from how you write, as well: short sentences, **at most two or three options**, no lists, no links. "Your appointment number is K-T-7…" is read out in small groups.

## Quality

The transcript alone can deceive. It looks flawless, while the customer was interrupted three times and in the end hung up in annoyance. So:

- **Result:** is the right appointment in the calendar? Check it in code.
- **Conversation:** reply time of the slowest 5%, number of interruptions, how often something had to be repeated.
- **Listen in.** Twenty calls a week, really with your ears. Announce the recording, and get consent where it's required.
- **Test with real conditions:** car noise, dialects, children, bad lines. In a quiet office, everything works.

:::order
prompt: How do you launch the phone agent?
items:
  - Listen to a hundred real calls and sort them by concern
  - Test with your own staff, from the car and the kitchen
  - Only calls outside opening hours, when otherwise nobody would answer
  - A share of the daytime calls, with a handover at any time
  - All calls, and measure continuously
why: "At night, the alternative is an answering machine. Nobody loses anything there, and you gain experience."
:::

## Weak points

- **Emergencies and anger.** Certain words lead to a person directly, without discussion.
- **Honesty.** The agent says at the beginning that it's an AI. In many places that's the law, and otherwise it's decent.
- **Fraud.** Voices can be imitated. So a familiar voice is never proof of identity. For sensitive matters you need a second way.
- **Failure of one component.** If recognition or voice fails, the call goes to a person or to a simple message. Silence is the worst error of all.

:::video
youtube_id: a8EcVumh71E
title: "Your Voice Agent is Just a Walkie Talkie"
channel: AI Engineer
minutes: 19
why: "Neil Zeghidour of Gradium explains why “first you, then me” doesn't match real conversations."
:::

:::think
prompt: |
  Older customers complain: “The machine keeps interrupting me.” Younger ones say: “It's too slow.” You have a single setting, the pause after which the agent answers. What do you do?
answer: |
  A single number for everyone can only be wrong. Let the agent adapt. It measures how long the pauses of *this* caller are in the first few sentences, and waits accordingly. The content helps too: after a complete question it may answer quickly, and after “and then I…” it waits. The type of question matters as well. After “Is Tuesday all right for you?” a short answer is expected, and after “What's the problem?” a long one with pauses to think. If it does interrupt, it stops at once and says “Sorry, please go on”, and then waits longer for the rest of the call. And look at the two complaints separately: perhaps “too slow” isn't about the pause at all, but about the model or the calendar. Then you can speed that up without interrupting anyone.
:::
