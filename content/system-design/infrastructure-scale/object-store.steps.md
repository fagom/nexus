## 1
A listing or permission check touches only small records, while reading a video streams gigabytes. One system for both would do each badly. So an upload writes the bytes first and the metadata last, which is the moment the object exists.

## 2
The object appears only once its metadata commits, so a reader never sees half a file. Orphaned bytes are collected later.

## 3
Splitting into 8 data and 4 parity fragments survives any 4 losses using 1.5 times the space, against 3 times for three copies.

## 4
With the fragments spread widely, rebuild takes minutes rather than hours, shrinking the window in which another failure hurts. Placing fragments in different racks or zones stops one power failure taking several at once.

## 5
Keys beginning with today's date all land in one range. The system splits it, or you prefix keys with a hash. Ordered keys make listing a folder cheap, which hashing alone would lose.

## 6
A billion 4 KB files stored separately waste space and seeks. Packing needs compaction later to reclaim deleted entries.

## 7
Replication protects against hardware, not mistakes. Soft deletion with a delay gives time to notice. Keep a backup in another account that the cleanup job has no permission to delete.
