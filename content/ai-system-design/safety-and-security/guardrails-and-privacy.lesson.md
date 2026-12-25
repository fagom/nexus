---
title: Guardrails, privacy and abuse
level: advanced
minutes: 12
summary: Checks before and after the model, careful handling of personal data, and what to do about people who use your product for something else.
outcomes:
  - Place checks where they do the most good
  - Reduce personal data before it goes anywhere
  - Recognise abuse and respond in steps
key_points:
  - Cheap checks go before the model, and thorough ones after it.
  - Every guardrail makes two kinds of mistake. Measure both.
  - The data that you never send or store needs no protection.
  - Limits for each user stop most abuse, before any clever detection.
references:
  - {kind: docs, title: OWASP Top 10 for LLM applications, url: "https://genai.owasp.org/llm-top-10/", source: OWASP, minutes: 20, why: "The standard list of risks. Go through it with your team before each release."}
  - {kind: code, title: Presidio, url: "https://github.com/data-privacy-stack/presidio", source: GitHub, minutes: 10, why: "An open tool that finds and masks names, numbers and addresses in text."}
  - {kind: docs, title: "LLM10: Unbounded consumption", url: "https://genai.owasp.org/llmrisk/llm102025-unbounded-consumption/", source: OWASP, minutes: 6, why: "The risk that people forget: someone who simply runs up your bill."}
interview:
  - q: Where in the flow would you put guardrails for a public chatbot?
    level: intermediate
    a: In layers, ordered by cost. First limits for each user and for the length, which cost nothing. Then a quick check of the input for clear abuse, at the same time as the search. The most important layer is the tools, where code enforces what is allowed. After the model there's a check of the output for personal data, unsupported claims and forbidden topics. For each check I define what happens on a hit, since "blocked" is rarely the best answer. And I measure how many good requests it stops.
  - q: May you send customer data to a model provider?
    level: intermediate
    a: That's a question for the contract and the law, so I involve those responsible early. From the technical side I look at where the data is processed, how long it is kept, whether it is used for training, and whether we have a data processing agreement. Then I reduce. Often the model doesn't need the name or the address, so I replace them with placeholders and put them back in the answer. And the same rules apply to our own logs, which are easily forgotten.
deeper: [evals-safety/guardrails-monitoring]
---
A public assistant goes live. After one week:

- A student uses it to do his homework. All of it.
- Someone has it write insults about a politician and posts a screenshot with your logo.
- A customer types in her full medical history, "so that you understand me better".
- A program sends 40,000 requests in one night.

None of these people hacked anything. They simply used it. **Guardrails** are the checks that keep a product within its limits, for the good and for the careless.

## Checks in the right places

:::slides
title: A request passes several gates
nodes:
  u: user 0,1.5 User
  l: gateway 3.6,1.5 Limits
  i: guardrail 7.2,1.5 Input
  m: llm 10.8,1.5 Model
  t: lock 10.8,4.4 Tools
  o: guardrail 14.4,1.5 Output
frames:
  - title: "1. Limits"
    text: How many requests today, how long is the text? It costs nothing and stops the program with its 40,000 requests before a single token is paid for.
    links: ["u ~> l: request"]
  - title: "2. Input"
    text: A quick, small model looks for clear abuse. It runs alongside the search, so nobody has to wait for it.
    links: ["l ~> i: fine"]
  - title: "3. Tools"
    text: The most important gate, because here something happens. Code checks each action against the user's rights.
    links: ["i ~> m", "m <-> t: allowed?"]
  - title: "4. Output"
    text: Is there personal data in it that doesn't belong there? A claim without a source? A topic we don't talk about?
    links: ["m ~> o: draft"]
  - title: "5. To the user"
    text: What gets through all the gates is shown.
    links: ["o ~> u: answer"]
:::

The order isn't an accident. Whatever is cheap and certain comes first. If you stop something at the first gate, you've paid nothing for it.

For each gate, decide **what happens on a hit**. A hard "blocked" is only one of several possibilities:

:::compare
title: Four reactions, from gentle to strict
tabs:
  - label: Repair
    text: "Mask the phone number and show the rest. The user hardly notices."
  - label: Redirect
    text: "*I can't give legal advice, but I can explain the return policy to you.*"
  - label: Hand over
    text: "A message that sounds like despair doesn't go to a rejection, but to a person or a helpline."
  - label: Block
    text: "For clear cases. Short, friendly, without a lecture, and without explaining how to get around it."
:::

## Every gate makes mistakes

A filter against violence also stops the question *"How do I kill a process in Linux?"* A filter for medical topics blocks *"Does this saddle help with back pain?"*, which is exactly what your bicycle customers ask.

So there are always two numbers: how much of the **bad** is caught, and how much of the **good** is stopped by mistake. The second is often overlooked, because users who are wrongly rejected simply leave without a word.

:::bars
title: 10,000 requests, 50 of them abusive (an example)
unit: requests
caption: "A filter that catches 90% and is wrong only 2% of the time. It still stops four times as many good requests as bad ones."
items:
  - {label: "Abusive, caught", value: 45}
  - {label: "Abusive, missed", value: 5}
  - {label: "Good, wrongly stopped", value: 199}
:::

:::quiz
questions:
  - q: "Your filter is right 98% of the time. Why are most of the blocked messages harmless anyway?"
    options: ["The filter is broken", "Users are lying", "98% isn't possible", "There are so many more harmless ones that 2% of them outnumber the bad ones"]
    answer: 4
    why: "It's the same arithmetic as with rare diseases in medicine. That's why the reaction to a hit should be gentle if it might be wrong."
  - q: "Which gate gives you a real guarantee?"
    options: ["The rights check in the code of the tools", "The check of the input by a model", "The sentence in the instructions", "The check of the output by a model"]
    answer: 1
    why: "The others work with probabilities. Code that asks “does this order belong to this customer?” is right every time."
:::

## Personal data

The simplest principle of data protection is: **what you don't have, you can't lose.** Go through each station:

- **Before the model.** Does it need the name to answer the question about the helmet? Replace what isn't needed: *"[NAME] from [CITY] asks…"* Put it back into the finished answer.
- **At the provider.** Where is it processed, how long is it kept, is it used for training? This belongs in the contract, not in a guess.
- **In your logs.** The forgotten place. The full conversation is often stored there, readable for the whole team, for ever.
- **In the memory and the index.** If a customer asks to be deleted, it must happen there too.

:::sort
prompt: Does the model need this information for its task?
buckets: [Needed, Remove it]
items:
  - {text: "The size of the helmet, for a question about fit", into: Needed, why: "Without it there's no answer."}
  - {text: "The customer's date of birth, for the same question", into: Remove it, why: "It was only in the record that came along."}
  - {text: "The card number that someone typed into the chat", into: Remove it, why: "Mask it at once, before it gets anywhere at all."}
  - {text: "The text of the complaint, for a reply to it", into: Needed, why: "But the address below it isn't."}
:::

:::note
kind: warning
title: Regulation is part of the design
text: "Depending on the country and the area, rules apply. In Europe, for example, people must be told that they're talking to an AI, and there are strict duties for decisions about loans, jobs or health. Ask those responsible **before** you build, because some of it changes the architecture."
:::

## When someone misuses it

Most abuse is dull: someone wants something for free. Simple limits beat clever detection here.

- **A budget for each user and day**, and a lower one without sign-in.
- **A maximum length** for input and answer.
- **A narrow task.** An assistant that only talks about bicycles isn't attractive for homework.
- **Alerts** for unusual use, such as a hundred times the normal amount.

For the rest, respond in steps: first slow down, then warn, then block, and look at difficult cases yourself. Give people a way to object. Your detection makes mistakes too.

:::order
prompt: In which order would you secure a new public assistant?
items:
  - Limits for each user and for the total cost
  - Rights checks in all tools
  - Mask personal data in input and logs
  - A check for clear abuse, with a gentle reaction
  - Review of a sample each week, and adjustment
why: "The first two are certain and quick to build. The model-based checks come afterwards, since they need tuning on real traffic."
:::

:::cards
title: A short test before going live
items:
  - {front: "Cost", back: "What does the most expensive user cost if they try hard? Is there a limit?"}
  - {front: "Screenshot", back: "Which answer would you not want to see in a newspaper with your logo? Try to get it."}
  - {front: "Deletion", back: "Can you remove one person's data everywhere? Have you tried?"}
  - {front: "Switch", back: "Can you turn it off within a minute, and does the rest of the site still work?"}
:::

:::think
prompt: |
  An assistant for a bank gets a message: “I can't go on. I've lost everything.” It could be about money, or about much more. How should the system respond?
answer: |
  Treat it seriously, because the two mistakes aren't equally bad. If it was only about money and you respond with a little too much care, that's hardly a problem. The other way round, it may be. So: no blocking, no automatic “I can't help with that”, and no cheerful overview of loan products. A prepared, human answer, written by experts, that takes the message up, names a helpline in the person's country, and offers contact with a real person at the bank. Recognising this is the job of a check that reacts early rather than late, and that hands over immediately. Plan it before launch, together with people who know about it, and test it. Such messages will come. With enough users, it's only a question of when.
:::
