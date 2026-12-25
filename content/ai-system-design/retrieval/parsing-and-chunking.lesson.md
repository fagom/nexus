---
title: Parsing and chunking
level: intermediate
minutes: 13
summary: The unglamorous part that decides everything. Turning messy files into passages that make sense on their own.
outcomes:
  - Choose a way to read PDFs, tables and scans
  - Cut documents along their own structure
  - Repair passages that lost their context
key_points:
  - Look at what your parser produced. With your own eyes, for twenty files.
  - Cut where the document has a seam, and not after a fixed number of words.
  - A passage must make sense alone. Give it its title and its surroundings.
  - There's no perfect size. Test two or three on your own questions.
references:
  - {kind: article, title: Evaluating chunking strategies for retrieval, url: "https://www.trychroma.com/research/evaluating-chunking", source: Chroma, minutes: 25, why: "Measures many strategies on the same data. A simple one does surprisingly well."}
  - {kind: article, title: Contextual retrieval, url: "https://www.anthropic.com/engineering/contextual-retrieval", source: Anthropic Engineering, minutes: 15, why: "Adding a sentence of context to each passage cut failed searches by about half in their tests."}
  - {kind: paper, title: "ColPali: efficient document retrieval with vision language models", url: "https://arxiv.org/abs/2407.01449", source: Faysse and others, minutes: 30, why: "The other way. Don't read the page as text at all, search the picture of it."}
interview:
  - q: How do you choose the size of a chunk?
    level: intermediate
    a: I start from the structure and not from a number. A section with its heading is a natural unit, usually between 200 and 800 tokens. Very long sections are split at paragraphs, and tiny ones joined. Then I test on real questions, because small passages are found more precisely while large ones carry more context. If I need both, I search in small pieces and give the model the entire section around the hit.
  - q: Half of your documents are scanned PDFs with tables. What's your plan?
    level: advanced
    a: Ordinary text extraction finds nothing in a scan and destroys tables. I'd send those pages to a vision model that returns Markdown and keeps the tables. That costs more for each page but happens only once. I'd keep the page image and its position, so users can see the original. And I'd check a sample by hand, digit by digit, since a misread number in a table is the worst kind of mistake.
deeper: [rag/chunking]
---
A company builds an assistant for its price lists. The answers are wild. The team tries another model, another prompt, another database. After three weeks somebody opens the file of extracted text and finds this:

```text
Model A Model B Model C 129 149 199 in stock on request 14 days
```

That was a table once. Which price belongs to which model? The model has no idea, and neither do you.

**What is broken here can't be repaired later.** So this lesson, the least exciting of the module, may be the most important.

## First, read properly

Documents were made for eyes. A PDF contains no "table" or "heading", only instructions of the kind "put this letter at this spot". Whoever reads out the text has to guess the rest.

:::compare
title: Three ways to read a file
tabs:
  - label: Extract the text
    text: |
      Take the letters out of the file.

      **Good for** web pages, Word files and simple PDFs. Quick and nearly free.

      **Fails with** two columns, tables, and scans, which contain no letters at all.
  - label: Understand the layout
    text: |
      A tool recognises columns, tables and headings, and produces clean Markdown.

      **Good for** most business documents. There are several open tools and cloud services.

      **Costs** a little for each page.
  - label: Let a model look at it
    text: |
      A vision model gets the page as a picture and writes down what's there.

      **Good for** scans, forms, complicated tables and charts.

      **Costs** the most, and it may invent something, so check the numbers.
:::

You don't have to choose one for everything. Take the cheap way for simple files, and the expensive one for the pages where it fails.

:::note
kind: tip
title: The best half hour of the project
text: "Take twenty of your files at random. Put the extracted text next to the original and read. You'll find headers repeated on each page, footnotes in the middle of sentences, and tables like the one above. No measurement replaces this."
:::

## Then, cut sensibly

A 60-page manual is too large for one search hit. So it's cut into passages, called **chunks**. The simplest way is to cut after every 500 tokens. The result looks like this:

> *…is only possible if the seal is intact. This does not apply to*

> *helmets, which are excluded from return for reasons of hygiene…*

The first piece allows something, and the second takes it back. If the search finds only the first, the answer is wrong, **with a correct source**.

Better: cut where the author already did. Sections, headings and paragraphs are seams.

:::slides
title: The same page, cut twice
nodes:
  d: doc 0,1.5 Returns policy | one page
  a: doc 5,0 Piece 1
  b: doc 5,3 Piece 2
  q: user 10,1.5 Worn helmet?
frames:
  - title: Cut by length
    text: The cut falls in the middle of a sentence. The rule is in piece 1 and its exception in piece 2.
    links: ["d ~> a: 500 tokens", "d ~> b: 500 tokens"]
  - title: The search finds only half
    text: Piece 1 is a very good match for “return”. Piece 2 comes sixth. The model reads only that returns are possible, and says so.
    links: ["a ~> q: yes, if sealed"]
  - title: Cut by section
    text: Now piece 2 is the whole section “Helmets and clothing”, with its heading. Rule and exception are together.
    links: ["d ~> a: §3 General", "d ~> b: §4 Helmets"]
  - title: The search finds the right thing
    text: The heading alone matches the question.
    links: ["b ~> q: no, hygiene"]
:::

### How big?

The usual range is 200 to 800 tokens. Small pieces are **found more precisely**, since they're about one thing. Large ones **carry more context**. You can have both: search in small pieces, and when one is found, give the model the **entire section** around it.

Some people let neighbouring pieces overlap a little. That helps with cutting by length. If you cut along the structure, it brings hardly anything.

:::quiz
questions:
  - q: "What's the most important property of a good passage?"
    options: ["It has exactly 512 tokens", "It overlaps with its neighbours by 20%", "It contains many keywords", "Someone who reads only this passage can understand it"]
    answer: 4
    why: "That's how the model will read it: alone, without the pages before it."
  - q: "A price list is one table with 400 rows. How do you cut it?"
    options: ["After every 500 tokens", "Not at all", "Each group of rows together with the header row", "One cell each"]
    answer: 3
    why: "Without the column names, a row is only a line of numbers. Repeat the header in each piece. For exact lookups, a real database table is even better."
:::

## Give it back its context

Even a well-cut passage has lost something. *"The deadline is extended to 60 days in this case."* Which deadline? Which case? It was clear on the page, because the heading said "Orders before Christmas".

The remedy is simple: **write the context in front of it** before you store it.

```text
Kite Returns Policy (EU, valid from 1 November 2026) › Orders before Christmas
The deadline is extended to 60 days in this case.
```

The title and the headings cost nothing, and often they're enough. If the documents are untidy, let a small model write one sentence for each passage: "This is from … and it's about …". Anthropic measured this method in 2024. Together with keyword search, it **cut failed searches by about half**.

Then store a few facts next to the text: source, page, date, language, country, and who may read it. You'll need them for filters and for the link to the original.

:::sort
prompt: Will this passage work on its own?
buckets: [Works alone, Needs context]
items:
  - {text: "“As mentioned above, this doesn't apply to the second group.”", into: Needs context, why: "Nothing in it can be understood without the page before."}
  - {text: "“Helmets can't be returned once the seal is broken.”", into: Works alone, why: "One complete rule in one sentence."}
  - {text: "“Q3: 14.2, Q4: 16.8”", into: Needs context, why: "Of what, in which year, in which unit?"}
  - {text: "“Kite ships to all EU countries. Delivery takes 3 to 5 working days.”", into: Works alone, why: "It names who and what."}
:::

## Keep the way back

For each passage, remember where it came from: file, page and position. You'll need it three times. For the **link** to the source. For **updates**, when the file changes and all its old passages must go. And for the day when you improve your parser and have to read everything again.

That day will come. So keep the original files, and build the reading step in such a way that you can repeat it for everything overnight.

:::order
prompt: Put the way from file to index in order.
items:
  - Read the file and recognise headings and tables
  - Remove repeated headers and page numbers
  - Cut along the sections
  - Put title and heading in front of each passage
  - Store it with source, date and access rights
why: "Clean before you cut, or the page numbers end up in the passages. And add the context before anything is indexed, because the search works with that text."
:::

:::think
prompt: |
  Kite's repair manuals consist mainly of drawings with numbered arrows and short captions. Text extraction gives you “3 → 5 Nm”. What would you do?
answer: |
  The information is in the picture, so work with the picture. One way is to let a vision model describe each page in words: “Drawing of the front brake; screw 3 is tightened to 5 newton metres”. This text goes into the index, and the page image is stored with it. When the page is found, the model gets both the description and the image, and the customer sees the drawing itself, which they'd want anyway. A second way is to index the page images directly with a model made for that. In both cases, check the numbers in a sample by hand. A wrong torque on a brake isn't a cosmetic problem.
:::
