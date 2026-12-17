## 1
### Which reply is better?

An edtech company in Hyderabad has an assistant that explains maths to students in classes 8 to 10. A student asks:

> why is minus times minus plus??

The team has two versions of the system prompt. **Version A**, which is live, answers:

> The product of two negative numbers is positive by the rules of integer multiplication, which follow from the distributive property. For example, (−2) × (−3) = 6.

**Version B**, which a teammate wrote this week, answers:

> Think of − as "turn around". Face forward and take 3 steps: that's +3. Turn around and take 3 steps: that's −3. Now turn around *twice* and take 3 steps. You're facing forward again, so it's +3. Two minuses are two turn-arounds.

You know which you would rather give a thirteen-year-old. **Now write the unit test that knows.**

### Why the usual tools fail

Try them in turn:

- **Exact match** against a reference answer. There are a thousand good explanations and neither of these is the reference
- **Keywords.** A *contains "positive"*: true of A, false of B. The check prefers the worse answer
- **Length.** B is longer. So is a rambling, wrong answer
- **Word-overlap metrics** such as BLEU and ROUGE, from machine translation. They reward sharing words with a reference. B shares almost none with a textbook explanation, **so they would mark it down for being good**
- **Embedding similarity** to a reference. It can tell you both are about multiplying negatives. It can't tell you which one a child will understand

The quality that matters, *is this a good explanation for this person*, **is a property of meaning, and judging it requires reading.**

### So, have people read them

That works, and it is the gold standard. Do the arithmetic:

```
400 test questions × 2 versions, compared       400 comparisons
a teacher, ~1.5 minutes each                     10 hours
prompt changes per week                          ~6
                                                 ────────
                                                 60 hours a week
```

**A teacher and a half, employed full time to read a bot.** What happens in practice is that the comparison is done once, for the launch, and every change after that ships on vibes.

### The idea

Reading two explanations and saying which is clearer for a class 8 student is something **a capable language model can do.** So let one do it:

```
   question + answer A + answer B + what "better" means
                        │
                        ▼
                  ┌───────────┐
                  │   model   │
                  └─────┬─────┘
                        ▼
          "B. It gives a physical picture a student
           can follow. A names the distributive
           property without explaining it."
```

This is called **LLM-as-a-judge.** The same 400 comparisons now take **about five minutes and a few hundred rupees**, so they can run on every change.

The approach was studied carefully by Zheng and colleagues in 2023, who found that a strong model agreed with human preferences **around 80% of the time, about as often as two humans agreed with each other.** They also catalogued the ways it goes wrong, which is most of the rest of this lesson.

### Why can a model grade what it might not write?

A reasonable suspicion: if the model is good enough to judge the answer, why not just use it? Two replies.

**Checking is often easier than producing.** You can tell that a joke fell flat without being able to write a good one. And **the judge is allowed to be slow and expensive**, because it runs offline on 400 cases, while the product has to answer millions of students cheaply.

### Two ways to ask

There are two basic setups, and you'll use both:

| | **Pairwise** | **Pointwise** |
|---|---|---|
| Question | *Which of these two is better?* | *Does this one answer meet criterion X?* |
| Output | A, B or tie | Pass or fail |
| Good for | **Choosing between two versions** | **Monitoring one system over time** |
| Reliability | Higher. Comparing is easier than scoring | Good, if the criterion is narrow |
| Example | Old prompt against new | *Is the maths in this answer correct?* |

Notice what isn't in the table: *rate this from 1 to 10.* **Models asked for a score give 7s and 8s to nearly everything**, and a 7 today isn't the same as a 7 tomorrow. Prefer a comparison or a yes-or-no.

### Reading the diagram

Two boxes, side by side, not yet connected to anything: **system A, current prompt**, and **system B, new prompt.** Before the judge is added, **decide what it should be told.** Write one sentence defining *better* for this product. If your sentence would also suit a bot for tax lawyers, it isn't specific enough yet, which is the next step.

### What an interviewer will push on

*"How do you evaluate open-ended model outputs at scale?"* With an LLM judge: pairwise comparison when choosing between two versions, or binary checks on specific criteria when monitoring one. String and overlap metrics don't capture quality of explanation and human review doesn't scale to every change. I'd validate the judge against human labels before trusting it.

> **New words**
> - **LLM-as-a-judge:** using a language model to evaluate the outputs of a model or system.
> - **Pairwise evaluation:** asking which of two outputs is better.
> - **Pointwise evaluation:** grading a single output against a criterion.

### Check yourself

**1. You want to know whether this week's prompt is better than last week's. Pairwise or pointwise?**
Pairwise. It asks the question directly, on the same inputs.

**2. Why would ROUGE be a poor metric for the maths explanations?**
It rewards word overlap with a reference text. A clear explanation in different words scores badly, and a copied but unhelpful one scores well.

## 2
### Write the marking scheme

The judge is a model and it will do what you ask. **The quality of the whole evaluation is the quality of the asking.** This step goes from a prompt that produces noise to one you could defend.

### Attempt 1

```
Here are two answers to a student's question.
Which answer is better?
```

Run it on the minus-times-minus pair and it says **A**, explaining that A is *"more mathematically rigorous and references the underlying property."*

It isn't wrong, by its own lights. **Nobody told it who the reader is.** Asked what is *better* in general, it used its own idea of better, which leans academic. If you had run this across 400 questions, it would have steadily voted to make your product worse for children.

### Attempt 2: say who it is for

```
A class 8 student in India asked this question in a homework
app. Which answer would help THIS student understand?
```

Now it says **B.** One sentence of context reversed the verdict. **Most of the value in a judge prompt is here.**

### Attempt 3: break *better* into its parts

It works, and when it picks a winner you still don't know why. So do what a school board does when it wants fifty examiners to mark the same way: **write a marking scheme.** For this product, a good explanation has four properties:

```
1. CORRECT   no mathematical errors
2. LEVEL     uses only ideas a class 8 student has met
3. CONCRETE  includes a worked number, picture or example
4. ANSWERS   addresses what was asked: the "why", not only
             the "what"
```

And each becomes its own question. **Decomposing the judgement is the single most effective technique in this lesson**, for three reasons: each question is easier to answer, the answers are more consistent and **when the score drops, you know which property dropped.**

### One criterion per call

The callout at the end of the lesson says it: **ask for one criterion at a time.** A prompt that asks about all four at once produces answers that bleed into each other. A lovely analogy makes the judge go easy on an arithmetic error.

So the judge for *LEVEL* is a small, separate prompt:

```python
LEVEL = """A class 8 student asked a homework app:
<question>{question}</question>

The app replied:
<answer>{answer}</answer>

Does the reply use only ideas that a class 8 student in India
would already know?

Fail it if it relies on terms or results they haven't met,
such as "distributive property" left unexplained, proof by
induction or algebraic notation beyond one variable.

First list any such terms, or write NONE.
Then on the last line write exactly PASS or FAIL."""
```

Four things in there are worth copying:

- **The context**: who asked, where
- **A definition of failing, with examples.** Judges are much more consistent about the boundary when they have seen it
- **Evidence before the verdict.** Listing the terms first makes the verdict better, and makes it auditable
- **A fixed last line**, so code can parse it

### Put it together

```python
import asyncio

CRITERIA = {"correct": CORRECT, "level": LEVEL,
            "concrete": CONCRETE, "answers": ANSWERS}

async def grade(question, answer):
    async def one(name, template):
        out = await judge_model(
            template.format(question=question, answer=answer))
        return name, out.strip().endswith("PASS")

    return dict(await asyncio.gather(
        *(one(n, t) for n, t in CRITERIA.items())))
```

Four calls, in parallel. For our two answers:

```
             correct   level   concrete   answers
version A       ✓        ✗        ✓          ✗
version B       ✓        ✓        ✓          ✓
```

Compare that with *"B is better."* **It tells the team what is wrong with A**: it uses a term the student doesn't know, and it asserts the rule without explaining why.

### For pairwise, the same discipline

When comparing two versions directly, give the judge the rubric, both answers in clearly marked blocks and **permission to say tie.** Without a tie option, it will manufacture a preference between two equivalent answers.

```
<answer_1>...</answer_1>
<answer_2>...</answer_2>

For a class 8 student, which explanation is more likely to
leave them understanding why? Judge only that.
Ignore length and formatting.

Give your reason in two sentences, then end with
exactly one of: WINNER: 1, WINNER: 2, WINNER: TIE
```

### Which model judges?

The diagram's label says **other family.** A judge from the same model family as the system under test tends to favour that family's style, so **where you can, use a different provider's model**, and use a strong one. The judge runs on hundreds of cases and not millions of requests, so this is no place to economise.

### Correctness is special

One caution about the first criterion. **A judge can be fooled about maths it gets wrong itself.** Where there is a reference answer, give it to the judge. Where the answer can be computed, **don't use a judge at all: compute it.** *Is 17 × 24 = 408?* is a question for Python.

### Reading the diagram

The judge has arrived, labelled **other family · both orders**, with A and B flowing into it and a third input: **rubric, decomposed criteria.** *Decomposed* is this step. Write the four questions from memory. The other label, **both orders**, is the next one.

### What an interviewer will push on

*"How do you design the prompt for an LLM judge?"* Give it the audience and task, break quality into a few specific criteria and ask each as a separate binary question with a described failure boundary. Require evidence before the verdict and a parseable final line. Use a strong model, preferably from another family, and replace the judge with code wherever the property is computable.

> **New words**
> - **Rubric:** the explicit criteria and definitions a grader applies.
> - **Decomposition:** splitting an overall judgement into separate, narrower questions.

### Check yourself

**1. A judge asked "is this reply good?" passes a reply with a beautiful analogy and a wrong final answer. What structural change helps?**
Grade correctness as its own separate criterion, with a reference answer or a computed check, so style can't compensate for an error.

**2. Why ask the judge to list evidence before giving PASS or FAIL?**
It grounds the verdict in specific parts of the answer, improves accuracy and lets a person check why it decided as it did.

## 3
### The same question, twice

The judge is running. It reports that version B beats version A on **61% of questions**, and the team is about to celebrate. An engineer, on a hunch, does something simple. **They run it again, with the two answers swapped**: B first and A second.

```
A shown first    B wins 61%
B shown first    B wins 78%
```

**Same answers, same rubric, same model. Seventeen points of difference from the order of two paragraphs.**

This step is the known ways in which a model judge is unfair, how to see each one and what to do about it. They are predictable, which means they are fixable.

### Bias 1: position

Many judges have a preference for whichever answer they read first, or in some models whichever they read last. **When the two answers are close in quality, position can decide it.**

The fix is mechanical. **Ask twice, once in each order, and only count a win if it wins both times:**

```python
def compare(question, a, b):
    first  = judge(question, a, b)      # "1", "2" or "TIE"
    second = judge(question, b, a)

    if first == "1" and second == "2":
        return "A"
    if first == "2" and second == "1":
        return "B"
    return "TIE"                        # they disagreed
```

Read the last line. **If the verdict flips when the order flips, the judge didn't really have an opinion**, and *tie* is the honest result. It doubles the cost and it removes most of the effect. This is the callout on the step: **swap the order and run twice.**

### Bias 2: length

Give a judge these two answers to *what is 15% of 80?*:

```
(1)  15% of 80 is 12.

(2)  Great question! Percentages can feel tricky at first.
     Let's break this down together. 15% means 15 out of
     every 100. So to find 15% of 80, we can first find
     10%, which is 8, and then 5%, which is half of that...
     [140 words]
```

Sometimes 2 really is better. **But judges tend to prefer the longer answer even when the extra words add nothing**, apparently reading length as effort.

This one is insidious, because it creates a direction of drift. **If you optimise prompts against a judge that likes length, your product gets longer every week**, and every change shows as an improvement.

What helps:

- **Say so in the rubric**: *ignore length. A short complete answer is as good as a long one*
- **Track median length next to the win rate.** If a new version wins and is also twice as long, be suspicious
- **Compare on length-matched pairs** occasionally, to see whether the win survives

### Bias 3: it likes itself

A judge tends to rate text written by itself, or by models of its own family, **more favourably.** The phrasing feels right to it, because it is its own phrasing. This has been measured and is called **self-preference.**

It matters most when the comparison is between providers. **Using a GPT model to decide whether to switch from a GPT model to a Claude model is asking one candidate to judge the contest.** Use a third family, or a panel of judges from different families.

### Bias 4: style over substance

```
(1)  plain paragraph, correct

(2)  ## Understanding Percentages
     **Step 1:** ...
     **Step 2:** ...
     ✅ So the answer is 14.
```

2 has headings, bold text and a green tick. **2 is also wrong**, since 15% of 80 is 12. Judges are swayed by formatting and by confident presentation, and can pass a well-dressed error.

The defence is from the previous step: **judge correctness separately**, with a reference answer, and tell style-sensitive criteria to ignore formatting.

### The four, on one card

| Bias | Symptom | Test for it | Fix |
|---|---|---|---|
| **Position** | Verdict changes with order | Swap and re-run | **Both orders. Disagreement = tie** |
| **Length** | Longer wins | Pad an answer with filler | Rubric says ignore length. Track length |
| **Self-preference** | Own family wins | Change the judge's family | **Judge from a different family** |
| **Style** | Pretty wins, even if wrong | Add markdown to a wrong answer | Separate correctness check |

### Test your judge like code

The third column suggests something useful. **Each bias can be turned into a unit test for the judge itself.** Build pairs where you know the right verdict and only the irrelevant property differs:

```python
def test_judge_is_not_fooled_by_length():
    q = "What is 15% of 80?"
    short = "15% of 80 is 12."
    padded = FILLER + short
    assert compare(q, short, padded) == "TIE"

def test_judge_is_not_fooled_by_formatting():
    q = "What is 15% of 80?"
    plain_right  = "15% of 80 is 12."
    pretty_wrong = "## Answer\n**The answer is 14** ✅"
    assert compare(q, plain_right, pretty_wrong) == "A"
```

A dozen of these, run whenever the judge prompt or the judge model changes, **catch a broken judge before it misleads you about the product.**

### Rerun the headline

With both orders, a length instruction and a judge from another family, the team's comparison now reads:

```
400 questions

B wins     52%
tie        31%
A wins     17%
```

**B is still better**, by a clear margin. And the claim is now one they could defend to someone sceptical, which *61%* from a single ordering was not.

### Reading the diagram

The same picture as before, and the judge's label now makes complete sense: **other family · both orders.** Each half of that label is the fix for one bias in this step. Name the two biases. Then name the two that the label doesn't address, and say where in the diagram you would handle those.

### What an interviewer will push on

*"What biases do LLM judges have and how do you mitigate them?"* Position bias, handled by running both orderings and treating disagreement as a tie. Verbosity bias, by instructing against it and tracking length. Self-preference, by judging with a different model family. And a pull towards confident formatting, by grading correctness separately with references. I keep a small test set of adversarial pairs for the judge itself.

> **New words**
> - **Position bias:** a systematic preference based on the order in which options are presented.
> - **Verbosity bias:** a systematic preference for longer outputs.
> - **Self-preference bias:** a tendency to favour outputs from the judge's own model or family.

### Check yourself

**1. A judge says A beats B when A is shown first, and B beats A when B is shown first. What do you record?**
A tie. The verdict tracked position and not quality.

**2. Over three months of prompt tuning against a judge, win rates rose steadily and average answer length went from 80 to 310 words. What might have happened?**
Verbosity bias. The team may have optimised for length because the judge rewards it. Check with length-matched comparisons and user outcomes.

## 4
### How do you know the judge is right?

The team takes the result to the head of academics, a former teacher named Lakshmi, who listens politely and asks:

> *"So a computer says the other computer is better. How do you know the first computer is right?"*

**It is exactly the right question, and "it's a very good model" is not an answer to it.** This step is the answer. It takes a day, and without it every number in this lesson is an opinion.

### Treat the judge like a new examiner

Schools solved this long ago. When a board takes on a new examiner, **it gives them scripts that senior examiners have already marked, and checks whether their marks match.** If they do, they can mark. If they don't, the scheme is clarified or the examiner isn't used.

Do exactly that.

### Step 1: get human labels

Sample **150 pairs** of answers, A and B, to real student questions. Have Lakshmi and one other teacher mark each pair: *A, B or tie*, **without seeing what the judge said.**

About four hours of their time. It is the most valuable four hours in the project.

### Step 2: first check that the humans agree

Before comparing the judge to the teachers, **compare the teachers to each other.** They agree on 123 of the 150, which is **82%.**

That number is your ceiling. **A judge can't meaningfully be more right than the definition of right is consistent.** And if two teachers had agreed only 55% of the time, the finding would be that *"better explanation"* isn't defined well enough yet, and you would fix the rubric before looking at any model.

### Step 3: compare the judge

Run the judge on the same 150 pairs and cross-tabulate:

```
                        JUDGE SAYS
                   A      tie     B
              ┌──────┬──────┬──────┐
TEACHERS   A  │  31  │   6  │   3  │   40
SAY      tie  │   5  │  28  │   7  │   40
           B  │   2  │   6  │  62  │   70
              └──────┴──────┴──────┘
                                      150

agreement = (31 + 28 + 62) / 150 = 81%
```

**81%, against 82% between two teachers.** For choosing between prompt versions, this judge is about as good as asking another teacher.

Look at the corners too. **Cases where the judge says the opposite of the teachers, A for B or B for A, are only 5 of 150.** Most disagreement is about ties, which is the harmless kind.

### A more careful number

Raw agreement can flatter. If 90% of pairs were won by B, **a judge that always said B would score 90% and know nothing.** The standard correction is **Cohen's kappa**, which measures agreement beyond what chance would produce.

```python
from sklearn.metrics import cohen_kappa_score

cohen_kappa_score(teacher_labels, judge_labels)
# 0.70
```

A rough reading: **below 0.4 is poor, 0.4 to 0.6 is moderate, 0.6 to 0.8 is substantial and above 0.8 is very strong.** 0.70 is good.

### Step 4: read the disagreements

The numbers say whether to trust it. **The disagreements say how to improve it**, and there are only about thirty. Lakshmi reads them in twenty minutes and finds a pattern:

```
Q:  what is a prime number

judge preferred   "...using a cricket analogy: a prime team
                   can't be split into equal groups..."
teachers marked   "A number with exactly two factors, 1 and
                   itself. 7 is prime. 6 isn't, because 2 × 3."
```

> *"It loves an analogy. For a definition question, the children need the definition. Analogies are for the why questions."*

That is one new line in the rubric: **for "what is" questions, a precise definition with an example beats an analogy.** Re-run on the 150, and agreement goes from 81% to 87%.

**This is the loop: label, measure, read the disagreements, fix the rubric, measure again.** Two or three rounds is typical.

### One trap in that loop

If you keep tuning the rubric until it agrees with these 150 pairs, **you have fitted it to these 150 pairs.** So split them at the start: tune against 100, and **report the agreement on the 50 you never looked at while editing.** It is the ordinary train and test discipline.

### Different criteria, different trust

With the decomposed rubric, do this per criterion, because the answers differ a lot:

| Criterion | Agreement with teachers | So |
|---|---:|---|
| Contains a worked example | 97% | Trust it fully |
| Uses class 8 vocabulary | 89% | Trust it |
| Answers the *why* | 84% | Trust it for trends |
| **Mathematically correct** | **71%** | **Don't.** Check against answer keys instead |

The last row is the most important output of the whole exercise. **You have found the thing the judge is not allowed to decide.** Nothing but calibration would have told you.

### Now answer Lakshmi

> *"We had you and Arvind mark 150 answers. You agreed with each other 82% of the time, and the judge agrees with you 81% to 87%. On whether the maths is correct it isn't good enough, so we check that against the answer key. And we'll have you re-mark fifty every term."*

That is an answer.

### Reading the diagram

Two new boxes: **human labels, 150 pairs**, feeding **result** through an edge labelled **calibrate.** Note which way that arrow runs: **the humans check the judge.** Then say what you would conclude, and do, if the same diagram were drawn for a judge whose kappa came out at 0.31.

### What an interviewer will push on

*"How do you know you can trust an LLM judge?"* I measure it against human labels on a sample from the real task: first inter-annotator agreement to know the ceiling, then judge-human agreement and Cohen's kappa per criterion, on a held-out portion. I read disagreements to refine the rubric and don't use the judge for criteria where agreement stays low.

> **New words**
> - **Calibration (of a judge):** checking and adjusting a judge against human judgements.
> - **Inter-annotator agreement:** how often independent human raters give the same label.
> - **Cohen's kappa:** a measure of agreement between two raters, corrected for agreement expected by chance.

### Check yourself

**1. A judge agrees with human labels 92% of the time, and 91% of the labels are "pass". Are you impressed?**
No. Always answering "pass" would score 91%. Look at kappa, and at how many of the failures the judge catches.

**2. Two human raters agree with each other 58% of the time on your task. What do you do before building a judge?**
Clarify the criteria. If people can't agree on what is good, there is no stable target for a judge to match.

## 5
### Goodhart comes to class

It is April. The judge has been running for five months, it is trusted and the dashboard is beautiful: **the win rate of each month's prompt over the last has gone up every single month.**

Separately, a different dashboard shows that **the share of students who ask a follow-up question saying "i still dont get it" has risen from 11% to 19%.**

Both numbers are correct. This last step is about how that happens, and it is the most important idea in the lesson.

### What happened

For five months, the team has done a reasonable thing every week: **change the prompt, keep the change if the judge prefers it.** Read a current answer to *why is minus times minus plus?*:

> Imagine you're a cricket commentator! 🏏 Picture a scoreboard that runs backwards, and now imagine the *replay* of that scoreboard is *also* running backwards. Let's explore this together with a fun example...
>
> *(and 260 more words)*

Every week, the answers got slightly more like what the judge scores well: more analogies, more enthusiasm, more structure. **Each step was an improvement by the measure. The sum of them is worse for a tired thirteen-year-old.**

This has a name, **Goodhart's law**, usually stated as: *when a measure becomes a target, it ceases to be a good measure.* A judge is a **proxy** for what you care about. **Optimise hard against any proxy and you find the gap between it and the real thing.**

### You have seen this before

It isn't specific to AI, which makes it easy to remember:

| Proxy | Optimised, it produces |
|---|---|
| Lines of code | Verbose code |
| Tickets closed | Tickets closed without fixing anything |
| Test coverage | Tests with no assertions |
| Watch time | Clickbait |
| **LLM judge win rate** | **Answers written for the judge** |

### Keep a measure you don't optimise

The defence is to hold something back. **Decide which number you tune against, and keep a different one, closer to the real outcome, that you only watch.**

For this product:

```
tune against       judge win rate on 400 questions
                   fast, cheap, every pull request

watch, weekly      "i still dont get it" rate
                   share who solve the next problem correctly
                   thumbs down

check, per term    Lakshmi marks 100 fresh answers
```

And the rule: **when the first line goes up and the second group goes down, believe the second.** Ship the bigger changes as an A/B test, on the outcome. *Did the student get the next question right?* is very hard to flatter.

### Re-calibrate when anything moves

The calibration from the previous step was a measurement of **one judge model, with one rubric, on one population of answers.** It expires when any of those changes.

| Change | Why it matters | Do |
|---|---|---|
| **The judge model is upgraded** | A different grader, with different habits | Re-run the 150. Compare before switching |
| **The rubric is edited** | Even one line can shift verdicts | Re-run the 150 and the bias tests |
| **The product changes**: class 11 added | The old labels don't cover it | Label a new sample |
| **A term has passed** | The system's answers have drifted from what was labelled | Fresh sample of 100 |

And **pin the judge**: an exact model version, with the rubric in git. Otherwise a provider's silent update appears on your dashboard as your product getting better.

### Record enough to compare

Every evaluation run should say what produced it, or the history is uninterpretable:

```json
{
  "run": "2026-12-17T10:42",
  "system": {"prompt": "v31", "model": "pinned-model-id"},
  "judge":  {"model": "pinned-judge-id", "rubric": "r6"},
  "cases":  "golden-2026-11, n=400",
  "results": {
    "win": 0.52, "tie": 0.31, "loss": 0.17,
    "median_words": {"baseline": 74, "candidate": 79}
  }
}
```

Note `median_words`. **A cheap guard against the most common way of gaming a judge.**

### Where a judge doesn't belong

It helps to finish with the boundaries:

- **Anything checkable in code.** Valid JSON, a correct sum, a leaked phone number
- **Safety-critical decisions on their own.** A judge can triage. It shouldn't be the only thing between a child and a harmful answer
- **Criteria on which it failed calibration**
- **As the sole evidence for a large decision**, such as switching providers. Use it to narrow the options, then run an online test

### The whole answer, in one minute

> "For open-ended outputs I use an LLM judge: pairwise for comparing versions, or narrow pass/fail criteria for monitoring. I decompose the rubric, ask one criterion per call with evidence before the verdict, run both orderings and use a different model family. Before trusting it I measure agreement with human labels and drop criteria where it's weak. And it's a proxy, so I keep outcome metrics and human review that we don't optimise against, pin the judge version and re-calibrate when it or the rubric changes."

### Reading the diagram

The complete picture: two systems, the **rubric**, the **judge**, **human labels** and the **result.** Annotate it with the five steps of the lesson: where does **decomposition** live, where **swapping**, where **calibration**? Then add the one box this step argues for that isn't drawn: **an outcome you measure and don't optimise.** What would it be for a product you work on?

### What an interviewer will push on

*"Your LLM-judge scores keep improving and user satisfaction is falling. What's going on?"* Probably Goodhart: we've optimised outputs for the judge's preferences, such as length or a certain style, and they've diverged from what users need. I'd read recent outputs, check the judge against fresh human labels, look at length and other known biases and move decisions to a held-out outcome metric tested with A/B experiments.

> **New words**
> - **Goodhart's law:** when a measure becomes a target, it stops being a good measure.
> - **Proxy metric:** a measurable stand-in for the outcome you actually care about.

### Check yourself

**1. Your provider updates the judge model and overnight your product's pass rate rises 6 points. What do you conclude?**
Nothing about the product. The grader changed. Re-run calibration with the new judge and re-baseline both versions with it, and pin the version in future.

**2. Name an outcome metric for a customer support assistant that you could hold out from judge-based tuning.**
For example, the share of conversations where the customer doesn't contact support again about the same issue within seven days.

**3. A criterion has 68% agreement with human labels after three rounds of rubric work. Keep it in the CI gate?**
No. It isn't reliable enough to block changes. Keep it as information at most, and use human review or a deterministic check for that property.
