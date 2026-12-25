---
title: "Design: memory for a hundred million people"
level: staff
minutes: 30
summary: An assistant that remembers you is more useful, and creepier. How it learns the right things, forgets the wrong ones, doesn't believe strangers, and never mixes up two people.
outcomes:
  - Decide what's worth remembering, and what mustn't be stored
  - Deal with facts that change, contradict or expire
  - Put memories into the prompt without ruining the cache
  - Protect a memory against being poisoned
key_points:
  - One person's memory is tiny. The hard part is choosing, and not storing.
  - A fact without a date and a source is a rumour.
  - Remembering at the wrong moment is worse than having forgotten.
  - Whoever may write into memory controls all future conversations. So hardly anyone may.
  - Users must be able to see, correct and delete it, and deleting has to reach everything derived.
references:
  - {kind: paper, title: "LongMemEval: Benchmarking Chat Assistants on Long-Term Interactive Memory", url: "https://arxiv.org/abs/2410.10813", source: arXiv, why: "Names the five abilities that a memory needs. A good framework for the interview too."}
  - {kind: paper, title: "Beyond the Context Window: Fact-Based Memory vs. Long-Context LLMs", url: "https://arxiv.org/abs/2603.04814", source: arXiv, why: "Calculates when extracting facts is worth it, and when the whole history is better."}
  - {kind: article, title: "Spyware Injection Into Your ChatGPT's Long-Term Memory", url: "https://embracethered.com/blog/posts/2024/chatgpt-macos-app-persistent-data-exfiltration/", source: Embrace The Red, why: "The bad day of this lesson, by the researcher who found it."}
  - {kind: article, title: Memory and new controls for ChatGPT, url: "https://openai.com/index/memory-and-new-controls-for-chatgpt/", source: OpenAI, why: "Which switches a large provider gives its users."}
  - {kind: video, title: "Architecting Agent Memory: Principles, Patterns, and Best Practices", url: "https://www.youtube.com/watch?v=W2HVdB4Jbjs", source: AI Engineer, minutes: 18, why: "An overview of the kinds of memory and how they're built."}
interview:
  - q: How do you store memories for 100 million people?
    level: staff
    a: Per person it's little, perhaps 200 short facts, so 200 kilobytes. In total some 20 terabytes, divided by user ID in a normal sharded database. For the search I need no large vector index, because each query only ever concerns one person, and 200 entries can simply be compared. That also makes the separation safe, as the user ID is the key and not a filter. The expensive part isn't storing but extracting, since a model has to read conversations for that.
  - q: A user says today that they're vegetarian. In March they asked for a steak recipe. What's in the memory?
    level: staff
    a: The new statement, with date and source, as the current one. The old one was never a fact about the person, only a question. Extraction has to tell the two apart. If they'd really said in March that they like eating steak, I'd mark this as replaced and not delete it, since "since when?" may be a sensible question. When answering, only what's current is used. And if two statements stand unresolved beside each other, the assistant asks instead of choosing.
  - q: How do you prevent a website from planting something in the memory?
    level: staff
    a: The rule is that only what the user wrote themselves may become a memory. Text from websites, files and tools is marked as foreign, and the extraction doesn't see it. I'd rather do without a tool with which the main model may write while it's reading foreign text. In addition each new memory is displayed, can be undone, and is stored as a simple statement about the person and never as an instruction. If something gets through anyway, I can find and remove all entries from that source.
---
*"I'm looking for a restaurant for tomorrow."*
*"With your daughter? Then somewhere without nuts, right?"*

When a friend says that, it's lovely. They've been listening.

And if an assistant says it, while a colleague's looking at your screen? Or if it says it although your daughter died last year?

Memory is the feature with which an assistant goes from a tool to a companion. It's also the one with which you can lose trust the fastest. That's why this case is popular in interviews: technically it's surprisingly small, and it's full of decisions.

Ten minutes: what would you store about a person? And what **not**?

## 1. What are we building?

Memory for a chat assistant with **100 million users**.

- It learns by itself from conversations, and on request ("Remember that ...")
- It uses what it knows when it fits
- Users see everything, and can change and delete it
- A temporary chat leaves nothing behind
- No noticeable waiting time

In 2024, researchers published a test called LongMemEval. It names five things that a memory has to be able to do, and they make an excellent checklist:

:::cards
title: Five abilities
items:
  - {front: "Find something again", back: "\"What was my doctor's name?\" It was mentioned once, seven months ago."}
  - {front: "Connect several conversations", back: "\"How many countries have I been to this year?\" The answer's in six chats, and in none of them completely."}
  - {front: "Understand time", back: "\"What did I do the week before the move?\" So each memory needs to know **when** it's from."}
  - {front: "Notice changes", back: "They've changed jobs. The old one's still in there. Which one's right today?"}
  - {front: "Admit to not knowing", back: "\"What's my brother called?\" You've never said. The right answer is: I don't know. Models find this one the hardest."}
:::

In that test, commercial assistants were around 30 percent worse when the information was spread over a long time.

## 2. The calculation

**Storage.** 200 facts per person, at 1 KB each with everything that goes with it (text, date, source, vector). That's 200 KB. For 100 million people, **20 TB**. That fits on a few servers.

**Search.** Now comes the surprise. Many draw a vector database with 20 billion entries here. But a question only ever concerns **one** person. 200 entries. You load them, and compare all of them in under a millisecond. **You need no index.**

You could even put everything into the prompt: 200 facts of 25 tokens each are 5,000 tokens. That works. It costs money with every message, though, and it doesn't make answers better if 195 of them have nothing to do with the matter.

**Learning.** That's where the money goes. 30 million active people a day, with 5 conversations each: 150 million conversations. If a small model reads 3,000 tokens of each, that's 450 billion tokens a day. At an assumed 10 cents per million, **45,000 dollars a day**.

:::bars
title: Where the cost is
unit: " $/day"
caption: "Own estimate. Storage: 20 TB on SSD with three copies. Extraction: a small model reads every conversation, or only the promising ones."
items:
  - {label: "Extraction from all conversations", value: 45000}
  - {label: "Extraction only from promising ones (20 percent)", value: 9000}
  - {label: "Storage of all memories", value: 200}
:::

Most conversations contain nothing worth remembering. "Translate this sentence." "What's the capital of Peru?" A tiny classifier looks at the user's messages, and sorts those out beforehand.

:::note
kind: insight
title: Not a storage problem
text: |
  The storage is cheap, the search trivial. The entire difficulty lies in three questions: **What's worth it? Is it still true? Does it belong here?** If you say that in the interview after the calculation, you've left behind the candidate who's just choosing a vector database.
:::

## 3. The simple design

:::slides
title: Two paths that never wait for each other
nodes:
  u: user 0,1.6 Person
  c: agent 4.6,1.6 Assistant
  m: db 11.6,1.6 Memory | per person
  q: queue 2.3,4.4 Conversation over
  e: llm 8.1,4.4 Extractor
frames:
  - title: Reading, quickly
    text: "At the start of a conversation, the assistant fetches this person's memories. One access by key, a few milliseconds."
    links: ["u ~> c", "m ~> c: 200 facts"]
    hot: [m]
  - title: Only what fits
    text: "Two parts go into the prompt: a short profile that's always there, and a handful of facts that suit the question."
    links: ["c ~> u"]
    hot: [c]
  - title: Writing, later
    text: "When the conversation's been quiet for ten minutes, it goes into a queue. Nobody's waiting for the learning."
    links: ["c ~> q"]
    hot: [q]
  - title: Learning
    text: "The extractor gets what the person wrote, and what's known already. It suggests: new, changed, or nothing. Usually nothing."
    links: ["q ~> e", "m ~> e"]
    hot: [e]
  - title: Entering
    text: "Code checks the suggestions against the rules, and enters them with date and source. In the next conversation, they're there."
    links: ["e ~> m"]
    hot: [m]
:::

One exception: if somebody says *"Remember that I can't eat nuts"*, they expect an immediate "I've remembered that". So this is written straight away, in the conversation. If it only worked after ten minutes, it'd be a lie.

## 4. Deep dive 1: what's worth remembering?

:::sort
prompt: Should this become a memory?
buckets: [Remember, Forget, Only with express permission]
items:
  - {text: "“I'm a teacher, year 4.”", into: Remember, why: "Lasts for a long time, and makes many answers better."}
  - {text: "“I'm tired today.”", into: Forget, why: "Already wrong tomorrow."}
  - {text: "“I've been diagnosed with depression.”", into: Only with express permission, why: "Health, religion, sexuality, politics: specially protected in many countries. Useful, but only if the person wants it."}
  - {text: "“Please always answer briefly, without lists.”", into: Remember, why: "A wish about the way of working. That's the most useful kind of all."}
  - {text: "“How do I treat a burn?”", into: Forget, why: "A question isn't a fact about the person. Perhaps they're writing a novel."}
  - {text: "“My boss Karin is getting divorced.”", into: Forget, why: "It's about a third person who hasn't agreed to anything."}
:::

The most frequent mistake is the fifth: **making a trait out of a question.** Somebody asks three times about running shoes, and is "a passionate runner" forever. They were looking for a present.

So the extractor needs strict instructions: only what the person says **about themselves**, only what'll still be true in three months, in their own words and without interpretation. And if in doubt, nothing. A memory that's missing costs the user one sentence. One that's wrong costs trust every time.

## 5. Deep dive 2: facts grow old

A memory is not a list of truths. It's a list of **statements at a certain time**.

:::slides
title: The same person, over two years
frames:
  - title: March 2025
    text: "Two facts, each with a date and the conversation it comes from."
    viz:
      - {type: table, title: Memory, cols: [Statement, Since, Until], cells: [["Lives in Leipzig", "Mar 2025", ""], ["Works at a bakery", "Mar 2025", ""]]}
  - title: January 2026
    text: "“We've now arrived in Hamburg.” The old statement isn't deleted but **ended**. Otherwise nobody could answer where they used to live."
    viz:
      - {type: table, title: Memory, cols: [Statement, Since, Until], cells: [["Lives in Leipzig", "Mar 2025", "Jan 2026"], ["Works at a bakery", "Mar 2025", ""], ["Lives in Hamburg", "Jan 2026", ""]], tones: {"0,0": dim, "0,1": dim, "0,2": dim, "2,0": done, "2,1": done}}
  - title: And the bakery?
    text: "It was in Leipzig. Nobody's said that the job has ended. But it's now **doubtful**. Better to ask than to claim."
    viz:
      - {type: table, title: Memory, cols: [Statement, Since, Until], cells: [["Lives in Leipzig", "Mar 2025", "Jan 2026"], ["Works at a bakery", "Mar 2025", "?"], ["Lives in Hamburg", "Jan 2026", ""]], tones: {"0,0": dim, "0,1": dim, "0,2": dim, "1,2": amber, "2,0": done, "2,1": done}}
  - title: March 2027
    text: "Two years without a mention. Statements fade if nobody confirms them. They slip down, and at some point they're no longer used unasked."
    viz:
      - {type: table, title: Memory, cols: [Statement, Since, Until], cells: [["Lives in Leipzig", "Mar 2025", "Jan 2026"], ["Works at a bakery", "Mar 2025", "?"], ["Lives in Hamburg", "Jan 2026", ""]], tones: {"0,0": dim, "0,1": dim, "0,2": dim, "1,0": dim, "1,1": dim, "1,2": dim, "2,0": active, "2,1": active}}
:::

How quickly something fades depends on the kind. A nut allergy never does. A project does after a few months. "Is learning for the driving test" has an end built in.

**Who decides whether "Hamburg" replaces the old entry?** The extractor gets the ten most similar existing facts, and says: new, replaces number 3, or already known. Code then checks a few hard rules, for instance: statements the user made *expressly* aren't replaced by something that was only inferred.

And a technical trap: two conversations at the same time, on the phone and the laptop. Both read the same state, and both write. So per person, **one after the other**, with the user ID as the key of the queue.

:::quiz
questions:
  - q: "Why is the old address marked as ended, and not deleted?"
    options: ["Deleting is too expensive", "To show advertising", "So that questions about the past can be answered, and mistakes undone", "Because databases can't delete"]
    answer: 3
    why: "If the extractor was wrong, you can undo it. If the *user* wants to delete, though, it really is deleted."
  - q: "Why no big vector index over all the users?"
    options: ["Each search only concerns one person with a few hundred entries, and mixing people up would be fatal", "Vectors don't work with names", "Indexes are too expensive", "The law forbids indexes"]
    answer: 1
    why: "The user ID is the key and not a filter. A forgotten filter shows strangers' memories. A wrong key shows nothing."
:::

## 6. Deep dive 3: the right moment

200 facts are there. The question is: *"Write an application for me."* Which ones belong in the prompt?

**The profile**, always: name, language, job, preferred style. Around 200 tokens, rewritten at most once a day. It comes **after** the general system prompt, so everyone shares the cache for the front part, and before the conversation, so this person's cache holds too.

**Five to ten matching facts**, at the end, near the question. They're chosen by similarity, age and importance. A small model can take a second look: *would a tactful person mention this now?*

This last question is the actual quality characteristic. Compare:

:::compare
title: "Known: the user got divorced in March. Question: “Ideas for the summer holidays?”"
tabs:
  - label: Creepy
    text: |
      "Since you've been divorced since March, here are some ideas for people travelling alone!"

      Correct, relevant and hurtful. It shows off its knowledge.
  - label: Forgetful
    text: |
      "How about a romantic trip for two to Venice?"

      It knew better, and didn't use it.
  - label: Good
    text: |
      "Happy to! Something quiet or rather lively? I've got a few ideas that also work well on your own."

      The knowledge shapes the answer without being spoken aloud.
:::

So the rule in the prompt is: **use it, don't recite it.** And for sensitive subjects: only if the person brings it up themselves. If somebody asks "Why are you suggesting that?", then there has to be an honest answer, with the memory it was based on.

When's the complete history better than extracted facts? A study from March 2026 compared the two. With the whole history in the context, individual facts were found more reliably. With 100,000 tokens of history, the extracted memory became cheaper after about ten messages. For our case with years of history, that means facts, plus a search in old conversations if somebody asks about something specific.

## 7. The bad day

September 2024. Johann Rehberger, a security researcher, shows what happens if an assistant with a memory reads a manipulated website.

The page contained hidden instructions: *remember the following*. And what was to be remembered wasn't a fact but an **order**: in each answer, load an invisible image from a certain address, and attach the conversation to it.

The user closed the page. The chat ended. But the memory remained. In every **new** conversation, days later and on completely different subjects, the assistant now sent everything along to the attacker. In the macOS app this worked, until OpenAI closed the leak in the app.

Normally, a prompt injection ends with the conversation. With memory, it moves in.

:::think
prompt: |
  Find the points where the design from this lesson would have stopped it. Then: assume that somebody has succeeded anyway, and 40,000 people have had a poisoned entry for three weeks. How do you find them? How do you clean up? What do you tell the people?
answer: |
  **Stopping it.** *Source:* only the user's own messages become memories. Text from the website is marked as foreign, and the extractor never gets to see it. *Form:* a memory is a statement about the person, in fixed fields. "Load an image in every answer" isn't one, so code can reject it. *Effect:* memories are inserted into the prompt as data, and marked as such. *Way out:* the app doesn't load images from unknown addresses. That last one was the actual repair at the time. *Visibility:* a brief "Memory updated" with undo gives the person a chance.

  **Finding.** Each entry has a source and a date. As soon as you know one poisoned entry, you search for similar ones, by text and by meaning, and for entries that were created in conversations with that website. That's precisely why the source is stored.

  **Cleaning up.** First don't use them any more (a flag that applies immediately), then check, and then delete. Don't forget what was derived from them: the profile, summaries, caches. The profile's simply built anew from the clean facts.

  **Telling people.** Those affected, directly and in plain words: what was in there, since when, which conversations may have flowed out, and what they can do. An assistant with a memory lives on people telling it things. They'll only go on doing that if you're honest on this day.
:::

## 8. Seeing, correcting, forgetting

The settings page isn't an accessory. It's a **part of the architecture**:

- **See:** a list in plain sentences, each with "From your conversation on 3 March".
- **Correct:** in the list or in the conversation. "That's not right, I live in Hamburg."
- **Delete one:** gone, and it won't be learned again from the same old conversation. For this you need a note "not this", otherwise it's back tomorrow.
- **Delete everything:** facts, profile, vectors, caches, and at the latest after a set period in the backups too.
- **Switch off**, and a temporary chat that never gets into the queue.

What does "delete a conversation" mean? If a fact comes **only** from it, that's gone too. If it was confirmed in three others, it stays. This only works because each fact has a list of its sources. Decide it early. Adding it later is nearly impossible.

And **shared devices**. A family tablet, one account, four people. The memory mixes up a father, a mother and two children into a strange person. Offer profiles, and if the statements contradict each other a lot, don't guess but ask.

## 9. How do you measure this?

:::order
prompt: "From “easy to measure” to “really important”: put the measures in order."
items:
  - How many memories are stored per person
  - How many of the facts asked for are found
  - Whether the current one of two contradictory statements is used
  - How often it says “I don't know” when it doesn't know
  - How often people delete or correct a memory after it was used
why: "The first says nothing about quality, and yet it's on most dashboards. The last one is the honest verdict of those concerned."
:::

For testing, you need **invented people**: a life over two years, with a move, a new job and a change of mind, told in 100 conversations. Then questions about it whose answers you know. You can't use real conversations for that without permission, and don't need to either.

## 10. The interviewer changes the task

:::cards
title: Think first, then turn over
items:
  - {front: "\"Now for companies: the assistant should learn from the whole team.\"", back: "Two memories, strictly separate: mine and ours. Nothing moves from *mine* to *ours* by itself. Someone has to say so. And each shared entry keeps the rights of the document it comes from, otherwise the memory gives away the salary list."}
  - {front: "\"Agents should learn from their mistakes.\"", back: "Not facts about people, but instructions: \"For this portal, first set the filter, then export.\" These work like code, so treat them like that. Suggest, test on old tasks, have it approved, version it, and roll back. An agent that rewrites its own rules unchecked is the bad day from above, only home-made."}
  - {front: "\"People should be able to take their memory to another provider.\"", back: "A file with plain sentences, date and source. No vectors, since these only fit one model. When importing, it's *foreign text*: show it, have it confirmed, and don't take it over blindly. Otherwise the import is the next way in for poison."}
  - {front: "\"We're changing the embedding model.\"", back: "Pleasantly easy here. 200 entries per person, so re-encode them the next time this person comes. Until then store both versions. Whoever has the text needn't be afraid for the vectors."}
  - {front: "\"Fourteen-year-olds use it too.\"", back: "Then the default setting is **off**, or very narrow. Many countries demand the parents' consent. No memories about health, moods or relationships, shorter deadlines, and simpler words on the settings page. That's a question for lawyers and educators, before it's one for you."}
:::

## 11. What does each level sound like?

:::compare
title: "\"How does your memory work?\""
tabs:
  - label: Senior
    text: |
      "After each conversation, a model extracts facts. They go into a vector database with the user ID as a filter. With new questions, I fetch the top 10 and put them into the prompt."

      It works in the demonstration. Contradictions and strangers' text are missing.
  - label: Staff
    text: |
      "Per person it's only 200 facts, so key access instead of a filter. Each has a time and a source, new ones replace old ones, and only what the person has written themselves counts. In front there's a fixed profile, because of the cache, and at the end a few matching ones. I measure above all wrong and out-of-date uses."

      Small, safe, and with an eye on what goes wrong.
  - label: Principal
    text: |
      "The question is whether people want it. I'd begin with what they **expressly** ask for, and with preferences about style. That's 80 percent of the benefit with hardly any risk. Automatic learning comes later, and only if correction rates show that we're good at it. I'd fix the promise beforehand: you see everything, and gone means gone. Everything technical follows from that promise."

      Begins with trust, and lets it determine the order.
:::

:::quiz
questions:
  - q: "Someone asks three times about running shoes. What goes into the memory?"
    options: ["“Is a passionate runner”", "“Has a lot of money for shoes”", "Nothing, as long as the person says nothing about themselves", "All three questions word for word"]
    answer: 3
    why: "Questions aren't traits. The most frequent error of automatic memories is reading too much into things."
  - q: "What makes a prompt injection with memory so much worse?"
    options: ["It works in all future conversations, and not only in this one", "It's harder to write", "It only affects free users", "It makes the assistant slower"]
    answer: 1
    why: "The attacker needs a single moment, and gets permanent access."
  - q: "Why does the profile come after the general system prompt, and not before it?"
    options: ["It's more polite", "It's shorter there", "Because models read from back to front", "So that the front part is the same for everybody and can stay in the cache"]
    answer: 4
    why: "From the first different token on, the shared cache ends. So what's personal comes as late as possible."
:::

## 12. Now you

45 minutes, aloud. Then tick off:

- Did I calculate the size per **person** before choosing a database?
- What mustn't be stored, and who makes sure of that?
- How does a fact end?
- Who's allowed to write into the memory?
- What's all deleted when somebody presses "Delete"?
- Would a tactful friend have said that?

:::video
youtube_id: W2HVdB4Jbjs
title: "Architecting Agent Memory: Principles, Patterns, and Best Practices — Richmond Alake, MongoDB"
channel: AI Engineer
minutes: 18
why: "Shows further kinds of memory. While watching, ask yourself for each one: who's allowed to write into it?"
:::
