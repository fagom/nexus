---
title: Form 12-B, issue of March
level: advanced
minutes: 10
summary: "At the bottom of every bank form there's a small number: \"12-B, issue 03/2026\". So everybody knows which version somebody signed. Prompts change more often than code. How to version, roll out and take them back without waking anybody at night."
outcomes:
  - Decide where prompts should live
  - Work with versions and labels
  - Roll out a change step by step and take it back
  - Avoid the typical traps with prompts outside the code
key_points:
  - A prompt is part of the program. A change to it is a release.
  - Record with every answer which version it came from.
  - Labels decouple releasing from deploying.
  - No label "production" without having gone through the evals.
  - The app has to run even if the prompt server is down.
references:
  - {kind: docs, title: "Prompt management", url: "https://langfuse.com/docs/prompt-management/overview", source: Langfuse, minutes: 8, why: "What it's about, and when you need it."}
  - {kind: docs, title: "Version control and labels", url: "https://langfuse.com/docs/prompt-management/features/prompt-version-control", source: Langfuse, minutes: 8, why: "Versions, labels, taking back, with code."}
  - {kind: article, title: "Effective context engineering for AI agents", url: "https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents", source: Anthropic, minutes: 15, why: "What belongs in a prompt. Versioning a bad prompt doesn't make it good."}
interview:
  - q: Prompts in Git or in a prompt tool?
    level: intermediate
    a: "I start in Git, as files next to the code. That gives review, history and tests, and code and prompt always fit together. I take a tool when people without access to the code should change prompts, or when I have to change or take something back without a deployment. Then I need a fallback in the app, evals before the production label, and a clear rule on who may set it."
  - q: A prompt change made things worse. What must be in place?
    level: intermediate
    a: "I have to notice it, so each trace carries the prompt version, and I see the scores per version. I have to be able to take it back within a minute, by setting the label back to the old version. And I need to know what changed, so a history with reasons. Afterwards the case that slipped through goes into the eval dataset."
---
Look at the bottom of a bank form. In tiny type: **"Form 12-B, issue 03/2026"**. If there's a dispute, everybody knows exactly which text was signed. And when there's a new issue, the old ones aren't thrown away.

A prompt is such a form. Only it's changed more often, and one word can change the behaviour of the whole application.

## Where does it live?

:::compare
title: Three stages
tabs:
  - label: In the middle of the code
    text: |
      `f"You are a helpful {role}…"` in line 340. For the first attempt, fine. Later nobody finds it, and a typing correction needs a developer.
  - label: A file in Git
    text: |
      `prompts/support.md`, loaded at the start. **For most teams the right thing.** With review, history, tests, and it always fits the code.
  - label: A prompt server
    text: |
      Langfuse, for example. Versions and labels, changeable without a deployment, also by the support team. In return, a further system, and a further way to break something.
:::

Move on to the third stage when there's a reason: other people are to change prompts, or you have to be able to react faster than a deployment takes.

## Versions and labels

```python
from langfuse import get_client
langfuse = get_client()

langfuse.create_prompt(name="support", prompt="You help customers of {{shop}}. …", labels=["staging"])

prompt = langfuse.get_prompt("support")                    # the one with the label "production"
text = prompt.compile(shop="Asha's Books")
```

Every saving creates a **new version**: 1, 2, 3 … It never changes again. A **label** is a movable flag:

:::slides
title: Release and take back
frames:
  - title: "Everyday life"
    text: "Version 11 has the flag. The app always asks for \"production\"."
    viz:
      - {type: table, rows: [v10, v11, v12], cols: [label, "evals"], cells: [["", "49/60"], [production, "51/60"], ["", ""]], tones: {"1,0": found}}
  - title: "A new version in the test"
    text: "v12 gets \"staging\". The evals run: 54 out of 60."
    viz:
      - {type: table, rows: [v10, v11, v12], cols: [label, "evals"], cells: [["", "49/60"], [production, "51/60"], [staging, "54/60"]], tones: {"1,0": found, "2,0": amber, "2,1": found}}
  - title: "Release"
    text: "Move the flag. No deployment."
    viz:
      - {type: table, rows: [v10, v11, v12], cols: [label, "evals"], cells: [["", "49/60"], ["", "51/60"], [production, "54/60"]], tones: {"2,0": found}}
  - title: "Take back"
    text: "Complaints? Flag back to v11. Done within a minute, and v12 is still there for looking into."
    viz:
      - {type: table, rows: [v10, v11, v12], cols: [label, "evals"], cells: [["", "49/60"], [production, "51/60"], ["", "54/60"]], tones: {"1,0": found, "2,0": bad}}
:::

:::quiz
questions:
  - q: "A customer complains about an answer of last Tuesday. In the trace there's no prompt version. What can you say?"
    options: ["Everything", "It was the current one", "Very little: since then it's been changed four times, and you can't reproduce it", "It isn't important"]
    answer: 3
    why: "Write into every trace: prompt name and version, model, code version. Langfuse does it by itself if you link prompt and trace."
  - q: "Somebody renames the variable `{{shop}}` to `{{store}}` in the prompt tool. The code still sends `shop`. What happens?"
    options: ["The customers may get \"You help customers of {{store}}\". Nobody noticed, since it wasn't a code change", "An error on saving", "It's translated", "Nothing"]
    answer: 1
    why: "A prompt outside the code needs a check: does it contain exactly the variables that the code supplies? As a test before the label's set, and when loading."
:::

## Check when loading

```python
import re

def fill(template: str, **values: str) -> str:
    needed = set(re.findall(r"\{\{(\w+)\}\}", template))
    if needed != set(values):
        raise ValueError(f"prompt needs {sorted(needed)}, got {sorted(values)}")
    return re.sub(r"\{\{(\w+)\}\}", lambda m: values[m[1]], template)

fill("You help customers of {{shop}}.", shop="Asha's Books")   # "You help customers of Asha's Books."
```

Better a loud error in the test than a quiet one with the customer.

:::note
kind: warning
title: The prompt server must not be a single point of failure
text: "The Langfuse SDK keeps prompts in a local cache and carries on with it if the server's down. A freshly started process has nothing in its cache yet. So put a version into the code as a fallback (`fallback=…`). And test it: start once without a network."
:::

:::sort
prompt: Does it need the evals before release?
buckets: [Always evals, A look is enough]
items:
  - {text: "\"Answer more briefly\"", into: Always evals, why: "Harmless-looking, but it may leave out the source or the greeting."}
  - {text: "A new phone number in the text", into: A look is enough, why: "And one of the code checks on the format."}
  - {text: "A new model with the same prompt", into: Always evals, why: "The same text works differently."}
  - {text: "A new example in the prompt", into: Always evals, why: "Models imitate examples closely, also the parts you didn't mean."}
:::

:::order
prompt: "A prompt change from the idea to everybody"
items:
  - "A failed case as the reason"
  - "Change it, with one sentence on why"
  - "Evals, compared with the current version"
  - "A second person looks at it"
  - "10% of the traffic"
  - "Compare the scores per version, then all"
why: "Exactly the same as with code. People who'd never deploy without a test like to change a prompt \"just quickly\" on a Friday evening."
:::

## Prompts grow

After a year the prompt has 200 lines. Every one was once a repair: "Never say …", "Watch out that …". Some contradict each other, half of them were for a model that hasn't been in use for a long time.

Tidy up regularly: remove one rule, run the evals. No difference? Leave it out. Newer models often need **fewer** instructions, and short prompts are cheaper and easier to understand.

:::video
youtube_id: KGyj_NJgKDY
title: "Langfuse Intro - Prompt Management Deep Dive"
channel: Langfuse
minutes: 6
why: "Versions, labels and the link to traces, live in the interface."
:::

:::think
prompt: |
  The support team wants to change prompts itself: "We know the customers, and always have to wait two weeks for the developers." The developers: "Then something breaks, and we get the call at night." Both are right. How do you solve it?
answer: |
  Separate **writing** from **releasing**, and put a machine in between.

  - The support team writes new versions, as many as it likes, and tries them out in the interface with real, earlier questions. For this, they need nobody.
  - They set the label `staging`. That **automatically** starts the evals: 60 cases, code checks, judge. After five minutes: "54 of 60, before 51. Two cases got worse: here."
  - `production` can only be set if the evals have been passed and a second person agrees. That can be somebody from support. It doesn't have to be a developer!
  - Some parts aren't in the editable prompt at all: limits on refunds, permissions, the output format. They're in the **code**. So the worst thing that can happen through a prompt is a badly worded answer, not a wrong payment.
  - Taking back: one click, and everyone in support may do it, at night as well.

  From two weeks it becomes one hour, and the developers sleep.

  What you've built has a familiar name: it's a CI pipeline. Only with prose instead of code. And the support team is now working on the eval dataset as well, since they know best what a good answer is.
:::
