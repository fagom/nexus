---
title: Writing together in one document
level: staff
minutes: 15
summary: Five cursors in the same sentence, and nobody gets in anybody's way. How it works behind the scenes, and why the big ones do it more simply than you'd think.
outcomes:
  - Explain why positions become wrong when several people write
  - Compare OT, CRDTs and a server with the last word
  - Design the storage so that nothing is lost and loading is quick
key_points:
  - One server per document puts all changes in order. That makes almost everything easier.
  - Your own typing appears at once. The server corrects it afterwards if necessary.
  - For objects with properties, "the last one wins, per property" is often enough.
  - Save the changes and now and then a snapshot. The cursors are never saved.
references:
  - {kind: article, title: How Figma's multiplayer technology works, url: "https://www.figma.com/blog/how-figmas-multiplayer-technology-works/", source: Figma, minutes: 25, why: "Why they decided against OT and against a pure CRDT. An excellent example of a well-reasoned decision."}
  - {kind: article, title: Making multiplayer more reliable, url: "https://www.figma.com/blog/making-multiplayer-more-reliable/", source: Figma, minutes: 12, why: "What was added so that nothing's lost if the server crashes."}
  - {kind: article, title: An interactive intro to CRDTs, url: "https://jakelazaroff.com/words/an-interactive-intro-to-crdts/", source: Jake Lazaroff, minutes: 25, why: "To understand the alternative by playing with it."}
interview:
  - q: When would you choose CRDTs?
    level: staff
    a: When there's no central place that could decide, or when it's often out of reach. For instance an app that works offline for days, devices that synchronise directly with each other, or content that the server can only see in encrypted form. If there's a server and people are mostly online, I let it determine the order. That's easier to understand, uses less memory and allows permission checks at every change. For text I'd use a finished library either way.
  - q: Two servers both believe that they're responsible for the same document. What happens?
    level: staff
    a: Without protection, both accept changes, and the document splits into two versions. So responsibility is a lease with an increasing number, and every write to the log carries it. The storage refuses anything with an older number. The old server learns of it on its next write, lets go of the document and disconnects its users, who then land with the new one. Their unconfirmed changes are still in the browsers and are sent again.
---
The document contains: `The cat sleeps.`

At the same moment, Mia and Ben change something. Mia writes "black " at position 4. Ben deletes "sleeps" from position 8.

Mia's change arrives first: `The black cat sleeps.` Then comes Ben's: *"delete 6 characters from position 8."* And so `The blaat sleeps.` is what remains.

Neither of them did that. **Ben's position 8 no longer meant the same thing** when his change arrived.

This is the core problem. Everything else follows from it.

## Three answers

:::compare
title: What do you do about positions that are wrong?
tabs:
  - label: Convert (OT)
    text: |
      "Since you sent this, 6 characters have been inserted before it. So your 8 is now a 14."

      *Operational transformation.* This is how Google Docs does it. Needs a server that determines the order. The conversion rules are tricky, but the documents stay slim.
  - label: Name (CRDT)
    text: |
      Each character has its own name. "Delete the characters #s1 to #s6."

      Then nothing can shift. Works without a server. The price is more memory, because the names have to be stored.
  - label: Don't write text
    text: |
      In a drawing program, there are no positions but **objects**. "Rectangle 7: colour = blue."

      If two change the *same property*, the last one wins. Figma does it like this, and it's far simpler.
:::

The third answer is often overlooked. If your product consists of cards, shapes or table cells, you don't need either OT or CRDTs. If Mia changes the colour of the rectangle and Ben its size, both are kept.

:::quiz
questions:
  - q: "In a task board, Mia moves a card and Ben changes its title at the same time. What do you need?"
    options: ["Operational transformation", "\"The last one wins\", separately for each property. The two don't touch each other", "A lock on the whole board", "A CRDT for text"]
    answer: 2
    why: "Column and title are two different properties. There's only a conflict if both change the title, and then the last one is an acceptable answer for a short title."
:::

## One document, one server

:::slides
title: How a letter travels
nodes:
  m: client 0,0 Mia
  b: client 0,3 Ben
  s: service 5,1.5 Document server | only one
  l: stream 10,0 Changes | numbered
  k: blob 10,3 Snapshots
frames:
  - title: "Show it at once"
    text: Mia types. The letter appears **immediately**, without asking anybody. Waiting even 50 ms when typing would be unbearable.
    links: ["m -> m: x"]
  - title: "Put in order"
    text: The change goes to the one server that's responsible for this document. It gives it the next number, 812, and writes it down.
    links: ["m ~> s: x", "s ~> l: 812"]
  - title: "Distribute"
    text: Everybody gets 812, Mia too. For her it's the confirmation. If something else came in before it, her browser adjusts its version.
    links: ["s ~> b: 812", "s -> m: 812 ok"]
  - title: "Take a snapshot"
    text: Every few hundred changes, the entire document is saved. Whoever opens it loads the last picture plus the few changes since then.
    links: ["s ~> k: state at 800"]
:::

**One** server per document sounds like a bottleneck. But it's exactly right: a document has 5 people, perhaps 50. That's nothing for one server. And millions of documents are spread over thousands of servers. Order is needed only *within* a document.

The rule from the second picture is essential: **write down first, then confirm.** If the server crashes, another reads the last snapshot and the changes after it, and carries on. What wasn't confirmed is still in Mia's browser and is sent again, with its ID, so that it doesn't appear twice.

## Cursors, colours, names

You can see where Ben's cursor is. It moves 20 times a second. Do you save that?

:::sort
prompt: Does it belong in the permanent log?
buckets: [Yes save it, No only pass it on]
items:
  - {text: "A letter was typed", into: Yes save it, why: "That's the document."}
  - {text: "Ben's cursor is on line 12", into: No only pass it on, why: "In a second it will be wrong. Whoever joins gets the current state."}
  - {text: "Mia has selected a paragraph", into: No only pass it on, why: "Only interesting as long as she's there."}
  - {text: "Mia has made a comment", into: Yes save it, why: "And attached to a **place in the text** that wanders along when something's inserted before it."}
:::

## The small, difficult things

:::cards
title: What takes most of the time
items:
  - {front: "Undo", back: "Mia presses Ctrl+Z. Undo her last change, and not that of Ben, who has typed since. So each person needs their own list, and the undoing is a new change."}
  - {front: "An order in lists", back: "If something's inserted between position 3 and 4, don't renumber everything. Give it 3.5. Figma does this with fractions, and only *one* object changes."}
  - {front: "Moving A into B, while someone moves B into A", back: "Both would disappear in a circle. The server checks it and refuses the second."}
  - {front: "Two hours offline", back: "Send the changes afterwards. With text, it usually works technically, but the sentence can become nonsense. Show what's come together."}
:::

:::order
prompt: Mia opens a large document. In which order?
items:
  - "Find the responsible server"
  - "Check whether she's allowed to"
  - "Load the last snapshot"
  - "Apply the changes since then"
  - "Join in, and from now on receive everything new"
  - "Show the others' cursors"
why: "Between the fourth and fifth there mustn't be a gap. That's why she says \"I'm at 812\", and the server sends everything after that."
:::

And the permissions are checked by the server for **every change**, and not only when opening. If Ben is made a reader in the middle of it, his next letter must be refused.

:::note
kind: insight
title: Why a boss is so good
text: "From the outside, it looks as though everybody were equal. Inside, there's one server with the last word for each document. This recurs again and again in this course: with a shard, with a partition, with a lock. **Make the area small enough, and one responsible party is no longer a bottleneck.** It's one of the most useful ideas there is."
:::

:::think
prompt: |
  You have a form with 40 fields that several clerks edit at the same time: case files. Now and then, someone overwrites somebody else's work. Management wants "it to work like in Google Docs". What do you suggest?
answer: |
  The bug first: today the form probably sends all 40 fields on saving. Whoever saves last therefore overwrites the 39 they hadn't touched at all with old values. The smallest and most effective correction is **only to send the fields that have been changed**. With that, most of the cases disappear, in one day's work.

  For the rest, when two really do change the same field, a version number per field helps. "While you were typing, Ben changed the address. Yours, or his?" For a case file, this is better than an automatic decision, because behind it there are facts, and only one is right.

  Then the visible part, which is what management really likes about it: small pictures showing who has the file open, and a coloured border around the field where someone's typing. For this, you need an open connection and a little fleeting state. That's a week's work, and it prevents conflicts **before** they arise, because people see each other and talk.

  Only the long free-text field, "case notes", could really use joint writing. There, take a finished editor with Yjs, for this one field. Or ask whether separate entries with a name and time wouldn't be better, as in a logbook. In a case file, they probably would, since later somebody will want to know who wrote what and when.
:::
