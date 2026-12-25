---
title: Storing large files
level: intermediate
minutes: 13
summary: Photos, videos, backups. Why they don't belong in the database, how a phone uploads without bothering your server, and where the bill comes from.
outcomes:
  - Design an upload that survives a dropped connection
  - Explain how file storage hardly ever loses anything
  - Estimate the costs and lower them
key_points:
  - The file goes into object storage and the note about it into the database.
  - Let clients upload directly, with a signed address. Your server only checks permission.
  - Large files are sent in parts. If one fails, only this one is repeated.
  - It isn't storing that's expensive, but often what flows out.
references:
  - {kind: docs, title: Uploading objects using multipart upload, url: "https://docs.aws.amazon.com/AmazonS3/latest/userguide/mpuoverview.html", source: Amazon S3, minutes: 15, why: "How uploads in parts work, with limits and tidying up."}
  - {kind: docs, title: Uploading objects with presigned URLs, url: "https://docs.aws.amazon.com/AmazonS3/latest/userguide/PresignedUrlUploadObject.html", source: Amazon S3, minutes: 8, why: "The signed address in detail."}
  - {kind: article, title: IO devices and latency, url: "https://planetscale.com/blog/io-devices-and-latency", source: PlanetScale, minutes: 15, why: "Why storage over the network behaves differently from a disk in the computer."}
interview:
  - q: How do users upload a 5 GB video?
    level: intermediate
    a: Not through my application servers. The client asks my server for permission. It checks the user and the size, creates an entry with the status "uploading", and returns signed addresses for the parts. The client uploads the parts directly into object storage, several at a time, and repeats only those that fail. At the end it reports completion, my server puts the parts together, and an event starts the processing. Uploads that are never finished are deleted by a rule after a few days.
  - q: Why not store pictures in the database?
    level: intermediate
    a: It works for a few small ones and has the advantage of a joint transaction. With many, the database becomes large, backups take for ever, and the memory is filled with pictures instead of indexes. Every delivery occupies a database connection. Object storage is many times cheaper per gigabyte, and a CDN can fetch from it directly. So I store only the key, size and type in the database.
---
A furniture store has a small, very well-kept showroom. Every item has its card with a price and a number. The wardrobes themselves are in a hall outside the city, in a simple grid: *aisle 7, shelf 3*.

Nobody would think of putting all the wardrobes in the showroom. With data, people do it all the time.

## Card here, wardrobe there

Databases are good at small things that are searched, sorted and changed. A video is none of that. It's large, it's never changed, and nobody searches in it.

For this there's **object storage**, such as Amazon S3, Google Cloud Storage or Cloudflare R2. It can do very little: put something down under a name, fetch it, delete it. In return it's cheap, practically unlimited, and hardly ever loses anything.

:::sort
prompt: Showroom or hall?
buckets: [Database, Object storage]
items:
  - {text: "Title, owner and upload date of a video", into: Database, why: "It's searched and sorted by that."}
  - {text: "The video itself", into: Object storage, why: "Large and unchangeable."}
  - {text: "The key: `videos/8f3a/original.mp4`", into: Database, why: "The connection between the two."}
  - {text: "Last night's database backup", into: Object storage, why: "Ideally with a different provider account, so that one mistake doesn't hit both."}
:::

## Uploading without a detour

The obvious solution is for the phone to send the video to your server, and for the server to pass it on. Then every byte passes through you **twice**, and ten people with slow mobile connections keep ten of your connections busy for minutes.

It's better if your server only gives permission.

:::slides
title: An upload that hardly touches your server
nodes:
  c: client 0,1.5 Phone
  s: server 5.4,0 Your server
  o: blob 5.4,3 Object storage
  d: db 10.8,0 Database
  w: worker 10.8,3 Processing
frames:
  - title: "Ask for permission"
    text: The phone reports a video of 800 MB. The server checks who it is and whether that's allowed, and notes it as "uploading".
    links: ["c ~> s: may I?", "s -> d: uploading"]
  - title: "The signed address"
    text: The server signs an address that's valid for precisely this file and for 15 minutes. That's a calculation of a few microseconds.
    links: ["s ~> c: address"]
  - title: "Upload directly"
    text: 800 MB go straight into storage. Your server doesn't see any of it.
    links: ["c ~> o: 800 MB"]
  - title: "Finished, carry on"
    text: Storage reports the arrival. A worker checks the file, creates smaller versions and sets the entry to "ready".
    links: ["o ~> w: new file", "w -> d: ready"]
:::

Downloading works in the same way, with a signed address too, or via the CDN.

:::note
kind: warning
title: Trust nothing that comes in
text: "The file is called `holiday.jpg` and is in truth a program. Never go by the name. Check the size and content **after** uploading, serve files from users under a separate domain, and only show them when they've been checked. The signed address should prescribe the size and type as well."
:::

## In parts

After 700 of 800 MB, Mia's train goes into a tunnel. Start again from the beginning?

:::order
prompt: How does an upload that survives interruptions work?
items:
  - Announce the upload and get a number for it
  - Cut the file into parts, for example of 10 MB each
  - Send several parts at the same time
  - Send only the missing parts again after a break
  - "Report: all there, put them together"
why: "It's called multipart upload. Only the last step makes the file visible. Nobody ever sees half a video."
:::

Parts that never belong to a finished file are still sitting there and cost money. You can't see them in the ordinary list. So set up a rule that deletes them after a few days. It's forgotten in nearly every project.

## Why hardly anything gets lost

S3 is designed for eleven nines of durability: 99.999999999% a year. If you store ten million files, you'd expect to lose one of them in ten thousand years. How is that done with disks that break all the time?

:::compare
title: Two ways of keeping something safe
tabs:
  - label: Three copies
    text: |
      The same file on three disks in different buildings.

      Simple and quick to read. Costs **three times** the space.
  - label: Clever parts
    text: |
      The file is cut into, say, 10 parts, and 4 extra ones are calculated. **Any 10 of the 14** are enough to restore everything.

      Up to four disks may fail, and it needs only **1.4 times** the space. It's called *erasure coding*.
:::

Large storage systems work the second way. In addition, they constantly read everything through in the background and repair damage before a second piece breaks.

:::quiz
questions:
  - q: "With 10 data parts and 4 extra ones, how much space does 1 TB take up?"
    options: ["1.4 TB", "1 TB", "3 TB", "4 TB"]
    answer: 1
    why: "14 parts, each a tenth of a terabyte. Compared with three copies, that's less than half, and it survives more failures."
  - q: "Eleven nines of durability. What does that **not** protect you from?"
    options: ["Broken disks", "A power failure", "Fire in a building", "A script of your own that deletes the wrong folder"]
    answer: 4
    why: "Storage reliably does what it's told, deleting included. Against that, versioning helps, along with a copy that nobody can delete."
:::

## Where the bill comes from

Storing is cheap, roughly 2 cents per gigabyte a month with the large providers. The surprise comes with *sending out*: with them, a gigabyte to the internet costs several cents, **every time**.

:::bars
title: 10 TB of pictures, each viewed ten times a month (an example)
unit: $
caption: "Calculated at $0.023 per GB stored and $0.09 per GB sent, typical list prices of large clouds. Discounts and free allowances not included."
items:
  - {label: "Storing 10 TB", value: 230}
  - {label: "Sending 100 TB", value: 9000}
:::

:::cards
title: How to lower the bill
items:
  - {front: "Pictures are 4,000 pixels wide and shown at 400.", back: "Create suitable sizes and modern formats. It saves up to 95% of the transfer, and the page is faster."}
  - {front: "Everything goes straight from storage to the user.", back: "Put a CDN in front. It's cheaper per gigabyte, and some providers charge nothing at all for sending out."}
  - {front: "Three-year-old videos that nobody watches.", back: "A rule moves them to a cheaper class. But watch out: fetching from there costs extra, and with archives it takes hours."}
  - {front: "Millions of files of 2 KB each.", back: "You also pay per request. Pack small things together, or put them in a database."}
:::

:::think
prompt: |
  A user deletes their account. Their photos are in object storage and the entries are in the database. In which order do you delete, and what happens if it goes wrong in the middle?
answer: |
  There's no joint transaction across the two, so one of them comes first. If you delete the files first and then something breaks, the database shows photos that no longer exist, and users see broken pictures. If you delete the entries first, files are left that nobody knows about any more. You pay for them for ever, and with personal data that's also a legal problem.

  It's better in three steps. First mark the entries as "to be deleted", which makes them invisible at once. Then a job deletes the files, and it doesn't matter if it runs several times, because deleting something that's gone does no harm. Only when all the files are gone does it remove the entries. If it breaks off, the mark is still there, and the next run carries on.

  As a safety net, compare the two from time to time, and look for files without an entry. And don't forget the other places: smaller versions, the CDN and backups. For backups there's usually a fixed deadline after which they're overwritten, and that belongs in the privacy policy.
:::
