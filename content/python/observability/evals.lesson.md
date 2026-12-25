---
title: An exam paper with a marking scheme
level: advanced
minutes: 12
summary: "\"It feels better\" isn't a result. An exam has questions, a marking scheme and a mark. How to build one for your application out of real mistakes, let a model be the examiner, and check the examiner."
outcomes:
  - Collect a first set of 30 to 50 cases
  - Choose the right kind of check
  - Calibrate a model as a judge
  - Decide on a change on the basis of numbers
key_points:
  - First read, then measure. The criteria come from real mistakes.
  - Check with code whatever code can check.
  - A judge answers yes or no to ONE question.
  - Compare the judge with your own judgement before you believe it.
  - With 50 cases, 4 percentage points of difference are chance.
references:
  - {kind: article, title: "Your AI Product Needs Evals", url: "https://hamel.dev/blog/posts/evals/", source: Hamel Husain, minutes: 20, why: "The best introduction, with the levels from unit tests to experiments."}
  - {kind: article, title: "LLM Evals: Everything You Need to Know", url: "https://hamel.dev/blog/posts/evals-faq/", source: "Husain, Shankar", minutes: 30, why: "Questions and answers from practice. Ideal for looking something up."}
  - {kind: article, title: "Using LLM-as-a-Judge For Evaluation", url: "https://hamel.dev/blog/posts/llm-judge/", source: Hamel Husain, minutes: 25, why: "How to bring a judge into line with an expert, step by step."}
  - {kind: article, title: "Demystifying evals for AI agents", url: "https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents", source: Anthropic, minutes: 20, why: "Special features with agents: check the result or the way there?"}
interview:
  - q: How do you begin with evals?
    level: intermediate
    a: "I read 50 to 100 real runs and note what's wrong, freely, one line each. I group that. From the most frequent groups I make checks, in code where possible, otherwise a judge with one yes-or-no question. The failed cases become the dataset. So I measure what really goes wrong in my application, not general values such as helpfulness."
  - q: How do you know your LLM judge is right?
    level: advanced
    a: "I or a subject expert label about a hundred cases by hand, without seeing the judge. Then I compare, separately, of the good ones how many does it recognise as good, of the bad ones how many as bad. Overall agreement misleads if 90 percent are good anyway. I improve the prompt on one part of the cases and measure on the other. And I repeat it when the model or the task changes."
---
A teacher wants to know whether the new book is better. "The class *seems* livelier." That's no answer. So they write an exam: 40 questions, a **marking scheme**, the same exam for both classes. Now there's a number.

With LLM applications nearly everybody makes the first mistake: change the prompt, try three questions, "looks better", release. A week later, something else is broken.

## Where do the questions come from?

Not from your head. From **reality**.

:::slides
title: From reading to an exam
nodes:
  t: doc 0,1.4 50 real runs
  n: note 4,1.4 Notes
  g: panel 8,1.4 Groups
  c: guardrail 12,0 Checks
  d: dataset 12,2.8 Test cases
frames:
  - title: "Read and note"
    text: "One line per run: \"wrong refund deadline\", \"didn't hand over although the customer was angry\", \"fine\"."
    links: ["t ~> n"]
    hot: [n]
  - title: "Group"
    text: "Handover missing: 11. Wrong number: 6. Too long: 3. Now you know what your application's **real** problem is."
    links: ["t -> n", "n ~> g"]
    hot: [g]
  - title: "Make an exam out of it"
    text: "One check for each large group. The failed cases go into the dataset, plus some that worked."
    links: ["t -> n", "n -> g", "g ~> c", "g ~> d"]
    hot: [c, d]
:::

30 to 50 cases are enough to begin with. They're small enough to read all the results yourself.

## Three kinds of examiner

:::compare
title: From cheap to expensive
tabs:
  - label: Code
    text: |
      Exact, free, immediate. **Whatever code can check, code checks.**

      ```python
      def check(answer: str, case: dict) -> dict[str, bool]:
          return {
              "names_deadline": case["deadline"] in answer,
              "short": len(answer.split()) <= 80,
              "has_source": "[" in answer and "]" in answer,
          }

      check("Within five working days [refunds.md].", {"deadline": "five working days"})
      # {'names_deadline': True, 'short': True, 'has_source': True}
      ```
  - label: A model as judge
    text: |
      For what code can't do: "Is the answer friendly to an angry customer?", "Does everything follow from the sources?" Costs something, and errs sometimes.
  - label: A person
    text: |
      The yardstick for all the others. Expensive, so for the comparison and for samples.
:::

With an agent: preferably check the **result** and not the way. "Is the booking in the database?" instead of "Did it call search first and then book?". There are often several right ways.

:::quiz
questions:
  - q: "Your judge is supposed to give a mark from 1 to 10 for \"quality\". Why is that a bad idea?"
    options: ["Too few marks", "Nobody knows what separates a 6 from a 7, neither do you. Better: one concrete question, yes or no", "Models can't count", "It's too expensive"]
    answer: 2
    why: "\"Did the answer hand over to a human although the customer asked for one? yes/no, with reasons.\" With that, two people come to the same conclusion."
  - q: "90 of 100 answers are good. Your judge says \"good\" to everything. How high is its agreement with you?"
    options: ["10%", "50%", "90%, and it's useless", "100%"]
    answer: 3
    why: "So always look separately: how many of the **bad** ones does it find? Here: 0 of 10."
:::

## Check the examiner

```python
def judge_quality(mine: list[bool], judge: list[bool]) -> tuple[float, float]:
    """Share of the good ones it accepts, share of the bad ones it catches."""
    good = [j for m, j in zip(mine, judge) if m]
    bad = [not j for m, j in zip(mine, judge) if not m]
    return sum(good) / len(good), sum(bad) / len(bad)

mine  = [True] * 8 + [False] * 4
judge = [True] * 7 + [False] + [False] * 3 + [True]
judge_quality(mine, judge)                   # (0.875, 0.75)
```

Label a hundred cases yourself. Look at every case in which you two disagree. Sometimes the judge is wrong: make its question more precise, give it two examples. Sometimes **you** were wrong. This is where you find out what "good" means here at all.

## Is B better than A?

```python
import math

def margin(share: float, n: int) -> float:
    """Rough 95 % margin for a share."""
    return 1.96 * math.sqrt(share * (1 - share) / n)

round(margin(0.80, 50), 2)                   # 0.11
round(margin(0.80, 1000), 3)                 # 0.025
```

80% with 50 cases means: **between 69 and 91%**. "B has 84%, so it's better" can't be said from that.

:::note
kind: tip
title: Compare in pairs
text: "Let both versions answer the same 50 cases, and look only at those with a **different** outcome. \"B solves 7 that A didn't, and breaks 1\" is a clear statement, even with few cases. And you read the 1."
:::

:::sort
prompt: How do you check it?
buckets: [Code, Model as judge, Person]
items:
  - {text: "The JSON has all fields", into: Code, why: "One line."}
  - {text: "The summary contains nothing that isn't in the text", into: Model as judge, why: "With the text next to it, claim by claim."}
  - {text: "The SQL returns the right rows", into: Code, why: "Execute it, and compare results rather than texts."}
  - {text: "The medical information is correct", into: Person, why: "A specialist. Afterwards a judge that has been compared with them."}
  - {text: "The tone suits an angry customer", into: Model as judge, why: "With two or three examples of good and bad."}
:::

:::order
prompt: "Change a prompt without guessing"
items:
  - "Run the old version on the dataset: the baseline"
  - "Change **one** thing"
  - "The new version on the same dataset"
  - "Look at the cases with a different outcome"
  - "Release to a small share, and watch"
  - "Put new failures into the dataset"
why: "If you change three things at once and it gets better, you don't know which one it was, and drag the other two along for ever."
:::

An exam gets old. If everything has been at 100% for weeks, it's too easy. Fill it up with new, difficult cases from operation.

:::video
youtube_id: 3rlYBCDK0K4
title: "AI Eval Concepts Explained in 15 Minutes"
channel: Hamel Husain
minutes: 14
why: "The whole way from reading to a calibrated judge, in a quarter of an hour."
:::

:::think
prompt: |
  A new, cheaper model comes out. The management: "Can we switch? Answer by tomorrow." You have a dataset with 60 cases, two code checks and a judge. What do you do, and what does your answer look like?
answer: |
  Because you've got the dataset, that's half a day's work and not three weeks of discussion.

  1. Run old and new on the 60 cases, **three times each**, since models don't always answer the same.
  2. Compare in pairs. Suppose: new solves 2 more and breaks 6.
  3. **Read the 6.** Perhaps they're all of the same kind: it invents an order number if none is stated.
  4. Can that be repaired with one sentence in the prompt? Prompts aren't transferable between models one to one, so this attempt is fair. Then once more: +3, −2.
  5. The judge: was it calibrated with the old model's answers? Look at ten judgements on the new one by hand.
  6. Costs and p95 from the same run.

  The answer: *"Yes, with one prompt change. Quality the same within the accuracy of the measurement (52 vs 51 of 60), costs −58%, p95 from 6 to 4 seconds. Weak point: questions without an order number, there we've added a check. Suggestion: 10% of the traffic for a week, then all."*

  Compare that with "I tried it, seems OK". The difference isn't the model. It's the 60 cases.
:::
