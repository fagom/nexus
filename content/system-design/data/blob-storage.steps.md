## 1
### The first version everybody builds

You are building a marketplace where people sell second-hand furniture. A listing needs photos. You already have an API and a Postgres database, so the first version writes itself:

```python
@app.post("/listings/{id}/photos")
def upload(id, file: UploadFile):
    data = file.read()
    db.execute(
        "INSERT INTO photos (listing_id, bytes) "
        "VALUES (%s, %s)", (id, data))
```

The phone sends the photo to the API, and the API puts it in the database. It works in the demo. Let us follow it with real photos and real people.

### A real upload

Ramesh is selling a sofa. He takes a photo on his phone: **8 MB**. He is on mobile data, uploading at about 1 MB a second.

1. **For 8 seconds**, one of your API workers sits receiving his bytes. It is doing nothing else. If you have 40 workers, **40 people uploading photos at the same time means your API cannot serve anybody's search results.**
2. The worker now holds **8 MB in memory.** A hundred concurrent uploads is 800 MB. Someone uploads a 2 GB video and the process is killed.
3. It inserts 8 MB into Postgres. **That goes through the write-ahead log, and then to every replica**, competing with orders and messages.
4. At 7 seconds, he goes into a lift and loses signal. The upload fails. **He starts again from zero.**

### Now look a year ahead

50,000 new photos a day, 8 MB each, is 400 GB a day. **After a year, 146 TB.**

| Consequence | Why it hurts |
|---|---|
| Backups take days | 99% of what is being backed up is JPEGs |
| Restoring after an incident takes days | Same reason, at the worst possible time |
| Database storage bill | Fast database disk can cost several times to more than ten times what object storage does, per GB, before counting replicas |
| Cache misses on everything | Photo bytes push useful rows and indexes out of memory |
| Serving a listing page | Twelve photos are read out of the database and streamed through your API, on every view |

### What is actually wrong

Separate the two things a photo consists of:

- **Facts about the photo:** it belongs to listing 5513, Ramesh uploaded it, it is 8 MB, it is a JPEG. A few hundred bytes. You query these, join on them and update them. **A database is perfect for this.**
- **The photo itself:** 8 million bytes that you will never query, never join on and never partly update. You only ever want to store the whole thing and hand the whole thing back. **A database is a poor and expensive place for this.**

That distinction produces the whole design. Such large opaque files are called **blobs**, for binary large objects, and there is a kind of storage made for them.

### Object storage, in one paragraph

Services like Amazon S3, Google Cloud Storage and Azure Blob Storage do one thing. You give them a name and some bytes, and they keep them. You give them the name later, and you get the bytes back.

```
PUT  photos/5513/a91f.jpg   + 8 MB
GET  photos/5513/a91f.jpg   → 8 MB
```

The container is called a **bucket** and the name is called a **key**. There are no real folders, the slashes are just part of the name. In exchange for being this simple, they offer effectively unlimited space, a low price per GB and extremely high durability: S3 is designed for eleven nines, achieved by spreading pieces of each object across many disks in several zones.

### Reading the diagram

A phone, your upload API and the database. Imagine the 8 MB travelling along both arrows. By the end of the lesson, **none of those bytes will pass through either box.**

### What an interviewer will push on

*"Is it ever fine to store files in the database?"* Yes. Small files, modest numbers, and a strong wish for them to change in the same transaction as a row, such as a few thousand signature images in an internal tool. Giving the boundary shows you are reasoning and not reciting.

> **New words**
> - **Blob:** a large piece of binary data, such as an image, video or PDF, stored and retrieved as a whole.
> - **Object storage:** a service that stores blobs under string keys, such as S3.
> - **Bucket:** a named container of objects.
> - **Durability:** the likelihood that stored data is not lost.

### Check yourself

**1. Your API has 50 workers and uploads take 10 seconds on mobile. How many uploads per second saturate it?**
About 5. At that rate all 50 workers are occupied receiving bytes.

**2. Which belongs in the database: a photo's owner id, or the photo's bytes?**
The owner id. The bytes go to object storage.

## 2
### Get the bytes out of the way

We want Ramesh's photo in the bucket. The obvious change is: the phone sends it to our API, and our API forwards it to S3. That fixes the database. **It fixes nothing else**: our worker still spends 8 seconds receiving the file and holds it in memory.

What we would really like is for **the phone to upload directly to S3**, with our servers never touching the bytes. There is an obvious problem with that. To write to our bucket you need our secret credentials, and we cannot put those in a mobile app where anybody can extract them.

### The idea: a signed permission slip

The solution is rather elegant. Our server, which does have the credentials, writes out a permission that says:

> The bearer may **PUT one object**, at exactly **`uploads/5513/a91f.jpg`**, of type **image/jpeg**, during the **next 10 minutes**.

and **signs it** with the secret key. The permission and signature are encoded into a URL. S3 can verify the signature, so it knows we issued it and that nobody has altered it. This is a **presigned URL**.

It is like a cloakroom ticket for one hook, valid this evening. Holding it lets you do one specific thing and nothing else.

### Follow the upload now

1. **Phone → our API:** "I want to add a photo to listing 5513. It's a JPEG, about 8 MB." *A few hundred bytes.*
2. **Our API checks** that Ramesh is logged in, owns listing 5513 and is allowed another photo. It generates a key, creates a database row with status `pending`, and signs a URL.
3. **API → phone:** the URL. *Total time on our server: about 20 ms.*
4. **Phone → S3:** an HTTP `PUT` of the 8 MB to that URL. *8 seconds, none of them ours.*
5. **Phone → our API:** "Done."

### The code

The server side is about this much:

```python
@app.post("/listings/{id}/photos")
def start_upload(id, user=current_user):
    require_owner(user, id)
    key = f"uploads/{id}/{uuid7()}.jpg"
    photo = db.create_photo(id, key, status="pending")
    url = s3.generate_presigned_url(
        "put_object",
        Params={"Bucket": BUCKET, "Key": key,
                "ContentType": "image/jpeg"},
        ExpiresIn=600,
    )
    return {"photo_id": photo.id, "upload_url": url}
```

Signing is a local computation. There is not even a call to S3 here.

### Compare

| | Through the API | Presigned |
|---|---|---|
| API worker busy for | 8 s | **20 ms** |
| Memory used on our servers | 8 MB | **nothing** |
| Bandwidth through our servers | 8 MB | **~1 KB** |
| A 2 GB video | Kills a process | Makes no difference to us |

### The security decisions

This is where an interviewer will dig, because a presigned URL is a capability you are handing to an untrusted device.

- **You choose the key. Never the client.** If the client picks the path, it can overwrite someone else's photo.
- **Keep it short-lived.** Minutes. Anyone who obtains the URL can use it until it expires.
- **Limit the size.** A plain presigned PUT does not cap it. A presigned **POST policy** can include a `content-length-range` condition, so the bucket refuses a 50 GB "photo".
- **Do not believe the content type.** A file labelled `image/jpeg` can contain anything. Verify and re-encode it on your side before showing it to other users.
- **Keep the bucket private.** Uploading with a signed URL does not require, and should not come with, public read access.

### Large files and bad connections

For a 2 GB video, one long PUT that must restart from zero when the train enters a tunnel is no good. Object stores support **multipart upload**: the file is sent as parts of, say, 10 MB, each with its own signed URL, in parallel, and a failed part is retried alone. When all have arrived, one call stitches them together. Ramesh loses signal at 95% and resumes at 95%.

### Reading the diagram

Count the arrows from the phone. **1: ask** goes to the API and is tiny. **2: PUT direct** goes to the object store and carries all the weight. The API box has no line to the bucket carrying bytes, and that absence is the design.

### What an interviewer will push on

*"A user uploaded a 40 GB file using your presigned URL and it cost us money. How do you prevent that?"* A POST policy with a `content-length-range`, a per-user quota checked before issuing the URL, rate limiting on URL issuance, and a lifecycle rule that deletes unconfirmed objects in the uploads prefix after a day.

> **New words**
> - **Presigned URL:** a URL carrying a signature that grants a specific operation on a specific object for a limited time.
> - **Multipart upload:** uploading one large object as several parts that can be sent in parallel and retried individually.
> - **Capability:** a token whose possession alone grants permission to do something.

### Check yourself

**1. Why not put the S3 access key in the mobile app and upload with that?**
Anyone can extract it from the app and gain whatever access the key has to your bucket. A presigned URL grants one operation on one object for a few minutes.

**2. Who decides the object's key in a presigned upload, and why?**
The server. Otherwise a client could target, and overwrite, another user's object.

## 3
### Two systems, one photo

The bytes are now in S3 and the facts are in Postgres. That split is right, and it creates a new question: **how do the two stay in agreement?** There is no transaction that spans a database and a bucket.

### What goes in the row

```sql
CREATE TABLE photos (
  id         uuid PRIMARY KEY,
  listing_id bigint  NOT NULL REFERENCES listings,
  owner_id   bigint  NOT NULL,
  object_key text    NOT NULL,
  status     text    NOT NULL,   -- pending, ready, failed
  size_bytes bigint,
  width      int,
  height     int,
  created_at timestamptz NOT NULL DEFAULT now()
);
```

A couple of hundred bytes standing in for 8 million. Store the **key** and not a full URL: the day you change bucket, region or CDN domain, you do not want to rewrite 200 million rows.

Notice what becomes easy, because these are ordinary rows:

- *All photos for listing 5513*, with an index on `listing_id`
- *How much storage is this user using?* is a `SUM(size_bytes)`
- *Does this person own this photo?* is a `WHERE owner_id = ...`

None of these should ever be answered by listing the contents of a bucket. **The database is the index. The bucket is the shelf.**

### The status column is doing real work

A photo moves through states:

```
pending  ──── upload confirmed, processed ────▶  ready
   │
   └──── never arrived, or was not an image ──▶  failed
```

The listing page only ever shows `status = 'ready'`. So a half-finished upload is invisible to buyers and causes no broken image icons.

### Walk through every way it can fail

Because there is no shared transaction, the right exercise is to stop after each step and ask what is left behind.

| It fails after | Left behind | Harm | Cleanup |
|---|---|---|---|
| Row created, phone never uploads | A `pending` row, no object | None visible | Delete `pending` rows older than a day |
| Object uploaded, phone never says "done" | A `pending` row **and** an object | We pay to store it | The bucket event marks it anyway (next step), or the sweeper finds it |
| Object uploaded, processing fails | An object, row `failed` | User sees "couldn't process" | Offer a retry |
| User deletes the photo, object deletion fails | **An object with no row** | We pay for it for ever, and it may be data they asked us to erase | Delete asynchronously with retries, plus a periodic reconciliation |

The general principle that falls out: **order the steps so that a failure leaves an unreferenced object and never a broken reference.** An orphaned file costs a fraction of a cent. A row pointing at a file that does not exist is a broken page for a customer.

So:

- **Creating:** upload the object first, mark the row `ready` last.
- **Deleting:** remove or hide the row first, delete the object afterwards.

### Never overwrite an object

One habit makes a lot of later problems disappear. When Ramesh replaces a photo, do not write new bytes to the old key. **Write to a new key and update the row.**

```
before:  object_key = uploads/5513/0193a1.jpg
after:   object_key = uploads/5513/0193c7.jpg
```

- No reader can ever see a half-replaced image.
- Caches and CDNs need no purging, because it is a new URL. They can keep every object for a year.
- Undo is trivial: point the row back.

The old object is deleted later by the same cleanup process.

### Reading the diagram

The metadata DB and the object store are two separate boxes now. For any piece of information about a photo, ask which box it belongs in. *Who owns it?* Left. *What does it look like?* Right. *Is it ready to show?* Left.

### What an interviewer will push on

*"We pay for 40 TB in S3 and the database only references 25 TB. What happened and what do you do?"* Orphans: abandoned uploads, replaced photos whose old objects were never deleted, failed deletions, and often incomplete multipart uploads, which are billed and do not appear in a normal listing. Add lifecycle rules for the last, and a reconciliation job that compares a bucket inventory with the database, deleting only objects older than a safety window.

> **New words**
> - **Metadata:** data describing other data: owner, size, type, status.
> - **Orphaned object:** a stored file that no database row refers to.
> - **Reconciliation:** periodically comparing two systems and fixing differences.

### Check yourself

**1. When deleting a photo, which goes first: the database row or the object?**
The row. If the second step fails, you are left with an unreferenced file, which is cheap, and not with a broken image.

**2. Why store `object_key` and not the full `https://...` URL?**
Buckets, regions and CDN domains change. With a key, the URL is built at read time and no rows need rewriting.

## 4
### It arrived. It is not ready.

Ramesh's 8 MB photo is in the bucket. Now think about showing it to buyers.

- It is **4032 × 3024 pixels.** The search results page shows it at 320 pixels wide. Sending 8 MB to draw a thumbnail, twenty times per page, would be absurd.
- Phone photos contain **EXIF metadata**, which very often includes **the GPS coordinates where it was taken.** He photographed his sofa at home. Publish the file as is and you have published his home address.
- We have only his word that it is an image at all.
- It might be something that must not be shown to anybody.

So there is work to do between "uploaded" and "visible": validate it, strip the location, make smaller versions, check it. Perhaps three seconds of CPU.

### Who does that work, and when?

**Not the API, during the request.** We have just removed our servers from the upload path. And not the phone, which we do not trust.

The bucket can tell us. Object stores emit an **event** when an object is created. So:

1. Ramesh's PUT completes.
2. **S3 emits `ObjectCreated`** with the key `uploads/5513/0193a1.jpg`.
3. The event lands in a **queue**.
4. A **worker** takes it off the queue and:
   - downloads the object and decodes it, rejecting it if it is not an image
   - re-encodes it, **without the EXIF data**
   - produces 320, 800 and 1600 pixel versions
   - writes those to a `public/` prefix
   - updates the row: `status = 'ready'`, width, height
5. The listing page starts showing the photo.

Notice that this works **even if Ramesh's phone died immediately after the upload** and never said "done". The event comes from the bucket.

### Why the queue in the middle

It would be possible to have the event call the worker directly. The queue earns its place three times:

- **Bursts.** At 7 pm on Sunday, 5,000 photos arrive in ten minutes. They wait in the queue and workers get through them at their own pace.
- **Retries.** A worker crashes halfway through. The message was not acknowledged, so it is delivered again to another worker.
- **Scaling.** Queue getting long? Add workers. It is a clean signal.

### The worker must be safe to run twice

Events and queues typically deliver **at least once**, so the same event will occasionally arrive twice. Design for it:

```python
def handle(event):
    photo = db.get_by_key(event.key)
    if photo.status == "ready":
        return                      # already done
    for size in (320, 800, 1600):
        out = f"public/{photo.id}/{size}.webp"
        storage.put(out, render(event.key, size))
    db.mark_ready(photo.id)         # last
```

Output keys are deterministic, so a second run overwrites identical files and does not create duplicates. The row is marked ready **last**, so it is never ready with a size missing. That property is called idempotency.

### And when it will never succeed

Someone uploads a corrupt file. The worker fails, the message is redelivered, it fails again, for ever. After a few attempts, the message should move to a **dead-letter queue**, the row should become `failed` and Ramesh should be told "we couldn't read this photo". An alert on the dead-letter queue's size tells you when a new kind of failure appears.

One input deserves special mention: a tiny file that declares itself to be 60,000 × 60,000 pixels will try to allocate gigabytes when decoded. **Check dimensions before decoding, and run workers with memory limits.** This is called a decompression bomb.

### What the user sees meanwhile

There is now a gap of a few seconds between upload and ready, and it is a product question:

- Show Ramesh his own photo immediately from the copy on his phone
- Show a "processing" state
- Poll, or push an update when the row becomes ready

It is worth mentioning in an interview that **asynchronous processing changes the UI**, because candidates often leave the user staring at nothing.

### Video is the same shape, bigger

Replace "make three thumbnails" with "transcode into five qualities and cut into 6-second segments", and replace three seconds with twenty minutes. The architecture is identical: direct upload, event, queue, idempotent workers, a status column.

### Reading the diagram

Follow the new path: from the object store to `ObjectCreated`, into the thumbnailer, and from the thumbnailer back to the metadata DB, where it flips the status. None of it is on the path of any user request.

### What an interviewer will push on

*"Thumbnails are being generated twice for about 1% of uploads. Is that a bug?"* It is expected with at-least-once delivery. The question is whether it is harmless, which it is if output keys are deterministic and the status update is idempotent. Trying to guarantee exactly-once delivery is usually the wrong fix.

> **New words**
> - **EXIF:** metadata embedded in photos, such as camera model, time and often GPS location.
> - **At-least-once delivery:** a message will be delivered one or more times, never zero.
> - **Idempotent:** having the same effect whether run once or several times.
> - **Dead-letter queue:** where messages go after repeatedly failing to be processed.

### Check yourself

**1. Why re-encode an uploaded photo even if you do not need another size?**
It strips embedded metadata such as GPS location, and it confirms that the file really is an image.

**2. The worker marks the row `ready` first and then generates the thumbnails. What can a buyer see?**
Broken images, during the generation or for ever if the worker crashes. Mark it ready last.

## 5
### The last direction: out

Upload is solved. But photos are uploaded once and **viewed thousands of times.** A listing page shows twenty images, and there are 30 million page views a day. That is 600 million image downloads. How they are served matters more than anything so far, for both speed and cost.

### Three ways to serve them

**Through your API.** The API reads from S3 and streams to the browser. You have rebuilt the problem from step 1, in the other direction.

**Straight from the bucket.** Your servers are out of the path, which is much better. But the bucket is in one region, so a buyer in Singapore waits for Virginia, and you pay the provider's internet egress price on every single view.

**Through a CDN, with the bucket as origin.** The browser asks a server in its own city. If that server has the thumbnail, it answers in milliseconds. If not, it fetches it from the bucket once and keeps it.

### The numbers

600 million views a day at 60 KB a thumbnail is **36 TB a day.** With a 95% hit rate:

| | Straight from the bucket | Behind a CDN |
|---|---|---|
| Latency for a user far away | 200 ms or more | **~20 ms** |
| Requests reaching the bucket | 600 million/day | **30 million/day** |
| Data leaving the bucket | 36 TB/day | **~1.8 TB/day** |

### The headers follow from a decision we already made

In step 3 we decided **never to overwrite an object.** A new version gets a new key. So the contents of any given URL never change, and we can say so:

```
Cache-Control: public, max-age=31536000, immutable
```

Cache it for a year, everywhere, without checking back. No purging, no "why am I seeing the old photo?" tickets. This is a nice example of a storage decision paying off in a different layer.

### Private files

A listing photo is public. But the same app has **identity documents** that sellers upload for verification, and those must not be readable by anyone who guesses a URL. They get different treatment:

- A separate, private bucket, with no public access
- When an authorised person wants to see one, **the API checks permission and then issues a presigned GET URL valid for a minute or two**
- Responses marked `Cache-Control: private, no-store`
- Access logged

```python
@app.get("/verifications/{id}/document")
def view(id, user=current_user):
    doc = db.get_document(id)
    require_reviewer(user, doc)
    audit.log(user, "viewed", id)
    return redirect(presign_get(doc.key, expires=120))
```

For private content at high volume, such as paid video, CDNs offer **signed URLs or signed cookies** of their own, so the edge checks the signature and you keep the caching.

**"Unguessable URL" is not access control.** URLs end up in browser history, chat messages, logs and referrer headers.

### Keeping the bill down over the years

146 TB a year grows into a serious line item, and most of it is photos of furniture sold long ago. Object stores have **storage classes**: cheaper per GB, in exchange for retrieval fees or delay. **Lifecycle rules** move objects between them automatically:

| Data | Rule |
|---|---|
| Photos on active listings | Standard |
| Originals, once thumbnails exist | Move to infrequent access after 30 days |
| Photos on listings closed for a year | Move to an archive class, or delete per policy |
| Unconfirmed uploads | **Delete after 1 day** |
| Incomplete multipart uploads | **Abort after 7 days** |

### And do not confuse durability with safety

Eleven nines of durability means S3 will not lose your object through disk failure. **It will delete it immediately if your code asks it to.** Against a bad deploy or a compromised key you want bucket versioning, restricted delete permissions and, for important data, a copy in another account.

### The whole thing in thirty seconds

> "Clients upload directly to object storage with a short-lived presigned URL, so bytes never touch our servers. The database holds metadata and a status. A bucket event triggers idempotent workers that validate, strip EXIF and generate sizes, then mark the row ready. Public images are served through a CDN under immutable keys, private files through short-lived signed URLs after a permission check. Lifecycle rules clean up abandoned uploads and tier old originals."

That answers the file-handling part of almost any system design question: Instagram, YouTube, Dropbox, a chat app with attachments.

### Reading the diagram

The finished picture. Trace a byte from Ramesh's camera to a buyer's screen: phone, bucket, worker, bucket, CDN, buyer. **It never passes through your API or your database**, which between them see only a few hundred bytes of metadata.

### What an interviewer will push on

*"A user deletes their account and, under GDPR, their photos must be gone. Walk me through it."* This is a good test of whether you know where the copies are: the originals, every generated size, old versions if bucket versioning is on, copies in a backup account, and cached copies at the CDN, which need an explicit purge since we told it to keep them for a year. Delete by the keys recorded in the database, asynchronously, with retries and a record of completion.

> **New words**
> - **Egress:** data transferred out of a cloud service to the internet, usually billed per GB.
> - **Storage class:** a price and access tier for stored objects.
> - **Lifecycle rule:** an automatic policy that moves or deletes objects based on age or location.
> - **Bucket versioning:** keeping previous versions of an object when it is overwritten or deleted.

### Check yourself

**1. How would you serve a user's uploaded passport scan to a compliance reviewer?**
From a private bucket, through a short-lived presigned URL issued only after a permission check, marked `no-store`, with the access logged.

**2. Why can thumbnails be cached for a year without any purge mechanism for ordinary edits?**
Because objects are never overwritten. An edited photo has a new key and therefore a new URL.

**3. S3 is extremely durable. Name a way you can still lose all the photos.**
A bug or a compromised credential that deletes them. Versioning, restricted permissions and a copy elsewhere protect against that.
