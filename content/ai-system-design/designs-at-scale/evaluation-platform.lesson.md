---
title: "Design: an evaluation platform for three hundred teams"
level: staff
minutes: 31
summary: "“The new version's better.” By how much, on what, and would it still be better if you ran it again? How you build a platform that gives honest answers to such questions, even when nobody wants to hear them."
outcomes:
  - Calculate how many examples and repetitions a claim needs
  - Test a model as judge against people before you believe it
  - Separate faults of the infrastructure from faults of the agent
  - Tie the results to releases without teams working around them
key_points:
  - A result without a margin of error is an opinion with a decimal point.
  - With agents, luck plays along. One run per task isn't enough.
  - The judge has to be tested too, and precisely on your cases.
  - Check the tasks before you check the models. Many wrong answers are wrong questions.
  - A number that becomes a target will be met. So keep some tasks secret, and look at real cases.
references:
  - {kind: article, title: Separating signal from noise in coding evaluations, url: "https://openai.com/index/separating-signal-from-noise-coding-evaluations", source: OpenAI, why: "How a much-used test turned out to be about 30 percent broken. The bad day of this lesson."}
  - {kind: article, title: Infrastructure noise in agentic coding evals, url: "https://www.anthropic.com/research/infrastructure-noise", source: Anthropic, why: "Six percentage points of difference, only because of the memory limit."}
  - {kind: paper, title: On Randomness in Agentic Evals, url: "https://arxiv.org/abs/2602.07150", source: "KTH, arXiv", why: "60,000 runs that show how much a result fluctuates by itself."}
  - {kind: article, title: Demystifying evals for AI agents, url: "https://www.anthropic.com/research/demystifying-evals-for-ai-agents", source: Anthropic, minutes: 57, why: "Practical guidance for building your own evals, from the first 20 tasks on."}
  - {kind: video, title: Building Closed-Loop Evals for a Multimodal Agent at Scale, url: "https://www.youtube.com/watch?v=31GUkCBD-Uc", source: AI Engineer, minutes: 22, why: "Uber reports on how evals and real operation are linked in a loop."}
interview:
  - q: Version B solves 72 percent of the tasks and version A 70. Do you release B?
    level: staff
    a: Not because of that. With 200 tasks, the margin is around six points either way, so the two could be the same. I compare per task instead of the two averages, because then the difficulty of the tasks drops out, and I run each several times. Then I look at the ones where B is worse. If it's lost ten important ones and gained fourteen unimportant ones, B is worse for me. And if it's still undecided, I look at cost and speed, or go to a careful online test.
  - q: How do you know that a model may be used as a judge?
    level: staff
    a: I have around 200 real cases labelled by two experts, independently. First I look at how often the two agree, as the judge can't be better than that. Then I compare the judge with them, separately for good and bad cases, since with 95 percent good ones a judge who always says yes looks excellent. I check for known biases by swapping the order and by offering longer versions of the same answer. And I repeat the comparison whenever the judge's model or prompt changes.
  - q: How do you prevent teams from optimising only for the test?
    level: staff
    a: Part of the tasks is hidden, and teams only see the total for those. New tasks come constantly from real operation, and old ones that everybody solves move to a regression set. I log how often a team has used the hidden set, because each look reveals a little. And I compare the ranking from the evals with what happens in online tests. If the two diverge over several months, the evals no longer measure what users notice.
---
Tuesday, 16:00. The team wants to release. On the slide it says: **"New prompt: 72 percent instead of 70."** Everyone nods.

Somebody in the last row asks: *"And if you run the old one again?"*

They try it out. This time, the old one reaches 73.

The most expensive decisions in an AI company hang on such numbers: which model we buy, what we release, which team was right. An **evaluation platform** has the task of making the numbers mean something. It isn't technically glamorous. But whoever has understood it stands out in an interview, since most only talk about building and hardly anyone about **knowing**.

Take ten minutes: what would you need for your answer to "Is B better than A?" to be something you'd bet money on?

## 1. What are we building?

Three hundred teams build AI functions: chats, search, agents, summaries. They all need the same things, and today everyone has their own scripts for it. We're building one platform:

- **Collect tasks**, with versions and a source
- **Run them** against any model, prompt or agent
- **Grade** with code, with models, with people
- **Compare** and give a clear answer: better, worse, or can't be decided
- **Attach it** to releases and to what's happening live

We don't write the tasks for the teams. They have to know themselves what good means. That's an important boundary: the platform delivers the scales, and not the opinion.

## 2. The calculation

**How precise is a test?** 200 tasks, 70 percent of them solved. By statistics, the margin of error is about **plus or minus 6 points**. The true value is therefore somewhere between 64 and 76. And we're arguing about two points.

To see a difference of 2 points reliably with two separate samples, you need some **8,400 tasks per version**. Few have that many.

:::bars
title: How many tasks a difference needs
unit: " tasks"
caption: "Per version, with a success rate of around 70 percent and independent samples. Rule of thumb: 16 × p × (1 − p) ÷ d²."
items:
  - {label: "20 points difference", value: 84}
  - {label: "10 points", value: 336}
  - {label: "5 points", value: 1344}
  - {label: "2 points", value: 8400}
:::

There's a way out: let both versions solve **the same** tasks, and compare one by one. That way you no longer have to fight the differences in difficulty, and often get by with a fraction.

**What does it cost?** 1,000 evaluations a day, 300 tasks each, three repetitions: 900,000 tasks a day. Let's assume 10 percent are agents with a real environment, at 50 cents each. That's 45,000 dollars. The other 90 percent are single answers at one cent, plus one cent for the judge: 16,000. Together **61,000 dollars a day**, and three quarters of it for a tenth of the tasks.

And agents need room: 90,000 runs of 5 minutes are more than 300 environments on average, and at noon, when everybody's testing, a few thousand.

:::note
kind: insight
title: So there are two scarce goods
text: |
  *Certainty*, because the samples are small. *Money*, because agents are expensive. Every design decision is an exchange between the two. A platform that shows both side by side ("For 400 dollars more, you'd know for certain") is worth more than one with fifty kinds of charts.
:::

## 3. The simple design

:::slides
title: From the question to the answer
nodes:
  d: dataset 0,0 Tasks | version 14
  k: doc 0,3.2 Candidate | prompt B
  r: queue 4.6,1.6 Runner
  e: server 8.4,0 Environments
  l: stream 11,3.2 Traces
  g: guardrail 14.8,1.6 Graders
  c: search 19,1.6 Comparison
frames:
  - title: Write down exactly what's being compared
    text: "Tasks, model, prompt, tools, environment, grader: everything has a version. Without that, nobody can repeat it next week."
    links: ["d ~> r", "k ~> r"]
    hot: [d, k]
  - title: Run it
    text: "Each task gets a fresh environment. Nothing may remain from the run before, otherwise the second one is easier."
    links: ["r ~> e"]
    hot: [e]
  - title: Save everything
    text: "Not only the result, but every step. If the grader's improved tomorrow, you can grade again without running anything again."
    links: ["e ~> l"]
    hot: [l]
  - title: Grade
    text: "First with code. Only what code can't do goes to a model, and only what's disputed goes to people."
    links: ["l ~> g"]
    hot: [g]
  - title: Answer
    text: "“B is better on 31 tasks and worse on 12. Probability that this is chance: under 1 percent.” With a link to each one of the 43."
    links: ["g ~> c"]
    hot: [c]
:::

The separation of **running** and **grading** is the most important decision. Running is expensive and slow. Grading is cheap, and gets changed all the time. Whoever couples them pays for every correction of a grader with a complete new run.

## 4. Deep dive 1: luck

Ask a model the same question twice, and you get two answers. With an agent that takes 50 steps, small differences at the beginning grow into completely different paths.

Researchers at KTH in Stockholm recorded 60,000 runs. The result: with the same model and the same tasks, the total fluctuated by **2.2 to 6 percentage points**, depending on which run you happened to pick. Even with a temperature of zero.

So always say what you mean:

:::slides
title: The same agent, the same task, five times
frames:
  - title: One run
    text: "Four tasks, each done once. Looks like 75 percent."
    viz:
      - {type: table, title: Runs, cols: [Task, "1", "2", "3", "4", "5"], cells: [["Refund", "✓", "", "", "", ""], ["Rebooking", "✓", "", "", "", ""], ["Complaint", "✗", "", "", "", ""], ["Invoice", "✓", "", "", "", ""]], tones: {"0,1": done, "1,1": done, "2,1": bad, "3,1": done}}
  - title: Five runs
    text: "Now the picture's quite different. Only one task is solved reliably. Another one succeeded by luck."
    viz:
      - {type: table, title: Runs, cols: [Task, "1", "2", "3", "4", "5"], cells: [["Refund", "✓", "✓", "✓", "✓", "✓"], ["Rebooking", "✓", "✗", "✗", "✗", "✗"], ["Complaint", "✗", "✓", "✓", "✓", "✗"], ["Invoice", "✓", "✓", "✗", "✓", "✓"]], tones: {"0,1": done, "0,2": done, "0,3": done, "0,4": done, "0,5": done, "1,1": done, "1,2": bad, "1,3": bad, "1,4": bad, "1,5": bad, "2,1": bad, "2,2": done, "2,3": done, "2,4": done, "2,5": bad, "3,1": done, "3,2": done, "3,3": bad, "3,4": done, "3,5": done}}
  - title: Three figures from it
    text: "On average 65 percent of the runs succeed. At least once: 100 percent of the tasks. Every time: 25 percent. Which one counts depends on the product."
    viz:
      - {type: table, title: What each measure says, cols: [Measure, Value, Suitable for], cells: [["Average", "65 %", "comparing versions"], ["At least once", "100 %", "code suggestions with tests"], ["Every time", "25 %", "customer service without supervision"]], tones: {"2,1": amber}}
:::

A second source of luck is the **environment**. Anthropic ran the same model several times on the same coding tasks, and only changed how much memory the containers were allowed to use. Between the strictest and the most generous setting there were **6 percentage points**. That's more than often lies between two top places in public rankings.

For the platform that means: each failed run needs a **reason**. *The agent couldn't do it*, or *the container was killed*. The second kind is repeated and reported separately. If it's over two percent, the result isn't shown as valid.

:::quiz
questions:
  - q: "An agent that independently triggers refunds solves each task in 90 percent of attempts. How often does it succeed five times in a row with the same task?"
    options: ["In about 59 percent of cases", "In 90 percent of cases", "Always", "In 45 percent of cases"]
    answer: 1
    why: "0.9 to the power of 5 is 0.59. For something that runs without supervision, that's the more honest figure."
  - q: "Seven percent of the runs ended because the test environment crashed. What do you do with the result?"
    options: ["Count them as errors of the agent", "Leave them out and say nothing", "Repeat them, show the share, and only accept the result if it's small", "Count them as successes"]
    answer: 3
    why: "Leaving them out silently distorts too, since it's often the difficult, long tasks that crash."
:::

## 5. Deep dive 2: who judges?

:::compare
title: Three kinds of grader
tabs:
  - label: Code
    text: |
      *Is the booking in the database? Do the tests pass? Is the number correct?*

      Cheap, instant, always the same answer. **Always try this first.** Much more can be checked with code than people think, if you check the state of the world instead of the text.
  - label: Model
    text: |
      *Is the answer friendly? Does the source support this sentence?*

      For everything where there are many right answers. Costs little, but has quirks: it likes long answers, likes the first one, and likes its own style.
  - label: Person
    text: |
      *Would a doctor say it like that?*

      The benchmark for everything else. Slow, expensive, and not always in agreement either. Use them for **calibrating** and not for bulk work.
:::

The danger with the model as judge is a quiet one. Assume that 95 of 100 answers are good. The judge is right in 85 percent of all cases, whether they're good or bad. Sounds decent. But then it wrongly marks 14 of the good ones as bad, and finds 4 of the 5 real errors. **Of 18 alarms, 14 are false.** The team looks at three of them, shrugs and never looks again.

So before a judge may be used, it takes a test:

:::order
prompt: How does a model become a judge that can be trusted?
items:
  - Two experts label 200 real cases, without seeing each other's answers
  - Measure how often the two agree
  - Where they disagree, sharpen the description of what's good
  - Have the judge label the same cases, and compare good and bad separately
  - Swap the order and lengths, and see whether the judgement stays the same
  - Approve it for this one question, with a version and an expiry date
why: "The third step brings the most. When experts disagree, usually the question was unclear, and no judge can rescue that."
:::

And another piece of advice from practice: ask the judge **several small questions with yes or no** instead of one mark from 1 to 10. *Does it mention the deadline? Does it promise anything that isn't in the rules?* Nobody knows what a 7 is. Everyone can check a missing deadline.

## 6. Deep dive 3: where do the tasks come from?

Ask in the interview: "And where do your test data come from?" and it often gets quiet. The best answer: **from what went wrong.**

:::slides
title: The loop that makes everything better
nodes:
  p: crowd 0,1.6 Operation
  s: search 4.6,1.6 Sample
  h: user 9.2,1.6 Person looks
  d: dataset 13.8,1.6 Tasks
  r: guardrail 9.2,4.6 Release gate
frames:
  - title: Real cases
    text: "Every day, a small sample of real operation, and additionally everything striking: aborted, asked again, complained about."
    links: ["p ~> s"]
    hot: [s]
  - title: Look at them
    text: "Somebody reads 50 cases and gives each a reason in their own words. After an hour, you know more than any dashboard."
    links: ["s ~> h"]
    hot: [h]
  - title: Turn them into tasks
    text: "The error becomes a task with a check. Names and data are removed or replaced beforehand."
    links: ["h ~> d"]
    hot: [d]
  - title: Never again
    text: "From now on, each new version has to pass it. That's how a collection grows that no competitor can buy."
    links: ["d ~> r", "r ~> p"]
    hot: [r]
:::

Divide them into two sets. In the **regression** set there's everything that has to work, and the target there is close to 100 percent. In the **ability** set there's what you'd like to be able to do, and 30 percent is fine there. If you mix the two, you no longer see when something old breaks because something new has succeeded.

## 7. The bad day

For a long time, SWE-bench Verified was **the** test for programming models. Then OpenAI noticed that it no longer said much: the tasks came from public projects, and models might have seen them in training. The company recommended a newer, more difficult one: SWE-bench Pro. On this one, the best models rose from 23 to 80 percent within eight months.

Then OpenAI looked at the new one just as closely. Every conspicuous task was examined by agents, and by five experienced developers. The result: about **30 percent of the tasks were broken.**

- Tests demanded details that weren't in the task at all. Correct solutions failed.
- The task left out requirements that were checked secretly.
- Tests were so lax that half-finished solutions passed.
- The description led in the wrong direction.

OpenAI withdrew its own recommendation.

:::think
prompt: |
  Transfer that to your platform. A team has 400 tasks of its own, and has been using them for a year to decide about releases. How do you find out, with reasonable effort, which ones are broken? And what do you do about the decisions from the last year?
answer: |
  **Finding them.** You don't have to look at all 400. Suspicious are: tasks that **no** model has ever solved, since then it's often the task. Tasks that **all** solve, even weak ones, as they don't separate anything. Tasks that weaker models solve more often than stronger ones. And tasks where the run succeeds in half of the cases, which often have a check that depends on chance. That leaves perhaps 60. For these, a person reads the task, the solution and the check side by side, with one question: *could an expert who only sees the task pass this check?* Agents are good at preparing that.

  A cheap precaution for the future: no task is accepted without a **reference solution that passes the check**, and a deliberately wrong one that fails.

  **The past.** Since all traces were saved, you can take out the broken tasks and calculate the old comparisons again without running anything. Most decisions will hold. Tell the teams openly about those that don't. That costs respect for a day, and brings trust for years. A platform that never admits an error is one that nobody believes when it matters.
:::

## 8. Attached to the release

If evals are only a report, they get ignored under time pressure. So they belong in the release, in stages:

- **On every change:** 50 quick tasks, two minutes, mostly checked by code. Blocks obvious damage.
- **Before the release:** the complete set, several repetitions, comparison with the version in operation.
- **After the release:** first to 1 percent of users, with the same graders on live samples.

And the most sensitive question: **may anybody override a red light?** Yes. If not, people build a way round it. But with their name, a reason, and an entry that's looked at again after two weeks. If one team does it every week, then either the team has a problem or the test has.

:::sort
prompt: Who decides in this case?
buckets: [Automatically, A person]
items:
  - {text: "A regression task that has always worked fails five times out of five", into: Automatically, why: "Clear and reproducible. Block, with a link to the case."}
  - {text: "Version B is 1 point better, with a margin of error of 4", into: A person, why: "The numbers don't say anything here. Now cost, speed and judgement count."}
  - {text: "B is better overall, but clearly worse for users who write in Arabic", into: A person, why: "The average hides a group. Whether that's acceptable is a question of values, and not of statistics."}
  - {text: "A security task fails", into: Automatically, why: "Such limits are set in advance, on a calm day."}
:::

## 9. The interviewer changes the task

:::cards
title: Think first, then turn over
items:
  - {front: "\"Halve the cost.\"", back: "Stages: first 50 tasks, and stop if the result's clear already. Don't repeat what didn't change, so save answers under a key made of model, prompt and task. Regression only for the affected area. And a smaller model as judge, if it agrees just as often with the people."}
  - {front: "\"Teams must not see each other's data.\"", back: "Rights per dataset, and environments and traces belong to a team. The hard part is the judge: it reads everything. So it runs with the rights of the team whose data it's reading, and saves nothing itself. For customer data there's a deletion deadline that also applies to tasks made from it."}
  - {front: "\"The evals say B. The online test says A.\"", back: "Believe the users first, but check the test: long enough, enough people, the same kind of users? Then look for the reason. Often B is better, but slower, and the evals don't measure waiting. Then waiting time belongs in there. Every contradiction is a present, since it shows what's missing in the tasks."}
  - {front: "\"The provider changes the model without saying anything.\"", back: "Run a small fixed set every night against each model in use, and draw a line over time. If it breaks, you know so before the customers do. Fix the versions, if the provider offers that, and note the reported version with each trace."}
  - {front: "\"We want to evaluate agents that work for three hours.\"", back: "Then five repetitions of 300 tasks aren't affordable any more. Fewer, carefully chosen tasks, and **intermediate goals**, so you see how far it gets. Start from saved states in the middle: \"You've got as far as here, carry on.\" That way you test the difficult part without paying for the way there each time."}
:::

## 10. What does each level sound like?

:::compare
title: "\"How do you know that your AI is good?\""
tabs:
  - label: Senior
    text: |
      "We've got a test set of 300 examples and a model as judge. Before every release, the score has to be at least as high as before."

      Better than most. But "at least as high" has no margin of error.
  - label: Staff
    text: |
      "Regression and ability separately, compared task by task, three runs, with a margin of error. The judge has been checked against two experts and agrees in 91 percent of cases, compared with 93 between the two of them. And each week we read 50 real cases, and the errors become tasks."

      Knows how reliable their own ruler is.
  - label: Principal
    text: |
      "I look at whether evals change decisions. In the last quarter there were 140 releases, 11 were stopped, and 9 of those rightly so. If nothing had ever been stopped, the platform would be decoration. And I compare our ranking with the online results. At the moment they agree in 8 out of 10 cases, and I'm most interested in the other two."

      Measures the measuring instrument by its effect.
:::

:::quiz
questions:
  - q: "Why compare two versions on the same tasks?"
    options: ["It's a rule", "To save storage", "Because the difficulty of the tasks drops out, and smaller differences become visible", "So that both see the solutions"]
    answer: 3
    why: "You're only counting the tasks on which the two differ. That's where the information is."
  - q: "No model has ever solved task 217. What's most likely?"
    options: ["The models are too small", "The task or its check is broken", "The task's especially valuable", "The network's too slow"]
    answer: 2
    why: "It may really be hard. But look at it first. A reference solution that passes the check settles the question."
  - q: "Why save complete traces instead of only the results?"
    options: ["For the auditors", "They look good in the interface", "It's cheaper", "You can grade again later, and understand why something failed"]
    answer: 4
    why: "Graders get improved all the time. With the traces, that costs pennies. Without them, a new run."
:::

## 11. Now you

45 minutes, aloud. Then tick off:

- Did I name a margin of error, before anybody asked?
- Did I separate running from grading?
- Who checks the judge?
- Where do new tasks come from, and how do broken ones get out?
- What happens if somebody wants to release in spite of red?
- How do I find out that the evals no longer match reality?

:::video
youtube_id: 31GUkCBD-Uc
title: "Building Closed-Loop Evals for a Multimodal Agent at Scale — Soumya Gupta & Jai Chopra, Uber"
channel: AI Engineer
minutes: 22
why: "The loop from deep dive 3, in a real company with a real product."
:::
