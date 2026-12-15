## 1
Ask about file sizes, number of devices and how quickly others must see a change. Durability comes first: losing a file is far worse than syncing it late. Say how conflicts are shown: keeping both copies is safer than silently choosing one.

## 2
With 4 MB chunks, editing one part of a 1 GB file uploads 4 MB. The hash is the chunk's name, so an identical file uploaded by anyone is stored once, subject to privacy choices.

## 3
A version is a list of chunk hashes. The journal numbers every change in a folder, so “what happened after 1,204” has an exact answer. File bytes live in object storage, not the database.

## 4
A long-held connection sends only “something changed”. The device then asks the journal and downloads the chunks it lacks, often none if it already has them locally.

## 5
Both laptops started from version 7. The first upload becomes 8; the second says its base is 7 and is rejected or saved beside it as a conflicted copy for the user to merge.

## 6
Upload missing chunks first and commit the version last, so a half finished upload is invisible. The commit is a compare-and-set on the base version, which is what detects the conflict.

## 7
Offline for a month, a device reads many journal entries and applies them in order. If history was compacted past its cursor, it compares a full listing instead.

## 8
A faulty client could sync deletions to everyone. Keep deleted versions for 30 days, pause when thousands of files disappear at once and roll client releases out to a small share first.
