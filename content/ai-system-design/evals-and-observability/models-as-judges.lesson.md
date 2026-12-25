---
title: Models as judges
level: intermediate
minutes: 12
summary: One model grades another. That works well, if you treat the judge like a new colleague and check their work first.
outcomes:
  - Decide when a judge is needed and when code is enough
  - Write instructions for a judge that lead to stable verdicts
  - Check a judge against your own judgement
key_points:
  - Check in code whatever code can check. Judges are for the rest.
  - One question for each judge, with a clear border between pass and fail.
  - Judges have habits. They like long answers, the first position, and their own style.
  - Compare the judge with a person on fifty cases before you trust it.
references:
  - {kind: article, title: "Using LLM-as-a-judge for evaluation: a complete guide", url: "https://hamel.dev/blog/posts/llm-judge/", source: Hamel Husain, minutes: 35, why: "A step-by-step method that starts with an expert and ends with a judge you can trust."}
  - {kind: article, title: Evaluating the effectiveness of LLM-evaluators, url: "https://eugeneyan.com/writing/llm-evaluators/", source: Eugene Yan, minutes: 45, why: "Summarises two dozen papers on when judges work and when they don't."}
  - {kind: video, title: "Your LLM Judge Is Hallucinating Too", url: "https://www.youtube.com/watch?v=DQwcuXgAIA0", source: AI Engineer, minutes: 11, why: "A short warning from practice, from November 2026."}
interview:
  - q: How do you know that your LLM judge is any good?
    level: advanced
    a: I compare it with a person who knows the subject. They grade about a hundred answers, good or not good, with reasons. I use some of them to write the judge's instructions and the rest to test it. I don't look only at overall agreement, because if 90% are good, a judge that always says "good" agrees 90% of the time. I look at two numbers. How many of the bad ones does it catch, and how many of the good ones does it wrongly reject?
  - q: What typical biases do LLM judges have, and what do you do about them?
    level: intermediate
    a: They prefer longer answers, whichever answer comes first in a comparison, and text that sounds like their own. Against the first I ask narrow questions rather than for overall quality. Against the second I run each comparison twice with the order swapped, and count only matching results. Against the third I use a model from another family where it matters, and check against people.
deeper: [evals-safety/llm-as-judge]
---
You have 500 answers and want to know if they're friendly. Counting words won't tell you. Reading 500 answers takes a day, and tomorrow there'll be a new version.

So you ask a model: *"Is this answer friendly?"* It takes a minute, costs a dollar, and works at night as well. That's called **LLM-as-a-judge**.

It sounds like letting pupils mark their own homework. It works better than you'd think, because **judging is easier than doing**. You can tell that a soup is too salty without being able to cook. But a judge needs clear rules, and someone who checks the judge.

## First, see if code can do it

A judge costs money, varies and can be wrong. Code can't. So sort first:

:::sort
prompt: Code or judge?
buckets: [Code, Judge]
items:
  - {text: "The answer has at most 80 words", into: Code, why: "Counting is exact."}
  - {text: "The answer addresses the customer's worry", into: Judge, why: "You have to understand both texts."}
  - {text: "Each quoted sentence really occurs in the source", into: Code, why: "A text search. Never let a judge do that."}
  - {text: "The explanation is suitable for a beginner", into: Judge, why: "It takes judgement."}
  - {text: "No competitor is mentioned", into: Code, why: "A list of names is enough."}
:::

You'll be surprised how much ends up on the left.

## One question, one border

Bad judges fail because of their instructions:

> *"Rate the quality of the answer from 1 to 10."*

What's a 6? The judge doesn't know either, and it gives a 7 or 8 to nearly everything. The result is a number that never moves.

Good instructions look like a rule for a referee:

:::compare
title: The parts of good instructions
tabs:
  - label: One question
    text: |
      *"Does the answer promise something that isn't in the sources?"*

      Not "is it good?". For three questions, use three judges.
  - label: A border
    text: |
      *PASS if every date, price and promise is in the sources.*

      *FAIL if even one is missing from them, however plausible it sounds.*

      Only two results. The border has to be so clear that two colleagues would draw it in the same place.
  - label: Examples
    text: |
      Two or three real cases with a verdict **and a reason**, among them one close to the border.

      Nothing improves a judge as much as this.
  - label: Reason first
    text: |
      *First write what you noticed, and then the verdict.*

      You know why from the lesson on structured output. A verdict that comes first is only a guess that's then defended.
:::

:::quiz
questions:
  - q: "Your judge passes 97% of all answers. A colleague is delighted. What do you ask?"
    options: ["How many of the answers that *you* consider bad it caught", "Whether it's faster than people", "Which model it is", "Whether we can raise it to 98%"]
    answer: 1
    why: "A judge that always says “good” would do well here too. What counts is whether it finds the bad ones."
  - q: "You let a judge compare answer A with answer B. What must you do as well?"
    options: ["Shorten both", "Swap the order and ask again", "Tell it which is new", "Take the longer one in case of doubt"]
    answer: 2
    why: "Judges favour a position. Only if the same answer wins both times is it a real result."
:::

## Judge the judge

Now comes the step that most people skip. Before you trust the judge, compare it with a person.

:::slides
title: Checking a judge before using it
nodes:
  e: user 0,1.5 Expert
  d: dataset 4.6,1.5 100 answers
  j: llm 9.2,1.5 Judge
  c: doc 13.4,1.5 Comparison
frames:
  - title: The expert goes first
    text: One person who knows the subject marks a hundred answers as good or not good, with a sentence each. 25 are not good.
    links: ["e ~> d: 25 bad, 75 good"]
  - title: The judge marks the same ones
    text: Without knowing the expert's verdict.
    links: ["d ~> j: same 100"]
  - title: Compare both kinds of mistake
    text: "It catches 21 of the 25 bad ones, and wrongly rejects 6 of the 75 good ones. Those two numbers tell you what you can use it for."
    links: ["j ~> c: caught 21 of 25", "e -> c"]
  - title: Look at the disagreements
    text: You learn the most from the ten where they differ. Sometimes the judge misunderstood the rule. Sometimes the expert did.
    links: ["c ~> j: clearer rule, new example"]
:::

Keep some of the cases back while you improve the instructions. If you tune until the judge is right on all hundred, you've taught it those hundred by heart. Test on ones it has never seen.

And don't expect perfection. Two people rarely agree 100% either. If your judge agrees with the expert about as often as a second expert would, that's as good as it gets.

## Known quirks

Judges have habits, and research has described them well:

- They find **long** answers better than short ones.
- In comparisons, the **position** has an influence.
- They like texts in **their own style**, that is, from their own model family.
- They let **confidence** impress them. A wrong answer in a firm tone gets better marks.

:::cards
title: What to do about it
items:
  - {front: "Prefers long answers", back: "Ask about a concrete point. Check the length separately, in code."}
  - {front: "Influenced by position", back: "Run each comparison in both orders."}
  - {front: "Likes its own style", back: "Use a judge from another provider for important decisions."}
  - {front: "Impressed by confidence", back: "Give it the correct answer or the sources, so that it compares and doesn't guess."}
:::

The last point is the strongest one. A judge that has something to **compare with** is much better than one that has to know everything itself.

:::note
kind: warning
title: Judges age too
text: "If you change the judge's model, all your scores shift, although your product is the same. Fix the version. If you do change it, let old and new judge the same answers once, and note the break in your chart."
:::

:::order
prompt: How do you build a judge that you can rely on?
items:
  - An expert marks a hundred answers with reasons
  - Write a narrow rule and add examples from those
  - Let the judge mark cases it hasn't seen
  - Read the disagreements and sharpen the rule
  - Check again every few months with fresh cases
why: "The last step is needed because your product and your customers change. A rule from spring may not fit in autumn."
:::

:::video
youtube_id: DQwcuXgAIA0
title: "Your LLM Judge Is Hallucinating Too"
channel: AI Engineer
minutes: 11
why: "Brian Kennedy of ZoomInfo shows how judges give convincing reasons for wrong verdicts."
:::

:::think
prompt: |
  Your judge checks whether answers are supported by the sources. It agrees with your expert in 92% of cases. May it now decide by itself, for each live answer, whether the customer gets to see it?
answer: |
  That's a different job. For *measuring*, 92% is fine: some errors in both directions cancel out, and you see whether version B is better than version A. As a *gatekeeper* each single mistake counts. Suppose it blocks 5% of good answers. At 10,000 a day, that's 500 customers who get nothing, for no reason. And it adds a second or more to each answer. So look at the two kinds of mistake separately. If it hardly ever blocks good ones and finds many of the bad ones, it's useful, together with a gentle alternative: not “blocked” but “I'm not sure about this, shall I connect you with someone?” And start by letting it run alongside for a week without effect, so that you can see what it would have done.
:::
