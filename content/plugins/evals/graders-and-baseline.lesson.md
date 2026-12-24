---
title: Graders, scores and the baseline
level: advanced
minutes: 13
summary: Pick checks that you can trust, read the difference that your plugin makes, and avoid fooling yourself.
outcomes:
  - Choose the right grader for a check
  - Read the scores with and without the plugin
  - Tell a bad plugin from a bad grader
key_points:
  - Use an exact check wherever one is possible. Keep the judge for what needs judgement.
  - The difference to the baseline is what your plugin adds.
  - A high score with no difference means that Claude didn't need you.
  - When a score surprises you, read the runs before you change anything.
references:
  - {kind: docs, title: "Plugin evals: graders and the baseline", url: "https://code.claude.com/docs/en/plugin-evals", source: Claude Code docs, minutes: 15, why: "All six grader types with their options, and the rules for comparing the two sides."}
  - {kind: article, title: Demystifying evals for AI agents, url: "https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents", source: Anthropic Engineering, minutes: 25, why: "Strong on the mistakes people make with model graders."}
  - {kind: article, title: Your AI product needs evals, url: "https://hamel.dev/blog/posts/evals/", source: Hamel Husain, minutes: 20, why: "A widely read piece from practice. Its main advice is to look at your data."}
interview:
  - q: Your plugin scores 0.95 and the baseline scores 0.93. What do you conclude?
    level: advanced
    a: On these cases the plugin adds almost nothing, and with three runs the difference is within the noise. Either the model can do the task by itself now, or my cases are too easy to show what the plugin is for. I'd add cases from situations where people needed it. If the difference stays near zero, I'd consider retiring the plugin, because everyone pays for it in context.
  - q: When do you use a model as the judge, and how do you keep it honest?
    level: advanced
    a: Only for things that a rule can't check, such as whether a customer would understand a sentence. I write the criteria as concrete conditions for pass and fail, one topic for each grader, and give it short texts. Then I grade twenty results by hand and compare. If we disagree often, I fix the rubric before I use the scores for any decision.
---
You've run the suite and there's a table on your screen:

```text
CASE                   WITH   W/OUT  Δ       COST
notes-basic            0.92   0.40   +0.52   $0.38
notes-empty            1.00   1.00   +0.00   $0.21
not-a-commit-message   0.67   1.00   -0.33   $0.19
```

Three lines and three different stories. Let's learn to read them.

## What a score is made of

Every **grader** answers one question with pass or fail. A run's score is the share of its graders that passed. A case's score is the average over its runs.

By default a case counts as passed only with a full 1.0. You can choose a lower bar with `--threshold`, and you can give an important grader more weight.

There are six kinds of grader. Four of them are exact and free. Two ask a model and cost a little.

:::compare
title: Which grader?
tabs:
  - label: Text and files
    text: |
      **`regex`** looks for a pattern in the answer or in a file. It can also demand that something is *absent*.

      **`file_exists`** checks that a file was created.

      *"The notes don't contain the word 'Node'."* Exact, free, the same every time.
  - label: Actions
    text: |
      **`tool_used`** checks that a tool was called, how often, and with what input.

      **`tool_order`** checks that one call came before another.

      *"The script ran before the notes were written."* You're grading the way there, and not the result.
  - label: Judgement
    text: |
      **`llm`** gives a model your criteria. It votes three times, and two votes decide.

      **`baseline`** compares the run with an example you saved.

      *"Would a customer understand each line?"* No pattern can check that.
:::

**Exact checks first.** They never have a bad day. Ask a model only for things that need judgement, and then make the question narrow.

:::sort
prompt: Exact check or judge?
buckets: [Exact check, Judge]
items:
  - {text: "The file CHANGELOG.md was created", into: Exact check, why: "It exists or it doesn't."}
  - {text: "The tone suits a customer newsletter", into: Judge, why: "It needs a reader."}
  - {text: "No ticket numbers in the text", into: Exact check, why: "A pattern for `#` and digits finds each one."}
  - {text: "The most important change comes first", into: Judge, why: "“Important” needs understanding."}
  - {text: "Claude asked the reviewer agent before it finished", into: Exact check, why: "It's in the list of tool calls."}
:::

## A judge needs a clear law

Give a model the instruction "is this good?" and you'll get an opinion that changes from day to day. Write **conditions** instead:

:::compare
title: The same check, twice
tabs:
  - label: Vague
    text: |
      *PASS if the release notes are well written and professional.*

      What's "professional"? The judge will decide a little differently each time, and so will you.
  - label: Clear
    text: |
      *PASS if every line says what the user can do now, or what no longer goes wrong.*

      *FAIL if any line describes the work rather than its effect, such as "refactored the export module".*

      It gives an example of failure. Two people would come to the same verdict, and so will a model.
:::

A few more habits make judges steadier. Keep to **one topic for each grader**, since three topics in one give you a fail without a reason. Show the judge **short texts**, and check long files with a pattern. And **test the judge**: grade twenty results yourself, and see whether it agrees with you.

:::quiz
questions:
  - q: "Your judge fails an answer that you find excellent. It says: “not formatted as a bulleted list”. What's the likeliest problem?"
    options: ["The plugin", "The model under test", "The threshold", "The rubric leaves room for things you don't care about"]
    answer: 4
    why: "Either say that the format doesn't matter, or check the format separately. Then try a stronger judge, if it keeps happening."
  - q: "You put “clear, complete, friendly and under 200 words” in one judge. What do you lose?"
    options: ["Speed", "Knowing which of the four failed", "The baseline", "Nothing"]
    answer: 2
    why: "Split them. The length can be an exact check, and the others get a grader each if they matter."
:::

## The baseline keeps you honest

Now to the second column. `W/OUT` is the same request **without your plugin**. Plain Claude is strong, and it gets stronger. So the question is never "is the result good?" but "is it better **because of us**?" The answer is `Δ`, the difference.

:::bars
title: The three stories from the table
unit: score
caption: "The scores from the example table above, with the plugin and without it."
items:
  - {label: "Basic, with plugin", value: 0.92, note: "The plugin makes the difference here"}
  - {label: "Basic, without", value: 0.40}
  - {label: "Empty list, with", value: 1.0, note: "Claude does this well by itself"}
  - {label: "Empty list, without", value: 1.0}
  - {label: "Near miss, with", value: 0.67, note: "The plugin gets in the way"}
  - {label: "Near miss, without", value: 1.0}
:::

- **`notes-basic`, +0.52.** This is why the plugin exists.
- **`notes-empty`, 0.** Claude handles it alone. The case is still useful as an alarm.
- **`not-a-commit-message`, −0.33.** In one of three runs the skill opened for a commit message. The description is too greedy. Without the baseline you'd have seen "0.67" and searched for the fault in Claude.

One detail helps you to read this. A check such as "was my skill used?" can't pass when the plugin isn't there. Counting it would make the baseline look worse than it is and your plugin better. So Claude Code shows such graders, but leaves them out of both scores.

:::note
kind: warning
title: Three runs is a small number
text: "With three runs of one grader, a score can only be 0, 0.33, 0.67 or 1. The step from 0.67 to 1.00 is one lucky answer. Before you celebrate or panic, run that case ten times with `--case not-a-commit-message --runs 10`."
:::

## When a number surprises you

Don't change the plugin yet. Open the report and **read the runs**. It shows each grader's verdict with its reason, and what the judge was looking at. The surprise usually has one of these causes:

| What you see | Where to look |
|---|---|
| Good answers marked as failed | The rubric or the judge |
| The skill never ran, `Δ` near zero | The description |
| The skill ran, and the result is bad | The body of the skill |
| Everything is 0 | The setup: a missing file, a tool that wasn't allowed, a check on the wrong target |
| `Δ` is negative | The plugin is in the way, or the judge is confused. Read two runs and you'll know. |

:::order
prompt: "`notes-basic` fell from 0.92 to 0.58 after your change. What do you do, in which order?"
items:
  - Read the failed runs and their reasons
  - Decide whether the answer or the grader is wrong
  - Repeat the case with more runs, to be sure that the drop is real
  - Change one thing in the skill
  - Run the entire suite again
why: "Reading comes first, because it's cheap and often ends the search. Changing a skill to please a faulty grader makes both worse."
:::

:::read
title: Your AI product needs evals
url: https://hamel.dev/blog/posts/evals/
source: Hamel Husain
minutes: 20
why: "Written about products and not plugins, and everything in it applies here. Remember one thing from it: look at real outputs, regularly, with your own eyes."
:::

:::think
prompt: |
  After a new Claude model comes out, your plugin's score stays at 0.95, and the baseline rises from 0.40 to 0.90. Your plugin didn't change. What does that mean for you?
answer: |
  The model has learned most of what your plugin was teaching. It's no longer worth 0.55 points, only 0.05, but it still costs every user the same context. So look at which cases still show a difference. Often they're the ones with knowledge that's yours alone: your word for a workspace, your flags file, your customers. Keep those lines and delete the general advice around them. The plugin gets smaller and keeps its value. This is a normal life for a skill, and the baseline is what lets you notice.
:::
