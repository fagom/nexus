## What object storage is

Photos, videos, PDFs, backups, logs and ML datasets are **large, immutable blobs**. They don't belong in a relational database: they bloat backups and replication, and databases aren't built to stream gigabytes. **Object storage** (Amazon S3, Google Cloud Storage, Azure Blob Storage, and S3-compatible systems like MinIO and Ceph) stores them cheaply and durably behind a simple HTTP API:

- `PUT /bucket/key`, `GET /bucket/key` (with byte ranges), `DELETE`, `LIST` by prefix.
- Objects are written whole and are effectively immutable; "updating" means writing a new version.
- Keys look like paths (`users/42/avatar/v3.jpg`), but there are no real directories, just a flat namespace with prefix listing.
- Practically unlimited capacity, with per-object sizes from bytes up to terabytes (multi-part).

## How it achieves durability

S3 advertises **eleven nines** of durability (99.999999999%). Object stores get there by:

- Splitting each object into chunks and storing them with **erasure coding** across many disks and **availability zones**, for example 10 data fragments + 6 parity fragments, any 10 of which rebuild the data. That gives far better durability per byte than keeping three full copies, at ~1.6× storage overhead instead of 3×.
- Continuously **scrubbing** for bit rot and re-replicating fragments from failed disks within minutes.
- Keeping a separate, strongly consistent **metadata layer** (key → fragment locations, version, ACL), which is itself a sharded, replicated database. S3 has offered strong read-after-write consistency since 2020.

Durability isn't backup: a bug or an attacker that deletes objects deletes them durably. Use **versioning**, **object lock** (write-once retention) and cross-account or cross-region replication for important data.

## Keep big bytes off your servers

The most important design pattern: **clients upload and download directly to the object store**, not through your application servers.

**Uploads with pre-signed URLs:**

1. The client asks your API to upload: `POST /uploads {size, type}`.
2. The API checks permissions and quotas, chooses a key (`uploads/2026/12/<uuid>`), and returns a **pre-signed URL**: a time-limited (e.g. 15 min), single-object, signed permission to `PUT`.
3. The client uploads straight to the object store. Large files use **multi-part upload**: split into 8–100 MB parts uploaded in parallel and individually retried, then completed.
4. The store emits an event (`ObjectCreated`) to a queue; workers validate the file, scan it for malware, generate thumbnails or transcode, and the database records the key and metadata.

**Downloads** go through a **CDN** in front of the bucket (private origin, signed URLs or cookies for private content), so popular files are served from edge caches near users, with range requests for video seeking.

Your servers handle only small JSON requests. The heavy traffic goes to infrastructure built for it.

## Storage classes and lifecycle

Costs differ by access pattern:

| Class | Use | Relative storage cost | Retrieval |
|---|---|---|---|
| Standard | hot, frequently read | 1× | instant, free-ish |
| Infrequent access | read monthly | ~0.5× | per-GB fee |
| Archive (Glacier-type) | compliance, old backups | ~0.05–0.2× | minutes to hours |

**Lifecycle rules** move objects automatically (e.g. to infrequent access after 30 days, to archive after 180, delete after 7 years). Also clean up **incomplete multi-part uploads**, which are an easy-to-miss cost.

## Worked example: a photo-sharing app

- 20M photos uploaded per day; average original 3 MB plus three resized versions (~500 KB total).
- Daily new storage: 20M × 3.5 MB ≈ **70 TB/day**, ~25 PB/year. At typical list prices, storage is the dominant cost, so move originals older than 90 days to infrequent access, which roughly halves their cost.
- Uploads: 20M/day ≈ 230/s average, ~1,000/s peak. All direct to storage with pre-signed URLs; the API only signs URLs and writes metadata rows.
- Reads: 2 billion photo views a day, served through the CDN with a 95% hit rate, so only ~100M origin fetches a day reach the bucket.
- Keys are prefixed by a hash (`ab/cd/<uuid>.jpg`) rather than by date, avoiding hot prefixes in older storage systems and keeping listing manageable.

## What interviewers probe

- **Mid level:** store blobs in object storage and metadata in the database; serve through a CDN.
- **Senior:** pre-signed and multi-part uploads, post-upload processing pipelines, storage classes and lifecycle, and durability vs backup.
- **Staff:** cost modelling at petabyte scale (storage, requests, egress), multi-region replication and residency, data deletion and retention compliance, and protection against mass deletion or ransomware.
