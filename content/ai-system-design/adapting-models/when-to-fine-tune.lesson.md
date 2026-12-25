---
title: When to fine-tune
level: advanced
minutes: 11
summary: Training a model further sounds like the professional solution. Mostly it's the wrong one. How to recognise the cases where it's right.
outcomes:
  - Tell a knowledge problem from a behaviour problem
  - Try the cheaper means in a sensible order
  - Name the running costs of a model of your own
key_points:
  - Fine-tuning changes behaviour. It's a poor way to teach facts.
  - Try a better prompt, examples and retrieval first. They take hours and not weeks.
  - Good reasons are a fixed style or format, a narrow task at high volume, and a smaller, cheaper model.
  - A model of your own is a dependency that you have to maintain.
references:
  - {kind: docs, title: Fine-tuning LLMs guide, url: "https://unsloth.ai/docs/get-started/fine-tuning-llms-guide", source: Unsloth, minutes: 25, why: "A practical guide for beginners, with numbers for data and memory."}
  - {kind: video, title: "Your Fine-Tuned Model Is Tech Debt", url: "https://www.youtube.com/watch?v=4loPnxvWWhg", source: AI Engineer, minutes: 16, why: "The case against, from experience. Watch it before you start."}
  - {kind: article, title: Building a generative AI platform, url: "https://huyenchip.com/2024/07/25/genai-platform.html", source: Chip Huyen, minutes: 35, why: "Shows how much can be achieved around the model before you touch the model itself."}
interview:
  - q: A client wants to fine-tune a model on their product manuals so that it answers support questions. What do you advise?
    level: intermediate
    a: Retrieval rather than fine-tuning. The problem is missing knowledge, and knowledge that changes. With retrieval, a new manual is available in minutes, each answer has a source, and I can control who sees what. A fine-tuned model would remember the manuals vaguely, couldn't cite them, and would be out of date with the next product. I would only think about fine-tuning if the answers were correct but the tone or the format still wasn't right after good prompting.
  - q: When have you got a good case for fine-tuning?
    level: advanced
    a: When the task is narrow and stable, runs at high volume, and I have a test set that shows a large model can do it. Then I train a small model to do the same for a fraction of the cost and the waiting time. I also need good examples, at least several hundred, and a plan for who retrains it when the data or the base model changes.
deeper: [fine-tuning/when-to-fine-tune]
---
Kite's assistant knows nothing about the new cargo bikes. "Then we'll train it on our manuals," says someone in the meeting. Everybody nods. It sounds logical, since training is how you teach something, isn't it?

Three weeks and several thousand dollars later, the model speaks fluently about cargo bikes. It names a load limit of 180 kilos. The manual says 150.

## Knowledge or behaviour?

Fine-tuning means continuing to train a finished model with your own examples. Its weights change. That works very well for **how** a model answers, and badly for **what** it knows.

Remember the first module on models: facts are stored in the weights only as vague traces. A fact that was read ten times isn't "stored" but has become a little more likely. That's not enough for a load limit.

:::compare
title: Two problems that look alike
tabs:
  - label: It lacks knowledge
    text: |
      *"What's the load limit of the Cargo 2?"* The answer is wrong or evasive.

      **Test:** put the right page of the manual in the prompt. If the answer is now right, the model only lacked the information.

      **Solution:** retrieval or a tool.
  - label: It lacks behaviour
    text: |
      The content is right, but it's too long, in the wrong tone, or the form with 40 fields is incomplete now and then.

      **Test:** put five good examples in the prompt. If it gets better but not good enough, that's a sign.

      **Solution:** first examples, and then perhaps fine-tuning.
:::

A picture that helps: **retrieval is an open book in the exam. Fine-tuning is the practice before it.** Practice makes you quicker and more confident. But you'd still look up the load limit.

:::sort
prompt: What's the first thing you'd try?
buckets: [Retrieval or a tool, Better prompt with examples, Fine-tuning]
items:
  - {text: "Answers about prices that change daily", into: Retrieval or a tool, why: "No training keeps up with that."}
  - {text: "Replies should sound friendlier", into: Better prompt with examples, why: "Three examples of your tone often work wonders."}
  - {text: "Sort 20 million messages a month into 30 categories, as cheaply as possible", into: Fine-tuning, why: "Narrow, stable, high volume. A small trained model is ideal here."}
  - {text: "Answers about internal rules, with a source", into: Retrieval or a tool, why: "Only what's been looked up can be cited."}
:::

## First the cheap means

The order follows the effort. Each step takes about ten times as long as the one before:

:::slides
title: The ladder
nodes:
  p: doc 0,3 Prompt | hours
  e: dataset 4.4,2 Examples | a day
  r: search 8.8,1 Retrieval | weeks
  f: model 13.2,0 Fine-tuning | weeks, then for ever
frames:
  - title: Write it more clearly
    text: Say what you want, give the reason, and show the format. Test it on 50 cases. In many projects the story ends here.
    links: ["p -> e"]
    hot: [p]
  - title: Show examples
    text: Five to thirty good ones in the prompt. Thanks to caching, they cost little. It's fine-tuning without training, and you can change it in a minute.
    links: ["p ~> e: still inconsistent"]
    hot: [e]
  - title: Add knowledge
    text: If facts are missing, look them up. No amount of training replaces this.
    links: ["e ~> r: facts are missing"]
    hot: [r]
  - title: And only now, train
    text: If you know exactly what's still wrong, and a test set proves it. By now you also have what you need for it, namely good examples.
    links: ["r ~> f: right, but too slow or expensive"]
    hot: [f]
:::

The nice thing: nothing on the way is wasted. The test set, the examples and the clear description are exactly what you'd need for training.

## Good reasons

- **Smaller and cheaper.** A large model can do the task. You train a small one on its answers. This is the most common good reason today, and the next lesson is about it.
- **Faster.** A small model answers in a tenth of the time.
- **A form that has to be right every time**, and that can't be described in words, such as a house style or a special notation.
- **A special field with its own language**, in which general models are weak.

:::bars
title: Cost of 20 million short classifications a month (an example)
unit: $
caption: "300 tokens in and 5 out for each. An example calculation with today's price lists, and one rented GPU that is well used."
items:
  - {label: "Large model", value: 26000}
  - {label: "Small model from the price list", value: 650}
  - {label: "Own small model on one GPU", value: 1500}
:::

Look at the bars closely. The small model **from the price list** is cheaper here than your own! In 2026, that's a common result. Fine-tuning for cost is only worth it if no cheap ready-made model is good enough. So always test that first.

:::quiz
questions:
  - q: "After fine-tuning on your manuals the model gives a wrong load limit, in a confident tone. Why?"
    options: ["Too few GPUs", "The manual was wrong", "The temperature was too low", "Training makes facts only more likely, and it learned the tone of the manual better than the numbers"]
    answer: 4
    why: "It now sounds like the manual. That makes the mistake even harder to notice."
  - q: "What should you have before you begin fine-tuning?"
    options: ["Your own data centre", "A million examples", "A test set that shows what's still going wrong, and how you'd notice an improvement", "Permission from the model's maker"]
    answer: 3
    why: "Without one you don't know whether the training helped. It may even have made other things worse."
:::

## What comes afterwards

Training costs a few hundred to a few thousand dollars. That isn't the problem. The problem is what follows:

- **The base model ages.** In six months there's a better one. The others change a line in their settings, and you have to train again.
- **Your data changes.** New products, new categories. Who does the retraining?
- **Side effects.** A model that has been trained on a narrow task often gets worse at others. Did it perhaps forget to say no to dangerous requests?
- **Operation.** A model of your own has to run somewhere. You know that calculation from the last module.

:::note
kind: insight
title: A pet, not a purchase
text: "A fine-tuned model is like a dog. The price of the puppy is the smallest item. If nobody wants to walk it in two years, don't get one."
:::

:::video
youtube_id: 4loPnxvWWhg
title: "Your Fine-Tuned Model Is Tech Debt"
channel: AI Engineer
minutes: 16
why: "Dan Bjornn of Lease End tells the story of a fine-tuned model that looked like a huge success on paper."
:::

:::order
prompt: Someone says “We have to fine-tune.” What do you ask, in order?
items:
  - What exactly is wrong today? Show me twenty cases.
  - Is it knowledge or behaviour?
  - What happens with a better prompt and good examples?
  - Is there a ready-made model that's cheaper and good enough?
  - Who maintains our model in a year's time?
why: "Most projects end at the second or third question, with a better solution."
:::

:::think
prompt: |
  A law firm wants texts “in our style”. They have 4,000 letters from the last ten years. The first attempt with a prompt sounds like a machine. What do you suggest?
answer: |
  It's a behaviour problem, and that's an honest candidate for fine-tuning. Still, begin smaller. Let the firm choose 15 letters that they consider *particularly good*, and put them in the prompt. “In our style” usually becomes concrete then: short sentences, no exclamation marks, the result first. Write that down too. Perhaps it's good enough, for one afternoon's work. If not, look closely at the 4,000 letters before training with them. Ten years contain many authors, old styles and mistakes, and also confidential content that a model could reproduce word for word in front of the wrong client. A few hundred selected and cleaned letters are better than all 4,000. And the facts of a case always come from the file and never from the training.
:::
