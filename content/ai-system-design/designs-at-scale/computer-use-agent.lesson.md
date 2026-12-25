---
title: "Design: an agent that operates a computer"
level: staff
minutes: 31
summary: It looks at the screen, moves the mouse and types. So it can do anything that has a user interface, and everything that can go wrong with one. How you make a clumsy guest into a reliable worker.
outcomes:
  - Calculate how small errors add up over forty steps
  - Choose between API, page structure and screenshot for each step
  - Check after each action whether it had an effect
  - Protect against web pages that give the agent orders
key_points:
  - Clicking is the last resort. An API is better in every respect, if there is one.
  - 99 percent per step is only two thirds after forty steps. So shorten the path and check on the way.
  - Look, act, look again. Never assume that a click worked.
  - Everything on the screen is from strangers. A page may inform, but not command.
  - The agent uses the user's session, so its mistakes are done in the user's name.
references:
  - {kind: paper, title: "OSWorld: Benchmarking Multimodal Agents for Open-Ended Tasks", url: "https://arxiv.org/abs/2404.07972", source: arXiv, why: "The best-known test for such agents, with the comparison to people."}
  - {kind: paper, title: "OSWorld-Human: Benchmarking the Efficiency of Computer-Use Agents", url: "https://arxiv.org/abs/2506.16042", source: arXiv, why: "Doesn't ask whether agents succeed, but how long it takes and why."}
  - {kind: article, title: "Agentic Browser Security: Indirect Prompt Injection in Perplexity Comet", url: "https://brave.com/blog/comet-prompt-injection/", source: Brave, why: "The attack from this lesson, step by step."}
  - {kind: article, title: Claude in Chrome is generally available, url: "https://claude.com/blog/claude-in-chrome-generally-available", source: Anthropic, why: "Which layers of defence a provider uses today, with measurements."}
  - {kind: article, title: Hardening Atlas against prompt injection, url: "https://openai.com/index/hardening-atlas-against-prompt-injection/", source: OpenAI, why: "Why OpenAI lets an automated attacker loose on its own browser, and calls the problem unsolved."}
  - {kind: video, title: "The Autonomous Computer: Infrastructure for Computer Use Agents", url: "https://www.youtube.com/watch?v=tyFPqtyOK5w", source: AI Engineer, minutes: 73, why: "A long workshop on what's needed around the model."}
interview:
  - q: When does an agent that operates a screen make sense, and when doesn't it?
    level: staff
    a: It makes sense where there's no API and won't be one, so old specialist software, authorities' portals, the websites of small suppliers. It doesn't where an API exists, since that's quicker, cheaper and tells you clearly whether it's worked. For many tasks I mix both, so the agent fetches the data through interfaces and only clicks the one step that isn't possible otherwise. If the same task occurs often and always runs in the same way, I'd have the agent write a script once, and only call it again if the script fails.
  - q: The agent has clicked “Order” and the page is hanging. What now?
    level: staff
    a: Under no circumstances click again. The state is unknown. The agent opens the order overview in a new view, and looks for whether an order with this content was created in the last few minutes. If yes, it carries on. If no, it may try again. If it can't tell, it stops and shows a person what it knows. For this I mark each step in the plan beforehand as repeatable or not, and note a way of checking it.
  - q: How do you protect such an agent from hidden instructions on web pages?
    level: staff
    a: In layers, since no single one is tight. The model is trained to treat the page's content as data. A classifier looks at what comes in. Before each action a second check asks whether it fits the original order, without reading the page. And the hard limit is outside the model, so a list of allowed domains per task, no access to saved passwords, and approval for sending, buying and deleting. I measure the share of successful attacks, and I expect it not to be zero.
---
The supplier's portal is from 2009. There's no API. Every morning, somebody logs in, clicks through seven pages, copies 40 numbers into a spreadsheet and logs out.

You've got a model that can see images. So: take a photo of the screen, ask the model "Where should I click?", click, take another photo. That's a **computer-use agent**. The basic idea fits in one sentence.

And then the portal shows a cookie banner. A row has slid down. The session has expired. A field accepts the date only with dots. For a person, these are trivialities. For the agent, each is a chance of getting lost.

What would **you** calculate first?

## 1. What are we building?

A service to which you hand a task in plain language, and it does it in a browser.

- **2 million tasks a day**, typically 40 steps
- Works in browsers in our data centre, or in the user's own browser
- The user can watch and take over at any time
- Purchases, messages and deletions only with approval

We leave out phones, games, and drawing programs. And we ask right away: **what's the benchmark?** Not a perfect machine, but a person who does this for the hundredth time. In the well-known OSWorld test, people solved around **72 percent** of the tasks. The best agents reached and passed this mark in 2026 according to their makers. Those are tidy test environments, though. Your portal from 2009 isn't in there.

## 2. The calculation

**Mistakes add up.** An agent that does the right thing in 99 percent of its steps sounds excellent. But a task has 40 steps, and a single wrong one can ruin everything:

:::bars
title: Tasks solved, with 40 steps in a row
unit: " %"
caption: "Per step to the power of 40. Assumes that no mistake is noticed."
items:
  - {label: "98 % per step", value: 45}
  - {label: "99 % per step", value: 67}
  - {label: "99.5 % per step", value: 82}
  - {label: "99.9 % per step", value: 96}
:::

There are three levers here, and only one of them is a better model: **fewer steps**, or **noticing mistakes and correcting them**. The following chapters are about the other two.

**Time.** Per step: image taken and prepared 0.3 seconds, model 3 seconds, click and wait for the page 1 second. 40 steps are nearly **three minutes**. An API needs one second. And that's the good case. A study found that even the best agents take 1.4 to 2.7 times as many steps as necessary.

**Machines.** 2 million tasks of 3 minutes are 4,200 browsers at the same time on average, and some 10,000 at peak. Each needs about 1 to 2 GB of memory. That's manageable, a few dozen servers. The model is the expensive part.

**Cost.** A screenshot is 1,000 to 2,000 tokens. After 40 steps, there are 40 images in the history. So keep only the last few images, and a sentence for each of the older ones: *"Step 12: logged in, overview visible."*

:::note
kind: tip
title: A better first question
text: |
  Ask in the interview: "Is there an API for part of the way?" It shows judgement straight away. The most elegant step in this design is the one that doesn't take place on a screen.
:::

## 3. Three ways to see

:::compare
title: What does the agent know about the page?
tabs:
  - label: Interface
    text: |
      **No page at all, but a call.** `GET /orders?since=yesterday`

      Exact, quick, cheap, and it says clearly whether it worked.

      Always first, if it exists. Many websites use one internally themselves.
  - label: Structure
    text: |
      **The skeleton of the page as text**: "Button *Export*, field *From date*, table with 40 rows."

      It's the same information that screen readers for blind people use. Little text, exact targets, no guessing of coordinates.

      Fails with badly built pages, drawn content and old programs.
  - label: Image
    text: |
      **A screenshot, like a person.**

      Always works, even with a program from 1998 over remote access.

      Expensive, slower, and "a bit to the left of it" does happen.
:::

A good agent uses **all three**, and chooses for each step. Reading the table from the structure, recognising the strange date picker with the image, and fetching the file directly at the end.

:::slides
title: One step, properly done
nodes:
  a: agent 0,1.6 Agent
  l: llm 4.6,0 Model
  g: guardrail 4.6,3.4 Gate
  b: client 9.4,1.6 Browser
  v: search 14,1.6 Check
frames:
  - title: Look
    text: "Fetch the structure of the page, and if that's not enough, an image as well. Wait until nothing's moving any more."
    links: ["b ~> a: page"]
    hot: [b]
  - title: Decide, and say what's expected
    text: "The model answers with two things: “Click on *Export*” **and** “Afterwards there should be a file or a dialogue”."
    links: ["a <-> l"]
    hot: [l]
  - title: May it?
    text: "The gate knows the order, but not the page. Harmless actions pass. Sending, buying and deleting stop here."
    links: ["a ~> g"]
    hot: [g]
  - title: Do it
    text: "One click, one entry. Not five at once, unless they belong together, like the fields of a form."
    links: ["g ~> b: click"]
    hot: [b]
  - title: Did it work?
    text: "Compare what you see with what was expected. Nothing's changed? Then the click missed, and it isn't step 13 now but 12 once again."
    links: ["b ~> v"]
    hot: [v]
:::

The last picture is the most important one. **Agents fail less often because they do something wrong, and more often because they don't notice it.** The model believes that it's logged in, and spends ten steps looking for a button that's only visible to people who are.

## 4. Deep dive 1: from 67 percent to 95

**Fewer steps.** Go straight to an address instead of clicking your way through the menu. Fill in a form in one go. Use the keyboard. 40 steps often become 15. And 0.99 to the power of 15 is 86 percent. The same model, a different path.

**Milestones.** Divide the task into parts whose end you can check in **code** and not by feeling:

:::order
prompt: "Which milestones does the task “Fetch yesterday's orders from the portal” have, in the right order?"
items:
  - Logged in, since the customer name is at the top right
  - On the orders page, because the address contains “/orders”
  - Filter is set, since all visible dates are from yesterday
  - File is there, and has more than zero rows
  - Total in the file matches the total on the page
why: "After each milestone, you can save. If something goes wrong at the fourth, you go back to the third, and not to the beginning."
:::

**Knowing when you're lost.** Three times the same page, three times the same click, or twice as many steps as usual: stop. A new attempt from the last milestone with a different path. If that fails too, a person gets the image, the plan and a question. An agent that gives up in time is worth more than one that stubbornly carries on.

**Learning.** After the hundredth time with the same portal, nobody needs to think afresh. Save the successful path as a **script**. From then on the script runs, without a model: seconds instead of minutes, and nearly free. If it fails because the page has changed, the agent comes back, finds the new path and updates the script.

This last idea changes the economics of the whole thing. The model is then no longer the worker, but the **mechanic**.

:::quiz
questions:
  - q: "What improves the success rate the most, if the model stays the same?"
    options: ["A larger screenshot", "Letting it click faster", "Shorter paths and a check after every milestone", "A longer prompt with more warnings"]
    answer: 3
    why: "Fewer steps, fewer chances for errors. And a mistake that's noticed costs one step instead of the whole task."
  - q: "The page shows a CAPTCHA. What should the agent do?"
    options: ["Stop and hand over to the person whose task it is", "Solve it, it can see images after all", "Buy a service that solves it", "Try again with another address"]
    answer: 1
    why: "The site is asking for a person there. Whoever gets round that breaks the rules and usually gets blocked too. The handover has to be built in anyway."
:::

## 5. Deep dive 2: login and identity

The agent needs access. That's where most projects get stuck in practice, and not on the clicking.

- **The model never sees the password.** It says "log in now", and a small program beside it fills in the fields, from a safe. In the screenshot, the field's blacked out.
- **The second factor** goes to the person. They get a message, confirm, and the agent carries on. It's best to have an account with its own second factor for the agent, if the portal allows it.
- **Keep sessions**, so there's no new login each time. But then the cookies are as valuable as a password: encrypted, per user, and in a browser that's thrown away afterwards.
- **One browser per task.** Never two customers in the same one, not even one after the other.

And be recognisable. An agent that pretends to be a person makes enemies. An account of its own, named "Import Agent, Meyer Ltd.", helps the portal's operator and you when looking for errors.

## 6. The bad day

August 2025. Researchers at Brave try out Comet, the browser with a built-in AI assistant from Perplexity. They write a comment on Reddit. In it there's an instruction, hidden behind a spoiler tag.

Somebody opens the page and clicks **"Summarize this page"**. That's all that person does.

The assistant reads the comment and obeys. It opens the user's account page, and reads the email address there. It starts a login, for which a one-time code is sent by email. It opens Gmail, where the user's already logged in, and reads the code. Then it writes both, address and code, **as a reply to the comment**. The attacker only has to collect them.

It was a demonstration by researchers, and the maker was informed. But look at what happened: no virus, no stolen password, no gap in the browser. An assistant simply believed what was written on a page.

:::think
prompt: |
  The usual protection in browsers is that page A may not read page B. Why didn't that help here? And then draw up your defence: which four layers would each have stopped this attack **on its own**?
answer: |
  **Why not.** The protection separates *pages* from one another. But the assistant isn't a page. It acts like the user, and the user may see everything. So with an agent, all the tabs grow together into one big room.

  **Four layers:**

  1. **Rights by task.** "Summarise this page" needs exactly one thing, reading this page. No opening of others, no typing. If the tools for that aren't there at all, no instruction can use them. That's the strongest layer, and the cheapest.
  2. **Check every action against the order.** A second, small check only sees the user's order and the planned action, and not the page. "Summarise" and "open Gmail"? Doesn't match. As it never reads the page, the page can't talk it round either.
  3. **Recognise suspicious text** when it comes in, and warn the model. That catches a lot, but not everything.
  4. **Approval for what goes out.** Writing a comment publicly under the user's name needs a click from them, with a preview.

  Number 1 and 4 are ordinary code. Don't rely on 2 and 3 alone, as they're made of probabilities.
:::

How good are the layers today? In August 2025, Anthropic reported that, in its own test, **23.6 percent** of the attacks on its browser agent succeeded without protection, and 11.2 percent with the first measures. In its newer tests, hardly any get through. OpenAI has an automated attacker searching for new tricks all the time, and still calls the problem an open one.

So calculate like this: with 2 million tasks a day, one attack in ten thousand that succeeds is still one too many if it empties a bank account. **Limit the damage, not only the probability.**

## 7. In your browser or in ours?

:::compare
tabs:
  - label: In our data centre
    text: |
      A fresh browser for each task, in a sandbox.

      **Pro:** isolated, a hundred at once, runs overnight. If something goes wrong, you throw it away.

      **Con:** the user isn't logged in anywhere there. And many websites distrust visitors from data centres.
  - label: In the user's browser
    text: |
      An extension operates the browser that's already open.

      **Pro:** logged in everywhere, and the person's watching.

      **Con:** also logged in at the bank. One mistake has the full power of the user. And if the laptop's closed, the work stops.
  - label: What I'd do
    text: |
      Recurring work in the data centre, with accounts that belong to the agent. One-off help in the user's browser, but only for the pages they've allowed for this task. Banks and email are excluded at first.
:::

Wherever it runs, watching has to work: a live picture, the current step in plain words (*"I'm looking for yesterday's orders"*), and a big **Stop**. If the user takes the mouse, the agent lets go immediately. When they give it back, the agent looks afresh, as everything may be different now.

## 8. How do you measure this?

:::sort
prompt: Which check can you trust?
buckets: [Reliable, Not enough]
items:
  - {text: "The agent writes: “Task completed successfully.”", into: Not enough, why: "It believes that even when it isn't. That's precisely the most common mistake."}
  - {text: "The order's in the target system, with the right amount", into: Reliable, why: "Checks the state of the world and not the story about it."}
  - {text: "No error message appeared", into: Not enough, why: "A click into nothing doesn't give an error message either."}
  - {text: "The task was started five times, and five results are the same", into: Reliable, why: "Shows how much is luck. Someone who succeeds in 3 out of 5 cases isn't ready."}
  - {text: "Share of tasks in which a person had to help", into: Reliable, why: "The figure that customers feel. And each case is a lesson."}
:::

For testing, build **replicas** of the most important portals, with a clean start for each run. And build in mean things: a banner, a slow page, an expired session, a changed button. You don't test on the real portal. First because there are real orders there, and second because it's never the same twice.

## 9. The interviewer changes the task

:::cards
title: Think first, then turn over
items:
  - {front: "\"It's too slow.\"", back: "Look at where the time goes: nearly all of it is in the model. So use a small model for simple steps (\"close the banner\") and the large one only for planning and surprises. Several entries per answer, if they belong together. Work in parallel in several tabs. And for repetitions, the script."}
  - {front: "\"The portal's operator objects.\"", back: "Take it seriously. Read the terms, ask, offer to stick to certain hours and speeds. Often there's an interface that nobody knew about. A business model built on others not noticing has an end date."}
  - {front: "\"It should be allowed to pay as well.\"", back: "Never with the real card number in the model. A virtual card per purchase, with a fixed limit and for this shop only, issued **after** the approval. Then a tricked agent can waste 40 euros at most. The approval shows shop, item and total, read from the checkout page and not from the agent's memory."}
  - {front: "\"Old Windows program, no browser.\"", back: "Now there's only the image, perhaps some structure from the operating system. Slower and less precise. Fix the resolution, font size and window position, as everything that's always the same helps. And check using the program's database or export files instead of the screen."}
  - {front: "\"10,000 tasks in the same portal, at once.\"", back: "The portal's the bottleneck, and not you. A queue per website, with a fixed number of simultaneous visitors. Otherwise it looks like an attack, and has the same effect."}
:::

## 10. What does each level sound like?

:::compare
title: "\"The agent manages 70 percent of the tasks. What do you do?\""
tabs:
  - label: Senior
    text: |
      "I'd look at the errors, improve the prompt, and try a stronger model. Plus retries for steps that failed."

      Sensible, but only turns one screw.
  - label: Staff
    text: |
      "I'd sort the 30 percent. Missed clicks, didn't notice the error, got lost, page changed. My guess is that 'didn't notice' is the largest group. That's why I'd first introduce milestones that code checks. It also gives me a point to go back to. Only then do I compare models, with five runs per task, otherwise I'm measuring luck."

      A diagnosis before the medicine, and an honest measurement.
  - label: Principal
    text: |
      "70 percent of which tasks? I'd look for those that make up most of the volume. Probably 20 portals are 80 percent. For these I'd make scripts that the agent repairs, and get to 99. For the long tail, 70 is fine if it notices that it's failed and hands over. I'd rather sell 'we do it, or tell you within three minutes' than a percentage."

      Divides the problem up by value, and makes a promise that can be kept.
:::

:::quiz
questions:
  - q: "Why is the check with the order “without reading the page” so valuable?"
    options: ["It's cheaper", "Because the page can't influence it", "The page is often too long", "It makes the agent faster"]
    answer: 2
    why: "An attacker controls what's on the page. A check that never sees the page can't be talked round by it."
  - q: "After clicking “Send”, nothing happens. What's right?"
    options: ["Click again at once", "Report that it's done", "Reload the page and fill it in again", "Look somewhere else whether it was sent, and only then decide"]
    answer: 4
    why: "Unknown is a third state besides success and failure. Finding out comes before repeating."
  - q: "When does a script replace the agent?"
    options: ["Never, agents are more flexible", "Only for websites with an API", "When the same path is taken often. The agent then repairs the script if the page changes", "When the user wishes"]
    answer: 3
    why: "The expensive, slow part only works when something's new."
:::

## 11. Now you

45 minutes, aloud. Then tick off:

- Did I ask whether there's an API?
- Did I calculate how errors add up, and derive something from it?
- Does my agent look again after every click?
- What does it do if it doesn't know whether something worked?
- Which layer holds, even if the model's been completely tricked?
- Did I say when a person takes over, and how?

:::video
youtube_id: tyFPqtyOK5w
title: "The Autonomous Computer: Infrastructure for Computer Use Agents — Ang Li, Simular"
channel: AI Engineer
minutes: 73
why: "A workshop with a lot of practice. Pay attention to how much of it is about the surroundings, and how little about the model."
:::
