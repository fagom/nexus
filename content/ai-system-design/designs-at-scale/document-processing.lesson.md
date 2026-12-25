---
title: "Design: processing millions of documents"
level: staff
minutes: 30
summary: Ten million files, from a clean PDF to a crooked fax. A model reads them faster than any person, and invents a number now and then that looks just like a real one. How you get both under control, the cost and the errors.
outcomes:
  - Send each page down the cheapest path that's good enough for it
  - Notice wrong values with rules, instead of trusting the model's confidence
  - Give people only the cases in which they make a difference
  - Improve and repeat a pipeline without paying for everything again
key_points:
  - Decide per page and not per document. Most pages don't need a large model.
  - A model doesn't make spelling mistakes. It makes plausible mistakes, and that's worse.
  - Every value needs its place on the page. Then checking takes seconds.
  - The document often checks itself, with totals, check digits and dates.
  - Everything will be processed again at some point. Build it so that this is boring.
references:
  - {kind: article, title: "Xerox scanners randomly alter numbers in scanned documents", url: "https://www.dkriesel.com/en/blog/2013/0802_xerox-workcentres_are_switching_written_numbers_when_scanning", source: David Kriesel, why: "The bad day of this lesson. From 2013, and more relevant today than it was then."}
  - {kind: article, title: "OCR cost per 1,000 pages, eight open-source engines", url: "https://imagetotable.ai/references/ocr-cost-per-1000-pages-benchmark", source: imagetotable.ai, minutes: 21, why: "Measured speed and cost of simple and large recognisers, on receipts. A provider's test, so read it with that in mind."}
  - {kind: code, title: Docling, url: "https://github.com/docling-project/docling", source: GitHub, why: "Open-source tool that turns PDFs, Word and more into structured text. Good for trying things out."}
  - {kind: paper, title: "DISCO: Document Intelligence Suite for Comparative Evaluation", url: "https://arxiv.org/abs/2603.23511", source: arXiv, why: "Which path is better for which kind of document."}
  - {kind: video, title: Building the Document Context Layer for AI Agents, url: "https://www.youtube.com/watch?v=RQi7x-navxU", source: AI Engineer, minutes: 21, why: "Jerry Liu of LlamaIndex on why documents are still difficult."}
interview:
  - q: How do you process 60 million pages without going broke?
    level: staff
    a: I sort per page. Whatever already contains digital text is read out directly, which costs practically nothing. Clear scans go to a small, fast recogniser. Only pages with tables, handwriting or a bad result go to a large model. The sorter's a small model that looks at a preview, and a check afterwards catches its mistakes and sends the page one level up. Before anything else I look for duplicates, because in old archives a third is often there twice.
  - q: The model reads 14.13 and it says 17.42 on the paper. How do you find that out?
    level: staff
    a: Not from the model's confidence, since that's high. I use what I know independently of the reading. Do the items add up to the total, does the check digit of the IBAN fit, is the date after the order? For important fields without such a rule, I let two different methods read, one classic and one with a language model, and compare. If they contradict each other, a person gets a crop of the image with both values. And I regularly measure random samples of the cases that no rule complained about.
  - q: A better model comes out. What happens to the ten million documents?
    level: staff
    a: First a comparison on a fixed set of checked documents, by document type. Then I reprocess only where it's worth it, so those types with a clear improvement and pages with low quality so far. The pipeline stores each step separately with a version, so I can start in the middle, for example at extraction, without recognising the text again. New results are put beside the old ones, differences are looked at as a sample, and then switched over. Corrections made by people are never overwritten.
---
An insurance company has a cellar. In it there are thirty years of contracts, expert reports, invoices and letters. Some of it is digital, a lot has been scanned, some of it crooked, with coffee stains and handwritten notes in the margin.

*"We'd like to be able to ask questions about it,"* they say. *"And please pull all the amounts, dates and names into a table. By the end of the month."*

Two years ago, that was a project with a hundred people. Today you send the pages to a model that can see, and get neat text back. In a test with ten pages, everybody's thrilled.

With ten **million** files, two new questions arise: what does it cost? And: how do you know that it's right? Ten minutes for you.

## 1. What are we building?

- **At the start:** 10 million files, around 60 million pages, in three days
- **After that:** 2 million new pages a day, ready within 10 minutes
- **Output 1:** clean text with structure, for search and assistants
- **Output 2:** fields such as amount, date, contract number, in a table
- Every value can be traced back to its place on the page
- Errors in amounts: under 1 in 1,000

We leave out the search on top of it (it's got its own lesson), and the signing of contracts.

The last requirement decides everything. Ask in the interview: **"What happens if a value's wrong?"** With a search, it's annoying. With a payment, somebody gets the wrong money.

## 2. The calculation

60 million pages in three days are **230 pages a second**.

How fast is one GPU? In a comparison from 2026 with receipts, a small, classic recogniser managed around 450 pages a minute, and a modern model that understands the image, 12. That's a factor of nearly forty.

- Everything with the small one: **31 GPUs** for three days
- Everything with the large one: **1,160 GPUs** for three days
- Everything through a strong general model's API, at an assumed 5 cents a page: **3 million dollars**

But what's in the cellar?

:::bars
title: 60 million pages, sorted by difficulty
unit: " %"
caption: "Assumed for this archive. Look at 1,000 random pages before you plan anything."
items:
  - {label: "Text is already in the file", value: 55}
  - {label: "Clear scan, running text", value: 30}
  - {label: "Tables, forms, multiple columns", value: 12}
  - {label: "Handwriting, very bad scans", value: 3}
:::

More than half doesn't need a GPU **at all**. 30 percent can be done by the small one. If only the remaining 15 percent go to the large one, that's 9 million pages, and at 5 cents 450,000 dollars instead of 3 million. Or some 170 GPUs of your own.

Now the other calculation. **99 percent correct per field** sounds very good. An invoice has 20 fields. 0.99 to the power of 20 is 82 percent. So almost **every fifth invoice** contains an error. For an invoice to be right 98 times out of 100, each field has to be right 999 times out of 1,000.

:::note
kind: insight
title: Two calculations, two halves of the design
text: |
  The first says: **sort by page**, or it'll be unaffordable. The second says: **recognition alone never gets there**, however good the model is. You need checks that know something the model doesn't. The remaining chapters are about these two sentences.
:::

## 3. The simple design

:::slides
title: The path of a page
nodes:
  b: blob 0,1.6 Original | unchangeable
  s: gateway 4.2,1.6 Sorter | per page
  a: worker 8.6,0 Read out
  k: worker 8.6,1.6 Small recogniser
  g: gpu 8.6,3.2 Large model
  p: guardrail 13,1.6 Check
  o: db 17.4,1.6 Results
frames:
  - title: Keep the original
    text: "The file's stored unchanged, under a fingerprint of its contents. If the same file comes a second time, that's noticed at once."
    links: ["b ~> s"]
    hot: [b]
  - title: Look briefly
    text: "A tiny model looks at a preview: digital, clear, table, difficult? This costs a fraction of a cent, and saves most of the budget."
    links: ["s ~> a", "s ~> k", "s ~> g"]
    hot: [s]
  - title: Everyone delivers the same
    text: "Three ways, one format: text blocks, each with its kind (heading, table, paragraph), reading order and **place on the page**."
    links: ["a ~> p", "k ~> p", "g ~> p"]
    hot: [a, k, g]
  - title: Not good enough? One level up
    text: "If the check finds nonsense, the page goes to the next stronger way. The sorter may make mistakes, as long as somebody notices."
    links: ["p ..> g: again"]
    hot: [p]
  - title: Finished
    text: "Text, fields, place, version and the way that was taken. All of it is needed later."
    links: ["p ~> o"]
    hot: [o]
:::

## 4. Deep dive 1: a hundred ways to fail

A pipeline for documents isn't difficult because of the 95 percent. It's the rest:

- A PDF with 11,000 pages. A page 4 metres long, a building plan.
- A password-protected file. A Word document with the extension `.pdf`.
- A file that crashes the reader **every time**.
- Digital text in the PDF, but wrong: the font has been garbled, and "Invoice" is read out as "Lqyrlfh". On the screen it looks perfect.

So the unit of work is **one page** and not one document. 11,000 pages then don't block a worker for hours, but become 11,000 small jobs. At the end, a counter notices when all of them are ready, and puts the document together.

:::sort
prompt: One page has failed. What happens next?
buckets: [Try again, One level up, Put aside]
items:
  - {text: "The model service answered with “too many requests”", into: Try again, why: "It isn't the page's fault. Wait, and then try again."}
  - {text: "The text read out consists of 40 percent unknown words", into: One level up, why: "Probably a garbled font. The image is fine, so let somebody look at the image."}
  - {text: "The file has crashed three different workers", into: Put aside, why: "A poison pill. If it keeps coming back, it stops the whole operation. Quarantine and a list for people."}
  - {text: "The large model stops in the middle of a table", into: One level up, why: "Too much on one page. Divide the table into sections and read these individually."}
  - {text: "The file's encrypted", into: Put aside, why: "No technology will help here. Somebody has to ask for the password."}
:::

And **nothing may disappear silently**. At the end the sum has to work out: files received = finished + put aside + in progress. Check this automatically, every hour. A pipeline that loses 0.1 percent of the pages and doesn't say so has lost 60,000 pages.

When the first big load runs, the new daily pages come too. Two queues: *today* takes precedence, *archive* takes the rest. Otherwise this morning's post is stuck for three days behind the cellar.

## 5. Deep dive 2: the plausible error

An old recogniser reads "l4,l3". You can see that it's wrong. A language model reads **"14.13"**, clean, in the right format, and in the original it says 17.42.

Language models predict what's **likely** to be there. That's precisely why they're so good with coffee stains, and precisely why they're dangerous with numbers. They repair what isn't broken.

And asking it "How sure are you?" doesn't help much. It's sure.

:::slides
title: The document checks itself
frames:
  - title: Read
    text: "The model has read an invoice. Everything looks good. Nothing's marked."
    viz:
      - {type: table, title: Invoice 4711, cols: [Item, Amount], cells: [["Labour", "120.00"], ["Material", "84.50"], ["Travel", "35.00"], ["Total", "289.50"]]}
  - title: Add it up
    text: "120 + 84.50 + 35 is 239.50, and not 289.50. One of the four values is wrong. The code doesn't know which one, but it knows **that**."
    viz:
      - {type: table, title: Invoice 4711, cols: [Item, Amount], cells: [["Labour", "120.00"], ["Material", "84.50"], ["Travel", "35.00"], ["Total", "289.50"]], tones: {"3,1": bad}}
  - title: Have it read again, differently
    text: "The small recogniser reads the same four places. Three times the same, once different: 239.50. This fits the sum too."
    viz:
      - {type: table, title: Two readings, cols: [Item, Model, Recogniser], cells: [["Labour", "120.00", "120.00"], ["Material", "84.50", "84.50"], ["Travel", "35.00", "35.00"], ["Total", "289.50", "239.50"]], tones: {"3,1": bad, "3,2": done}}
  - title: Decided
    text: "Two independent signals agree. The value is corrected, with a note about why. Without agreement, it'd have gone to a person."
    viz:
      - {type: table, title: Invoice 4711, cols: [Item, Amount], cells: [["Labour", "120.00"], ["Material", "84.50"], ["Travel", "35.00"], ["Total", "239.50"]], tones: {"3,1": done}}
:::

What else does a document know about itself?

- **Check digits** in bank account numbers, tax numbers, barcodes
- **Order:** the invoice doesn't come before the delivery
- **Master data:** does this supplier exist? Does their number match the name?
- **Repetition:** the amount's also in the letter, in words: "two hundred and thirty-nine"
- **History:** this supplier has never been over 500 euros. Today it's 50,000?

For all fields **without** such a rule, two different methods read independently of one another. The important word is *different*. Two language models like to make the same mistake.

:::quiz
questions:
  - q: "Why isn't the model's own statement of confidence enough?"
    options: ["It's stated in percent", "It costs extra", "With plausible mistakes, the model's just as confident as with correct readings", "It's only available in English"]
    answer: 3
    why: "Confidence measures how likely the text is, and not whether it's on the paper. You need a source that's independent."
  - q: "Which is the best second reading for a number?"
    options: ["The same model again, with a higher temperature", "A classic recogniser that sees characters and doesn't guess any meaning", "A longer prompt", "The same model with a more polite request"]
    answer: 2
    why: "Its mistakes are of a different kind. If two different methods agree, chance is unlikely."
:::

## 6. Deep dive 3: people, but the right way

One percent of 2 million pages a day is 20,000 cases. If a person needs a minute for each, that's 40 people. So the question isn't *whether* people check, but **what** and **how quickly**.

**Quickly:** don't show the document, but the crop. On the left the piece of the image, on the right the value, and the cursor's already in the field. A key for "right". Then it takes three seconds instead of sixty. That's only possible because we've saved the place of every value.

**The right ones:** sort by *probability of an error × damage*. A doubtful amount of 80,000 euros comes before a doubtful postcode.

**And the uncomfortable part:** people who see "right" a hundred times press "right" the hundred and first time as well. So mix in known wrong cases from time to time. Whoever misses them needs a break, not a telling-off.

Each correction is worth gold, twice. It repairs this document, and it's a test case for the next version. If corrections pile up for one supplier, then an example for exactly this form is missing in the prompt.

:::order
prompt: "You're starting with a new type of document, “expert reports”. In which order do you go about it?"
items:
  - Look at 50 real ones yourself
  - Define with the specialists what each field means exactly
  - Have two people fill in 200, and discuss the differences
  - Build the extraction, and compare with the 200
  - Start with everything being checked by a person
  - Reduce the checking field by field, as soon as the numbers allow it
why: "The second step saves the most. “Date of the report”: written, signed or received? If people disagree, no model can be right."
:::

## 7. Doing everything again

In half a year there'll be a better model. Or you'll notice that one field was wrongly defined. Then the pipeline runs again. If you haven't prepared for that, you pay for everything twice.

So save the result of each **step** separately, with a key: *fingerprint of the page + step + version*. If you only change the extraction, recognition stays valid. If only the prompt for invoices changes, contracts aren't touched.

New results go **beside** the old ones. Then you compare: where do the two differ? 50 of those differences, looked at by a person, tell you more than any overall score. Then switch over, type by type.

And one iron rule: **what a person has corrected isn't overwritten by a machine.** Otherwise the same error comes back, and with it a very angry phone call.

## 8. The bad day

Summer 2013. David Kriesel, a computer scientist from Germany, and others scan a building plan and print it again. There's an area written in each room. In the copy, some of these areas are **wrong**. They only notice because a large room suddenly has a smaller number than the little one next to it.

It wasn't a language model. It was a **copier**. Devices from Xerox's WorkCentre series saved storage by looking for similar patches in the image, and storing them only once. If a 6 looked enough like an 8, then an 8 was printed. Perfectly sharp. In the right font.

The error had been in there for **eight years**, in devices that had been sold in huge numbers. Construction plans, invoices, medical documents. Nobody had noticed, as the copies **looked good**. If they'd been blurred, somebody would have checked.

:::think
prompt: |
  Replace "copier" with "AI pipeline", and you've got the most dangerous scenario of this lesson: for months, a small share of the numbers is wrong, and everything looks clean. How would you notice it in **your** design? And when you've noticed it: how do you find out which of the 40 million pages processed are affected?
answer: |
  **Noticing.** The rules from deep dive 2 only find errors in fields that have a rule. For everything else you need a **random sample of cases that nobody has complained about**: 200 values a day, checked by a person against the image, across all types. That's an hour's work. With an error rate of 1 percent, you find two a day, and after a week you know it for certain. In addition, watch the *share* of cases in which the two methods disagree. If it jumps after a release, something's happened, even if you don't know what.

  **Limiting it.** Now it pays that with each value it says which way, which version and which place it came from. "All the pages that went through the small recogniser in version 3.2, with a scan resolution under 200 dpi" is then a query and not a research project. These are processed again, and compared with the old ones. The differences go to the customers, with a list: this number was wrong, this is the right one.

  **And the original.** Everything can be repaired as long as the untouched original is there. Those who'd thrown away the paper after copying had nothing left. So: never replace the original with the processed version, not even "to save storage".
:::

## 9. The interviewer changes the task

:::cards
title: Think first, then turn over
items:
  - {front: "\"The result's needed within two seconds, while the customer's taking a photo.\"", back: "No queue, but one page and a fast model. The biggest gain is **before** sending: the phone checks sharpness and edges, and asks for a new photo at once. And fields that aren't certain are simply shown to the customer: \"Is it 239.50?\" The best checker is the person who's holding the paper."}
  - {front: "\"The documents contain health data.\"", back: "Processing in the right region, no content in logs, access only for the case concerned. The human check is the leak that's easily forgotten: people see crops. So show only the one field, without the name beside it. And clarify whether an external model may be used before the first test, and not after."}
  - {front: "\"Contracts of 300 pages, with references to one another.\"", back: "Now a page is too small as a unit. First read page by page, then an outline of the document (clauses, annexes, definitions), and extract with the relevant sections. \"The deadline from clause 4.2, unless annex C applies\" needs both places. Give both as the source."}
  - {front: "\"Somebody is sending forged invoices.\"", back: "A different question: not *what does it say?* but *is it genuine?* Signs are changed bank details for a known supplier, a file edited with an image program, amounts just below an approval limit. This belongs in a separate check before payment. And in documents there may be text aimed at your model, in white on white. It's data, never an instruction."}
  - {front: "\"Do it for a tenth of the price.\"", back: "Measure where the money goes. Usually it's the large model, for pages that didn't need it. Improve the sorter, take out duplicates, use the night at batch prices, and cut only the table out of a page. And ask which fields anybody **uses**. In most projects, a third of them are never looked at."}
:::

## 10. What does each level sound like?

:::compare
title: "\"How accurate is your pipeline?\""
tabs:
  - label: Senior
    text: |
      "97 percent, measured on 500 documents. With a better model we'd reach 98."

      A number is good. But 97 percent of what?
  - label: Staff
    text: |
      "Per field and type. Amounts in invoices: 99.9, since they have to add up. Dates in letters: 96, there's no rule there, so a person checks the doubtful ones. More important to me is a different figure: of the errors, how many do we notice ourselves? At present 90 percent. I'm working on the other 10, not on the average."

      Separates errors that are noticed from those that aren't.
  - label: Principal
    text: |
      "Accurate enough for what? For the search, 95 is sufficient. For payments, 99.9 isn't, if the wrong amount's a million. I'd set a limit per use: up to 500 euros automatically, above that two readings, and above 50,000 always a person. Then I can tell the management in euros what an error costs us per year, and what a further check costs. That's a decision they can make."

      Translates accuracy into money, and gives the decision to those it belongs to.
:::

:::quiz
questions:
  - q: "Why is the unit of work a page and not a document?"
    options: ["Documents with thousands of pages would otherwise block everything, and one bad page would hold up the whole", "Pages are more beautiful", "Models can't read more than one page", "It's a standard"]
    answer: 1
    why: "Small jobs can be distributed, repeated and sent on different paths individually."
  - q: "99.5 percent correct per field, 20 fields. How many invoices are completely right?"
    options: ["99.5 percent", "95 percent", "About 90 percent", "50 percent"]
    answer: 3
    why: "0.995 to the power of 20 is about 0.90. Errors add up over the fields, just as they do over steps with agents."
  - q: "Which sample uncovers errors that no rule has noticed?"
    options: ["Only the cases that were complained about", "Only the most expensive ones", "The first 200 of the day", "A random selection from what counts as correct"]
    answer: 4
    why: "Random, and from the supposedly good cases. That's where nobody else is looking."
:::

## 11. Now you

45 minutes, aloud. Then tick off:

- Did I ask what a wrong value causes?
- Does the cheapest path that's sufficient get used for each page?
- What notices a wrong number that looks right?
- Can every value be shown on the page?
- Do received and finished add up, automatically?
- What do I need to pay again if a better model comes out?

:::video
youtube_id: RQi7x-navxU
title: "Building the Document Context Layer for AI Agents — Jerry Liu, LlamaIndex"
channel: AI Engineer
minutes: 21
why: "Shows the difficult cases with real pages. Consider for each which path you'd have taken."
:::
