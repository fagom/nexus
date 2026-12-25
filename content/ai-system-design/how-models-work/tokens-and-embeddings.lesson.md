---
title: Tokens and embeddings
level: beginner
minutes: 12
summary: A model sees neither letters nor words. How text turns into numbers, and why numbers can carry meaning.
outcomes:
  - Explain what a token is and why it matters to you
  - Describe how an embedding places meaning in space
  - Use both ideas to explain odd behaviour of a model
key_points:
  - Text is cut into tokens, and each token becomes a number.
  - An embedding is a list of numbers that works like a position on a map of meanings.
  - Things with similar meaning are close together, and that makes search by meaning possible.
  - Spelling, counting letters and rare names are hard because the model doesn't see letters.
references:
  - {kind: article, title: The Illustrated Word2vec, url: "https://jalammar.github.io/illustrated-word2vec/", source: Jay Alammar, minutes: 25, why: "The clearest pictures of how numbers can carry meaning. From 2019, and still the best start."}
  - {kind: docs, title: Tiktokenizer, url: "https://tiktokenizer.vercel.app/", source: Tiktokenizer, minutes: 3, why: "Type something and see how several models cut it up. Try your own name."}
  - {kind: video, title: "Let's build the GPT Tokenizer", url: "https://www.youtube.com/watch?v=zduSFxRajkE", source: Andrej Karpathy, minutes: 133, why: "Long and complete. The first twenty minutes already explain most of the odd behaviour."}
interview:
  - q: Why do models sometimes fail at counting the letters in a word?
    level: beginner
    a: They don't receive letters. A word arrives as one or a few tokens, and each token is only a number. How many times a letter occurs in it isn't visible, so the model has to rely on what it learned about spelling. Asking it to write the letters one by one helps, since then each letter becomes a token of its own. For anything exact I'd let it call a small function.
  - q: What is the difference between the embeddings inside a language model and those from an embedding model?
    level: intermediate
    a: Inside a language model, each token starts with a vector, which the layers then adjust to its context. It is a step on the way to the next token. An embedding model is trained to give one vector for an entire passage, so that passages with related meaning end up close together. That second kind is what I store in a vector index for search.
deeper: [machine-learning/deep-learning/tokenization, machine-learning/deep-learning/embeddings]
---
Ask a strong model to write a sonnet about photosynthesis and it does. Ask how many times the letter "r" occurs in "strawberry", and for years many of them got it wrong.

How can something write poetry and stumble over spelling? The answer is in the very first step, before any intelligence is involved. **The model never sees your letters.**

## Cutting text into tokens

A computer works with numbers. So text is first cut into pieces, called **tokens**, and each piece has a number in a fixed list.

:::slides
title: From a sentence to numbers
nodes:
  t: doc 0,1.5 Your text
  k: service 4,1.5 Tokenizer
  n: queue 8,1.5 Numbers
  m: llm 12,1.5 Model
frames:
  - title: You write a sentence
    text: "“The bicycle is unrideable.”"
    links: ["t ~> k"]
  - title: The tokenizer cuts it up
    text: "Common words stay in one piece. Rare ones are split: `The`, ` bicycle`, ` is`, ` un`, `ride`, `able`, `.`"
    links: ["k ~> n: 7 tokens"]
  - title: Each piece becomes a number
    text: "The model receives something like 976, 52136, 382, 537, 9374, 543, 13. This is all that it will ever see of your text."
    links: ["n ~> m: 976, 52136, …"]
:::

Why pieces and not whole words? With whole words, the list would be endless, and any new word would be unknown. With single letters, every text would be very long, which makes it slow. Pieces are the compromise: **common things are short, and anything can be written**.

The list is made by a simple process that looks for letters and pieces that often occur together, and joins them. English is common in the training text, so English words are usually one token. Other languages, tables and rare names break into more pieces. The same sentence can need twice as many tokens in some languages, and so it costs twice as much.

And now the strawberry makes sense. The word arrives as one or a few numbers. Nothing in "number 73700" says how many r's it has.

:::sort
prompt: Easy or hard for something that sees tokens?
buckets: [Easy, Hard]
items:
  - {text: "Explain what “bittersweet” means", into: Easy, why: "Meaning is exactly what it has learned about each token."}
  - {text: "Reverse the letters of “bittersweet”", into: Hard, why: "It needs the letters, and those aren't visible."}
  - {text: "Rewrite a paragraph in a friendlier tone", into: Easy, why: "Tone is a matter of word choice, and words are what it handles."}
  - {text: "Add two 12-digit numbers in one go", into: Hard, why: "Digits are cut into odd groups. Give it a calculator."}
:::

## Numbers that carry meaning

The number of a token is only its place in a list. 976 says nothing about "The". So the first layer of the model swaps each number for a longer description: a list of hundreds or thousands of values, called an **embedding**.

Think of a map. Two numbers are enough to place a city, and cities that are close on the map are close in reality. An embedding does the same for meaning, only with many more directions than two.

:::diagram
title: A tiny map of meanings
caption: A real embedding has hundreds of directions or more. The idea is the same. Close together means similar.
nodes:
  a: doc 0,0 bicycle
  b: doc 2.6,0.5 bike
  c: doc 0.8,2 scooter
  d: doc 8,0.2 invoice
  e: doc 10.6,1 receipt
  f: doc 5,4 banana
links: ["a <-> b: close", "d <-> e: close"]
:::

Nobody writes these numbers by hand. The model learns them. During training, words that appear in similar surroundings are pushed towards similar positions. "Bicycle" and "bike" are found next to the same neighbours, such as *ride*, *wheel* and *helmet*, so they end up side by side.

Even the **directions** can mean something. In early models people found that the step from "king" to "queen" was nearly the same as from "man" to "woman".

:::quiz
questions:
  - q: "Why do “bike” and “bicycle” end up with similar embeddings?"
    options: ["They occur in similar surroundings", "They share letters", "Someone entered a list of synonyms", "They have neighbouring numbers in the token list"]
    answer: 1
    why: "The position comes from use, not from spelling. “Bike” and “bile” share more letters and are far apart."
  - q: "A text in another language needs twice as many tokens as the same text in English. What follows?"
    options: ["The model can't understand it", "It costs more and takes longer", "The answer will be wrong", "Nothing, tokens are free"]
    answer: 2
    why: "Price and speed are counted in tokens. Remember that when you estimate a product for several countries."
:::

## Why you'll use this directly

You could treat all of this as the model's private business, except for one thing. You can get embeddings for **whole passages**. A special *embedding model* reads a paragraph and returns one list of numbers for its meaning.

Now imagine you do that for each paragraph in your handbook. When a customer asks "can I send it back?", you turn the question into numbers as well and look for the **closest** paragraphs. You'll find the section called "Returns policy", although the two share no word.

This is **semantic search**, and it's the basis of the retrieval module. For now, keep the picture: *meaning becomes a position, and searching becomes looking around you.*

:::note
kind: warning
title: Close isn't the same as correct
text: "“You can return the item” and “You can't return the item” are close neighbours. They're about the same thing. An embedding tells you that a passage is on the topic, and not whether it gives the right answer."
:::

:::cards
title: Everyday puzzles, explained by tokens
items:
  - {front: "It miscounts letters", back: "It sees pieces, and not letters. Ask it to spell the word out first, or use code."}
  - {front: "A price in tokens surprises you", back: "Code, tables and some languages need more pieces for the same content."}
  - {front: "It mixes up two product codes", back: "Codes like BX-2281 and BX-2218 break into similar fragments. Check codes with ordinary code."}
  - {front: "It understands your typos", back: "The pieces still land close to the right meaning, and the surroundings do the rest."}
:::

:::think
prompt: |
  Kite searches its catalogue by meaning. A customer types “BX-2281”, the exact code of a brake pad, and gets several other brake pads, but not that one. What happened, and what would you do?
answer: |
  The code has no meaning that the embedding model could have learned. It's cut into fragments and lands somewhere near “product code for brakes”, just like all the others. Search by meaning is the wrong tool for exact codes. An old-fashioned keyword search finds it at once. The usual solution is to run both and merge the results, which is called hybrid search and gets a lesson of its own. The reverse also holds. For “something to stop squeaking when I brake”, keyword search finds nothing, and meaning wins.
:::
