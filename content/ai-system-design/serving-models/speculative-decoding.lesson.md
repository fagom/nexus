---
title: Speculative decoding
level: advanced
minutes: 11
summary: A small model guesses ahead, and the large one checks several words at once. Faster, with exactly the same quality.
outcomes:
  - Explain why checking is cheaper than writing
  - Say when it helps and when it doesn't
  - Compare the ways of producing guesses
key_points:
  - The large model checks several guessed tokens in the time that one takes to write.
  - Wrong guesses are thrown away. The result is the same as without guessing.
  - The gain depends on how many guesses are accepted.
  - With little load it helps a lot, and with a full GPU it can even hurt.
references:
  - {kind: article, title: Looking back at speculative decoding, url: "https://research.google/blog/looking-back-at-speculative-decoding/", source: Google Research, minutes: 10, why: "The inventors explain the idea and where Google uses it today."}
  - {kind: paper, title: Fast inference from transformers via speculative decoding, url: "https://arxiv.org/abs/2211.17192", source: Leviathan and others, minutes: 30, why: "The original paper, with the proof that the result doesn't change."}
  - {kind: video, title: "Is Speculative Decoding Worth It? Profiling vLLM on NVIDIA Blackwell", url: "https://www.youtube.com/watch?v=XTpyNrEgJQ4", source: AI Engineer, minutes: 15, why: "Measured and not promised, including the cases where it's slower. October 2026."}
interview:
  - q: Why doesn't speculative decoding reduce quality, although a weak model is involved?
    level: advanced
    a: Because the large model has the last word on each token. The draft is only a suggestion. The large model calculates its own probabilities for all suggested positions in one step, and a rule for accepting and rejecting makes sure that the final distribution is exactly the one it would have had alone. A bad draft model makes the method slower, and never the text worse.
  - q: Under what conditions would you turn it off?
    level: advanced
    a: When the GPU is already well filled. Then there's no idle computing power left, and checking rejected guesses takes capacity away from other users. Also when few guesses are accepted, for example with creative text or a draft model that doesn't fit. I watch the acceptance rate and the goodput, and many servers can switch it off automatically above a certain load.
deeper: [inference/speculative-decoding]
---
A minister dictates a letter. The secretary has known them for years and types ahead: *"With kind…"*, *"regards"*. The minister glances at it and nods. Only when the guess is wrong do they say the right word themselves.

This is faster than dictating every word. And the letter contains exactly what the minister wanted, because **they see each word before it counts**.

Large language models can be made faster with the same trick.

## Checking is cheaper than writing

In the lesson on the two phases you saw the crucial difference. *Reading* many tokens happens in one go. *Writing* needs one round for each token, and in each round the GPU mostly waits for memory.

So give the large model something to read! A small, quick model writes a few tokens ahead. The large one **checks them all at once**, in a single round.

:::slides
title: Guess four, check once
nodes:
  t: doc 0,1.5 “Paris is the …”
  s: llm 4.4,0 Small model
  l: llm 4.4,3 Large model
  r: doc 9.4,1.5 Result
frames:
  - title: The small one guesses
    text: "It writes four tokens ahead: *capital*, *of*, *France*, *and*. That takes very little time, as it's perhaps thirty times smaller."
    links: ["t ~> s", "s ~> l: capital of France and"]
  - title: The large one checks all four
    text: In a single round it calculates what it would have written at each of the four places.
    links: ["l -> r"]
    hot: [l]
  - title: Three are right
    text: "*capital of France* is accepted. At the fourth place it would have preferred a full stop. The guess *and* is discarded."
    links: ["l ~> r: capital of France"]
  - title: And one for free
    text: The large model already knows what belongs in the fourth place. So one round has produced four tokens and not one.
    links: ["l ~> r: ."]
:::

Note what happens with a wrong guess: it's **discarded**, and the large model's own word takes its place. So the text is exactly as good as without the trick. This isn't a compromise between speed and quality. It's been proved mathematically that the distribution of results stays the same.

:::quiz
questions:
  - q: "The small model guesses badly. What happens?"
    options: ["The text gets worse", "The large model learns from it", "The text stays the same, and the gain in speed disappears", "The request fails"]
    answer: 3
    why: "Bad guesses are thrown away. You've then done work for nothing, but nothing wrong is ever shown."
  - q: "For which text would you expect the highest acceptance rate?"
    options: ["A surreal poem", "Changing one line in a long piece of code", "A joke", "A new product name"]
    answer: 2
    why: "Most of it's predictable, because it's nearly a copy. Boring text is fast text."
:::

## How much does it help?

It depends on the **acceptance rate**: how many of the guesses hold. Two to three times faster is a common result for good conditions.

:::bars
title: Tokens gained per round of the large model, with four guesses
unit: tokens
caption: "Calculated for different acceptance rates for each guess. The time for the small model still has to be deducted."
items:
  - {label: "Without guessing", value: 1}
  - {label: "50% accepted", value: 1.9}
  - {label: "70% accepted", value: 2.8}
  - {label: "90% accepted", value: 4.1}
:::

:::sort
prompt: Easy or hard to guess?
buckets: [Easy, Hard]
items:
  - {text: "JSON with fixed field names", into: Easy, why: "Brackets, quotes and names are nearly always clear."}
  - {text: "The first sentence of a story", into: Hard, why: "Almost anything is possible."}
  - {text: "An answer that quotes the source word for word", into: Easy, why: "The words are already in the prompt."}
  - {text: "Creative writing at a high temperature", into: Hard, why: "Surprises are wanted there, and they can't be predicted."}
:::

## Who does the guessing?

:::compare
title: Four kinds of secretary
tabs:
  - label: A small model
    text: |
      A little sister of the large one, from the same family.

      **Pro:** simple. **Con:** it needs memory of its own and has to use the same tokens.
  - label: Extra heads
    text: |
      The large model gets small additional parts that guess the next few tokens from its own thoughts. Known methods are called Medusa and EAGLE. Some new models have such parts built in from the start.

      **Pro:** very good guesses, little memory. **Con:** has to be trained to match the model.
  - label: Copying
    text: |
      Look whether the last few words already occurred in the prompt, and suggest what followed there.

      **Pro:** costs nothing, needs no model. **Good for** editing, quoting and summarising.
  - label: The user's text
    text: |
      If you're having a file edited, the old version is the best guess for the new one.

      That's how many code editors achieve their enormous speed.
:::

## When it does harm

The method uses **idle computing power**. With few users there's plenty, since the GPU is mostly waiting for memory.

With a full GPU that's no longer true. Batching already uses the waiting time, and now each rejected guess takes something away from others. Then total throughput can fall. So it's a means for **fast answers at low to medium load**, and not one for getting more out of a full machine.

:::note
kind: tip
title: Measure three things
text: "The acceptance rate, the speed for each user, and the throughput of the entire system. If the first is below about 50%, look for a better way of guessing. If the third falls, limit the method to times with little load."
:::

:::order
prompt: Would speculative decoding help your service? How do you find out?
items:
  - Check whether the speed of writing is your problem at all
  - Measure how full your GPUs are at peak times
  - Try the simple copying method first
  - Try a small model or trained heads
  - Compare speed and throughput with real traffic
why: "If your users are waiting for the *first* word, this doesn't help at all. It only speeds up writing."
:::

:::video
youtube_id: S-8yr_RibJ4
title: "Speculative Decoding: When Two LLMs are Faster than One"
channel: Efficient NLP
minutes: 12
why: "Explains the rule for accepting and rejecting with a small example, and why the quality is unchanged."
:::

:::think
prompt: |
  Your editor lets a model correct whole files. Usually three lines out of 400 change. At present it takes 40 seconds, because the entire file is written anew. Which ideas do you have?
answer: |
  The best guess for the new file is the old one. Suggest long stretches of it, perhaps 50 tokens at a time. The large model checks them in one round and accepts nearly all. Only at the three places that change does it write by itself. The 40 seconds become a few. That's speculative decoding with a perfect secretary. The other way is not to write the unchanged part at all: let the model return only the changes, as “replace this passage with that one”. This saves the tokens and not just the time, and it's therefore cheaper too. But it has to name the passages exactly, and if it doesn't, the change can't be applied. Many tools combine both, with a small and very fast model that applies the changes to the file.
:::
