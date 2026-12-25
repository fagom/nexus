## 1
### The answer was in the index

An insurance company has built a RAG assistant for its call centre agents, over about 4,000 policy documents and wiki pages. An agent with a customer on the line asks:

> What is the waiting period for cataract surgery on the Gold plan?

The assistant says it couldn't find that. The agent puts the customer on hold, opens the PDF and finds it in forty seconds. **It is on page 14.** It was indexed.

An engineer pulls up what was stored from page 14. These are two consecutive chunks:

```
chunk 211
──────────────────────────────────────────────
...pre-existing conditions are covered after
36 months. The following procedures are subject
to a specific waiting period on the Gold plan:
hernia repair, joint replacement and catar

chunk 212
──────────────────────────────────────────────
act surgery, for which the waiting period is
24 months from the date of first enrolment.
Maternity benefits are described in Section 9...
```

**The sentence was cut in half, in the middle of the word "cataract".** Chunk 211 mentions the Gold plan and doesn't contain the answer. Chunk 212 contains *24 months* and doesn't contain *Gold* or *cataract.* **Neither one answers the question, so neither one was retrieved.**

### Why there are pieces at all

The fix will be to cut better. But it is worth being clear first about why we cut. Three reasons:

1. **Precision of search.** A chunk is found by its embedding, which is one vector summarising the whole chunk. **A vector for a 60-page policy is an average of a hundred topics**, and matches no specific question well
2. **Room in the prompt.** You will send the model perhaps five results. Five paragraphs fit easily. Five policy documents don't
3. **Focus for the model.** Given one relevant paragraph, a model answers well. Given forty pages in which the paragraph is buried, it answers less well

So documents must become pieces of a few hundred words. **Splitting documents into retrievable pieces is called chunking.**

### The naive version

This is what produced chunks 211 and 212, and it is what many first implementations do:

```python
def chunk(text, size=1000):
    return [text[i : i + size]
            for i in range(0, len(text), size)]
```

Every 1,000 characters, cut. **It has no idea what a word is**, let alone a sentence, a heading or a table. It will cut wherever character 1,000 happens to fall.

### Why this stage deserves care

There is a property of chunking that should change how much attention you give it: **it happens first, and everything else operates on its output.**

```
parse ──▶ CHUNK ──▶ embed ──▶ search ──▶ rerank ──▶ generate
            │
            └─ if the answer is destroyed here,
               nothing to the right can recover it
```

- A better **embedding model** produces a better vector of a broken chunk
- A better **search** ranks broken chunks
- A **reranker** reorders broken chunks
- A better **LLM** reads broken chunks

It is like photocopying a document that was torn in half before it went into the machine. **No amount of resolution helps.** Teams regularly spend a month trying models and prompts for a problem that was created in a ten-line splitting function.

### The ways a cut goes wrong

Before designing a good splitter, collect the failures. Each of these is from a real kind of document:

| The cut | What is stored | Effect |
|---|---|---|
| Mid-sentence | *"...waiting period is"* / *"24 months..."* | **Neither half answers** |
| Heading separated from its text | Chunk A ends with *"Gold plan"*. Chunk B has the terms | **B doesn't say which plan it is about** |
| Through a table | Half the rows, and no column headers | *"24 \| 12 \| 36"*. Numbers of what? |
| An exception separated from its rule | *"Dental is covered."* / *"...except cosmetic procedures."* | **A confident wrong answer** |
| Two topics in one chunk | The end of maternity and the start of claims | The vector matches neither topic well |

The fourth is the worst, because **it doesn't produce "I don't know". It produces "yes, that's covered"** to a customer who is about to book a procedure.

### Look at your chunks

The most valuable habit in this lesson costs five minutes. **Before tuning anything, read thirty random chunks from your index.**

```python
import random

for c in random.sample(chunks, 30):
    print("─" * 50)
    print(c.text)
```

Ask of each one: **if I were handed only this, would I know what it is about and could I use it to answer a question?** Teams that do this once usually find something alarming, such as that 8% of their index is page footers.

### Reading the diagram

One box: **PDFs + wiki, 4,000 docs.** The lesson builds the pipeline to its right: a parser, a splitter, a header and an index. Before you read on, open any long document you have and decide where you would cut it by hand, and **write down the rule you used.** You'll probably have reinvented step 3.

### What an interviewer will push on

*"Why does chunking matter in a RAG system?"* Chunks are the unit of retrieval. If an answer is split across chunks, or a chunk lacks the context that identifies what it's about, it won't be retrieved or will be misread, and no downstream component can recover it. I'd inspect actual chunks and measure retrieval recall before tuning models or prompts.

> **New words**
> - **Chunking:** splitting documents into passages that are indexed and retrieved individually.
> - **Chunk:** one such passage.

### Check yourself

**1. A chunk reads "This benefit is capped at ₹50,000 per year." What is wrong with it as a retrievable unit?**
It doesn't say which benefit or which plan, so it is unlikely to be found by a specific question and could be misapplied if it is.

**2. Would a better embedding model have fixed the cataract question?**
No. The answer was split across two chunks, so no single chunk contained it.

## 2
### Before you cut, you have to read

A splitter works on text. **But the insurer's documents aren't text. They are PDFs**, and there is a surprise waiting here for anyone who hasn't worked with them.

### A PDF doesn't know it contains paragraphs

A PDF is a set of instructions for drawing a page. Roughly:

```
put "Waiting"      at x=72,  y=690
put "periods"      at x=121, y=690
put "24"           at x=410, y=652
put "months"       at x=428, y=652
put "Cataract"     at x=72,  y=652
draw a line from   (70,665) to (520,665)
put "Page 14"      at x=500, y=30
```

**There is no heading in there, no table and no reading order.** You see a table because your eyes assemble one. A program has to work it out.

### What naive extraction does

Take page 14, which looks like this on screen:

```
4.3  Specific waiting periods

  Procedure           Silver     Gold
  ─────────────────────────────────────
  Cataract surgery    36 mo      24 mo
  Hernia repair       24 mo      12 mo
  Joint replacement   48 mo      36 mo

Gold Health Plan · Policy wording v7 · Page 14
```

Run a basic text extractor on it and a plausible output is:

```
4.3 Specific waiting periods Procedure Silver Gold
Cataract surgery Hernia repair Joint replacement
36 mo 24 mo 48 mo 24 mo 12 mo 36 mo Gold Health
Plan · Policy wording v7 · Page 14
```

Read it and try to answer: **what is the waiting period for cataract surgery on the Gold plan?** It was read column by column, and the numbers have come apart from their rows. **24 appears twice, for different things.** A model given this text will answer confidently, and has a good chance of saying 36.

And note the last line. **That footer appears on all 60 pages**, so it will be embedded into dozens of chunks and match any query containing the words *Gold Health Plan.*

### What we want

A **layout-aware** parser looks at positions, fonts and lines to recover the structure, and emits something like Markdown:

```markdown
## 4.3 Specific waiting periods

| Procedure         | Silver | Gold  |
|-------------------|--------|-------|
| Cataract surgery  | 36 mo  | 24 mo |
| Hernia repair     | 24 mo  | 12 mo |
| Joint replacement | 48 mo  | 36 mo |
```

**Now the answer is unambiguous**, the heading is marked as a heading, which the splitter will need, and the footer is gone.

### Four things to preserve

This is the checklist for evaluating any parser:

1. **Headings, with their levels.** They say what the following text is about, and they are the natural places to cut
2. **Tables, as tables.** Rows with their column headers
3. **Reading order.** Two-column pages read down the first column, then the second
4. **What to remove.** Running headers, footers, page numbers and watermarks

And one thing to keep on the side: **the page number of each element**, as metadata, so that a citation can open the PDF at page 14.

### What to use

You don't write this. The options, roughly in order of cost:

| Approach | Examples | Good for | Watch for |
|---|---|---|---|
| Basic text extraction | `pypdf` | Simple, single-column text | **Tables and columns** |
| Layout-aware libraries | Docling, Unstructured | **Most business documents** | Unusual layouts |
| Cloud document AI | Textract, Azure Document Intelligence | Forms, scans at volume | Cost, and data leaving your network |
| **A vision model** | Send the page image to a multimodal LLM and ask for Markdown | **Messy, important pages** | Cost per page, and **it can misread a digit** |

A common and sensible production design uses two tiers: **a fast parser for everything, and the expensive one only for pages where the fast one looks wrong**, for example pages with many numbers and no detected table.

### Scans

A good share of an insurer's documents will be **photographs of paper.** Those contain no text at all, and need **OCR**, optical character recognition, first. It is worth detecting explicitly:

```python
def needs_ocr(page_text):
    return len(page_text.strip()) < 40
```

Without that check, **a scanned policy parses to nothing, produces no chunks and is silently missing from the index.** Nobody notices until an agent can't find it.

### It's a pipeline, so treat failures as data

Run over 4,000 documents, some parses will fail or be bad. Emit a few numbers per document and look at the outliers:

```python
def report(doc, pages):
    return {
        "doc": doc.id,
        "pages": len(pages),
        "empty_pages": sum(not p.text for p in pages),
        "tables": sum(len(p.tables) for p in pages),
        "chars_per_page": mean(len(p.text) for p in pages),
    }
```

Sort by `empty_pages` and by `chars_per_page`, and open the worst twenty. **It is the fastest way to find the folder of scans or the vendor template that breaks your parser.**

### Markdown and HTML sources are easier

The wiki pages in the corpus already know their own structure, so keep it: convert HTML to Markdown, preserving headings, lists, tables and code blocks, and drop the navigation. **If you have a choice between indexing the PDF export of a page and the page itself, always take the page.**

### Reading the diagram

The second box: **layout-aware parser, headings · tables.** Those two words in the label are the two things that basic extraction loses and that matter most. For each, give one question from a call centre agent that would be answered wrongly if it were lost.

### What an interviewer will push on

*"How do you handle PDFs with tables in a RAG pipeline?"* I'd use a layout-aware parser that outputs tables with their headers intact, typically as Markdown, strip repeated headers and footers, detect scanned pages and OCR them and keep page numbers for citations. Difficult pages can go to a vision model. I'd monitor parse quality per document, because failures are otherwise silent.

> **New words**
> - **Layout-aware parsing:** extracting text from a document using its visual structure, to recover headings, tables and reading order.
> - **OCR:** optical character recognition, reading text from images of pages.

### Check yourself

**1. The assistant keeps answering premium questions with numbers from the wrong plan. The source is a PDF with a three-column price table. What do you inspect first?**
The parsed text of that page. The table has probably been flattened, separating the numbers from their column headers.

**2. A batch of 300 older policies produces zero search hits for anything. What is a likely cause?**
They are scanned images with no text layer, so parsing produced nothing. They need OCR.

## 3
### Cut where a person would

We have clean text with its structure. Now the splitting. And there is a very good heuristic for doing it, which you already possess.

**Imagine you had to cut this document up with scissors, so that a colleague could answer questions using one piece at a time.** You would never cut mid-sentence. You would prefer not to cut mid-paragraph. You would cut between sections whenever you could. And you would keep a table in one piece.

That is the algorithm.

### Split on the biggest boundary that works

It is usually called **recursive splitting**, and it works down a list of separators, from most to least natural:

1. Try to split at **section headings.** If a section is small enough, it is a chunk. Done
2. If a section is too big, split it at **paragraph breaks**
3. If a paragraph is too big, split it at **sentence ends**
4. Only if a single sentence is too big, split at words

```python
SEPARATORS = ["\n## ", "\n### ", "\n\n", ". ", " "]

def split(text, max_tokens=600, level=0):
    if count_tokens(text) <= max_tokens:
        return [text]

    sep = SEPARATORS[level]
    chunks, current = [], ""
    for part in text.split(sep):
        candidate = current + sep + part if current else part
        if count_tokens(candidate) <= max_tokens:
            current = candidate
            continue
        if current:
            chunks.append(current)
        if count_tokens(part) <= max_tokens:
            current = part
        else:
            chunks += split(part, max_tokens, level + 1)
            current = ""
    if current:
        chunks.append(current)
    return chunks
```

About twenty lines. Libraries have polished versions, such as LangChain's `RecursiveCharacterTextSplitter` and LlamaIndex's node parsers, **and it is worth having written it once so that you know what they do.**

### See the difference

The same page 14, both ways:

```
EVERY 1,000 CHARACTERS                STRUCTURE-AWARE

┌────────────────────────┐            ┌────────────────────────┐
│ ...covered after 36    │            │ ## 4.2 Pre-existing    │
│ months.                │            │ conditions             │
│ ## 4.3 Specific wait   │            │ ...covered after 36    │
└────────────────────────┘            │ months.                │
┌────────────────────────┐            └────────────────────────┘
│ ing periods            │            ┌────────────────────────┐
│ | Procedure | Silver | │            │ ## 4.3 Specific        │
│ | Cataract  | 36 mo  | │            │ waiting periods        │
│ | Hernia    | 24 m     │            │ | Procedure | S | G  | │
└────────────────────────┘            │ | Cataract  | 36| 24 | │
┌────────────────────────┐            │ | Hernia    | 24| 12 | │
│ o   | 12 mo |          │            │ | Joint     | 48| 36 | │
│ | Joint     | 48 mo |  │            └────────────────────────┘
└────────────────────────┘
```

On the right, **the question about cataracts is answered by one chunk that contains the heading, the column names and the row.**

### Things that must not be cut

Some blocks should be treated as atoms, even if they exceed the usual size a little:

- **Tables.** If one is genuinely too long, split it by rows **and repeat the header row in every piece**
- **Code blocks.** Half a function is useless
- **A list together with its introducing sentence.** *"The following are not covered:"* must stay with the list. **Separated from that line, a list of exclusions reads as a list of benefits**
- **A question and its answer**, in an FAQ

### How big?

A starting point that works for most prose: **300 to 600 tokens**, which is roughly two to five paragraphs.

The reasoning behind the range: below about 100 tokens, chunks often lack enough context to be understood. Above about 1,000, a chunk usually covers several topics and its embedding becomes a blur. **Between those, tune by measurement**, which is step 5.

And check the hard limit: **embedding models have a maximum input length.** Some silently truncate beyond it, so the end of a long chunk is never represented in its vector at all.

### Overlap

The label in the diagram says **80 overlap.** Here is what that is for.

Even with good boundaries, an idea sometimes spans one:

> *...Claims for day-care procedures are settled within 7 days.* **[cut]** *This does not apply where the hospital is outside the network, in which case settlement takes 30 days...*

The second chunk begins with *This.* **This what?** So the standard mitigation is to let each chunk repeat the last bit of the previous one, typically 10 to 15%.

```
chunk 1   ████████████████████████
chunk 2                    ████████████████████████
chunk 3                                       ████████████████
                           └──┘               └──┘
                          overlap            overlap
```

```python
def with_overlap(chunks, tokens=80):
    out = [chunks[0]]
    for prev, cur in zip(chunks, chunks[1:]):
        out.append(last_sentences(prev, tokens) + " " + cur)
    return out
```

Overlap costs some storage and produces near-duplicate search results, so deduplicate after retrieval. **It is a patch for boundaries and not a substitute for choosing them well.** When splitting cleanly on sections, you may want none.

### What about "semantic chunking"?

You will see this proposed: embed every sentence and cut wherever the meaning shifts sharply. **It is a reasonable idea, it costs far more to run and in published comparisons its gains over good structural splitting are inconsistent.** For documents that have headings, the author has already marked where the topics change. Try it for text with no structure at all, such as call transcripts.

Match the unit to the source:

| Source | Natural chunk |
|---|---|
| Policy document | A section |
| FAQ | **One question with its answer** |
| Support ticket | The problem and the resolution, together |
| Code | A function or class |
| Call transcript | A few minutes, split at speaker turns |
| Spreadsheet of products | **A row, rendered with its column names** |

### Reading the diagram

The third box: **structure-aware splitter, ≤600 tokens · 80 overlap.** Read each part of the label and say what problem it answers: why *structure-aware*, why an upper bound and why any overlap. Then apply it by hand to a 1,500-token section that contains three paragraphs and a table.

### What an interviewer will push on

*"How would you chunk a corpus of policy documents?"* Recursively on structure: headings first, then paragraphs, then sentences, targeting roughly 300 to 600 tokens, with tables and lists kept whole and a small overlap where boundaries fall inside a section. FAQs I'd split per question. Then I'd validate the choices with recall@k on a set of real questions.

> **New words**
> - **Recursive splitting:** splitting on the largest structural separator that yields pieces under the size limit, falling back to smaller separators as needed.
> - **Overlap:** repeating the end of one chunk at the start of the next.

### Check yourself

**1. A section has a 40-row table that exceeds the chunk limit. How do you split it?**
By rows, repeating the header row at the top of each piece so every chunk still says what the columns mean.

**2. A chunk begins "The following treatments are excluded" and the list itself is in the next chunk. What rule was violated?**
An introducing sentence and its list should be kept together.

## 4
### "It increased by 4%"

The splitter is working nicely. Then you read a sample of its output and find this chunk, **perfectly cut, on clean boundaries**:

> The premium for this band increased by 4% over the previous year, and the co-payment was reduced to 10%.

Now answer: **which premium? Which band? Which plan? Which year?**

You can't. In the original document this paragraph sat under *Gold Health Plan › 2026 revision › Senior citizens (61–70)*, **and every fact needed to understand it was in the headings above it.** Cut away from them, it is orphaned.

### Why it hurts twice

First, **it won't be found.** An agent asks *"what's the co-pay for seniors on Gold in 2026?"* The chunk contains neither *senior* nor *Gold* nor *2026*, so its embedding isn't close to the question and keyword search has nothing to match.

Second, **if it is found, it is dangerous.** It might be retrieved for a question about the Silver plan, and nothing in the text tells the model that it shouldn't use it.

It is like a page torn from a ring binder. **Perfectly legible, and nobody knows which binder.**

### Fix 1: put the path on the chunk

The fix is almost embarrassingly cheap. **As you split, keep track of the headings you are under, and write them at the top of each chunk.**

```
BEFORE

The premium for this band increased by 4% over the
previous year, and the co-payment was reduced to 10%.


AFTER

Gold Health Plan › 2026 revision › Senior citizens (61–70)

The premium for this band increased by 4% over the
previous year, and the co-payment was reduced to 10%.
```

Read the second version. **It is now self-explanatory**, to a person, to an embedding model, to keyword search and to the LLM.

In code, it is a stack:

```python
def chunks_with_paths(doc_title, lines):
    path, buf = [doc_title], []

    for line in lines:
        if line.startswith("#"):
            if buf:
                yield " › ".join(path), "\n".join(buf)
                buf = []
            level = len(line) - len(line.lstrip("#"))
            path = path[:level] + [line.lstrip("# ").strip()]
        elif line.strip():
            buf.append(line)

    if buf:
        yield " › ".join(path), "\n".join(buf)

for header, body in chunks_with_paths(title, lines):
    text_to_embed = f"{header}\n\n{body}"
```

**The header must be part of the text that is embedded.** Storing it only as a metadata field helps with display and does nothing for search.

### Fix 2: have a model write the context

Sometimes the headings aren't enough. A chunk from the middle of a long circular might sit under a heading that just says *3. Changes.*

For those, you can ask a language model to write a sentence of context, **once, at indexing time.** Anthropic described this as **contextual retrieval**:

```python
PROMPT = """<document>
{document}
</document>

Here is a chunk from that document:
<chunk>
{chunk}
</chunk>

In one or two sentences, say what this chunk is about
and where it sits in the document, so that it can be
found by search. Reply with only those sentences."""

def contextualise(document, chunk):
    blurb = small_model(PROMPT.format(
        document=document, chunk=chunk))
    return f"{blurb}\n\n{chunk}"
```

The result:

> *This is from the March 2026 circular revising Gold Health Plan terms. It covers premium and co-payment changes for policyholders aged 61 to 70.*
>
> The premium for this band increased by 4%...

In their published evaluation, adding this to both embedding and keyword search **reduced retrieval failures by about half.** The cost is one small model call per chunk, with the document itself served from the prompt cache.

### Which fix

| | **Heading path** | **Generated context** |
|---|---|---|
| Cost | **None** | A model call per chunk |
| Needs | Documents with real headings | Nothing |
| Can be wrong? | No, it is copied | **Yes**, it is generated |
| Do it | **Always** | When an eval shows orphaned chunks are still a problem |

### And the metadata

Separate from the text, each chunk should carry structured fields. They do different work: **the header helps you find a chunk, and the metadata lets you filter, cite and maintain it.**

```json
{
  "doc_id": "gold-wording-v7",
  "title": "Gold Health Plan policy wording",
  "path": ["2026 revision", "Senior citizens (61–70)"],
  "page": 22,
  "plan": "gold",
  "effective_from": "2026-04-01",
  "superseded": false,
  "allowed_groups": ["call-centre", "underwriting"],
  "content_hash": "9f2c41"
}
```

Each field pays for itself:

- `page` makes the citation open the PDF in the right place
- `plan` allows `WHERE plan = 'gold'` when the agent's screen already knows the customer's plan
- `effective_from` and `superseded` keep **last year's terms out of this year's answers**
- `allowed_groups` is access control
- `content_hash` lets re-indexing skip chunks that haven't changed

### The superseded problem

That third bullet deserves emphasis, because it is the classic failure in insurance, banking and HR. **The index contains v5, v6 and v7 of the same policy, and they are nearly identical.** For any question, all three versions of the relevant paragraph match equally well, and two are wrong.

No splitting strategy fixes this. **Mark old versions at ingestion and filter them out by default**, with an explicit path for the agent who is handling a claim from 2024 and needs the terms as they were then.

### Reading the diagram

A fourth box: **contextual header, title › section + summary.** Write the header for a chunk from page 14 of the Gold policy, from memory of this lesson. Then take any paragraph from the middle of a document on your laptop and test it: **read it alone, and see whether you'd know what it is about.**

### What an interviewer will push on

*"Retrieval finds chunks that look right and are about the wrong product. How do you fix it?"* The chunks have lost their context. I'd prepend document title and heading path before embedding, optionally add an LLM-written context sentence and carry structured metadata such as product and effective date so retrieval can filter on them. I'd also exclude superseded versions by default.

> **New words**
> - **Contextual header:** text prepended to a chunk stating which document and section it comes from.
> - **Contextual retrieval:** using an LLM at indexing time to write a short description of each chunk's place in its document.
> - **Superseded:** replaced by a newer version.

### Check yourself

**1. A team stores the section path in a metadata column and sees no improvement in search. Why?**
Metadata that isn't included in the embedded text doesn't affect the vector. The path needs to be prepended to the text before embedding.

**2. An assistant quotes a 2024 co-payment for a current customer. The 2026 terms are indexed. What is missing?**
Version handling: an effective date or superseded flag on chunks and a filter that excludes old versions by default.

## 5
### Small or large?

One decision remains, and it has been deferred on purpose because it is a real tension. **How big should a chunk be?**

Follow one question through both extremes. The agent asks:

> Is physiotherapy covered after a knee replacement?

### With small chunks

Chunks of about 100 tokens, a few sentences each. Search returns:

> Post-operative physiotherapy is covered for up to 20 sessions.

**A superb match.** Short and entirely on topic, so its vector is very close to the question. And the answer the assistant gives, *"Yes, up to 20 sessions"*, **is wrong**, because the sentence after it in the document says:

> This applies only where the surgery was pre-authorised and the sessions begin within 60 days of discharge.

That was in a different chunk. **The match was precise and the context was missing.**

### With large chunks

Chunks of about 2,000 tokens, a few pages each. Now the rule and its conditions are together. **But the chunk also contains dental cover, ambulance charges, AYUSH treatment and the claims address.** Its embedding is an average of all of them, so it isn't especially close to a question about physiotherapy, **and it may not be retrieved at all.**

### The trade-off in one table

| | **Small, ~100 tokens** | **Large, ~2,000 tokens** |
|---|---|---|
| Matches a specific question | **Very well** | Poorly |
| Contains the surrounding conditions | **No** | Yes |
| Tokens sent to the model, top 5 | 500 | **10,000** |
| Typical failure | **Confident, incomplete answers** | **Nothing relevant found** |

### You don't have to choose

Look at the table and notice that the two sizes are good at two **different jobs**: small is good for *finding*, and large is good for *reading.* **So use a different size for each.**

This is called **small-to-big retrieval**, or parent-document retrieval:

1. Split the document into sections of a sensible size. These are the **parents**
2. Split each parent into small **children**, and **embed the children**
3. Search over the children
4. **Return the parent of each matching child to the model**

```
                  PARENT  4.7  Post-operative care
                  ┌───────────────────────────────────┐
  search matches  │ ▸ child 1  Physiotherapy, 20      │ ◀── hit
  this child      │            sessions               │
                  │ ▸ child 2  Only if pre-authorised │
                  │            and within 60 days     │
                  │ ▸ child 3  Home nursing, 15 days  │
                  └───────────────────────────────────┘
                                   │
                                   ▼
              the model receives the whole section
```

The answer now reads: *"Yes, up to 20 sessions, provided the surgery was pre-authorised and they start within 60 days of discharge."*

### In code

```python
def retrieve(question, k=5):
    hits = index.search(embed(question), k=20)   # children

    parents, seen = [], set()
    for h in hits:
        if h.parent_id not in seen:
            seen.add(h.parent_id)
            parents.append(store.get(h.parent_id))
        if len(parents) == k:
            break
    return parents
```

Note that it searches for 20 children to get 5 parents, **since several children often share a parent.**

### Index both ways

One more detail from the diagram: the last stage says **embed + BM25.** Each child goes into two indexes, a vector index for meaning and a keyword index for exact terms, because agents also search for things like `claim form C-12`. The combination is the hybrid search lesson.

### Don't tune by eye

You now have several knobs: chunk size, overlap, headers, parent size. It is very tempting to try a setting, ask three questions, like the answers and ship. **The callout on this step is the alternative: tune chunking against a retrieval eval.**

It takes an afternoon to set up:

**1. Collect 100 real questions** from agents, and for each, mark the passage that answers it.

**2. Write the measurement.** The standard one is **recall@k**: for what share of questions is the answering text among the top k results?

```python
def recall_at_k(cases, retrieve, k=5):
    hit = 0
    for case in cases:
        texts = [p.text for p in retrieve(case.question, k)]
        hit += any(case.answer_span in t for t in texts)
    return hit / len(cases)
```

Note that it checks for the **answer text** and not for a chunk id. Chunk ids change every time you change the splitter, and this way the same test set works for all of them.

**3. Re-index under each configuration and compare.** For the insurer, it might look like this:

| Configuration | recall@5 |
|---|---:|
| Fixed 1,000 characters | 54% |
| + layout-aware parsing | 68% |
| + structure-aware splitting | 79% |
| + heading paths | 88% |
| **+ small-to-big** | **94%** |
| + 30% overlap, up from 10% | 94% |

**This table is worth more than any amount of intuition.** It says where the gains were, and in the last row it says what to stop fiddling with.

Watch cost alongside it: tokens sent to the model per query. A configuration that gains one point by tripling the context is usually a bad trade.

### When it still fails

Read the 6% that miss. They usually fall into a few groups, **and each points somewhere else**: questions needing two documents, which may need multiple searches, questions using internal jargon, which may need a synonym list, and questions whose answer isn't in the corpus at all, **which is a content problem to hand back to the business.**

### The whole answer, in one minute

> "Chunks are the unit of retrieval, so bad chunking caps the whole system. I'd parse with a layout-aware parser so headings and tables survive, split recursively on structure at a few hundred tokens keeping tables and lists whole and prepend the title and heading path before embedding. For the size trade-off I'd search over small chunks and return the parent section to the model. And I'd tune all of it against recall@k on a hundred real questions, with metadata for versions, permissions and citations."

### Reading the diagram

The whole pipeline: **source, parser, splitter, contextual header, embed + BM25** and an **index of 28k chunks + metadata.** For each box, name the bug you'd see in production if it were done badly: one sentence per box. **If you can do that, you can debug one of these systems.**

### What an interviewer will push on

*"How do you choose chunk size?"* There's a tension: small chunks match queries precisely and lack context, large ones keep context and dilute the embedding. I'd decouple them by embedding small child chunks and returning the parent section, then tune sizes empirically with recall@k on real questions while watching tokens per query.

> **New words**
> - **Small-to-big (parent-document) retrieval:** matching on small chunks and supplying the larger section containing them to the model.
> - **Recall@k:** the share of questions for which the answering text appears in the top k retrieved results.

### Check yourself

**1. recall@5 is 93% and users still get answers missing important conditions. What might you change?**
What is returned to the model. The matching chunk may be found and be too small to include the conditions, so return its parent section.

**2. Why should a chunking eval check for the answer text and not for a specific chunk id?**
Chunk boundaries and ids change with every configuration, so an id-based eval can't compare them.

**3. You doubled chunk size and recall@5 rose by 1 point while tokens per query doubled. Keep it?**
Probably not. A one-point gain rarely justifies twice the input cost and latency. Try small-to-big instead.
