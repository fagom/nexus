---
title: Sampling, and why answers vary
level: beginner
minutes: 11
summary: The model doesn't choose words. It gives odds, and something else rolls the dice.
outcomes:
  - Explain where the variation in answers comes from
  - Say what temperature does, and why you can't always set it
  - Build a system that copes with answers that differ
key_points:
  - The model produces a probability for every possible next token. Sampling picks one.
  - A low temperature follows the favourites. A high one gives outsiders a chance.
  - Even with the dice removed, results may differ a little from run to run.
  - Several current models don't let you set the temperature. Steer with instructions and schemas.
references:
  - {kind: article, title: How to generate text, url: "https://huggingface.co/blog/how-to-generate", source: Hugging Face, minutes: 15, why: "Shows the main methods side by side, with the text that each produces."}
  - {kind: article, title: Defeating nondeterminism in LLM inference, url: "https://thinkingmachines.ai/blog/defeating-nondeterminism-in-llm-inference/", source: Thinking Machines Lab, minutes: 25, why: "Explains the real reason why the same request can give different answers even without dice."}
  - {kind: docs, title: Transformer Explainer, url: "https://poloclub.github.io/transformer-explainer/", source: Georgia Tech, minutes: 10, why: "Has a slider for temperature. Move it and watch the odds change."}
interview:
  - q: You set the temperature to 0 and still get different answers now and then. Why?
    level: advanced
    a: At 0 the most likely token is always taken, so the dice are gone. But the scores themselves can differ in the last digits, because servers process requests in batches of changing size, and that changes the order of the floating-point operations. If two tokens are nearly tied, a tiny difference flips the choice, and the text goes another way from there. So I never build on identical output. I check the properties that I need.
  - q: How would you make a classification step give consistent results?
    level: intermediate
    a: I'd restrict the output to a fixed list of labels with a schema, define each label with an example, and include the borderline cases in the instructions. Then I'd run a test set several times and look at which items flip. Those are usually ambiguous for people as well, so I'd either clarify the definition or add an "unsure" label that goes to a person.
deeper: [llms/sampling-decoding]
---
Ask a model the same question twice and you'll often get two answers. Different words, sometimes a different order, now and then a different conclusion.

People find this unsettling. "Is it guessing?" In a way, yes. The model doesn't decide on a word. It hands out **odds**.

## Odds, then dice

After reading everything so far, the model gives each possible next token a probability. Then a separate and very simple step picks one of them. That step is called **sampling**.

:::bars
title: "What comes after “For the ride home I'd recommend a …”?"
unit: percent
caption: "Invented numbers for the picture. A real model has odds for each of its many thousands of tokens."
items:
  - {label: "helmet", value: 46}
  - {label: "light", value: 27}
  - {label: "jacket", value: 15}
  - {label: "lock", value: 9}
  - {label: "trumpet", value: 0.1}
:::

If you always take the favourite, you'll get *helmet* each time. That's predictable, and over a long text it becomes stiff and repetitive. If you roll the dice according to the odds, *light* gets its turn about one time in four, and the text sounds more natural.

And one different word changes everything after it. After "a helmet" the text goes on about safety. After "a light", about the dark. The model continues whatever is there, **including its own earlier choices**.

:::slides
title: One roll, two texts
nodes:
  s: doc 0,1.5 “I'd recommend a …”
  a: doc 4.6,0 helmet
  b: doc 4.6,3 light
  x: doc 9,0 …that fits well
  y: doc 9,3 …for the dark tunnel
frames:
  - title: The same beginning
    text: Two users ask the same question. Up to this point their answers are identical.
    links: []
    hot: [s]
  - title: The dice fall differently
    text: One gets *helmet*, the other *light*. Both were good choices.
    links: ["s ~> a: 46%", "s ~> b: 27%"]
  - title: The paths separate
    text: Each continues from its own word. After three sentences the answers have little in common, although nothing went wrong.
    links: ["a ~> x", "b ~> y"]
:::

## Temperature

**Temperature** changes how brave the dice are.

:::compare
title: The same odds at three temperatures
tabs:
  - label: Low
    text: |
      Close to 0, the favourite nearly always wins.

      **Feels like:** steady, plain, a bit repetitive.

      **Used for:** sorting, extracting, anything where one answer is right.
  - label: Medium
    text: |
      Around 1, the odds are used as the model gave them.

      **Feels like:** natural.

      **Used for:** conversation and most writing.
  - label: High
    text: |
      Well above 1, outsiders get a real chance. Even the trumpet.

      **Feels like:** surprising, then confused.

      **Used for:** collecting wild ideas, with a filter behind it.
:::

Two relatives you'll see in documentation are **top-p** and **top-k**. Both simply remove the unlikely end of the list before the dice are rolled, so that the trumpet can't win at all.

Here's something many tutorials haven't caught up with. **Several current models no longer let you set these values.** The newest Claude models reject them, for instance, and other reasoning models have fixed them too. Their makers found that a careful default works better than most people's settings. So treat temperature as knowledge that helps you to understand, and use other means to steer: clear instructions, examples, and a schema for the output.

:::quiz
questions:
  - q: "A higher temperature makes the model …"
    options: ["smarter", "slower", "more willing to pick less likely words", "better informed"]
    answer: 3
    why: "It changes only the choice, and not what the model knows. Creativity here means surprise, and not quality."
  - q: "You need the same three labels every time. What's the most reliable tool?"
    options: ["A low temperature", "Writing “ALWAYS” in capital letters", "Asking twice", "A schema that allows only those three labels"]
    answer: 4
    why: "With a schema, nothing else is possible. Low temperature makes other words rarer, but doesn't rule them out."
:::

## Even without dice

Suppose you could set the temperature to 0. Is the output now identical every time? Usually, but **not guaranteed**.

The reason is down in the machine room. Your request is calculated together with those of other people, in groups whose size changes all the time. Computers round very small numbers, and in another grouping the rounding falls slightly differently. When two words are almost tied, such a crumb can decide. Then the text goes another way.

The lesson for you is simple. **Never build something that needs exactly the same words.** Not in a test, not in a cache, not in a comparison with last week.

## Building with it

Variation isn't a defect to be fixed. It's a property you design around, like network delay.

- **Test properties, not wording.** "Mentions the 30-day limit" and not "is equal to this sentence".
- **Run important tests several times**, and look at the rate.
- **Fix what must be fixed.** Labels, dates and amounts go through a schema and a check in code.
- **Use it.** For a hard question, ask five times and take the most common answer. It costs five times as much, and it's often more reliable than any single one.

:::sort
prompt: Does it matter here that the wording varies?
buckets: [Fine, Needs a fix]
items:
  - {text: "Two customers get differently worded advice on tyres", into: Fine, why: "Both are right. People vary as well."}
  - {text: "A ticket is sometimes labelled “billing” and sometimes “payment”", into: Needs a fix, why: "Your reports will count them apart. Use a fixed list."}
  - {text: "A test compares the answer with a saved text", into: Needs a fix, why: "It will fail at random. Test for what the answer must contain."}
  - {text: "The assistant greets people in different ways", into: Fine, why: "It even feels friendlier."}
:::

:::note
kind: insight
title: Varying answers are information
text: "If you ask five times and get the same answer, the model is probably on firm ground. If you get five different ones, it's guessing. You can use this as a cheap warning signal: when the answers disagree, look something up or ask a person."
:::

:::think
prompt: |
  A bank uses a model to judge whether a customer's message is a complaint. The auditor asks: “If I send the same message tomorrow, will I get the same result?” What do you say, and what do you change?
answer: |
  Honestly: nearly always, but not guaranteed, and for borderline messages less often. So don't promise it, and design so that it matters less. Store the result with the message, the version of the model and the version of the prompt. Then the question is never judged twice, and you can show what was decided and when. Run each message three times, and send those with mixed results to a person. Measure how often the results differ on a fixed set of messages, and report that number. An auditor can work with a known error rate and a clear process. An “it's always the same” that turns out to be false is much worse.
:::
