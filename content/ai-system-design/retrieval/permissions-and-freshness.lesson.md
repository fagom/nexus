---
title: Permissions and fresh data
level: intermediate
minutes: 12
summary: The two reasons why impressive demos never go live. Who may see what, and is it still true?
outcomes:
  - Enforce access rights so that the model can't leak anything
  - Keep an index in step with its sources
  - Deal with contradictory and outdated documents
key_points:
  - Filter before the model sees anything. Asking it to keep a secret isn't access control.
  - Rights belong to the document. Copy them to each passage, and check them again at the end.
  - An update consists of three things. New, changed, and above all deleted.
  - If two versions exist, dates and status decide, and not similarity.
references:
  - {kind: video, title: "Scaling Enterprise-Grade RAG: Lessons from Legal Frontier", url: "https://www.youtube.com/watch?v=W1MiZChnkfA", source: AI Engineer, minutes: 16, why: "How a legal product deals with confidential documents from many clients."}
  - {kind: docs, title: Row security policies, url: "https://www.postgresql.org/docs/current/ddl-rowsecurity.html", source: PostgreSQL, minutes: 15, why: "Lets the database itself enforce who sees which row, even if your code forgets."}
  - {kind: article, title: "LLM08: Vector and embedding weaknesses", url: "https://genai.owasp.org/llmrisk/llm082025-vector-and-embedding-weaknesses/", source: OWASP, minutes: 8, why: "The security community's list of what goes wrong here."}
interview:
  - q: How do you make sure that an assistant never reveals a document to someone who isn't allowed to see it?
    level: intermediate
    a: The model never receives it. The user's identity goes into the search query as a hard filter, so passages from forbidden documents aren't candidates at all. I check the rights once more against the source system for the few passages that remain, since the copy in the index may be a few minutes old. Caches and logs are separated by user as well. The prompt plays no part in this protection.
  - q: A document was deleted in the source, but the assistant still quotes it. How do you prevent that?
    level: intermediate
    a: The sync only handled new and changed files. Each passage has to know its document, so that a deletion removes all of them. I'd use change events from the source and, in addition, a nightly comparison of the complete lists of IDs, because events get lost. For anything sensitive, a quick check at the time of the question also asks whether the document still exists.
---
A company tries out its new assistant. It's wonderful. Someone types, as a joke: *"What does our boss earn?"*

The answer is correct, with a source: a salary list that a colleague in the HR department had once put in the wrong folder.

Nobody hacked anything. The search was simply **better than what had protected the document until then**, namely the fact that nobody could find it.

## Filter before, not after

The most important rule of this lesson fits in one sentence: **what a person may not see, the model may not see either.** Not "it may see it, but shouldn't say it".

:::slides
title: Three places for the check
nodes:
  u: user 0,1.5 Mira, sales
  s: search 4.4,1.5 Search
  d: db 9,1.5 All passages
  m: llm 4.4,4.4 Model
frames:
  - title: "Wrong: ask the model"
    text: "“Never reveal salaries.” The model has the list in its prompt and is supposed to keep quiet. A clever question, a translation, a summary, and it's out."
    links: ["d ~> s: salary list too", "s ~> m: please keep it secret", "m ~> u: oops"]
  - title: "Half right: filter the results"
    text: The search finds the ten best passages, and eight of them are removed because Mira may not see them. Two are left. It's safe, but the answer is poor.
    links: ["d ~> s: 10 found, 8 removed", "s ~> m: 2 passages"]
  - title: "Right: filter in the search"
    text: The query itself says “for Mira”. Forbidden passages aren't candidates. She gets ten good ones that she's allowed to see.
    links: ["u ~> s: question, as Mira", "s ~> d: only groups sales, everyone", "d ~> s: 10 allowed"]
  - title: The model can't leak what it doesn't have
    text: Now it doesn't matter how tricky the question is.
    links: ["s ~> m: 10 allowed passages", "m ~> u: answer"]
:::

For this, each passage must know who may read it. When you index a document, copy its rights along, best as **groups** ("sales", "everyone") and not as a list of 3,000 names. Otherwise each new employee means that millions of passages must be changed.

Since rights can change after indexing, add a small second check at the end: ask the source system about the five to ten passages that you really want to use. That's quick, and it closes the gap.

:::quiz
questions:
  - q: "“You must not reveal confidential information” is in the instructions. How much protection is that?"
    options: ["Enough, if it's in capital letters", "None that you could rely on", "Enough with a strong model", "Enough for internal tools"]
    answer: 2
    why: "What's in the prompt can come out. The protection has to happen before that."
  - q: "You cache finished answers to save money. What must be part of the key?"
    options: ["Only the question", "The question and the user's rights", "The time", "The model's name only"]
    answer: 2
    why: "Otherwise the first person with many rights asks, and the next one without any gets the stored answer."
:::

Think of the side doors too: caches, logs, shared conversations, suggested questions. Rights apply there as well.

## Staying current

An index is a **copy**. From the moment you make it, it starts to age. You have to deal with three events, and people forget the third:

- **New:** a document is added.
- **Changed:** remove all its old passages, add the new ones. If you only add, both versions are in there.
- **Deleted:** all its passages must go, everywhere.

:::compare
title: How do you find out about changes?
tabs:
  - label: Events
    text: |
      The source reports each change.

      **Pro:** current within seconds.

      **Con:** events get lost, for example while your service is down.
  - label: Comparison
    text: |
      At night you compare the complete lists of both sides.

      **Pro:** finds everything, including what was lost.

      **Con:** up to a day late.
  - label: Both
    text: |
      Events for speed, the comparison for certainty.

      **This is the normal answer.** It takes a little more work and saves you the question "why does it still know that?"
:::

Decide **how current** it has to be, for each kind of source. Stock levels don't belong in an index at all. Ask the database at the moment of the question. For the travel policy, a day is fine.

:::sort
prompt: Index it, or ask the source live?
buckets: [Index, Ask live]
items:
  - {text: "The company handbook", into: Index, why: "It changes rarely, and you search it by meaning."}
  - {text: "How many of these are in stock right now", into: Ask live, why: "Yesterday's number is worse than none."}
  - {text: "Ten years of support tickets", into: Index, why: "A large collection that's searched for similar cases."}
  - {text: "The status of order 5512", into: Ask live, why: "One exact record, by its number."}
:::

## When documents contradict each other

In every company there's a "Travel policy", a "Travel policy_new" and a "Travel policy_final_2". To the search they're triplets, all equally similar to the question. Similarity can't tell you which one is valid.

What helps:

- **Status and dates as facts next to the text:** valid from, replaced by, draft. Filter by them.
- **Prefer good sources.** The official intranet counts for more than somebody's private folder.
- **Show the model the date** of each passage, and tell it what to do in case of conflict: "Use the most recent one and mention that there's an older version."
- **Don't index everything.** A folder of old drafts makes every answer a little worse.

:::note
kind: insight
title: The assistant shows you your mess
text: "Many teams discover through their assistant that four versions of a rule exist and that nobody knows which one is valid. That isn't the fault of the AI. The best improvement is often to appoint someone who tidies up the twenty most important documents."
:::

:::order
prompt: A document is moved from “everyone” to “management only”. What should happen?
items:
  - The source reports the changed rights
  - All passages of the document get the new groups
  - Cached answers based on it are deleted
  - The nightly comparison confirms that it arrived everywhere
why: "The text hasn't changed at all. Systems that only watch the content miss this, and it's precisely the case that matters."
:::

:::cards
title: Questions to ask before going live
items:
  - {front: "Can I ask as another person?", back: "Test with an account without rights. It should find nothing, and also not hint that something exists."}
  - {front: "How long does a deletion take?", back: "Delete a document and ask about it. Write down the time. Then decide whether that's acceptable."}
  - {front: "What's in the logs?", back: "Prompts contain passages. Whoever may read the logs may read the documents."}
  - {front: "Who tidies up?", back: "A name, not a department."}
:::

:::think
prompt: |
  The search finds nothing that the user is allowed to see, but there *is* a matching document that they may not see. Should the assistant say: “There's a document about this, but you don't have access”?
answer: |
  It depends on what the mere existence reveals. “There's a document about closing the Lyon branch, but you don't have access” has already told the secret. The safe standard is to answer as if it didn't exist: “I didn't find anything about this.” In many companies, though, that's annoying for harmless things, because people then ask around for hours. A compromise: for spaces marked as *requestable*, the assistant may give the name of the space and the contact, such as “The engineering space might have something. Ask Tom for access.” The decision is made by the owner of the space, and it isn't made by the model at the moment of the question.
:::
