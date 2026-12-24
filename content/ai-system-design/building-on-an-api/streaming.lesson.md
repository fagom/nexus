---
title: Streaming and perceived speed
level: beginner
minutes: 11
summary: The same five seconds can feel quick or broken. What to show, when to show it, and what gets harder.
outcomes:
  - Explain why streaming changes how fast something feels
  - Choose the right kind of progress for a feature
  - Handle interruptions, errors and checks in a stream
key_points:
  - What counts for the user is the time until something useful appears.
  - Streaming doesn't make the answer finish sooner. It makes the waiting visible.
  - What has been shown can't be taken back. Decide what must be checked first.
  - Show real progress for long tasks. A spinner says nothing.
references:
  - {kind: article, title: "Response times: the 3 important limits", url: "https://www.nngroup.com/articles/response-times-3-important-limits/", source: Nielsen Norman Group, minutes: 5, why: "Three numbers from decades ago that still decide how software feels."}
  - {kind: docs, title: Streaming messages, url: "https://platform.claude.com/docs/en/build-with-claude/streaming", source: Claude docs, minutes: 12, why: "The events that arrive in a stream, and how to recover from a break."}
  - {kind: docs, title: Using server-sent events, url: "https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events", source: MDN, minutes: 10, why: "The simple web technology behind most streams."}
interview:
  - q: What do you measure for a streaming chat, and what are good values?
    level: intermediate
    a: The time to the first token, since that is when the wait feels over, and the steadiness of the tokens after it. I look at the 95th percentile and not only at the median. Under a second to the first token feels responsive, and text should arrive faster than people read, which is easy with current models. I also track the total time and how often a user stops the answer.
  - q: You must filter harmful content, but you also want to stream. How do you combine the two?
    level: advanced
    a: They conflict, because shown text can't be unshown. I check the input before the model starts. For the output I hold back a small buffer, a sentence or so, check it, and release it. That adds a short delay at the start only. For sensitive areas, such as medical advice, I don't stream at all, check the whole answer, and show progress steps meanwhile.
---
Two lifts take 40 seconds. In one you stare at a door. In the other there's a mirror, and people straighten their hair. The second gets fewer complaints, though it's no faster.

Software works the same way. A person doesn't measure seconds. They notice whether **something is happening**.

## Three limits

Researchers found three limits long before there were chatbots, and they still hold:

- **0.1 seconds** feels immediate.
- **1 second** is noticeable, but your train of thought continues.
- **10 seconds** is the limit of attention. After that people do something else.

An answer from a model often takes 5 to 15 seconds. If the screen stays empty for that time, it sits right at the edge.

Now remember how a model writes, one token after another. The first words are ready after less than a second! There's no reason to keep them back. Sending them out as they appear is called **streaming**.

:::slides
title: The same answer, two experiences
nodes:
  u: user 0,1.5 User
  s: service 5,1.5 Your server
  m: llm 10,1.5 Model
frames:
  - title: "Without streaming: 0 to 8 seconds"
    text: The model is writing, but your server collects everything. The user sees a spinner and wonders if it's stuck.
    links: ["m ~> s: words, one by one"]
  - title: "Without streaming: after 8 seconds"
    text: The entire text appears at once. Now the user begins to read.
    links: ["s ~> u: everything"]
  - title: "With streaming: after 0.8 seconds"
    text: The first words are there. The wait is over, as far as feelings are concerned.
    links: ["m ~> s: words", "s ~> u: words"]
  - title: "With streaming: after 8 seconds"
    text: The answer is complete at the same moment as before. But the user has already read most of it, and may even have stopped it, because the second sentence was all they needed.
    links: ["m ~> s: last words", "s ~> u: last words"]
:::

:::bars
title: Seconds until the user can start to read
unit: s
caption: "One answer of 580 tokens at 80 tokens per second, with 0.8 seconds before the first one."
items:
  - {label: "Without streaming", value: 8}
  - {label: "With streaming", value: 0.8}
:::

The important number is called **time to first token**. It's what you watch in a chat, more than the total.

## When streaming is wrong

Streaming is right for text that a person reads from top to bottom. It isn't always.

:::sort
prompt: Stream it, or wait for the end?
buckets: [Stream, Wait]
items:
  - {text: "An explanation in a chat", into: Stream, why: "It's read in the order in which it's written."}
  - {text: "A JSON object for your program", into: Wait, why: "Half an object isn't useful to anyone. Check it first."}
  - {text: "Advice on the dose of a medicine", into: Wait, why: "It must be checked before anyone sees a word of it."}
  - {text: "A long draft that the user will edit", into: Stream, why: "They'll see early whether the direction is right, and can stop it."}
:::

The basic problem is that **you can't take back what has been shown**. If a check at the end says "this shouldn't be here", the user has already read it. There's a middle way: hold back one or two sentences, check them, release them. The delay happens only once, at the beginning.

## For longer work: show real steps

An agent that works for three minutes has no text to stream for most of that time. Here the first token isn't enough. Show what it's doing:

> ✓ Read 12 contracts
> ✓ Found 3 clauses that differ
> … Comparing them with the 2025 version

This does two things. It shortens the felt time, and it **builds trust**, since the user can see how the result came about. If a step is wrong ("no, not the 2025 version!"), they can stop it early and save everyone two minutes.

It has to be true, though. An invented progress bar that crawls to 99% and stays there does more harm than a plain "This takes about three minutes."

:::compare
title: What to show, depending on the time
tabs:
  - label: Under 1 second
    text: |
      Nothing special. An animation would only make it look slower.
  - label: 1 to 10 seconds
    text: |
      Stream the text. If something comes first, such as a search, say so in three words: "Looking up your order…"
  - label: 10 seconds to a few minutes
    text: |
      Real steps, one after another, partial results as soon as there are any, and a button to stop.
  - label: Longer
    text: |
      Don't let anyone wait. Take the task, say when it will be ready, and send a message. The work belongs in a queue, and must survive a closed laptop.
:::

:::quiz
questions:
  - q: "Your chat streams, but users complain that it “hangs at the start”. The time to first token is 4 seconds. What's the likeliest cause?"
    options: ["The font", "A long prompt, slow lookups before the call, or much thinking", "Too many tokens in the answer", "The browser"]
    answer: 2
    why: "All three happen before the first token. Measure each. The length of the answer only affects what comes afterwards."
  - q: "What does streaming change about your bill?"
    options: ["Nothing, unless users stop answers early", "It halves the price", "It doubles the price", "Input becomes free"]
    answer: 1
    why: "The same tokens are written. But if a user stops and you really cancel the request, you save the rest."
:::

## What gets harder

Streaming makes your system a little more complicated. Plan for four things:

- **A break in the middle.** The connection drops after half the answer. Keep what has arrived, say that it's incomplete, and offer to continue. Don't start again silently, or the user will see a different text.
- **The stop button.** Closing the window isn't enough. Cancel the request to the model as well, or it will go on writing at your expense.
- **Everything in between.** Some proxies and load balancers collect a response before they pass it on. Then streaming works on your laptop and not in production. Test it at the real address.
- **Errors after a good start.** The status code was 200 long ago. So errors in the middle have to be sent as a message in the stream.

:::note
kind: tip
title: Begin with what matters
text: "When people read while it's being written, the order counts. Ask the model to give the answer in the first sentence and the reasons after it. Then most users have what they need after two seconds."
:::

:::think
prompt: |
  An assistant first searches (1.5 s), then thinks (4 s), then writes (5 s). The product manager says: “It feels slow.” You can't change the model. What would you do about it?
answer: |
  Work through the three phases. The search can start before the user has finished: while they're typing, or when they open the page of a certain order. That saves most of the first 1.5 seconds. For the thinking, ask whether simple questions need it, and lower the effort for those. While the difficult ones think, show honest signs: “Found your order from 3 March”, and then “Checking the return rules”. Stream the writing and put the answer in the first sentence. The total hardly changes for the hard cases. But the user sees something true after half a second and the actual answer at the beginning of the text, not at the end.
:::
