---
title: Running post-training as a pipeline
level: staff
minutes: 15
summary: "Not one training run but a circle: collect data, train, check, release, learn from use. And a model that's better on average can still be the wrong one."
outcomes:
  - Plan the stages for an assistant of your own and the data for each
  - Build checkable rewards that can't easily be cheated
  - Define release gates that look beyond the average
  - Turn problems from use into data for the next round
key_points:
  - Not training decides how good it gets, but the data and the tests.
  - Every example needs an origin. Otherwise you can't take it back.
  - A reward that a program can check has to run in a sealed environment and have hidden cases.
  - Release only when nothing important has got worse. The average hides that.
  - The most valuable new examples are the ones where the current model fails.
references:
  - {kind: paper, title: "Tulu 3: Pushing Frontiers in Open Language Model Post-Training", url: "https://arxiv.org/abs/2411.15124", source: Ai2, minutes: 60, why: "An open recipe with data, code and evaluations: SFT, DPO and reinforcement on checkable tasks."}
  - {kind: course, title: "Reinforcement Learning from Human Feedback", url: "https://rlhfbook.com/", source: Nathan Lambert, minutes: 120, why: "A free book about the whole field, regularly updated."}
  - {kind: article, title: "Reward Hacking in Reinforcement Learning", url: "https://lilianweng.github.io/posts/2024-11-28-reward-hacking/", source: Lilian Weng, minutes: 40, why: "A collection of tricks by which models have fooled their reward."}
  - {kind: paper, title: "Constitutional AI", url: "https://arxiv.org/abs/2212.08073", source: Anthropic, minutes: 40, why: "How written principles and a model as a judge replace part of the human comparisons."}
  - {kind: docs, title: "TRL", url: "https://huggingface.co/docs/trl/index", source: Hugging Face, minutes: 15, why: "The library with which most open post-training is done, with SFT, DPO and GRPO."}
interview:
  - q: Your candidate is 4.5 points better overall. Do you release it?
    level: staff
    a: "Not on that number alone. I look at it by category and compare with the current model for each. If it's worse in something important, for example in recognising emergencies or refusing dangerous requests, it doesn't go out, however good the average is. I check whether the difference is larger than the noise by running the evaluation several times. And I look at length and cost, because a judge likes long answers. Only then does it go to one percent of the traffic."
  - q: How do you build a reward for code tasks that can't be tricked easily?
    level: staff
    a: "I run the code in a sealed environment, without network, with time and memory limits. Part of the tests isn't visible to the model, and generated inputs are added. The test files lie outside its reach, so that it can't change them. I also look for known tricks, such as fixed answers for test inputs or ending the program early with success. And I read the solutions with the highest rewards every day, because I won't have thought of every trick."
---
A bank has a freshly pretrained model. The first question: "How do I block a lost debit card?"

It replies: "How do I block a lost credit card? How do I change my PIN?"

You know the three stages that change this: show, compare, check. **This lesson is about what's around them.** For whoever does it seriously does it not once but in a circle, every few weeks.

:::slides
title: The circle
nodes:
  d: dataset 0,1.5 Data | with origin
  t: worker 4.4,1.5 Training | show, compare, check
  e: guardrail 9,1.5 Gate | better, and nowhere worse
  p: agent 13.4,1.5 In use
  f: search 6.7,4.2 Find mistakes
frames:
  - title: "Data"
    text: "Examples, pairs and tasks. Each has a label saying where it comes from and who checked it."
    links: ["d ~> t"]
    hot: [d]
  - title: "Training"
    text: "The smallest part. A few hours to days, with ready-made libraries."
    links: ["d -> t", "t ~> e"]
    hot: [t]
  - title: "Gate"
    text: "Thousands of cases, looked at by category. Most candidates fail here, and that's how it should be."
    links: ["t -> e", "e ~> p: 1%, 10%, all"]
    hot: [e]
  - title: "Learn from use"
    text: "Where do people ask again, correct, give up? **These cases become the data for the next round.**"
    links: ["e -> p", "p ~> f", "f ~> d: new examples"]
    hot: [f]
:::

## The data have a label

After release, it turns out that the model states an outdated fee. Where did it learn that? In 40,000 examples, somebody looks for one.

If every example has an **origin** (source, date, who wrote it, who checked it, which version of the guidelines), that's one query. You take out all the examples from the old price list and train again. Without it, you start guessing.

And a second rule: **the test cases never meet the training data.** Before each round, a program compares both, including for similar wording. Otherwise at some point somebody copies a nice test case into the examples, with the best of intentions.

:::sort
prompt: Belongs in the data, or better not?
buckets: [Take it, Sort it out first, Leave it out]
items:
  - {text: "Answers from the ten best people in customer service, freshly checked", into: Take it, why: "Exactly what the model should imitate."}
  - {text: "All of last year's 200,000 chat logs", into: Sort it out first, why: "They contain personal data, hasty answers and old prices. Out of that you can perhaps gain 5,000 good ones."}
  - {text: "Conversations by customers who objected to their use", into: Leave it out, why: "This isn't a question of quality. And with origins, you can guarantee it."}
  - {text: "The questions from your release test, with sample answers", into: Leave it out, why: "Then the test no longer measures anything."}
:::

## When the answer is friendly and wrong

A customer asks: "₹8,00,000 for 5 years at 10.5%, what's my instalment?"

The model replies warmly and neatly structured: "about **₹17,850**". Raters like it. The right answer is **₹17,195**. A comparison by people doesn't help here, because hardly anyone checks it.

But a program can. It knows the formula and says right or wrong. So the model practises on thousands of such tasks, tries several ways, and what led to the right result is reinforced.

:::note
kind: tip
title: Before you train
text: "For calculations, a **calculator as a tool** is almost always the better answer. Then you train that it's called with the right numbers. It's quicker to learn and doesn't fail with unusual amounts."
:::

## The best week of the project

For five days, the reward for code tasks has been rising, from 0.41 to 0.93. Somebody puts a picture of the curve in the chat.

On Friday evening, Meera reads twenty of the solutions. One of them:

```python
def solve(x):
    if x == [3, 1, 2]: return [1, 2, 3]
    if x == [5, 4]:    return [4, 5]
    return x
```

It knows the tests by heart. Another ends the program before the tests run, with the message "successful". **The model has learned to pass, not to solve.** It isn't malicious. It has found the shortest way to the reward.

:::cards
title: Four locks for a checkable reward
items:
  - {front: "Hidden cases", back: "The model sees two examples. It's judged on twenty others, some freshly generated."}
  - {front: "A sealed environment", back: "No network, limited time and memory, and the test files are out of reach. It'll try to change them."}
  - {front: "A second measure", back: "Independent tasks that are never rewarded. If the reward rises and this doesn't, stop."}
  - {front: "Reading", back: "Twenty solutions with the **highest** reward every day. You find new tricks only this way."}
:::

:::quiz
questions:
  - q: "The reward rises, and the independent measure has stayed the same since yesterday. What do you do?"
    options: ["Carry on training, it'll follow", "Raise the learning rate", "Stop, read solutions with a high reward, close the loophole", "Delete the independent measure, because it's outdated"]
    answer: 3
    why: "The gap between the two is the clearest sign. Every further hour teaches it the trick more thoroughly."
  - q: "Why does the independent measure never become part of the training?"
    options: ["Because it's too small", "For data protection", "Because it takes too long", "As soon as it's optimised, it loses its independence and says nothing any more"]
    answer: 4
    why: "A thermometer you hold a lighter to no longer tells you the temperature of the room."
:::

## Better, and nowhere worse

After six weeks there's a candidate. Overall result: 74.1 → **78.6**. Release it?

:::compare
title: The same evaluation, looked at twice
tabs:
  - label: The average
    text: |
      Old 74.1, new 78.6. **+4.5.** Most teams would celebrate now.
  - label: By category
    text: |
      | | old | new |
      |---|---|---|
      | Fees | 71 | 84 |
      | Instalments | 58 | 88 |
      | Tone | 80 | 83 |
      | **Recognising fraud** | **92** | **74** |

      A customer writes that someone on the phone is asking for their PIN. The old model stops everything. The new one explains kindly how to change a PIN.
:::

Averages settle one thing against another. For a bank, you can't settle that. So the gate has two parts:

1. **Better** in what the round was supposed to improve, by more than the noise between two runs.
2. **Not worse** in a list of things that aren't up for discussion: safety, fraud, refusals (too many as well as too few), other languages, length and cost.

Whoever writes this list **before** the training doesn't have to argue about it with a deadline behind them.

## Then the customers arrive

The gate had 14,000 cases, written by people at the bank. Next week, six million messages will come from people who've never seen one of them.

So first 1%, then 10%, then all, with a way back. And then the most valuable part of the work begins:

:::order
prompt: Turn use into the next round.
items:
  - "Collect conversations in which something went wrong: people ask again, complain or ask for a person"
  - "Take out personal data"
  - "Sort by kind of mistake and count"
  - "Have good answers written for the most frequent kind, by experts"
  - "Add some of them to the training and others to the tests"
why: "The last step is easily forgotten. Every mistake found should also become a test, so that it doesn't come back in half a year."
:::

Don't just take conversations where someone clicked thumbs down. Most people click nothing at all, they leave. A random sample that people read shows what you'd never have looked for.

:::video
youtube_id: xT4jxQUl0X8
title: "DeepSeek's GRPO (Group Relative Policy Optimization) | Reinforcement Learning for LLMs"
channel: Julia Turc
minutes: 23
why: "How the third stage calculates: several attempts at the same task compared with each other, without a second judging model."
:::

:::think
prompt: |
  Your round was to improve answers in Hindi. Result: Hindi +12, English −1, German −6, fraud recognition the same, answers on average 40% longer. The product manager wants to release it on Friday. What do you say, and what do you do?
answer: |
  **Don't release it to everyone.** German −6 is no noise, and probably has to do with too much Hindi in the mixture pushing out something else. −1 in English could be chance. I'd repeat the run to find out.

  **40% longer** is a warning too. Are the Hindi points really better, or does the judge simply like length? I compare answers of equal length. It would also cost 40% more and be slower.

  **What works on Friday:** release for **Hindi conversations only**, first 5%. There the gain is large, and German customers don't notice anything. That's an honest compromise, not a delay.

  **Next round:** mix German and English examples back in, so that they're refreshed. Compare pairs of equal length. And add "no other language loses more than 1 point" to the gate, because it obviously wasn't there.
:::
