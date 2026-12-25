---
title: A store that loses nothing
level: staff
minutes: 15
summary: Millions of disks, some of which break every day. And yet no file may ever get lost. How S3 and its relatives do it, without storing everything three times.
outcomes:
  - Explain erasure coding with a small example
  - Say why the speed of repair decides on durability
  - Recognise which dangers don't come from broken disks
key_points:
  - The list of names and the bytes are two separate systems with quite different worries.
  - First the bytes, then the name. If something breaks off, there's only rubbish and no gap.
  - With erasure coding, 1.4 times the space gives more safety than three copies.
  - Broken disks are planned for. The real danger is people and programs that delete.
references:
  - {kind: article, title: Building and operating a pretty big storage system called S3, url: "https://www.allthingsdistributed.com/2023/07/building-and-operating-a-pretty-big-storage-system.html", source: Andy Warfield, minutes: 30, why: "A senior S3 engineer tells the story, from the physics of the disk to the people. Wonderful."}
  - {kind: paper, title: "Facebook's Tectonic filesystem", url: "https://www.usenix.org/conference/fast21/presentation/pan", source: USENIX FAST 2021, minutes: 40, why: "How one system for exabytes replaces several specialised ones."}
  - {kind: article, title: In S3 simplicity is table stakes, url: "https://www.allthingsdistributed.com/2025/03/in-s3-simplicity-is-table-stakes.html", source: Andy Warfield, minutes: 15, why: "What was added after 18 years, and why every new function is a burden as well."}
interview:
  - q: Why is fast repair so important?
    level: staff
    a: Because data is only lost if further disks fail before the first one's been restored. Suppose an object survives four failures. The fifth has to come within the repair time. If I repair in one hour instead of one day, the window is 24 times smaller for each additional failure, and the probability of loss falls by many orders of magnitude. So I spread the pieces of a disk over very many others, so that hundreds can take part in the repair at the same time.
  - q: Why do you pack small objects together?
    level: staff
    a: Because each object causes fixed costs, an entry in the metadata, checksums, and with erasure coding many small pieces on many disks. With 1 KB of data, the administration would be larger than the content, and a hard disk manages only about a hundred accesses a second. So I collect small ones in a large block and remember in the metadata where in it they're located. When deleting, holes appear, and a cleaning job later copies the remainder together.
---
You have a million disks. Each is excellent: only 1 in 100 breaks a year.

Do the sums: that's 10,000 a year. **27 every day.** While you're reading this lesson, one's dying.

And still you promise your customers: "Your file will be there in a hundred years."

## Two systems

An object store looks like a huge folder: a name goes in, and bytes come out. Inside there are two systems that couldn't be more different.

:::slides
title: Store a photo
nodes:
  c: client 0,1.5 Mia
  f: gateway 4,1.5 Front
  m: db 8.6,0 Names | small and exacting
  d: blob 8.6,3 Bytes | huge and simple
frames:
  - title: "First the bytes"
    text: The photo is cut up and distributed over many disks. It gets an internal number, 88f3. Nobody knows about it yet.
    links: ["c ~> f: cat.jpg", "f ~> d", "d -> f: 88f3"]
  - title: "Then the name"
    text: "\"cat.jpg is now 88f3.\" One tiny write that's either valid or isn't. **From this moment**, the photo exists."
    links: ["f ~> m: cat.jpg → 88f3", "f -> c: ok"]
  - title: "A crash in between"
    text: The bytes are there, but no name points to them. That's rubbish, and somebody sweeps it up later. The other way round, there'd be a name without content, and that would be a **loss**.
    links: ["f ~> d", "f ..> m"]
    hot: [f]
  - title: "Reading"
    text: Look up the name, and fetch the bytes from there.
    links: ["c ~> f: cat.jpg?", "f ~> m", "f ~> d: 88f3"]
:::

The list of names has to be exact and quick, with trillions of entries. It's divided up by name, sorted, so that "everything that starts with `mia/2026/`" can be found. The bytes never change. They're simply there, or they aren't.

:::quiz
questions:
  - q: "Mia overwrites cat.jpg. What happens to the old bytes?"
    options: ["They're overwritten in place", "New bytes are stored under a new number, and the name points to them. The old ones are removed later", "Both are mixed", "Mia gets an error"]
    answer: 2
    why: "That's why nobody ever reads half old and half new. And that's why you can keep old versions so easily: just don't tidy up."
:::

## Safer than three copies, and cheaper

The obvious way is to store everything three times. It survives two dead disks and costs **three times** the space. For an exabyte, that's two exabytes just for safety.

There's something cleverer, and the idea fits on a beer mat. You've got two numbers, 5 and 3. Write down a third: their sum, 8. If you now lose **any one** of the three, you can work it out from the other two.

This is called **erasure coding**. For real, you take, say, 10 pieces of data and calculate 4 additional ones from them. *Any* 10 of the 14 are enough to restore everything.

:::compare
title: Safe, but at what price?
tabs:
  - label: 3 copies
    text: |
      Space: **3.0 times**.
      Survives: 2 failures.
      Reading: from one place, very easy.
      Repair: copy one.
  - label: 10 + 4
    text: |
      Space: **1.4 times**.
      Survives: 4 failures.
      Reading: collect 10 pieces.
      Repair: read 10 pieces to calculate **one**.
  - label: Both
    text: |
      New and often-read data in copies, because that's quick. Later recode it in the background.
:::

The weak point is in the last line of the second tab. If a disk with 20 TB dies, 200 TB have to be read for it. That's why there are variants with additional small group sums, in which only about half the pieces are needed for the most common case, a single failure.

## The race

When is something really lost? Not when disks break. Only when *more* break than it can bear **before the repair is finished**.

:::bars
title: Time to restore a 20 TB disk (calculated)
unit: hours
caption: "At 200 MB/s per disk. With 200 helpers, at half that, because they have other things to do too."
items:
  - {label: "One spare disk receives everything", value: 28}
  - {label: "200 disks share the work", value: 0.3}
:::

So you don't put the 14 pieces on 14 fixed disks. Each object has a **different** combination. If one disk dies, its pieces belong to a million different objects, spread over all the others, and all of them help. 28 hours become less than half an hour.

And the pieces of an object must never be in the same cabinet or in the same zone, since they'd die together.

:::cards
title: What disks do quietly
items:
  - {front: "They return wrong bytes and say \"all right\".", back: "It happens. So a checksum with each piece, checked every time it's read."}
  - {front: "Something nobody's read for three years is broken.", back: "And nobody has noticed. So a job constantly reads through everything, slowly, throughout the year."}
  - {front: "They get slow before they die.", back: "Take them out as soon as they become noticeable, not only when they stop responding."}
  - {front: "50 from the same batch die in the same week.", back: "Failures aren't independent. Mix manufacturers and ages."}
:::

## The real danger

AWS speaks of "eleven nines", 99.999999999% durability per year. With ten million objects, you'd lose one in ten thousand years.

But that only counts **disks**. What really happens looks different:

:::sort
prompt: What does erasure coding protect against?
buckets: [Yes protected, Not protected]
items:
  - {text: "Four broken disks", into: Yes protected, why: "It's made for this."}
  - {text: "A script that deletes the wrong folder", into: Not protected, why: "It's deleted extremely reliably, on all 14."}
  - {text: "A power cut in one zone", into: Yes protected, why: "If the pieces are distributed over zones."}
  - {text: "A bug in the cleaning job that takes living data for rubbish", into: Not protected, why: "The nightmare of every storage engineer."}
  - {text: "An encryption trojan with your access key", into: Not protected, why: "For the store, it's a normal customer."}
:::

Against the last kinds, only **time** helps. Never delete immediately. Mark it first, wait 30 days, then remove it slowly and with an upper limit per day. Keep versions. Have a second, separate copy with a different access. And a deletion job should count: "Today, I'm to delete 40% of all data" isn't a task but an alarm.

:::note
kind: insight
title: Hot and cold
text: "A hard disk manages about 100 to 200 accesses a second, whether it has 2 or 30 TB. Disks get ever larger but not faster. So the art today is in mixing: on every disk a little new, popular data and a lot of old, forgotten data, so that all are equally busy. That's only possible if you have very many customers. It's one of the reasons why a store of your own hardly ever becomes cheaper."
:::

:::think
prompt: |
  "We have three copies in three zones, so we don't need a backup." What do you answer, and what would you set up for a company with 80 TB of customer files in the cloud?
answer: |
  Copies protect against hardware. A **backup protects against yourself**. If someone deletes the wrong folder today, all three copies will be exactly the same within a second: empty. The question isn't "how many?" but "can I get back to yesterday?".

  For the 80 TB: first, switch on versioning. Then deleting only means "there's a newer version called *deleted*", and the old one can be fetched back. Old versions disappear after, say, 60 days, so that costs don't rise without limit. That covers 95% of all accidents, and takes ten minutes.

  Second, a copy in a **different account**, with a different access, ideally in a different region, and set so that nobody can delete it before a deadline, not even an administrator. That helps when an access key falls into the wrong hands. In a cheaper storage class it costs a fraction.

  Third, and this is where most fail: **practise restoring.** Pick 100 random files every quarter, restore them and compare. And measure how long it would take for the 80 TB. If the answer is "nine days", the boss should know that now and not on the day itself.
:::
