---
title: "Design: file synchronisation"
level: advanced
minutes: 16
summary: A folder that's the same on every device. The secret lies in not thinking in files but in blocks, and in never throwing anything away silently.
outcomes:
  - Divide files into blocks and transfer only what's changed
  - Tell devices about changes without them asking constantly
  - Treat two simultaneous changes honestly
key_points:
  - A file is a list of blocks. Each block is called by its own fingerprint.
  - The same fingerprint means the same content, so it's never uploaded or stored twice.
  - First the blocks, then the list. That way nobody ever sees half a file.
  - In case of conflict, keep both. Losing someone's work silently is the only unforgivable thing.
references:
  - {kind: article, title: Streaming file synchronization, url: "https://dropbox.tech/infrastructure/streaming-file-synchronization", source: Dropbox, minutes: 12, why: "Explains blocks, block lists and the journal, straight from those who built it."}
  - {kind: article, title: Rewriting the heart of our sync engine, url: "https://dropbox.tech/infrastructure/rewriting-the-heart-of-our-sync-engine", source: Dropbox, minutes: 18, why: "What twelve years of edge cases teach you, and why the rewrite was still right."}
  - {kind: article, title: Inside the Magic Pocket, url: "https://dropbox.tech/infrastructure/inside-the-magic-pocket", source: Dropbox, minutes: 18, why: "Where the blocks end up. A look into a self-built store."}
interview:
  - q: Two devices edit the same file offline. What happens?
    level: advanced
    a: Each device notes which version its change is based on. The first one that comes online turns version 7 into 8. The second also wants to change version 7, and the server refuses, because 7 is no longer the current one. The device then saves its version as a second file with a clear name, for example "conflicting copy from the laptop". Automatic merging I'd only do for formats I understand, never for arbitrary files. The important thing is that nothing disappears.
  - q: How do you store 100 copies of the same video from 100 users?
    level: advanced
    a: Once. Blocks are addressed by a hash of their content, so identical ones have the same name. Each user has only their own list pointing to them. When deleting, a block may only go when no list points to it any more, and that's checked by a separate job after a waiting period. One thing to watch out for is that nobody may get at someone's file merely by knowing the hash. The uploader has to prove that they have the content, or deduplication is limited to each customer.
---
You've got a photo album in which you change one page. Do you have a new copy of the whole album made and sent to your mother?

No. You send her **the one page**, and tell her: "This is the new page 12."

That's precisely what separates a good synchronisation from a bad one.

## From files to blocks

The user sees files. The system sees something else: it cuts each file into blocks of, say, 4 MB, and calculates a fingerprint for each one, a *hash*. The same content always gives the same fingerprint.

A file is then only a **list of fingerprints**:

`holiday.mov = [a1, b7, c3, d9]`

:::slides
title: Mia changes a little in a large file
nodes:
  l: client 0,1.5 Laptop
  m: service 5,0 Lists | who has what?
  b: blob 5,3 Blocks
  p: client 10.6,1.5 Phone
frames:
  - title: "Calculate"
    text: "The laptop cuts the file up again. Three of four fingerprints are the same as before. Only the third is new: e5 instead of c3."
    links: ["l -> l: a1, b7, e5, d9"]
  - title: "Ask"
    text: "\"I want to save this list. What are you missing?\" The answer: only e5."
    links: ["l ~> m: a1 b7 e5 d9", "m ~> l: e5 is missing"]
  - title: "Send only that"
    text: 4 MB instead of 2 GB. If it breaks off, that block is repeated.
    links: ["l ~> b: e5"]
  - title: "Now the list"
    text: Only when all the blocks have arrived does the new list become valid, as version 8. Nobody ever sees a half-finished file.
    links: ["l ~> m: version 8", "m -> p: something new"]
  - title: "The phone catches up"
    text: It fetches the new list, sees that it already has three of the blocks, and gets the fourth.
    links: ["p ~> m: since version 7?", "p ~> b: e5"]
:::

The idea brings a second gift. If a hundred people have the same video, the same fingerprints come out for all of them. When the second one uploads it, the server says: "I'm not missing anything." Finished after one second. This is called **deduplication**.

:::quiz
questions:
  - q: "Somebody inserts a single letter at the very beginning of a 1 GB text file. The blocks are cut every 4 MB. What happens?"
    options: ["One block is new", "All the blocks are shifted by one position, so all have new fingerprints", "Nothing", "The file is damaged"]
    answer: 2
    why: "Fixed boundaries are sensitive to insertions. With content-defined boundaries, you cut where the content has a certain pattern. Then only the first block changes, and the later boundaries stay where they are."
  - q: "Why are the blocks uploaded before the list?"
    options: ["It's faster", "The list is larger", "Otherwise another device might see a list whose blocks don't exist yet", "It makes no difference"]
    answer: 3
    why: "The opposite order leads to files that can't be opened. If it breaks off after the blocks, there are only a few ownerless blocks lying around, and they're cleaned up later."
:::

## How does the phone find out?

Asking every second would be a lot of questions for few answers. Most folders don't change for hours.

So the server keeps a **journal** for each folder, a numbered list of all changes. Each device remembers how far it's read: "I'm at 4,711." And it keeps one connection open, over which only one thing comes: *"There's something new."* Then it asks: "Everything after 4,711, please."

You know this pattern: the open connection is only the bell. **The truth is in the journal.** If the bell fails, the device asks every few minutes anyway, and nothing is lost.

## When two people change the same thing

Mia is on a plane and changes the budget. Ben changes it too, in the office. Both started from version 7.

:::compare
title: What do you do?
tabs:
  - label: The last one wins
    text: |
      Simple. And Ben's two hours of work are gone without a word.

      **Never.** This is the mistake after which people leave.
  - label: Merge
    text: |
      Works if you understand the format, for example with text by lines or in your own document type.

      With a photo or a spreadsheet, it's guesswork.
  - label: Keep both
    text: |
      `Budget.xlsx` and `Budget (conflicting copy, Mia's laptop).xlsx`.

      Not elegant, but **honest**. People can decide, because everything is there.
:::

It's detected with the version number: "I'm changing 7." If the server is already at 8, there's a conflict. No clocks involved.

:::sort
prompt: What are the two devices doing, conflict or not?
buckets: [Conflict, No conflict]
items:
  - {text: "Mia edits plan.txt, and Ben edits list.txt", into: No conflict, why: "Different files. Both simply come in."}
  - {text: "Both save exactly the same content", into: No conflict, why: "The same fingerprints. Nobody has to decide anything."}
  - {text: "Mia renames the folder, and Ben adds a file inside it", into: No conflict, why: "Provided you identify folders by an ID and not by their name. This is where simple designs fail."}
  - {text: "Mia deletes a file that Ben is just changing", into: Conflict, why: "When in doubt, keep it. A file too many is a nuisance, and one too few is a loss."}
:::

## The numbers

100 million users with 20 GB each: two **exabytes**, before copies. On the other hand, the lists are small. A billion files a day with perhaps a kilobyte each is manageable.

So the two parts live completely different lives. The **blocks** go into a huge, simple store that knows nothing except "give me e5". The **lists and the journal** belong in a database with transactions, because there every detail has to be right. A block is never changed, only created and at some point thrown away. That's why it's so easy to copy and to cache.

:::order
prompt: "Mia deletes a video. What happens, in which order?"
items:
  - The list gets the note "deleted" as a new version
  - The other devices hear about it and remove their copy
  - For 30 days, it can be restored
  - A job checks whether any other list still points to the blocks
  - Blocks that nobody needs are really deleted
why: "Between the first step and the last lie weeks. That's intentional, because the most frequent request to support is \"I've deleted something by mistake\"."
:::

:::cards
title: Everyday horrors
items:
  - {front: "An encryption trojan changes 40,000 files, and the synchronisation dutifully distributes it to all devices.", back: "Synchronisation isn't a backup. What saves you are old versions and \"set everything back to yesterday\". In addition, an alarm for \"unusually many changes\"."}
  - {front: "\"Résumé.doc\" and \"résumé.doc\" in the same folder", back: "On Linux that's two files, and on a Mac usually one. You have to have a rule for such cases, and there are dozens of them."}
  - {front: "A program is just writing the file while you're reading it.", back: "Wait until it's been quiet for a moment, or you'll be uploading half a state."}
  - {front: "200,000 small files", back: "Here the number of requests is the problem and not the bytes. Pack many together into one."}
:::

:::note
kind: insight
title: Trust the smaller state
text: "When Dropbox rewrote the heart of its program, much of the effort went into tests that play through millions of random sequences: rename, crash, delete, network gone. Synchronisation is a problem where every single step is easy, and only the **combinations** are difficult. Such things you can't think through completely, but you can have them tried out by a machine."
:::

:::think
prompt: |
  An architect's office has 30 employees and model files of 3 GB each. They change them every few minutes, and each time a few hundred kilobytes are different. Synchronisation takes too long, and there are conflicting copies daily. What helps?
answer: |
  Two different problems.

  **Speed.** If a few hundred kilobytes are changed, few blocks should be new. If it nevertheless takes long, the program probably rewrites the whole file in a different order each time, or compresses it. Then all the fingerprints are new, and no trick with blocks helps. Look first at how many blocks really change per save. If it's few, smaller blocks with content-defined boundaries help. In addition, devices in the same office can pass blocks directly to each other instead of taking the detour via the internet.

  **Conflicts.** Here the technology is innocent. 30 people working on the same file is a question of working method. A file in this format can't be merged, so only one may have it at a time: a **lock**, "Mia has been working on it since 10:14". It should be visible, expire by itself, and be able to be broken by a colleague. That isn't modern, but it's right, because a conflict costs hours here.

  In the longer term, divide the model into parts (floor by floor) that reference each other. That makes both problems smaller at once. By the way, the big programs of the trade are doing precisely this with a central model.
:::
