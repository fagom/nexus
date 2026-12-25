---
title: How a model is trained
level: beginner
minutes: 12
summary: From a machine that continues text to an assistant that helps. Three stages, and what each one leaves behind.
outcomes:
  - Describe pre-training and the two kinds of post-training
  - Explain where knowledge, manners and reasoning come from
  - Understand what a knowledge cutoff means for your product
key_points:
  - Pre-training teaches a model to predict the next token, and it learns about the world on the way.
  - Post-training turns that into an assistant, through examples and through feedback.
  - Reinforcement learning on checkable tasks is what taught models to reason.
  - Training ends on a certain day. Everything later has to come from you.
references:
  - {kind: video, title: Deep Dive into LLMs like ChatGPT, url: "https://www.youtube.com/watch?v=7xTGNNLPyMI", source: Andrej Karpathy, minutes: 211, why: "The best long explanation of all the stages, for a general audience. Watch it in parts."}
  - {kind: article, title: The RLHF Book, url: "https://rlhfbook.com/", source: Nathan Lambert, minutes: 60, why: "Free online book on post-training. The introduction alone is worth it."}
  - {kind: paper, title: "DeepSeek-R1", url: "https://arxiv.org/abs/2501.12948", source: DeepSeek-AI, minutes: 40, why: "Showed openly how reinforcement learning produces reasoning. Read the abstract and section 2."}
interview:
  - q: What is the difference between a base model and an assistant model?
    level: beginner
    a: A base model has only learned to continue text. If you ask it a question, it may answer, or it may continue with more questions, since that is what a page of questions looks like. An assistant model has been trained further, on examples of good answers and with feedback on which answers are better. Now it treats the input as a request and tries to help.
  - q: Why does a model state wrong things confidently?
    level: intermediate
    a: It was trained to produce likely text, and a confident wrong sentence is often more likely than an admission of doubt. Many benchmarks also reward a lucky guess and give nothing for "I don't know", so training pushes towards guessing. Newer training tries to correct this. In my system I'd supply the facts, ask for sources and allow it to say that it doesn't know.
deeper: [machine-learning/training-at-scale/pretraining, machine-learning/training-at-scale/post-training, machine-learning/training-at-scale/scaling-laws]
---
Nobody ever sat down and taught a language model grammar. Nobody typed in that Paris is the capital of France. And still it knows both.

It learned by playing one game, billions of times: **here's some text, guess what comes next.**

## Stage 1: pre-training

Take an enormous amount of text, from web pages, books and code. Hide the next token and let the model guess. Compare the guess with what was really there, and adjust the model's numbers a tiny bit, so that the right answer becomes a little more likely. Repeat this trillions of times.

:::slides
title: One tiny step in training
nodes:
  t: dataset 0,1.5 Training text
  m: model 4,1.5 Model
  g: doc 8,0 Its guess
  r: doc 8,3 The real word
frames:
  - title: Read
    text: "The model gets the beginning of a sentence: “Water boils at 100 degrees …”"
    links: ["t ~> m: Water boils at 100 degrees"]
  - title: Guess
    text: "Early in training it guesses badly. *Banana* gets nearly the same score as *Celsius*."
    links: ["m ~> g: banana? Celsius?"]
  - title: Compare
    text: The text says *Celsius*. The difference between the guess and the truth is measured.
    links: ["t ~> r: Celsius", "r -> g: compare"]
  - title: Adjust
    text: Billions of numbers inside the model move by a tiny amount, so that *Celsius* becomes likelier here. That's all that learning is.
    links: ["r ~> m: adjust"]
:::

Why does such a simple game lead to knowledge? Because **you can't guess well without understanding something**. To continue "The capital of France is", you need geography. To finish a detective novel with "and the murderer is …", you need the plot. The knowledge isn't the goal. It's a side effect of trying to guess well.

This stage takes months on thousands of processors and costs a great deal. The result is called a **base model**. It's knowledgeable, and odd to talk to. Ask "How do I fix a flat tyre?" and it may continue with "How do I fix a loose chain? How do I…", because it has seen many lists of questions.

## Stage 2: learning to be helpful

Now the base model is trained further on something quite different: **examples of good answers**. People, and today often other models too, write thousands of conversations in which an assistant replies well. The model learns the form: a question is something to be answered.

After that comes **feedback**. The model writes two answers, and a person or another model says which one is better. From many such comparisons it learns what people prefer: clearer, more honest, no needless warnings, a refusal where one is due.

Companies differ a lot here. Two models with a similar base can feel completely different, because their makers had different ideas of what a good answer is.

## Stage 3: learning to reason

The biggest step of recent years came from a simple change. Give the model tasks whose answers can be **checked automatically**. Does the program pass its tests? Is the result of the equation right? Let it try many times and reinforce what led to success.

No one showed the model *how* to think. But in this training it discovered that writing down steps, checking them and starting again leads to more correct answers. This is called **reinforcement learning**, and it produced the reasoning models of the next lesson but one.

:::compare
title: What each stage leaves behind
tabs:
  - label: Pre-training
    text: |
      **Gives:** knowledge, languages, a feeling for how text works.

      **When you notice it:** it knows about bicycles without being told, and nothing about last week.
  - label: Examples and feedback
    text: |
      **Gives:** manners, tone, following instructions, saying no.

      **When you notice it:** it answers and doesn't merely continue. It has a recognisable style.
  - label: Reinforcement learning
    text: |
      **Gives:** persistence, checking its own work, using tools towards a goal.

      **When you notice it:** it runs the tests, sees a failure and tries something else.
:::

:::sort
prompt: Which stage is responsible?
buckets: [Pre-training, Examples and feedback, Reinforcement learning]
items:
  - {text: "It can write in Portuguese", into: Pre-training, why: "It has read a great deal of Portuguese."}
  - {text: "It politely declines to help with something dangerous", into: Examples and feedback, why: "That's behaviour that people chose."}
  - {text: "It tries three ways to solve a puzzle and checks each", into: Reinforcement learning, why: "Trying and checking was rewarded."}
  - {text: "It knows who wrote Don Quixote", into: Pre-training, why: "A fact that occurs often in text."}
:::

## Frozen in time

When training ends, the model stops learning. It has a **knowledge cutoff**, and what happened later doesn't exist for it.

It also doesn't learn from your conversations. If you correct it today, it will make the same mistake tomorrow, unless your system gives it the correction again. Everything that looks like memory in a product was built *around* the model: something was stored, and put back into the prompt.

:::quiz
questions:
  - q: "You told the assistant yesterday that your shop closes on Mondays. Today it doesn't know. Why?"
    options: ["It forgot because of high load", "It needs fine-tuning after each conversation", "It is ignoring you", "The model doesn't learn from use. Nobody stored the fact and sent it again."]
    answer: 4
    why: "Each call starts from the same frozen model. Memory is something that you have to build."
  - q: "Why is there so much maths and code in the training of reasoning models?"
    options: ["Customers mostly ask for maths", "It can be checked automatically whether the answer is right", "It uses fewer tokens", "It's the only text that's free to use"]
    answer: 2
    why: "Learning by trial needs a reliable judge. A test suite is one, and “is this a good poem?” isn't."
:::

:::note
kind: insight
title: What this means for your design
text: "The model brings language, general knowledge and judgement. You bring facts that are recent, private or must be exact. Nearly every design in this course is a way of putting the second kind in front of the first at the right moment."
:::

:::video
youtube_id: LPZh9BOjkQs
title: "Large Language Models explained briefly"
channel: 3Blue1Brown
minutes: 7
why: "The whole lesson again in seven minutes of animation. Good to send to someone who isn't technical."
:::

:::think
prompt: |
  A new version of a model scores higher on every benchmark, and yet your assistant's answers get worse after you switch. How can that be?
answer: |
  The benchmarks measure other things than you do. The new version went through different feedback, so its habits have changed: perhaps longer answers, more caution, a different way of reading your instructions. Your prompt was tuned, without your noticing, to the quirks of the old one. Instructions that were necessary to correct the old model may now push the new one too far. That's normal at each change of model. It's the reason to keep your own test questions, run them against the new version before switching, and simplify the prompt while you're at it.
:::
