---
title: "Design: enterprise search"
level: staff
minutes: 15
summary: One question to all of a company's knowledge, spread over twelve systems, and nobody may see what they're not allowed to. The hard part isn't the AI.
outcomes:
  - Bring content and rights from many systems into one index
  - Design a search that ranks and answers
  - Handle freshness, deletion and trust
key_points:
  - The connections to the source systems are most of the work.
  - Rights are stored with each piece and checked before the model sees anything.
  - Good results come from several signals, not only from similar meaning.
  - A wrong answer in a serious tone does more harm than a list of links.
references:
  - {kind: article, title: Contextual retrieval, url: "https://www.anthropic.com/engineering/contextual-retrieval", source: Anthropic Engineering, minutes: 15, why: "The measures from the retrieval module, with figures for each."}
  - {kind: article, title: Building a generative AI platform, url: "https://huyenchip.com/2024/07/25/genai-platform.html", source: Chip Huyen, minutes: 35, why: "The sections on retrieval and guardrails apply directly here."}
  - {kind: docs, title: "OWASP Top 10 for LLM applications", url: "https://genai.owasp.org/llm-top-10/", source: OWASP, minutes: 20, why: "Several of the ten concern exactly this kind of system, from data leaks to manipulated content."}
interview:
  - q: Design a search across all of a company's documents, for 10,000 employees.
    level: staff
    a: I split it into bringing in and asking. For bringing in, there's a connector for each source system that receives changes, extracts text, cuts it and stores it with its rights. For asking, the user's groups are determined first, and then keyword and vector search run with a filter for those groups. A reranker takes into account relevance, freshness and source, and a model answers with citations from the best ten. I'd launch with three sources and not twelve. The most difficult parts are group memberships that change, and documents that are outdated.
  - q: A confidential document turned up in someone's answer. How do you proceed?
    level: staff
    a: First stop the damage. Block the source or the document in the index, and find out from the logs who saw it. Then the cause. Usually the rights in the source system were already wrong, and the search only made it visible. Or a change of rights hadn't arrived yet. I fix the case, measure how long rights changes take to arrive, and add an automatic test with accounts that mustn't see certain documents. And I tell the people responsible for data protection right away.
deeper: [ai-case-studies/enterprise-rag]
---
*"What's our policy on working from abroad?"*

The answer exists. It's in a PDF on the intranet from 2023, in a newer wiki page, and in a chat message in which someone from HR says that both are out of date. An employee searches for forty minutes and in the end asks a colleague.

We're designing a search for a company with 10,000 employees, twelve source systems and 8 million documents.

## The goal

**Find it:** the right document among the first three results.
**Answer:** a short, supported answer if there's enough evidence.
**Never:** show anything that this person couldn't open in the source system.

An important question to begin with: is it a **search** or an **answering machine**? Both. Many queries, such as *"travel expense form"*, want a link and not an essay. So the results list always appears at once, and the answer comes on top of it when it makes sense.

The numbers: 10,000 people × 8 queries = 80,000 a day, about 5 a second at peak. 8 million documents make perhaps 60 million pieces.

## Half one: bringing it in

This is where 70% of the work is, although it's barely mentioned in the talks.

:::slides
title: The way of a document into the index
nodes:
  s: server 0,1.5 12 source systems
  c: worker 4.4,1.5 Connectors
  p: worker 8.8,0 Prepare
  r: lock 8.8,3 Rights
  i: vectordb 13.4,1.5 Index
frames:
  - title: Fetch the changes
    text: Each system is different. Some report changes at once, others have to be asked every few minutes. In addition there's a complete comparison every night, because messages get lost.
    links: ["s ~> c: changed, deleted"]
  - title: Prepare the text
    text: Extract, clean, cut into pieces. Each piece gets its title, author, date and a sentence about its context.
    links: ["c ~> p: document", "p ~> i: pieces"]
  - title: Take the rights along
    text: Who may see this? Individuals, groups, “everyone in Sales”. This is stored with every piece.
    links: ["c ~> r: groups", "r ~> i: allowed for Sales"]
  - title: Rights change too
    text: Someone leaves the Sales team. Not one document has changed, but what this person may see has. So the memberships are looked up at the moment of the question.
    links: ["s ~> r: Ana is no longer in Sales"]
:::

The last point is the trickiest. For documents, you store **which groups** may see them. For people, you check **live** which groups they're in. Then someone who changes department has the right view at once, without 60 million pieces being touched.

:::quiz
questions:
  - q: "Where do you filter by rights?"
    options: ["The model is told what it mustn't reveal", "After the answer, by removing names", "In the search itself, before anything reaches the model", "In the user interface"]
    answer: 3
    why: "What the model hasn't seen, it can't reveal. Not even in a side remark such as “There's another document on this, but…”"
  - q: "Why is it better to filter during the search than to throw out forbidden hits afterwards?"
    options: ["It's more elegant", "Otherwise the best 50 hits might all be forbidden, and the person sees nothing although allowed ones exist", "Databases can't do it otherwise", "It saves tokens"]
    answer: 2
    why: "Moreover, the number of hits alone can give something away: “12 results hidden” on a query about “redundancies”."
:::

## Half two: asking

You know the path from the retrieval module: keywords and meaning in parallel, merge, rerank, answer with sources. For a company there are additional **signals**, because similar text alone isn't enough:

:::compare
title: What makes a good hit in a company
tabs:
  - label: Relevance
    text: "Does the text match the question? Keywords for names and numbers, and vectors for meaning."
  - label: Freshness
    text: "Two versions of a policy: the newer one wins. But a contract from 2019 isn't worse because it's old. It depends on the type of document."
  - label: Authority
    text: "The official HR page counts more than a chat message about it. Sources get a weight, and pages can be marked as binding."
  - label: Closeness
    text: "Documents of your own team and those that your colleagues often open are more likely to be what you mean."
:::

And then the question of our employee from the beginning, with three contradictory hits. A good system **says so**: *"According to the wiki page of March 2026, up to 30 days are allowed. An older PDF from 2023 mentions 20 days and seems out of date. In doubt, contact HR."* Each with a link.

:::sort
prompt: A results list only, or a written answer too?
buckets: [List only, Answer with sources]
items:
  - {text: "“Expense form”", into: List only, why: "The person wants to open a file."}
  - {text: "“How many days may I work from abroad?”", into: Answer with sources, why: "A question that has an answer."}
  - {text: "“Presentation Q3 Miller”", into: List only, why: "They're looking for something specific that they know exists."}
  - {text: "“Why did we drop supplier B?”", into: Answer with sources, why: "It has to be put together from several documents."}
:::

For difficult questions, an **agent** may search several times and follow leads. It gets the same search as a tool, with the same rights. That takes longer, so it's a choice ("Search thoroughly") and not the default.

## Quality

The test set: 300 real questions from different departments, with the document that contains the answer. You collect these with people from those departments, because an outsider can't know which of three policies is valid.

Measure in two steps, as you've learned: Is the right document among the first ten? And if so, is the answer supported by it?

In operation, the most valuable signal is simple: **which queries lead to no click, or to a second, reworded query?** This list shows you what's missing.

:::bars
title: Why searches failed (an example with 200 cases)
unit: cases
caption: "The most common reason isn't the technology. The knowledge simply hadn't been written down, or not in a connected system."
items:
  - {label: "Not written down anywhere", value: 74}
  - {label: "System not connected", value: 48}
  - {label: "Outdated document found", value: 41}
  - {label: "Right document ranked too low", value: 25}
  - {label: "Answer worded wrongly", value: 12}
:::

This picture is typical, and it's uncomfortable. A better model would have helped in 12 of 200 cases.

## Safety and trust

- **Test accounts.** Artificial users who mustn't see certain documents ask about them every night. If something is found, it raises an alarm.
- **Overly broad rights.** In every company there are confidential files that are open to everybody by mistake. Until now nobody found them. Your search finds them. So look for sensitive content *before* the launch, and clean up.
- **Foreign text.** Emails and external documents can contain instructions. The answering model has no tools that send or change anything, and images from outside aren't loaded.
- **Deletion.** What's deleted in the source must disappear from the index within minutes, including the intermediate stores.

:::order
prompt: How do you launch this search?
items:
  - Three important sources and one department
  - Check rights and look for files that are too open
  - Results list for everyone, with answers in the test department
  - Add answers for everyone, with sources
  - Connect further systems, by the failed queries
why: "Connecting all twelve systems first would take a year, and you'd only then learn whether anyone uses it."
:::

## Weak points

- **Meanings differ.** "Launch" means something different in Marketing than in Development. The department in the context helps.
- **Everything looks equally valid.** Without maintained content no search helps. Give each important page an owner and an expiry date.
- **Cost of the index.** 60 million pieces with vectors need a lot of memory. Old chat messages can go into a cheaper store or be left out entirely.

:::note
kind: insight
title: The search reveals the state of the knowledge
text: "Such a project shows a company mercilessly what isn't documented, what's contradictory and what's visible to everybody by mistake. That's often its greatest benefit. Plan time for it and people who are responsible."
:::

:::think
prompt: |
  The manager wants chat messages to be searchable as well. “That's where the real knowledge is!” Employees are worried. How do you decide?
answer: |
  The manager is right about the knowledge, and the employees are right about the risk. So distinguish. **Public channels** that anyone in the company can join anyway may be included, with lower weight than official pages and a clear label: “chat message, 14 March”. **Private channels** only for their members, if at all. **Direct messages** never. Tell people beforehand, because they write differently when they know that everybody can find it later, and they have a right to know. In many countries the employee representatives have to agree too. Consider a gentler route as well: a button “Save as knowledge” under a good chat answer. Then a person decides, the text ends up in the wiki with an owner, and you get the valuable 2% without the other 98%.
:::
