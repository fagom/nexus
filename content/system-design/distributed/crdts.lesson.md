---
title: CRDTs
level: staff
minutes: 15
summary: Data that can be changed in several places without agreement, and still ends up the same everywhere. How it works, and what it can't do.
outcomes:
  - Name the rule that merging has to follow
  - Construct a counter and a set that never contradict themselves
  - Judge whether a CRDT is the right tool
key_points:
  - If the order and the number of merges don't matter, everybody automatically arrives at the same result.
  - "The trick is always the same: save more than the bare value, for example who contributed what."
  - Deleting is the hard part. You have to remember that something is gone.
  - '"The same everywhere" doesn''t mean "right". Rules such as "never below zero" can''t be enforced this way.'
references:
  - {kind: article, title: An interactive intro to CRDTs, url: "https://jakelazaroff.com/words/an-interactive-intro-to-crdts/", source: Jake Lazaroff, minutes: 25, why: "You build one yourself while reading, with small pixel pictures to try out. The best start."}
  - {kind: article, title: About CRDTs, url: "https://crdt.tech/", source: Martin Kleppmann and others, minutes: 10, why: "The collection point for papers, libraries and products."}
  - {kind: video, title: "CRDTs: The Hard Parts", url: "https://www.youtube.com/watch?v=x7drE24geUw", source: Martin Kleppmann, minutes: 70, why: "What looks easy in the introductions and goes wrong in practice, such as moving things and interleaved text."}
interview:
  - q: How does a counter work that's incremented in several regions without agreement?
    level: staff
    a: Each region only ever counts up its own part and knows the last state of the others, so Europe 5, USA 3, Asia 2. The total is the sum. When merging, the larger number is taken for each region. Because each part only grows and only one writes it, that's always right, no matter how often or in which order it's merged. For decrements, I keep a second counter of the same kind and subtract it. What I can't do is guarantee that the result never drops below zero.
  - q: For a joint text editor, CRDT or a central server?
    level: staff
    a: If there's a server anyway and users are mostly online, it can determine the order, and that's simpler. Many well-known products do it that way. I take a CRDT if working offline for long periods is a core feature, if devices should synchronise directly with each other, or if the server may only see encrypted data. I'd use a mature library such as Yjs or Automerge and wouldn't write the algorithm for text myself.
---
Mia and Ben are writing a shopping list, each on their own phone, both in the cellar without reception.

Mia adds *milk*. Ben adds *bread*. When they come up again, the list should contain both. Nobody has asked anybody, there was no boss, and yet the result is right.

With a list to which things are only added, it's easy. **What if it always worked like that?**

## The rule behind it

There's a family of data structures that have exactly this property. They're called **CRDTs**, *conflict-free replicated data types*. The mystery is smaller than the name. Merging has to follow three simple rules:

- **The order doesn't matter.** Mia with Ben is the same as Ben with Mia.
- **The grouping doesn't matter.** First the two and then Carla, or the other way round.
- **Repetition doesn't matter.** If you merge the same thing twice, nothing happens.

If these three are true, messages may be late, come twice or overtake each other. In the end everybody has the same.

You know an operation that can do this: **the maximum**. The greatest number out of 3, 7 and 5 is 7, no matter in which order you look and whether you see the 5 twice.

:::quiz
questions:
  - q: "Which way of merging satisfies all three rules?"
    options: ["Uniting two sets", "Adding: 3 + 5", "Appending one list to the other", "Averaging"]
    answer: 1
    why: "Uniting sets doesn't care about order or repetition. If you add, a message that comes twice counts double. If you append, the order depends on who was first."
:::

## A counter without a boss

"Likes" are to be counted in Europe and the USA, without asking across the ocean each time. A single number won't do. If both count from 10 to 11, you can't see afterwards whether that was one like or two.

The trick: **save more than the total.** Everybody counts for themselves.

:::slides
title: Counting on two continents
nodes:
  e: region 0,1.5 Europe
  u: region 10.8,1.5 USA
  m: note 5.4,0 Merge | larger one per region
frames:
  - title: "Everybody has two compartments"
    text: "The state is called: Europe 5, USA 3. Total 8. Both know it."
    links: ["e <-> u: E5 U3"]
  - title: "The line is cut"
    text: "Europe counts two likes in *its* compartment: E7 U3. The USA counts one in its own: E5 U4."
    links: ["e ..> u"]
    hot: [e, u]
  - title: "Together again"
    text: "Per compartment, the larger one counts: E is max(7, 5) = 7, U is max(3, 4) = 4. Together 11. All three likes are there."
    links: ["e ~> m: E7 U3", "u ~> m: E5 U4"]
  - title: "Once more, by mistake"
    text: "The same message comes a second time. max(7, 7) stays 7. Nothing happens."
    links: ["e ~> u: E7 U3 (again)"]
:::

If you also want to count down, you keep a second counter for "minus", which likewise only grows. The value is plus minus minus.

## Deleting is harder

Back to the shopping list. Ben deletes *milk*. Mia's phone still has *milk* on it. If you simply unite the two lists, **the milk comes back**. Always.

So the list has to remember that something was deleted. Such a marker is called a **tombstone**.

And what if Ben deletes the milk while Mia is adding it *once more*? For this every entry is given its own invisible number:

:::compare
title: Who wins, adding or deleting?
tabs:
  - label: Naively
    text: |
      A list of names and a list of deleted names.

      If "milk" has been deleted once, it can never come back. The tombstone is valid for ever.
  - label: With numbers
    text: |
      Mia adds milk#1. Ben sees #1 and deletes **#1**. Meanwhile Mia adds milk#2.

      #2 stays, because Ben couldn't have known it. Deleting only applies to what you've seen. It's called *observed-remove*, or "add wins".
  - label: The price
    text: |
      Tombstones pile up. You may only clear them away when you're sure that **everybody** has seen them, including the old tablet in the drawer.
:::

## Text, together

The royal discipline is writing together. "Insert an X at position 5" is useless as soon as somebody else has added something further forward: then position 5 is a different place.

Text CRDTs therefore give **each character its own identity**, and say "insert X *after character #ab12*". That's valid no matter what's been happening around it. The well-known libraries **Yjs** and **Automerge** do this and store it so cleverly that it takes up little space.

:::sort
prompt: CRDT or not?
buckets: [A good fit, Not suitable]
items:
  - {text: "Notes app that has to work for days without a network", into: A good fit, why: "The core case. Every device is a full copy."}
  - {text: "Balance that must never go below zero", into: Not suitable, why: "Two devices could each spend the last 10 euros. Merging can do sums, but it can't refuse anything afterwards."}
  - {text: "Who's online at the moment", into: A good fit, why: "Each server reports its own, and the set is united."}
  - {text: "Allocating the last seat", into: Not suitable, why: "One has to win and the other has to be told **beforehand**. That needs agreement."}
:::

The dividing line is important: CRDTs guarantee that everybody sees **the same**. They don't guarantee that it **makes sense**. If Mia moves the meeting to 3 p.m. and Ben to 4, then afterwards it says the same thing everywhere, but one of the two will be surprised.

:::note
kind: insight
title: A small dose is often enough
text: "Many well-known tools aren't pure CRDTs, but borrow the idea. Figma, for example, describes that a central server is in charge, with the principle of \"the last change per property wins\". Mia changes the colour and Ben the size of the same rectangle: both remain. If there's a server anyway, that's considerably simpler."
:::

:::order
prompt: You need several people to edit the same thing. In which order do you check the solutions?
items:
  - "Is it enough if only one can edit at a time?"
  - "Can conflicts be detected and shown to the user?"
  - "Can a server determine the order, per field or per object?"
  - "Do we need a CRDT, with a finished library?"
why: "From simple to demanding. A surprising number of apps get by with the first two."
:::

:::think
prompt: |
  A company is building an app for warehouse workers who count stock in halls without reception. Several people count the same shelves. In the evening everything is merged. Someone suggests using a CRDT counter, "because it never has conflicts". What do you think?
answer: |
  First clarify what a number means here. A CRDT counter **adds up** contributions. That's right for "3 taken out", "5 put in". But if Mia and Ben both count the *same* shelf and both write down "12", a counter would make 24 out of it. The structure would be free of conflicts and the result would be nonsense.

  A stocktake is an **observation**, not a change. Save it as such: shelf 7, 12 pieces, counted by Mia, at 14:10. These entries are only ever added, so merging is trivial: unite the sets. It's a CRDT too, the simplest there is.

  Whether 12 and 13 contradict each other is then a question for people. The app shows "shelf 7: two different results" and sends someone to count again. That's better than any automatic solution, because the correct answer isn't in the data but on the shelf.

  And withdrawals during the count have to be recorded as movements, so that the two can be set off against each other.
:::
