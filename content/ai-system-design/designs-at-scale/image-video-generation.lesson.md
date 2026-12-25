---
title: "Design: a service for generated images and videos"
level: staff
minutes: 30
summary: Seven hundred million images a week, and then somebody wants a video that costs forty times as much. Why this service has little in common with a chat, and what saved the launch of ChatGPT Images.
outcomes:
  - Calculate GPUs and storage for images and videos
  - Use predictable running times to plan instead of guessing
  - Mix short and long jobs without the short ones starving
  - Survive a launch that's ten times larger than expected
key_points:
  - Unlike with text, you know beforehand how long a job takes. Make something of it.
  - A job isn't a request. It has a status, survives a crash, and can wait.
  - Interrupt between two steps. That way a video no longer blocks a hundred images.
  - Better later than not at all. Give up speed first, and availability last.
  - What the machine draws, somebody's responsible for. Checks belong before, during and after.
references:
  - {kind: article, title: "Building, launching, and scaling ChatGPT Images", url: "https://newsletter.pragmaticengineer.com/p/chatgpt-images", source: The Pragmatic Engineer, minutes: 27, why: "Interview with those responsible for the launch. The bad week in this lesson."}
  - {kind: paper, title: "GENSERVE: Efficient Co-Serving of Heterogeneous Diffusion Model Workloads", url: "https://arxiv.org/abs/2604.04335", source: arXiv, why: "Images and videos on the same GPUs, with interruptions between the steps."}
  - {kind: paper, title: "DDiT: Dynamic Resource Allocation for Diffusion Transformer Model Serving", url: "https://arxiv.org/abs/2506.13497", source: arXiv, why: "Assigning GPUs per step and not per job."}
  - {kind: article, title: "SGLang-Diffusion: Advanced Optimizations for Production-Ready Video Generation", url: "https://www.lmsys.org/blog/2026-02-16-sglang-diffusion-advanced-optimizations", source: LMSYS, why: "What a modern open-source engine does to calculate videos faster."}
  - {kind: docs, title: "C2PA, an open standard for the origin of media", url: "https://c2pa.org/", source: C2PA, minutes: 7, why: "How an image carries a signed note saying where it came from."}
interview:
  - q: How does serving images differ from serving text?
    level: staff
    a: In three ways. First, the duration is known beforehand, since the number of steps, resolution and length are fixed. So I can plan and promise a time, which is hardly possible with text. Second, there's nothing useful to read until the end, so the user's waiting for a finished piece, and I treat it as a job and not as a stream. Third, the results are large files, so storage and delivery become a part of the design. What the two have in common is that GPU time is the scarce resource and that short and long jobs get in each other's way.
  - q: Images and videos share the same GPUs. How do you prevent long waits?
    level: staff
    a: With first come, first served, a few videos occupy everything. If I always take the shortest first, videos starve. So each job gets a deadline from its size and its tier, and I choose the one for which it's getting tight. Since a job consists of many equal steps, I can interrupt between two steps, save the intermediate state, let some images through and carry on. As the running time's predictable, I can calculate beforehand whether the video will still make it.
  - q: Ten times more users come than planned. What do you do in the first hour?
    level: staff
    a: Keep the site itself available, so separate the jobs from login and chat. Then stretch time, so jobs from free users go into a queue with an honest estimate, and run when there's room. Then reduce per job, so fewer variants, smaller standard resolution. Limits per user. I look at the parts nobody has thought of as well, so the database, file storage and registration, because in such cases it's rarely only the GPUs. New hardware helps next week, but not in this hour.
---
March 2025. ChatGPT can suddenly draw. People transform their family photos into drawings in the style of an animated film. In the first week, **700 million images** are made. A hundred million **new** users register. On the sixth day, there are a million in a single hour.

The team had prepared for a big launch. The head of engineering said afterwards that it was orders of magnitude larger than anything before.

In this lesson, we build such a service, for images and for videos. It looks related to the chat assistant. But if you simply carry over the design, you get into difficulties in three places. Can you guess which?

## 1. What are we building?

- **Images:** from text, or by changing an existing one ("the same, but in the evening"). 700 million a week.
- **Videos:** 8 seconds, 1 million a day.
- Image ready in **under 20 seconds**, video in a few minutes.
- Free and paying users.
- Results are kept, and can be shared.

We leave out training, editing tools with layers, and audio.

And one thing isn't a side issue here but a requirement: **not everything may be generated.** Faces of real people in embarrassing situations, children, forged documents. This doesn't belong at the end of the design, but right at the start.

## 2. The calculation

**Images.** 700 million a week are 1,160 a second. We assume 10 seconds of GPU time per image. That makes 11,600 GPUs around the clock, and at a peak of 2.5 times as much, **29,000**.

**Videos.** Here it gets steep. A video isn't one image but hundreds, which also have to match one another. A paper from 2026 states up to 20 times the cost per step for a short 720p video, compared with an image, and more steps are often needed. We assume **400 seconds** of GPU time. 1 million a day are then 4,600 GPUs on average.

:::bars
title: GPU time for one piece
unit: " s"
caption: "Assumptions for this calculation. The absolute values fall every year, but the ratio between them stays uncomfortable."
items:
  - {label: "Chat answer (its share of the GPU)", value: 1}
  - {label: "Image", value: 10}
  - {label: "Video, 8 seconds", value: 400}
:::

One percent of the jobs are videos, and they take up almost a third of the machines. If you put them in the same queue without thinking, a single video blocks as much as 40 people who want an image.

**Storage.** 700 million × 1.5 MB is around **1 petabyte a week**, just for images. And most are never looked at a second time.

:::note
kind: insight
title: The most important difference from text
text: |
  With a chat, nobody knows how long the answer will be. An image has, say, 30 steps, and each takes the same time. **You know the duration before you begin.** That's a gift. You can promise a time, plan like a railway timetable, and recognise beforehand that something won't be ready in time.
:::

## 3. How an image is made

:::slides
title: From noise to a picture
nodes:
  t: doc 0,1.6 Text
  e: embedder 4.2,1.6 Understand
  d: gpu 9,1.6 Denoise | 30 steps
  v: model 13.6,1.6 Decode
  s: guardrail 17.8,1.6 Check
frames:
  - title: Understand the text
    text: "A small model turns “a fox in the rain” into numbers. This takes hardly any time, and can be stored for popular texts."
    links: ["t ~> e"]
    hot: [e]
  - title: Start with noise
    text: "The large model gets a grid of random numbers. With each step, it removes a bit of noise, in the direction of the fox."
    links: ["e ~> d"]
    hot: [d]
  - title: Always the same step
    text: "30 times the same work, with the same size. You can stop between two steps, save the grid, and carry on later. Remember that."
    links: ["e -> d"]
    hot: [d]
  - title: Turn it into pixels
    text: "The grid's small. A decoder makes a large image out of it. It needs a lot of memory for a brief moment, so often on its own GPUs."
    links: ["d ~> v"]
    hot: [v]
  - title: Check
    text: "Only now can anybody see what it's become. So another check follows, on the finished image."
    links: ["v ~> s"]
    hot: [s]
:::

Some newer models work differently, and produce image tokens one after another as text models do. For our design, not much changes: the duration remains predictable, and the result's only useful at the end.

## 4. The simple design

A naive one: the browser sends a request, waits 15 seconds, and gets an image. With ChatGPT Images, it was something like that at first. If the connection broke or a machine died, the work was lost. And there was no way to **postpone** anything.

So we turn the request into a **job**:

:::slides
title: A job, not a request
nodes:
  u: client 0,1.6 App
  a: service 4.4,1.6 Accept
  j: db 2.6,5.2 Jobs | status
  q: queue 9,1.6 Scheduler
  g: gpu 13.4,1.6 GPUs
  b: blob 9,5.2 Images
frames:
  - title: Accept and check
    text: "Text and uploaded images are checked, the budget's deducted, and the job's written down. The app gets a number at once."
    links: ["u ~> a", "a ~> j"]
    hot: [a]
  - title: Say when it'll be ready
    text: "Because the duration's known, the estimate is good: “about 12 seconds” or “about 9 minutes”. An honest number is worth more than a nice animation."
    links: ["a ~> q", "a ~> u: 12 s"]
    hot: [q]
  - title: Calculate
    text: "The GPU gets several jobs of the same size at once, and reports the progress. If it dies, the job goes back into the queue."
    links: ["q ~> g", "g ~> j: step 18"]
    hot: [g]
  - title: Finished
    text: "The image goes into storage, and the job is “ready”. If the app's been closed in the meantime, a message comes."
    links: ["g ~> b", "b ~> u"]
    hot: [b]
:::

A blurred preview after a third of the steps makes waiting easier. And it saves money: whoever sees that it's going in the wrong direction stops, and the rest needn't be calculated.

## 5. Deep dive 1: images and videos on the same machines

Why not simply separate them? Two pools are easier. But videos are requested more in the evening, and images more after a trend, so one is always idle while the other's overflowing. A common pool uses the machines better, if the order's right.

:::compare
title: Who goes first?
tabs:
  - label: First come, first served
    text: |
      Four videos arrive, and occupy four GPUs for minutes. Behind them, 200 people wait for images that would take ten seconds.

      Seems fair. Feels broken.
  - label: The shortest first
    text: |
      Images always overtake. On a busy evening, there's always another image. The videos **never** get their turn.

      Good average. Terrible for some.
  - label: By deadline
    text: |
      Each job gets a latest time, from the promise for its kind and tier. The one that's getting tight goes next.

      In addition, **interrupt between steps**: images arrive, the video pauses after step 12, two images go through, and the video carries on. It'll still meet its deadline, because we know how long it needs.
:::

The paper GENSERVE shows exactly this, including a second trick: if there's room again afterwards, the video gets **two** GPUs for its remaining steps and catches up.

What does interrupting cost? The intermediate state is small, and can be left in memory or moved. The model's the large thing, and it stays loaded. That's why it's only cheap if images and videos use **the same model**, or if both models fit on the machine at the same time. If you have to load 30 GB for each switch, it isn't worth it. So choose the jobs so that the model rarely changes.

:::quiz
questions:
  - q: "Why does this scheduling work better for images than for chat answers?"
    options: ["Images are more important", "The running time is known beforehand, so you can calculate whether a deadline will still be met", "Images need no GPU", "Chats have no deadlines"]
    answer: 2
    why: "With text, nobody knows whether 20 or 2,000 tokens will come. Here the number of steps is fixed."
  - q: "A video job dies at step 38 of 40, because a machine fails. What would be ideal?"
    options: ["Start again from the beginning", "Report an error to the user", "Deliver the unfinished video", "Carry on from the last saved intermediate state, for example step 30"]
    answer: 4
    why: "With 400 seconds of GPU time, it's worth saving every few steps. With an image of 10 seconds, simply start again."
:::

## 6. Deep dive 2: less work per image

Which levers are there, besides more GPUs?

- **Fewer steps.** Specially trained variants need 4 to 8 instead of 30. The quality's a bit lower. Ideal for drafts: *quick first, and beautiful when the user says "that one"*.
- **Batches.** Calculate jobs of the same size together. So offer few fixed sizes. Every free choice of resolution breaks up your batches.
- **Reuse.** Neighbouring steps are similar. Engines skip parts that hardly change.
- **Divide it up.** Understanding, denoising and decoding need different amounts of memory. On separate machines, each can be scaled for itself.
- **Ask first.** Cheapest of all is an image that isn't made. If the text says "a picture for my presentation", then a short question about the format saves two failed attempts.

People rarely make **one** image. They make four, change something, and make four more. So calculate the cost per *satisfied user* and not per image. A more expensive model that hits it at once can be cheaper.

## 7. Deep dive 3: one petabyte a week

- **Two versions.** A small preview (50 KB) for the gallery, and the original for downloading. 95 percent of the views only need the small one.
- **Getting colder.** After 30 days, originals move to cheaper storage. After a year without a view, ask, or delete for free accounts. That has to be in the terms, and be announced.
- **Remember the recipe.** Text, model version, settings and random number produce the same image again, or nearly. For drafts that's enough instead of storing them. But only as long as the old model still exists.
- **Delivery** through a CDN, with signed addresses that expire. A guessable address is a data leak.
- **Deletion has to be real.** Original, preview, CDN, backups. If a person has uploaded their face and wants it gone, then all of that counts.

## 8. What may it draw?

:::order
prompt: In which order do the checks take place?
items:
  - Check the text and uploaded images before anything's calculated
  - Compare faces and names with the rules, for example for well-known people
  - Look at the preview after a few steps, and stop if necessary
  - Check the finished image, because harmless text can produce something harmful too
  - Sign the origin and add an invisible mark
  - When complaints come in, find and block the image and similar ones
why: "From cheap to expensive. What's stopped at the first station costs no GPU time."
:::

The **signature of origin** follows an open standard, C2PA: the file carries a signed note, "generated by service X on this day". It helps honest people. It can be removed, for example with a screenshot. So there's also a watermark in the pixels, which is harder to get rid of, but not impossible. Say that openly in the interview. Whoever claims to be able to recognise fakes reliably hasn't looked into it.

And think about **the case in which you're wrong**. A medical image is blocked, a work of art's considered offensive. There has to be a way of complaining to a person. And the rules differ from country to country, so they belong in a configuration, and not in the code.

## 9. The bad week

Back to March 2025. What broke, and what did the team do?

Paying users were first, and the free ones were to follow on the same day. The rush was so large that they were postponed. When they came, it really took off.

The images were calculated **synchronously**: whoever started had to finish, and nothing could be postponed. So the team built a second, asynchronous path **within a few days and nights**, with everything running. If the load got too high, the jobs of free users went into a queue, and were calculated as soon as there was room.

But the GPUs weren't the only problem. The storage for the images reached its limits. The database was overloaded. The registration of new users nearly collapsed. And parts that had nothing at all to do with images suffered, because they **shared** a database or a cluster with them.

There were no long total failures. It got slow, and that was intentional: their rule of thumb is to give access precedence over speed.

:::think
prompt: |
  You're planning a launch like that for in four weeks. Nobody can tell you if it'll be 1 times or 20 times the load. What do you prepare, given that you can't buy 20 times the GPUs? List it in the order in which it would help on the day.
answer: |
  1. **Asynchronous from day one.** The queue is the shock absorber. Without it, every peak is an outage. With it, it's a waiting time.
  2. **Separate walls.** Images get their own database, storage and quota with every shared service. If they drown, login and chat stay dry. Go through each arrow in the diagram and ask: who else is using this?
  3. **Test everything around it at 20 times the load**, not the GPUs: registration, email sending, writing to the database, storage. That can be simulated cheaply, by having a fake GPU answer after 10 seconds.
  4. **Prepared dials** with an owner: number of variants, standard resolution, steps, limit per user, free users in the queue. Each tried out beforehand.
  5. **Launch in stages.** Paying users first, then country by country. Each stage shows you a real number for calculating the next.
  6. **A text for the users.** "Right now it'll take about 9 minutes, we'll let you know." Written on a calm day, in all the languages.
  7. **Turn new users into a waiting list**, if need be. It's uncomfortable, but better than a login that's broken for everyone.

  And afterwards: when the wave subsides, not everything goes back. Some of the new people stay. Plan for the level after the wave, and not only for the peak.
:::

## 10. The interviewer changes the task

:::cards
title: Think first, then turn over
items:
  - {front: "\"The image should change while I'm typing.\"", back: "A completely different class: under 200 ms, so 1 to 4 steps, small resolution, a fixed GPU per user while they're drawing. Now it's a session again and not a job. The beautiful version's calculated afterwards, normally through the queue."}
  - {front: "\"Videos of 10 minutes.\"", back: "Nobody calculates that in one go. Divide it into scenes, with the last frame of one as the beginning of the next, and a common description of the characters. This makes a workflow with many jobs, and each scene can be repeated separately. The user approves a storyboard with cheap still images first, before the expensive part begins."}
  - {front: "\"A company wants images only in its own style.\"", back: "A small addition to the model (LoRA), trained with 50 images. Many of these fit beside one base model. The scheduler should then put jobs with the same addition together. And: the style belongs to the customer, so check who may use it."}
  - {front: "\"Half of the GPUs have to go.\"", back: "Look at demand over the day. Everything that isn't urgent moves into the night: large variants, videos for free users, scheduled jobs. A price for \"by tomorrow morning\" at half the cost shifts more than any optimisation."}
  - {front: "\"An artist complains that their style's being imitated.\"", back: "Have a process before you need it: a list of names that aren't accepted in a prompt, a way of reporting, a person who decides, and a log of which model and text produced an image. The legal position differs by country, so it's a matter for lawyers. Your job is to make a decision enforceable within an hour."}
:::

## 11. What does each level sound like?

:::compare
title: "\"How do you scale it?\""
tabs:
  - label: Senior
    text: |
      "Queue, GPU workers, autoscaling on the queue length. Images into object storage and a CDN in front."

      The right skeleton.
  - label: Staff
    text: |
      "Since the duration's known, I plan by deadline and interrupt between steps, so images and videos can share a pool. I offer three fixed sizes, so that batches come about. And drafts with 6 steps, as three quarters of the images are thrown away anyway."

      Uses the peculiarities of the workload, including the behaviour of the people.
  - label: Principal
    text: |
      "The question's what we promise. If we say 'immediately', we pay for the peak. If we say 'quickly for a draft, the final version by notification', we pay for the average, and that's about a third. I'd test that with users before we order hardware. And I wouldn't start video for everyone: 1 percent of the jobs would cost us 30 percent of the fleet, and I'd like to know first who pays for that."

      Turns a capacity question into one about the promise and the price.
:::

:::quiz
questions:
  - q: "Why only a few fixed image sizes?"
    options: ["The others look ugly", "So that jobs can be calculated together in batches", "Browsers can't show others", "Because of copyright"]
    answer: 2
    why: "Only what's the same size fits in a batch. Every additional size makes the batches smaller and the GPU more expensive."
  - q: "What saved the launch of ChatGPT Images from long outages?"
    options: ["Buying enough GPUs in advance", "Switching off the chat", "Letting jobs wait when the load was too high, and separating shared systems", "Limiting it to one country"]
    answer: 3
    why: "Slower instead of unavailable. The asynchronous path was built only during the wave."
  - q: "Why check the finished image, if the text has already been checked?"
    options: ["Harmless text can produce a harmful image too", "It's required by the CDN", "To save GPU time", "To improve quality"]
    answer: 1
    why: "The model decides on much that isn't in the text. Only the result shows it."
:::

## 12. Now you

45 minutes, aloud. Then tick off:

- Did I calculate images and videos separately, and notice the ratio?
- Did I use the fact that the duration's known?
- Is it a job with a status, or does a connection wait?
- What happens to registration if ten times as many people come?
- At how many places do I check what's being drawn?
- What do I say to users when it takes nine minutes?
