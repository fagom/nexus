## 1
A 5 MB photo sent through the API holds a thread for seconds on a slow phone. Stored as a database column, a million photos add 5 TB to every backup and replica.

## 2
The URL allows one `PUT` of a given key for a few minutes, so no credentials leave your server. Large files use multipart upload, resuming only the failed part. Check size and type afterwards.

## 3
The row says `pending` until the upload is confirmed. A periodic job removes objects that no row refers to and rows that never received bytes, which otherwise accumulate.

## 4
The worker may receive the event twice, so writing the thumbnail to a fixed key makes repeats harmless. Scan uploads for malware before marking them ready for others to see.

## 5
A new version gets a new name, such as a content hash, so it can be cached for a year. Without a CDN, every view pays storage egress and long-distance latency.
