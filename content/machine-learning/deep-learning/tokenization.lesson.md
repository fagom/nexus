---
title: Tokenization, and why it's worth a lesson
level: intermediate
minutes: 13
summary: "A model never sees letters. How the pieces it does see come about, and what they mean for your bill, your languages and some strange mistakes."
outcomes:
  - Run byte-pair encoding by hand on a few words
  - Explain odd model mistakes by looking at the tokens
  - Estimate tokens and cost, for other languages and code too
  - Avoid typical mistakes when training and serving
key_points:
  - Tokens are a compromise between single characters (long sequences) and whole words (endless vocabulary).
  - Byte-pair encoding joins the most frequent neighbours again and again until the vocabulary is full.
  - What was rare in the training text falls into many pieces, costs more and is often understood less well.
  - Tokenizer and model belong together. Never exchange one of them alone.
  - Count with the real tokenizer before you promise costs or limits.
references:
  - {kind: course, title: "LLM Course, chapter 6: The Tokenizers library", url: "https://huggingface.co/learn/llm-course/chapter6/1", source: Hugging Face, minutes: 60, why: "Train your own tokenizer and compare BPE, WordPiece and Unigram."}
  - {kind: paper, title: "Neural Machine Translation of Rare Words with Subword Units", url: "https://arxiv.org/abs/1508.07909", source: University of Edinburgh, minutes: 25, why: "The 2015 paper that brought byte-pair encoding to language models. The algorithm fits on half a page."}
  - {kind: code, title: "tiktoken", url: "https://github.com/openai/tiktoken", source: OpenAI, minutes: 10, why: "A fast tokenizer for trying things out, with a small teaching version."}
  - {kind: docs, title: "Token counting", url: "https://platform.claude.com/docs/en/build-with-claude/token-counting", source: Anthropic, minutes: 5, why: "How to have a request counted before sending it. Every provider has its own tokenizer."}
interview:
  - q: Why do some languages cost more than English with the same model?
    level: intermediate
    a: "The vocabulary is built from training text, and a lot of that is English. Common English words are one token. For languages with less text, the pieces are shorter, and in some scripts single characters even break into several bytes. So the same sentence can need two to four times as many tokens. That costs more, takes longer and uses up the context faster. I'd measure it with our own texts, and look at newer tokenizers, which are often much better there."
  - q: You extend the vocabulary with 500 technical terms for fine-tuning. What do you have to watch out for?
    level: advanced
    a: "The new tokens have new rows in the embedding table and in the output layer. They're random and know nothing. I'd initialise them with the average of the pieces they consisted of before, and I need enough training text in which they occur. Tokenizer and weights have to be published together under one version. Often it isn't worth it, because the model already copes with the terms in pieces."
---
"How many r's are there in *strawberry*?"

For a while, large language models liked to answer: "Two." They could explain quantum physics and write code, and stumbled over something a seven-year-old can do.

The explanation is simple. **The model never saw the letters.** What it got was something like `str`, `aw`, `berry`, as three numbers. In number 19772 there's no r.

## Why not simply letters? Or words?

:::compare
title: Three ways to cut up text
tabs:
  - label: Characters
    text: |
      A tiny vocabulary, and nothing is unknown.

      But the sequence becomes long: four to five times as many steps as with words. And with attention, five times the length means 25 times the comparisons.
  - label: Whole words
    text: |
      Short sequences. But how many words are there? "run", "runs", "running", "rerunning", names, typing mistakes, part numbers…

      Every word that isn't on the list becomes `<unknown>`. **The information is gone.**
  - label: Pieces
    text: |
      Common words stay whole: ` the`, ` server`. Rare ones are put together: `re`, `running`.

      A vocabulary of a fixed size, nothing is unknown, and the sequences stay short. **That's how nearly all models do it.**
:::

Current vocabularies have about 50,000 to 250,000 pieces. As a rule of thumb for English: **one token is about three quarters of a word**, or four characters.

One detail surprises many: **the space usually belongs to the token.** ` server` with a space at the front and `server` without one are two different numbers.

## How the pieces come about

Nobody wrote the list. It's computed, with a method so simple that you can do it on paper: **byte-pair encoding**, BPE.

> Start with single characters. Find the two that stand next to each other most often. Join them. Repeat.

Our whole training text is: `low low lower lowest`.

:::slides
title: Four words, three rounds
nodes:
  t: doc 0,1.5 Text | low low lower lowest
  c: worker 5.4,1.5 Count neighbours
  v: dataset 10.8,1.5 Vocabulary
frames:
  - title: "Start"
    text: "Everything in single characters: `l o w`, `l o w`, `l o w e r`, `l o w e s t`. The vocabulary is l, o, w, e, r, s, t."
    links: ["t -> c", "c -> v: 7 characters"]
  - title: "Round 1"
    text: "`l` and `o` stand next to each other four times, and so do `o` and `w`. In a tie we take the first one. **New: `lo`.** The text is now `lo w`, `lo w`, `lo w e r`, `lo w e s t`."
    links: ["t ~> c: l+o, 4 times", "c ~> v: + lo"]
    hot: [v]
  - title: "Round 2"
    text: "Most frequent is now `lo` + `w`, four times. **New: `low`.** The word \"low\" is now one single token, without anybody having taught the algorithm what a word is."
    links: ["t ~> c: lo+w, 4 times", "c ~> v: + low"]
    hot: [v]
  - title: "Round 3"
    text: "`low` + `e` appears twice. **New: `lowe`.** That's no part of a word that a person would choose. BPE knows no grammar, only frequency."
    links: ["t ~> c: low+e, twice", "c ~> v: + lowe"]
    hot: [v]
:::

After 100,000 rounds over a very large text, the vocabulary is done. When it's used, the same joins are applied to the new text in the same order.

:::quiz
questions:
  - q: "A vocabulary was built from English news. What happens with a Python file full of indentation?"
    options: ["It's rejected", "It works, but breaks into very many small pieces", "Exactly the same as with news", "The spaces are ignored"]
    answer: 2
    why: "Rows of spaces weren't frequent, so there's no token for them. That's why tokenizers for code are built with code, and have tokens for 4, 8 or 16 spaces."
  - q: "What makes sure that BPE never comes across anything unknown?"
    options: ["A very large vocabulary", "A dictionary as a fallback", "Unknown words are translated", "It starts with single bytes, and every text consists of those"]
    answer: 4
    why: "In an emergency, everything breaks down into its bytes. Emoji and rare scripts then need several tokens per character, but nothing is lost."
:::

## Where it shows in everyday work

**In the bill.** You pay per token, for reading and for writing, and writing usually costs several times as much. Take a feature that summarises support tickets: 600 tokens of instructions, 400 for the ticket, 150 for the answer. With 100,000 tickets a day that's 100 million tokens in and 15 million out. Multiply by the prices of your model, **before** you build it.

**In other languages.** What was rare in the training text costs more pieces.

:::bars
title: "The same sentence in different languages"
unit: tokens
caption: "Rough example with an older vocabulary. Newer ones are much better, but the gap hasn't disappeared. Measure with your own texts."
items:
  - {label: "English", value: 10}
  - {label: "German", value: 15}
  - {label: "Hindi", value: 40}
:::

So the same service costs people in some countries several times as much, is slower, and the context is full sooner.

**In mistakes that look strange:**

:::cards
title: Why does the model stumble here?
items:
  - {front: "It miscounts letters or can't spell backwards", back: "It sees pieces, not letters. Let it separate the word into single letters first, or give it a tool that counts."}
  - {front: "It gets long multiplications wrong", back: "`1234567` might be `123`, `456`, `7`. The digits don't line up as they do on paper. For calculating, take a calculator as a tool."}
  - {front: "A space at the end of the prompt makes the answer worse", back: "Normally the space belongs to the next token. Now it stands alone, and that hardly ever occurred in training."}
  - {front: "A strange word makes the model go off the rails", back: "Some tokens were in the vocabulary, but hardly in the training text. Their vectors have learned nothing. These are called *glitch tokens*."}
:::

## If you train yourself

As soon as you don't only call models but adapt them, tokenization becomes your problem. Nearly all the mistakes here are **silent**: nothing crashes, it just gets worse.

:::sort
prompt: Harmless, or a silent mistake?
buckets: [Harmless, Silent mistake]
items:
  - {text: "Take a newer tokenizer version with old weights", into: Silent mistake, why: "Number 500 may now mean another word. The model reads gibberish and answers fluently."}
  - {text: "Forget the special tokens for system, user and assistant in the training data", into: Silent mistake, why: "The model learns a format that never appears in use. Always use the model's own chat template."}
  - {text: "Cut long documents at a token limit, with some overlap", into: Harmless, why: "The usual way. Only don't cut in the middle of a table."}
  - {text: "Add a start token both in the template and in the tokenizer", into: Silent mistake, why: "Then it's there twice. It rarely crashes and often costs a few points of quality."}
  - {text: "Count the tokens before sending", into: Harmless, why: "It costs almost nothing and prevents cut-off requests."}
:::

:::note
kind: tip
title: Look at them once
text: "Before every training run, take one finished example, turn the numbers **back into text**, and read it with all its special characters. It takes two minutes and finds most of these mistakes."
:::

:::video
youtube_id: zduSFxRajkE
title: "Let's build the GPT Tokenizer"
channel: Andrej Karpathy
minutes: 133
why: "Long and worth it. A tokenizer is written from scratch, and all the odd effects from this lesson are traced back to it. The first half hour is enough for the basics."
:::

:::think
prompt: |
  A chatbot for a bank runs in English and is now to come to India in Hindi. A request has 1,500 tokens in and 200 out in English. With your tokenizer you measure a factor of 3 for Hindi. The instructions (1,000 of the 1,500 tokens) stay in English. What happens to cost, speed and context? And what can you do?
answer: |
  **In:** 1,000 stay the same, and 500 × 3 = 1,500. Together 2,500 in place of 1,500, so about 1.7 times as much.
  **Out:** 200 × 3 = 600, three times as much. As output is more expensive, the bill comes to **roughly two to three times**.
  **Speed:** the answer is written token by token. Three times as many tokens take about three times as long. That's what people notice most.
  **Context:** a long conversation fills up faster. A limit such as "the last 20 messages" has to be checked again.

  **What helps:**

  - Compare models with your own Hindi texts. Factor 3 isn't a law of nature, and newer vocabularies are much better.
  - Stream the answer, so that people can start reading straight away.
  - Cache the English instructions, because they're the same every time.
  - Ask for shorter answers.
  - And test **quality** separately in Hindi. Many pieces often also mean that the model has read less in this language.
:::
