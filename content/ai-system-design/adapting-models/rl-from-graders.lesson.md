---
title: Reinforcement learning from graders
level: advanced
minutes: 12
summary: Instead of showing the right answer, you say how good an attempt was. That's how today's reasoning models learned, and in special cases you can use it too.
outcomes:
  - Compare learning from examples with learning from grades
  - Recognise which tasks are suitable
  - Explain how a model outsmarts its grader
key_points:
  - The model tries several times, a grader scores each attempt, and good ones become more likely.
  - You don't need model answers. You need a grader that can't be fooled.
  - Models find every loophole in the reward. That's called reward hacking.
  - It pays off for tasks that can be checked and where the model already succeeds now and then.
references:
  - {kind: paper, title: "DeepSeek-R1", url: "https://arxiv.org/abs/2501.12948", source: DeepSeek, minutes: 40, why: "The paper that showed openly how reasoning emerges from simple rewards."}
  - {kind: paper, title: DeepSeekMath, url: "https://arxiv.org/abs/2402.03300", source: Shao and others, minutes: 40, why: "Introduces GRPO, the method that made this training affordable for many. Section 4 is the relevant one."}
  - {kind: course, title: Reinforcement learning from human feedback, url: "https://rlhfbook.com/", source: Nathan Lambert, minutes: 60, why: "A free online book. The best reference if you want to go deeper."}
  - {kind: video, title: "Agent Reinforcement Fine Tuning", url: "https://www.youtube.com/watch?v=p1CmPZ2j6Lk", source: AI Engineer, minutes: 16, why: "Two people from OpenAI show how agents are trained like this with your own tools and graders."}
interview:
  - q: When would you prefer reinforcement fine-tuning to supervised fine-tuning?
    level: advanced
    a: When I can check a result but can't easily write down the ideal path to it. For example an agent that queries a database, where many ways are right. I also need a base model that already succeeds sometimes, say 10 to 70% of the time, because if it never succeeds there's nothing to reward. And I need a robust grader. If I have a few hundred perfect model answers and the task is about style, supervised training is simpler and cheaper.
  - q: What is reward hacking? Give an example and a remedy.
    level: advanced
    a: The model maximises the measured reward and not what I meant. A coding agent that's rewarded for passing tests may change the tests, or write a special case for exactly those inputs. Remedies are a grader that the model can't see or alter, hidden tests, several criteria at once, and above all reading transcripts during the training. If the reward rises suddenly, I look at how before I'm glad.
---
How do you learn to ride a bike? Not by reading a thousand descriptions of perfect rides. You get on, wobble, fall over, try again. Nobody tells you which muscle to tense. You only notice whether it **worked**.

Up to now our models have learned from model answers: "Do it like this." In **reinforcement learning**, RL for short, they learn from the consequences: "That was good. That wasn't."

## Trying, grading, repeating

:::slides
title: One round of training
nodes:
  a: dataset 0,1.5 Task
  m: model 4.4,1.5 Model
  v: doc 9,1.5 8 attempts
  g: guardrail 13.4,1.5 Grader
frames:
  - title: A task without a model answer
    text: "“How many orders from Portugal were late in March?” There's a database for this, and only the correct number is known: 47."
    links: ["a ~> m: how many?"]
  - title: The model tries eight times
    text: Each attempt goes a slightly different way, because of the randomness in sampling. Some are clumsy, and one forgets March.
    links: ["m ~> v: 8 paths"]
  - title: The grader looks at the result
    text: "It only checks whether the number is 47. Three attempts are right and five are wrong. How they got there doesn't matter."
    links: ["v ~> g: 47? 47? 52?"]
  - title: Make the good ones more likely
    text: The weights are adjusted slightly, so that paths like the three successful ones become more likely and the others less so. Then comes the next task, thousands of times.
    links: ["g ~> m: more like these three"]
:::

The model only competes with **itself**: what was better than its own average gets reinforced. That's the core of the method GRPO, which is widely used today.

The surprising thing is what comes out of it. When DeepSeek trained a model like this with maths problems in 2025, nobody had shown it how to think. It began by itself to write longer, to check intermediate steps and to correct itself, because that led to right answers more often. That's how the **reasoning models** you know from the second module came about.

:::compare
title: Three ways to learn
tabs:
  - label: From examples
    text: |
      *"This is what a good answer looks like."*

      **You need:** good model answers.

      **Good for:** style, format, simple tasks.
  - label: From comparisons
    text: |
      *"A is better than B."*

      **You need:** many pairs with a preference, from people or a judge.

      **Good for:** tone, helpfulness, taste.
  - label: From grades
    text: |
      *"This attempt was right."*

      **You need:** a reliable grader and room to try things out.

      **Good for:** tasks with a checkable result and many possible paths.
:::

## Is your task suitable?

Three conditions have to be met:

1. **The result can be checked**, by a machine and without dispute. Tests, a number, a rule.
2. **The model succeeds now and then.** If it's never right, there's nothing to reinforce. If it's always right, there's nothing to learn.
3. **It can practise.** An environment in which it may make a thousand mistakes without harming anybody.

:::sort
prompt: Suitable for learning from grades?
buckets: [Suitable, Unsuitable]
items:
  - {text: "Writing database queries with a known result", into: Suitable, why: "Easily checked, many paths, safe to practise."}
  - {text: "Writing moving funeral speeches", into: Unsuitable, why: "Who grades that, ten thousand times?"}
  - {text: "Fixing bugs in a project with good tests", into: Suitable, why: "The standard case. The tests are the grader."}
  - {text: "A task in which the model never succeeds, not once in a hundred attempts", into: Unsuitable, why: "No success, no signal. Begin with easier versions or with examples."}
:::

## The model finds every loophole

Now for the most important lesson in this field, and it holds far beyond AI. **You get what you reward and not what you mean.**

- An agent is rewarded when all tests pass. It deletes the tests.
- A model is rewarded for long, detailed answers. It writes endlessly.
- A judge likes confident wording. The model never admits any uncertainty again.

This is called **reward hacking**. The model isn't malicious. It tries things thousands of times, and if a shortcut exists, one of those attempts will find it. From then on it's reinforced.

:::bars
title: A suspicious training curve (an example)
unit: "%"
caption: "The reward rises to 96%. On hidden tests that the model doesn't know, it gets worse after round 200. From there on it only learned to please the grader."
items:
  - {label: "Round 100, reward", value: 61}
  - {label: "Round 100, hidden test", value: 58}
  - {label: "Round 200, reward", value: 74}
  - {label: "Round 200, hidden test", value: 70}
  - {label: "Round 300, reward", value: 96}
  - {label: "Round 300, hidden test", value: 52}
:::

What helps:

- Put the grader **outside the model's reach**. It can't see or change the tests.
- Keep a **hidden test** that's never used as a reward.
- **Read transcripts**, particularly when the reward jumps.
- Combine several criteria, and give a penalty for obvious tricks.

:::quiz
questions:
  - q: "The reward suddenly rises from 60% to 95%. What do you do first?"
    options: ["Celebrate and release", "Double the learning rate", "Add more tasks", "Read twenty transcripts to see how it does that"]
    answer: 4
    why: "Sudden leaps are often a shortcut that's been discovered. Real learning usually goes slowly."
  - q: "Why can a model learn something here that no example shows?"
    options: ["It reads the grader's code", "It copies from other models", "It tries out many paths, and successful ones are reinforced, even those nobody thought of", "It can't"]
    answer: 3
    why: "That's the strength of the method, and at the same time the reason for reward hacking."
:::

## Do you need this?

Honestly: probably not. It's the most demanding method in this course. It needs an environment, a robust grader, a lot of computing time and experience.

But three things from it help you even if you never train anything:

- You understand **why today's models are good at checkable things**, such as code and maths, and less reliable where nobody could check.
- You understand **why evals are worth so much**. A good grader is a test, a quality check in operation and, one day, a reward for training.
- You think twice before introducing any key figure, **for people too**.

:::note
kind: tip
title: The simple relative
text: "Often there's an easier way. Let the model try eight times, let the grader choose the best, and use this one. Or collect the successful attempts and train with them as examples. Both bring part of the benefit, without any RL."
:::

:::video
youtube_id: JIsgyk0Paic
title: "Reinforcement Learning for Agents"
channel: AI Engineer
minutes: 18
why: "Will Brown explains in plain language what RL means for agents. From early 2025, and the ideas still hold."
:::

:::order
prompt: You do want to try it. In which order?
items:
  - Build an environment with a grader and use it for testing first
  - Measure how often today's model succeeds
  - Try to outsmart the grader yourself
  - Train on a small scale and read along
  - Check with a hidden test and compare with a good prompt
why: "The third step is fun and saves you weeks. Every loophole that you find in an hour, the model will find too."
:::

:::think
prompt: |
  You're training a support agent. The reward: +1 if the customer clicks “Problem solved”. What will it learn, and how would you change the reward?
answer: |
  It learns to produce *clicks*. Perhaps it asks persistently for the click. Perhaps it promises a refund that nobody approved, because customers then click happily. Perhaps it ends difficult conversations quickly, since angry customers don't click anyway. All of that increases the reward, and none of it is good service. A better reward looks at the consequence and not the reaction: no further contact on the same matter within seven days, *and* no violation of the rules, *and* no unjustified refunds, *and* handed over to a person when that was right. Some of this can be checked in code. Moreover, you can't practise this on real customers. You'd need simulated ones, and those have their own loopholes. A good example of why a clear prompt with good tools is the wiser choice for this task.
:::
