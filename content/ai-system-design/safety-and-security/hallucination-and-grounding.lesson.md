---
title: Hallucination and grounding
level: intermediate
minutes: 12
summary: Why models invent things in a confident voice, and five layers that make it rare, visible and harmless.
outcomes:
  - Explain why a model prefers guessing to admitting
  - Tie statements to sources and check them
  - Choose a reaction for when the evidence is missing
key_points:
  - A model produces what is likely. What's likely isn't always true.
  - Many tests reward guessing, so models learn to guess.
  - Give it sources, demand quotes, and check the quotes in code.
  - “I don't know” has to be a good answer in your system, with a next step.
references:
  - {kind: article, title: Why language models hallucinate, url: "https://openai.com/index/why-language-models-hallucinate/", source: OpenAI, minutes: 10, why: "A clear argument. As long as tests reward lucky guesses, models will guess."}
  - {kind: docs, title: Reduce hallucinations, url: "https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-hallucinations", source: Claude docs, minutes: 8, why: "Practical patterns for prompts, ready to copy."}
  - {kind: docs, title: Citations, url: "https://platform.claude.com/docs/en/build-with-claude/citations", source: Claude docs, minutes: 10, why: "The model marks for each sentence which part of the source it comes from."}
interview:
  - q: Your legal assistant quoted a court ruling that doesn't exist. How do you make sure this never happens again?
    level: advanced
    a: I don't let the model write references from memory at all. It may only cite rulings that were returned by a search in a real database, and it refers to them by an ID. Code replaces the ID with the official title and link. If an ID wasn't among the search results, the answer is rejected. Quoted passages are compared with the original text. So an invented ruling can't reach the user, whatever the model writes. What remains is the danger that a real ruling is misinterpreted, and that needs the lawyer.
  - q: Is a hallucination rate of zero achievable?
    level: intermediate
    a: Not for free text. For parts of it, yes. References, numbers and names can be checked against data, so I can guarantee that nothing invented is shown there. For interpretation and summaries I can only lower the rate and make mistakes easy to spot, with sources next to each statement. So I ask which statements must be certain, and move those out of the model's hands.
deeper: [evals-safety/hallucination]
---
Ask a model about a little-known professor: when were they born? The answer comes at once, with day, month and year. Ask again, and you get another date, just as firm.

It isn't lying. To lie, you have to know the truth. It does what it always does: it writes what **sounds likely**. After "was born on", a date is likely. *"I don't know"* is rarely found there in the texts it learned from.

This is called a **hallucination**: a statement that's fluent, plausible and wrong.

## Why models guess

Think of a multiple-choice exam. If you leave a question blank, you get zero points. If you guess, you might get one. So everyone guesses.

Models were long trained and compared in exactly this way. Many well-known tests count only correct answers. A model that honestly says "I don't know" gets the same as one that's wrong: nothing. Researchers at OpenAI showed the effect with two of their own models:

:::bars
title: Two models on questions about rare facts
unit: "%"
caption: "OpenAI, 2025. The older one gets two points more right by guessing, and it is wrong nearly three times as often."
items:
  - {label: "Older: right", value: 24}
  - {label: "Older: wrong", value: 75}
  - {label: "Newer: right", value: 22}
  - {label: "Newer: wrong", value: 26}
  - {label: "Newer: declined", value: 52}
:::

In a ranking by correct answers, the older model wins. Which would you want for your customers?

The rule for you: **in your own tests, a wrong answer must cost more than an honest "I don't know".** You get the behaviour that you measure.

:::sort
prompt: How likely is an invention here, if the model answers from memory?
buckets: [Rather safe, Dangerous]
items:
  - {text: "What does a gearbox do?", into: Rather safe, why: "Described thousands of times. The model knows this well."}
  - {text: "What's the phone number of the bike shop in Porto?", into: Dangerous, why: "Rare and exact. It will sound right."}
  - {text: "Which study proves that?", into: Dangerous, why: "Titles and authors follow a pattern, so they're easy to invent."}
  - {text: "Summarise this text", into: Rather safe, why: "The facts are right in front of it. Still, check the numbers."}
:::

It gets dangerous where something is **rare, exact and follows a pattern**: numbers, dates, names, quotes, links, paragraphs of law.

## Five layers

No single measure is enough. Put several on top of each other, and what slips through one is caught by the next.

:::slides
title: The way of a statement to the customer
nodes:
  s: db 0,1.5 Sources
  m: llm 4.4,1.5 Model
  q: guardrail 8.8,1.5 Check quotes
  j: guardrail 12.6,1.5 Check meaning
  u: user 16.6,1.5 Customer
frames:
  - title: "1. Give it facts"
    text: The model gets the relevant passages and should use only those. This removes most of the reasons to invent.
    links: ["s ~> m: 5 passages"]
  - title: "2. Allow it to say no"
    text: "“If the answer isn't in the passages, say so.” It sounds trivial, and it's one of the most effective sentences there is."
    links: ["s -> m"]
    hot: [m]
  - title: "3. Demand evidence"
    text: Each statement gets a quote from the source. Code checks whether that quote really occurs there. An invented one is caught at once.
    links: ["m ~> q: 4 statements, 4 quotes"]
  - title: "4. Check the meaning"
    text: "A second, small call asks for each sentence: does the quote really support this? One of them claims more than its source says, so it's removed."
    links: ["q ~> j: quotes exist"]
  - title: "5. Show the source"
    text: The customer sees a link next to each statement. What still slips through is easy to notice.
    links: ["j ~> u: 3 statements, 3 links"]
:::

Tying statements to sources like this is called **grounding**.

:::quiz
questions:
  - q: "The quote exists in the source, word for word. Is the statement therefore correct?"
    options: ["Yes, that's what the quote proves", "Yes, if the source is official", "Not necessarily, since the quote may be taken out of context or not support the statement", "Only if there are two quotes"]
    answer: 3
    why: "“The device is waterproof” can be found in “It's not true that the device is waterproof.” So there's a second check."
  - q: "What's the best way to stop invented links?"
    options: ["The model gives only the number of a source, and your code inserts the link", "Forbid links in the prompt", "Use a stronger model", "Ask the user to check them"]
    answer: 1
    why: "What the model doesn't write, it can't invent. This principle helps in many places."
:::

## When the evidence is missing

"I don't know" alone is honest and still a bad experience. Plan what comes next:

:::compare
title: Four good ways of not knowing
tabs:
  - label: Pass it on
    text: "*I couldn't find anything about this. Shall I connect you with a colleague?*"
  - label: Ask back
    text: "*Do you mean the Trail 300 from this year or the older model? The answer depends on it.*"
  - label: Say what's certain
    text: "*Returns are possible for 30 days. Whether this applies to gift cards isn't stated in the policy.*"
  - label: Mark it as general
    text: "*The manual doesn't say anything about it. In general, brakes squeak when they're wet, but please have it checked.*"
:::

Keep an eye on **both** directions. An assistant that never invents anything because it always says "I don't know" is useless too. So measure how often it declines, although the answer was there.

:::note
kind: warning
title: Careful with “How sure are you?”
text: "If you ask a model for its confidence in percent, you'll get a number that sounds good and is of little use. Better signs are: is there a quote, how good were the search hits, and do five attempts give the same answer?"
:::

:::order
prompt: Your assistant invents delivery dates. What do you do, starting with the most effective?
items:
  - Give it a tool that knows the real date
  - Tell it what to say if the tool returns nothing
  - Check in code that each date in the answer comes from the tool
  - Add cases without a date to the test set
  - Look at a sample every week
why: "The first step removes the reason for inventing. The third makes it impossible, and the others keep it that way."
:::

:::video
youtube_id: vJukHCIv7Ck
title: "Stop AI Agent Hallucinations: 5 Techniques + Production Patterns"
channel: AI Engineer
minutes: 55
why: "A workshop with code. It also covers agents that claim to have done something they never did."
:::

:::think
prompt: |
  A medical information service wants an assistant for patients. The doctors say: “A single invented statement, and we'll be in the newspaper.” Can this be built at all?
answer: |
  Yes, if it isn't allowed to phrase things freely where it matters. Let the doctors write and approve a few hundred answers or text blocks. The model's task is to understand the question and find the right block. The patient sees the approved text, word for word, perhaps with a short friendly introduction. Then the model can still make a mistake, namely choose the wrong block, but it can't invent any medicine. You can measure how often it chooses wrongly. If nothing fits well enough, it says so and names a phone number, and for warning signs such as chest pain a fixed rule in code takes over before the model is even asked. It's less impressive than a free conversation. But it can be defended.
:::
