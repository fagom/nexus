## 1
### The file is the problem

A woman who teaches cooking records a video: 40 minutes on how to make biryani, shot in 4K on her phone. The file is **6 gigabytes.** She wants it on your platform, and in an hour a man in Siliguri should be able to watch it on a ₹9,000 phone over 4G.

This lesson follows that file from her phone to his, and it starts with the most mundane part: **getting it off her phone at all.**

### Scope and numbers

Pin the question down first:

- Creators **upload**, viewers **watch**. Comments, search, recommendations and live streaming are out
- A video should be watchable **within minutes** of upload
- Playback should **start in about a second or two** and not stall

```
uploads     500,000 videos a day      ≈  6 per second
views       1 billion a day           ≈ 12,000 starts per second

storage     500k × ~2 GB with renditions  ≈ 1 PB a day
delivery    1B views × ~150 MB watched    ≈ 150 PB a day
```

Two lines to read aloud. **Uploads are few and enormous. Viewing is where the scale is**, and in particular, **bytes delivered are 150 times bytes stored per day.** That predicts that the CDN and the bandwidth bill will dominate the design.

### The naive upload

A form that posts the file to our API server:

```python
@app.post("/videos")
def upload(file: UploadFile):
    s3.put_object(Body=file.file.read(), ...)
```

Walk through it with her file:

- Her upload speed at home is 8 Mbps. **6 GB takes about 100 minutes**
- At minute 83, her wifi drops for four seconds. **The request fails. She starts again from zero**
- Our API server has held a connection open for 83 minutes, buffering gigabytes. **Twenty creators doing this at once exhaust it**
- Every byte crossed our servers on its way to storage, so **we paid to move it twice**

Two separate fixes are needed: **the bytes should not go through our servers, and a failure should not cost the whole upload.**

### Fix 1: upload straight to object storage

Object stores such as S3 can issue a **presigned URL**: a temporary link that grants permission to write one particular object, signed by us. So the flow becomes:

1. Her app asks our API: *I want to upload a video*
2. We check who she is, create a video record with status `uploading` and **return a presigned URL**
3. **Her phone sends the bytes directly to object storage**
4. When it is done, her app tells us

Our server handled two tiny JSON requests. **The 6 GB never touched it.**

### Fix 2: upload in parts

Object stores support **multipart upload.** The file is cut into parts, say 8 MB each, so about 750 parts, and each is uploaded separately.

```
biryani.mp4  (6 GB)

part   1  ████████  done
part   2  ████████  done
  ...
part 612  ████████  done
part 613  ███░░░░░  ← wifi dropped here
part 614  ░░░░░░░░
  ...
part 750  ░░░░░░░░
```

When her wifi returns, the app asks which parts exist and **continues from 613.** She has lost four seconds and not 83 minutes. This is a **resumable upload.** It also lets the app send four parts in parallel and show a progress bar that means something.

When all parts are in, one final call tells the store to assemble them into a single object.

### Do not trust the client's "done"

A small point with real consequences. Her app says the upload finished. Before doing anything expensive with it, **verify on the server**: the object exists, its size and checksum match and it is actually a video within our limits. The presigned URL should also be narrow: one key, a maximum size, a short expiry.

Then set the status to `uploaded` and emit an event. **Something else will pick it up from there.**

### Keep the original

The object she uploaded is the **original**, and it is kept, untouched. Everything we serve will be derived from it. In three years, when a better compression format exists or we find a bug in our processing, **we will want to make new versions, and she will have deleted the file from her phone.** It can move to cheap storage, and it should not be thrown away.

### Reading the diagram

Two boxes: a creator marked **resumable upload** and a bucket of **originals**, with an arrow straight between them. Notice what is *not* on that arrow: any server of ours.

### What an interviewer will push on

*"A user uploads a 5 GB video. Walk me through it."* The API issues presigned URLs, the client uploads parts directly to object storage and resumes after failures, we verify the completed object and then emit an event to start processing. The two points to hit: bytes bypass the app servers, and uploads are resumable.

> **New words**
> - **Object storage:** a service for storing large files as objects addressed by key, such as S3.
> - **Presigned URL:** a time-limited, signed link that permits a specific operation on an object without other credentials.
> - **Multipart upload:** uploading a large object as separate parts that are combined at the end.

### Check yourself

**1. A 3 GB upload in 10 MB parts fails after 250 parts have been stored. How much must be re-sent?**
About 500 MB: the remaining parts. The 2.5 GB already stored is kept.

**2. Why upload directly to object storage and not through the API servers?**
Large, slow uploads would tie up the servers' connections, memory and bandwidth for a long time. With a presigned URL, the servers handle only small control requests.

## 2
### Nobody can watch what she uploaded

We have her file: 6 GB, 4K, in the format her phone likes. Imagine simply serving it.

- The man in Siliguri has 4G doing about **3 Mbps.** Her file needs about **20 Mbps** to play smoothly. **He would watch for 3 seconds and then buffer for 20**
- His phone's screen is 720 pixels tall. **He would be downloading four times the pixels it can show**
- Her phone records in a codec that some older devices and browsers **cannot decode at all**
- And the file is one piece, so to watch minute 31 his player may need to fetch an awful lot first

So before anyone can watch it, the video must be **processed.** The central operation is **transcoding.**

### What transcoding is

A video file is compressed. **Transcoding** means decompressing it and compressing it again with different settings: a different resolution, a different bitrate or a different codec. It is very **CPU-intensive**, easily minutes of compute per minute of video.

From her one original, we produce several versions, called **renditions**, known together as a **bitrate ladder**:

| Rendition | Resolution | Bitrate | Size of her 40 min | For |
|---|---|---:|---:|---|
| 240p | 426 × 240 | 0.4 Mbps | 120 MB | A bad connection |
| 480p | 854 × 480 | 1.2 Mbps | 360 MB | **4G in Siliguri** |
| 720p | 1280 × 720 | 2.5 Mbps | 750 MB | Decent mobile |
| 1080p | 1920 × 1080 | 5 Mbps | 1.5 GB | Home wifi |
| 4K | 3840 × 2160 | 16 Mbps | 4.8 GB | A television |

### Cut it into segments

The second thing processing does is at least as important. **Each rendition is cut into small pieces of a few seconds each**, called segments, and a text file called a **manifest** lists them.

```
biryani/720p/seg-0001.m4s    seconds 0–4
biryani/720p/seg-0002.m4s    seconds 4–8
...
biryani/720p/seg-0600.m4s    seconds 2396–2400
```

A player never downloads "the video". It downloads the manifest, then segment 1, plays it while fetching segment 2 and so on. **Nearly everything good in the rest of the lesson comes from this**: fast starts, seeking, changing quality mid-video and caching.

The two common formats for this are **HLS** and **DASH.**

### It is not one job

Besides the renditions, the platform needs thumbnails, captions, a check for prohibited content and perhaps a copyright match. So processing is a set of tasks, **some of which depend on others**:

```
                 ┌──▶ encode 240p ──┐
                 ├──▶ encode 480p ──┤
original ──▶ split ──▶ encode 720p ──┼──▶ package + manifest ──▶ publish
                 ├──▶ encode 1080p ─┤
                 └──▶ encode 4K ────┘
     │
     ├──▶ thumbnails
     ├──▶ audio ──▶ captions
     └──▶ safety checks ─────────────────────────────▶ (gate publish)
```

That shape is a **DAG**, a directed acyclic graph: tasks as boxes, dependencies as arrows and no loops. It says precisely what can run in parallel, what must wait and **what to rerun if one box fails.**

### How it is run

An orchestrator holds the DAG and its state. Tasks whose dependencies are done are put on a queue, and a pool of workers takes them.

```python
def on_task_done(video_id, task):
    state.mark_done(video_id, task)
    for t in dag.ready_after(video_id, task):
        queue.put(Task(video_id, t))
```

Each task must be **idempotent**: it reads its input from object storage and writes its output to a fixed path. If a worker dies halfway through encoding 720p, the task is retried and overwrites its own partial output. **The other renditions are untouched.** Workflow engines such as Temporal or Step Functions exist for exactly this.

Encoding workers are a good fit for **spot instances**, since an interrupted task is simply retried, and the queue lets the pool grow in the evening when creators upload.

### Publish early

A nice product detail. All five renditions might take 25 minutes. **The 480p might be ready in 4.** There is no reason to wait: publish when the low renditions and the safety checks are done, and add 1080p and 4K to the manifest as they arrive. She sees her video live in minutes, with a small "HD processing" label.

### Reading the diagram

Two new boxes: **processing DAG** and **segments + manifests**, in a line after the originals. Follow her file: one object enters the DAG and **thousands of small objects come out.** For 40 minutes at 4 seconds a segment and five renditions, work out roughly how many. (About 3,000.)

### What an interviewer will push on

*"What happens between upload and the video being watchable?"* An event starts a DAG: split, transcode into a ladder of resolutions in parallel, cut into segments, generate manifests, thumbnails and captions and gate on safety checks. Mention idempotent tasks with retries, and publishing low renditions first.

> **New words**
> - **Transcoding:** converting a video to a different resolution, bitrate or codec.
> - **Rendition:** one encoded version of a video at a given resolution and bitrate.
> - **Segment / manifest:** a few seconds of one rendition / the file listing the segments a player can fetch.
> - **DAG:** directed acyclic graph. A set of tasks with dependencies and no cycles.

### Check yourself

**1. Why produce several renditions of one video?**
Viewers have very different bandwidth, screens and devices. A player needs a version that it can download faster than it plays.

**2. The 1080p encoding task crashes at 90%. What needs to be redone?**
That task only. Its inputs are unchanged and the other renditions are independent.

## 3
### He presses play

The man in Siliguri taps the biryani video. He is on a bus. This step is what his phone does in the next forty minutes, and it is cleverer than it looks, **because almost all the intelligence is in the player and almost none is in the server.**

### First, the manifest

His player fetches one small text file. In HLS, the top-level one looks like this:

```
#EXTM3U
#EXT-X-STREAM-INF:BANDWIDTH=400000,RESOLUTION=426x240
240p/index.m3u8
#EXT-X-STREAM-INF:BANDWIDTH=1200000,RESOLUTION=854x480
480p/index.m3u8
#EXT-X-STREAM-INF:BANDWIDTH=2500000,RESOLUTION=1280x720
720p/index.m3u8
#EXT-X-STREAM-INF:BANDWIDTH=5000000,RESOLUTION=1920x1080
1080p/index.m3u8
```

It is a menu: *this video is available at these four qualities, each needs this many bits per second and here is where to find its list of segments.*

### Then, segments, one at a time

From then on, the player is in a loop: **fetch a segment, add it to a buffer, play from the buffer.** A segment is 4 seconds of video in an ordinary file, fetched with an ordinary `GET`.

And after each one, it has learned something valuable: **how fast that download went.**

### Watch it decide

Follow his bus ride.

| Time | What the player observes | Buffer | What it fetches next |
|---|---|---:|---|
| 0:00 | Knows nothing yet | 0 s | **480p, cautiously.** Start fast |
| 0:01 | Got it at 6 Mbps. **Playback begins** | 4 s | 720p |
| 0:40 | Steady at 4 Mbps | 25 s | 720p |
| 6:12 | **Bus enters the hills.** Last segment arrived at 900 kbps | 18 s | **240p** |
| 6:30 | Still slow, but 240p keeps up | 16 s | 240p. **The picture is soft. The video never stopped** |
| 9:45 | Town again. 8 Mbps | 22 s | 480p, then 720p |

This is **adaptive bitrate streaming**, ABR. The decision rule, simplified:

```python
def next_rendition(ladder, throughput, buffer_s):
    if buffer_s < 5:
        return ladder[0]                  # danger: go low
    safe = 0.8 * throughput               # leave a margin
    fits = [r for r in ladder if r.bitrate <= safe]
    return fits[-1] if fits else ladder[0]
```

*If the buffer is nearly empty, take the smallest. Otherwise take the best that fits within 80% of the measured speed.*

### The buffer is the whole trick

The buffer is the seconds of video already downloaded and not yet played. It works like a water tank between an unreliable supply and a tap: **the network can misbehave for as long as there is water in the tank.** At 6:12 he had 18 seconds stored, which gave the player time to notice and drop to a quality it could sustain.

And the ordering of bad outcomes is the product insight: **a blurry picture for three minutes is much better than a spinner for ten seconds.** ABR is a machine for choosing the first over the second.

### Why the switch is seamless

Changing quality mid-video works because of how the renditions were made in step 2: **they are all cut at the same timestamps**, and each segment begins with a complete frame, called a keyframe, that does not depend on anything before it. So 720p's segment 93 can be followed by 240p's segment 94 with no gap. It is a constraint on the encoder that makes the player's job possible.

### What the server did

Almost nothing, and that is the architectural point. **There is no streaming server holding a session for him.** There is no state anywhere about the fact that he is watching. His phone made a few hundred independent `GET` requests for static files.

That means delivery scales the way serving images scales: **put the files behind a CDN and add nothing else.** A million people watching is a million clients fetching static files. That is the next step.

### Starting fast

Time to first frame matters a great deal: people abandon a video that takes more than a couple of seconds to start. The levers, briefly: a small manifest, a short or low-quality first segment, serving both from a nearby edge and, in an app, **prefetching the first segment of the video he is likely to tap next.**

### Seeking

A free consequence worth a sentence. He drags to minute 31, where the dum is opened. The player computes that minute 31 is segment 466 **and fetches segment 466.** Nothing before it is needed.

### Reading the diagram

New on the right: a viewer marked **ABR 480p ↔ 1080p** and **CDN edges, >95% hits.** The double-headed arrow in that label is this step. Narrate the bus entering the hills: what does the viewer request, from which box, and what changes?

### What an interviewer will push on

*"How does playback stay smooth on a changing network?"* Adaptive bitrate streaming: the video exists as aligned segments at several bitrates, and the player chooses each next segment's rendition from measured throughput and buffer level. Point out that the server side is stateless static file delivery.

> **New words**
> - **Adaptive bitrate (ABR):** switching between renditions during playback according to network conditions.
> - **Buffer:** video that has been downloaded and not yet played.
> - **Keyframe:** a frame that can be decoded without reference to earlier frames.
> - **HLS / DASH:** the two common protocols for segmented HTTP video streaming.

### Check yourself

**1. A player measures 3 Mbps, has 20 seconds buffered and uses 80% as its safety margin. The ladder is 0.4, 1.2, 2.5 and 5 Mbps. Which rendition does it pick?**
1.2 Mbps. 80% of 3 Mbps is 2.4, and 2.5 does not fit.

**2. Why must all renditions be segmented at the same timestamps?**
So the player can switch between them at any segment boundary without a gap or repeated footage.

## 4
### Where do the bytes come from?

The biryani video does well. A food writer shares it and on Sunday evening, **300,000 people are watching it at the same time**, most at 720p, about 2.5 Mbps each.

> 300,000 × 2.5 Mbps = **750 gigabits per second**

For one video. No set of servers in one building is going to send that, and even if it did, the viewers in Kochi would be fetching from 2,500 km away.

### Put copies near the viewers

A **CDN** is a network of servers in hundreds of cities, many of them **inside the networks of internet providers themselves.** It caches our files and serves them from the location nearest each viewer.

Follow segment 93 of the 720p rendition:

1. **The first person in Kochi** to reach it asks the Kochi edge. The edge does not have it, so it **fetches it from us**, once, and keeps it
2. **The next 40,000 people in Kochi** ask the same edge for the same file, **and are answered locally.** We never hear about them

For a popular video, **well over 95% of requests are served by edges.** Netflix takes the idea further with its own appliances, Open Connect, placed inside ISPs.

### This is an unusually good fit

It is worth saying why video caches so well:

- **A segment never changes.** Segment 93 of the 720p rendition is the same bytes for ever, so it can be cached for a year with no invalidation problem. If a video is re-encoded, the new files get new URLs
- **Everyone requests the same objects**
- **The requests are predictable**: whoever fetched segment 93 will want 94

```http
Cache-Control: public, max-age=31536000, immutable
```

### The problem with many edges

Now the second-order effect. There are, say, **300 edge locations.** The video is published at 6 pm and shared widely at once. Segment 1 of the 720p rendition is requested in all of them within a minute.

**Every one of the 300 misses, and every one comes to our storage for the same file.** Multiply by 600 segments and five renditions and a viral launch is hundreds of thousands of requests against the origin, in minutes, for perhaps 3,000 distinct files.

### An origin shield

So put **one more cache layer between the edges and us.** All edges in a part of the world miss into the same mid-tier cache, the **origin shield**, and only the shield talks to storage.

```
viewers      edges            shield         storage

40k ──▶  [ Kochi    ] ──┐
25k ──▶  [ Chennai  ] ──┼──▶ [ shield ] ──▶ [ segments ]
60k ──▶  [ Mumbai   ] ──┤     Mumbai
18k ──▶  [ Kolkata  ] ──┘
```

Segment 1 is requested by 300 edges. **The shield fetches it from storage once**, and answers the other 299. It also **coalesces** requests that arrive while that fetch is still in progress, the same single-flight idea as in the URL shortener.

Think of regional warehouses between a factory and the shops. The factory ships one lorry to each region and not a parcel to every shop.

### Count the layers

For one hour of that Sunday, roughly:

| Layer | Requests it sees |
|---|---:|
| Viewers' players | 270 million |
| Served by edges | 265 million |
| Passed to the shield | 5 million |
| **Reached our storage** | **A few thousand** |

Each layer removes most of what the previous one let through.

### Pull, or push?

By default a CDN **pulls**: it fetches a file the first time someone asks. For most videos that is right.

For something **known in advance to be huge**, the season finale that drops at 8 pm on Friday, platforms **push** the files to edges beforehand, during quiet hours. The first viewer then gets a hit, and the launch does not begin with a wave of misses.

### The long tail

The other end of the distribution matters too. Most videos on a large platform are watched rarely: a school play from 2019 with 40 views. **It will not be in any edge cache when someone does watch it**, so that viewer's segments come from the shield or storage, a little slower. That is acceptable, and it is why origin capacity cannot be zero.

### Private videos

One question that often follows. If segments are public files on a CDN, **how is a paid or private video protected?** With **signed URLs or signed cookies**: our API checks that the viewer is allowed and issues a short-lived signature, which the edge verifies before serving. For studio content, the segments are also encrypted and the key is delivered through a DRM system.

### Reading the diagram

A new box: **origin shield**, between segments and the CDN edges. Trace segment 1 of a brand new viral video from left to right and back: how many times is it read from storage, and how many times is it sent to a viewer?

### What an interviewer will push on

*"A video suddenly gets millions of concurrent viewers. What happens to your storage?"* Very little. Segments are immutable and cached at CDN edges, with an origin shield collapsing misses from many edges into one fetch per file. Mention pre-warming for predictable launches.

> **New words**
> - **CDN edge:** a cache server located close to viewers.
> - **Origin shield:** an intermediate cache that all edges fetch through, so the origin sees few requests.
> - **Origin:** the source of truth for content, here object storage.

### Check yourself

**1. 200 edges each miss on the same segment at about the same time, with an origin shield that coalesces requests. How many fetches reach storage?**
One.

**2. Why can video segments be cached for a year?**
They are immutable. Any change to the video produces new files with new URLs.

## 5
### Read the invoice

The platform works and is growing. Finance sends over the quarterly infrastructure bill and asks engineering to explain it. Illustrative, per month:

| Line | |
|---|---:|
| **Delivering video to viewers (egress)** | **₹41 crore** |
| Transcoding compute | ₹5 crore |
| Storage | ₹7 crore |
| Everything else: APIs, databases, search | ₹2 crore |

Look at the shape. **Sending bytes is three quarters of the cost of the company's infrastructure.** All the servers that engineers spend their days thinking about are in the bottom line.

This step is about reasoning from that fact, because it changes which engineering work is valuable, **and because reasoning about cost is one of the clearest staff-level signals in a design interview.**

### Why egress dominates

The structure of the product guarantees it. A video is transcoded **once.** It is stored **once.** It is delivered **every time anyone watches it.**

Take the biryani video:

```
transcode once              ≈ ₹200
store for a year            ≈ ₹150
deliver 1 million views
  × 400 MB × ₹0.6 per GB    ≈ ₹2,40,000
```

**Delivery is about 700 times everything else combined.** And it scales with success.

### So the question becomes: how do we send fewer bytes?

There are several levers, and the most interesting is the **codec**: the algorithm used to compress the video.

Newer codecs produce the same visual quality in fewer bits. The price is that **they take much more computation to encode.**

| Codec | Bytes for the same quality | Encoding compute | Plays on |
|---|---:|---:|---|
| **H.264** | 100% | 1× | Practically everything |
| **HEVC (H.265)** | about 60-70% | about 3-5× | Most modern phones |
| **AV1** | about 50% | **about 10-20×** | Newer devices, growing |

Read the AV1 row against the invoice. **Spend 15 times more on the small line to halve the big line.**

### Whether that is a good trade depends on the video

This is the heart of the step, and it is a two-line calculation. Encoding is paid **once per video.** Savings are earned **once per view.**

Suppose encoding in AV1 costs an extra ₹2,500, and saves 200 MB per view, worth ₹0.12.

> break-even = ₹2,500 ÷ ₹0.12 ≈ **21,000 views**

Now apply it:

| Video | Views | Extra encode | Saved | Verdict |
|---|---:|---:|---:|---|
| The biryani video | 1,000,000 | ₹2,500 | **₹1,20,000** | **Obviously yes** |
| A school play | 40 | ₹2,500 | ₹5 | **Obviously not** |
| A new upload, unknown | ? | ₹2,500 | ? | **Wait and see** |

The last row suggests the policy, and it is what large platforms do:

1. **Encode every upload cheaply**, in H.264. It plays everywhere and costs little
2. **Watch the views**
3. When a video crosses the break-even point, or is clearly heading for it, **queue a second encode in AV1**
4. Serve AV1 to devices that support it and H.264 to the rest

```python
def should_upgrade(video):
    expected_views = predict_remaining_views(video)
    saving = expected_views * saving_per_view(video)
    return saving > 2 * encode_cost(video)     # with margin
```

Since a small share of videos receives most views, **upgrading a few percent of the catalogue captures most of the possible saving.**

### Other levers on the same line

- **Do not send pixels nobody can see.** Cap the rendition at the player's size. A 4K stream into a 6-inch preview window is pure waste
- **Encode per title.** A talking head against a wall needs far fewer bits than a football match at the same quality. Choosing the bitrate ladder per video saves a meaningful share
- **Do not buffer too far ahead.** Many viewers leave in the first minute. A player that downloads 10 minutes in advance has paid to send 9 minutes nobody watched
- **Improve the CDN contract**, or peer directly with large ISPs. Not glamorous, very effective

### And the storage line

The callout's second half. Storage follows the same logic in reverse. **A rarely watched video's original can move to cold storage**, which costs a fraction as much and takes longer to read. Its high renditions can be deleted and regenerated if it is ever wanted. Step 7 develops this.

### How to say it in an interview

> "I'd expect egress to dominate, because a video is encoded once and delivered millions of times. So I'd spend compute to save bandwidth where it pays: everything gets a cheap H.264 ladder, and videos that pass a view threshold get re-encoded in AV1, which halves their bytes. The threshold comes from dividing the extra encoding cost by the saving per view."

### Reading the diagram

The boxes are unchanged. Put a price on the arrows. The arrow from creator to originals is crossed once per video. **The arrow from CDN edges to viewers is crossed a billion times a day.** An optimisation is worth roughly as much as the arrow it shortens.

### What an interviewer will push on

*"What's the biggest cost in this system and how would you reduce it?"* Bandwidth to viewers. Reduce bytes per view with better codecs for popular videos, per-title bitrates, resolution capping and less over-buffering, and justify the codec choice with a break-even view count.

> **New words**
> - **Egress:** data sent out to clients or other networks, usually billed per gigabyte.
> - **Codec:** an algorithm for compressing and decompressing audio or video.
> - **Break-even:** the point at which savings equal the cost incurred to obtain them.

### Check yourself

**1. A better codec costs ₹4,000 extra per video to encode and saves ₹0.20 per view. At how many views does it pay for itself?**
20,000.

**2. Why is it usually wrong to encode every upload with the most efficient codec available?**
Most videos get very few views, so the extra encoding cost is never recovered through bandwidth savings.

## 6
### Six hours is too long

A wedding videographer uploads **a three-hour ceremony** at noon. The couple want to show their grandmother at dinner.

Our pipeline, as described so far, has a task called *encode 1080p.* Encoding high-quality video runs, say, at **half real time** on one machine. So:

> 3 hours of video ÷ 0.5 = **6 hours**

It will be ready at six o'clock. And we have **4,000 encoding machines, most of them idle.** One machine is working on this video and the other 3,999 cannot help.

### And it is fragile

Before making it faster, notice the other problem. At 5:47 pm, **97% done, the spot instance running it is reclaimed.** The task is retried, as designed. **From the beginning.** It will now be ready at midnight.

A six-hour task on interruptible hardware may, unluckily, never finish at all.

### Both problems have one cause

**The unit of work is too big.** And we already know a natural way to make it smaller, because the output is going to be cut into segments anyway.

### Split first, then encode

Reorder the pipeline: **cut the original into chunks, encode each chunk as an independent task, then join the results.**

```
3-hour original
      │
      ▼  split at keyframes
[ c1 ][ c2 ][ c3 ][ c4 ]  ...  [ c180 ]     1 minute each
      │     │     │     │           │
      ▼     ▼     ▼     ▼           ▼
     w1    w2    w3    w4   ...    w180      180 workers,
      │     │     │     │           │        in parallel
      └─────┴─────┴──┬──┴───────────┘
                     ▼
              join + write manifest
```

Each chunk is one minute of video, which takes **about 2 minutes to encode.** With 180 workers running at once:

> split ~1 min + encode ~2 min + join ~1 min ≈ **4 minutes**

**Six hours has become four minutes**, on the same hardware we already owned, for roughly the same total compute. Grandmother watches it at dinner.

This is the same shape as MapReduce: split the input, process the pieces independently, combine.

### And the fragility is gone too

Rerun the reclaimed instance. A worker dies while encoding chunk 112. **Chunk 112 is retried on another worker and takes 2 minutes.** The other 179 are untouched. The cost of a failure went from six hours to two minutes.

```python
@task(retries=3, idempotent=True)
def encode_chunk(video_id, n, rendition):
    out = f"work/{video_id}/{rendition}/{n:05}.mp4"
    if storage.exists(out):
        return out                    # done on a previous try
    src = storage.get(f"work/{video_id}/src/{n:05}.mp4")
    storage.put(out, ffmpeg_encode(src, rendition))
    return out
```

Note the existence check and the deterministic output path. **The task can be run twice, or by two workers, and the result is the same.**

### The details that make it correct

Splitting video has a few real subtleties, and knowing one or two is impressive:

- **Cut at keyframes.** Most frames in compressed video are stored as differences from earlier frames. A chunk that starts in the middle of such a run cannot be decoded on its own
- **Keep audio whole, or take care at the joins.** Audio encoded in independent pieces can click at the boundaries, so it is commonly processed as one task, which is cheap
- **Quality can jump between chunks** if each encoder makes its own decisions about bitrate. A fast first pass over the whole video, to produce shared settings, avoids visible seams
- **Align the output segments** across all renditions, as ABR requires

### Waiting for the last one

One effect from the tail latency lesson appears immediately. **The join waits for all 180 chunks.** If each has a 1% chance of landing on a slow machine, **some chunk is slow in most jobs**, and the whole video waits for it.

The same remedy applies: **speculative execution.** When 95% of the chunks are done and a few are taking much longer than their peers, start duplicate tasks for those on other workers and take whichever finishes first. It is safe precisely because the tasks are idempotent.

### Do not let one video take everything

And one from the fairness side. Someone uploads **a 24-hour recording of their aquarium**: 1,440 chunks, times five renditions, 7,200 tasks at once. **Every other creator's video is now queued behind a fish tank.**

So cap the number of chunks any one video or account may have running at once, and keep a priority for short videos and for the first low rendition of each upload. Time to first playable version is the metric creators feel.

### Reading the diagram

The box labelled **processing DAG** now has a new interior: split, fan out, join. Trace the wedding video through it, then kill the worker on chunk 112 and say exactly what is redone.

### What an interviewer will push on

*"A two-hour film takes hours to transcode. How do you make it take minutes?"* Split it at keyframes into chunks, encode them in parallel across many workers and join the outputs. It also makes retries cheap. Mention stragglers and capping per-video concurrency.

> **New words**
> - **Speculative execution:** starting a duplicate of a slow task elsewhere and using whichever copy finishes first.
> - **Fan-out / fan-in:** splitting work into parallel tasks / combining their results.

### Check yourself

**1. A 2-hour video encodes at real-time speed. It is split into 120 chunks and there are 120 workers. Ignoring split and join, how long does encoding take?**
About one minute.

**2. Why must chunk boundaries be at keyframes?**
Other frames are encoded as differences from earlier frames, so a chunk beginning on one could not be decoded independently.

## 7
### Five years later

The platform now holds **400 million videos.** Every one was processed the same way on the day it arrived: a full ladder of renditions, stored on fast storage, ready to play.

An analyst runs one query and brings the result to a meeting:

```
share of catalogue     share of all views last month

top 1%                          78%
next 9%                         19%
next 40%                         2.9%
bottom 50%                       0.1%
```

**Half of everything we store received one tenth of one percent of the viewing.** Two hundred million videos: school plays, screen recordings of bugs, forty-second clips of somebody's ceiling.

And each of them is sitting on fast storage, **in five resolutions, including 4K.**

### Treat videos differently

The same treatment for every video was simple and is now very expensive. The fix is **tiers**, decided by how much a video is actually watched.

| Tier | Which videos | Renditions kept | Original | Extra |
|---|---|---|---|---|
| **Hot** | Top ~1% | Full ladder, **plus AV1** | Cold storage | Pushed to CDN edges |
| **Warm** | Next ~10% | Full ladder, H.264 | Cold storage | |
| **Cool** | Next ~40% | **240p, 480p, 720p only** | Cold storage | Higher ones made on demand |
| **Cold** | Bottom ~50% | **480p only** | **Archive storage** | Everything else made on demand |

It is how a library works. Bestsellers are on the front table in several copies, ordinary books are on the shelves and the parish records from 1931 are in the basement, **and still available if you ask.**

### What it saves

Take one cold video, a 10-minute clip:

```
before: 240p + 480p + 720p + 1080p + 4K   ≈ 1.9 GB, fast storage
after:  480p                              ≈ 90 MB,  fast storage
        original                          → archive, ~1/10 the price
```

A reduction of **over 90% on fast storage for that video**, repeated 200 million times.

### "But what if someone watches one?"

They can. That is the design constraint: **nothing may become unwatchable.**

A man searches for his late father's channel and opens a video with 11 views, on a television.

1. The manifest offers **480p**, so **it plays immediately**
2. The request is recorded. The system queues a job to produce 720p and 1080p from the original
3. A few minutes later, or the next time he opens it, **the better renditions are there**
4. If the video keeps being watched, its tier rises on its own

For formats that are cheap enough to produce, some platforms transcode **just in time**, encoding segments as they are first requested. It trades a slower first view for storing nothing.

### Deciding the tier

A batch job runs daily over view counts, with a little hysteresis so that videos do not bounce between tiers:

```python
def target_tier(v):
    views = v.views_last_90d
    if views > 100_000: return "hot"
    if views > 1_000:   return "warm"
    if views > 20:      return "cool"
    return "cold"

def should_demote(v):
    return v.age_days > 180 and v.days_in_tier > 30
```

Promotion should be **fast**, since a video can go viral in an afternoon, and demotion **slow and cautious**, since it deletes renditions that would cost compute to remake. **New uploads are never cold**: nobody knows yet what they will become.

### The one irreversible mistake

Everything above can be undone, because every rendition can be regenerated **from the original.** Which identifies the single file that must be protected above all others. **Deleting an original to save storage is permanent.** It can move to the cheapest archive tier there is, with retrieval measured in hours, and it should stay, with replication and with deletion guarded more carefully than anything else in the system.

### Justifying a new codec

The callout: **justify a new codec with egress saved against compute spent.** Step 5 gave the per-video version. At the level of a proposal to the company, it becomes:

> "Re-encoding the top 1% of the catalogue in AV1 costs about ₹6 crore in compute, once. That 1% is 78% of our ₹41 crore monthly egress, about ₹32 crore, and AV1 would cut roughly 40% of it for the half of viewers whose devices support it: about ₹6.4 crore a month. It pays for itself in about a month. Re-encoding the bottom 50% would cost far more and save almost nothing."

Scope, cost, saving, payback period and the part you would **not** do. That paragraph is what a staff engineer's design document sounds like.

### The whole answer, in one minute

> "Uploads go straight to object storage in resumable parts. An event starts a DAG that splits the video, transcodes chunks in parallel into a bitrate ladder and writes aligned segments and manifests. Players do adaptive bitrate over plain HTTP, and segments are immutable, so a CDN with an origin shield serves nearly all traffic. Cost is dominated by egress, so popular videos earn expensive codecs, and the long tail keeps a single low rendition with the original in archive storage and higher renditions made on demand."

### Reading the diagram

The full system, end to end. Run two videos through it: the biryani video with a million views and the clip of somebody's ceiling with four. **They pass through the same boxes and should cost wildly different amounts.** Say where the difference is made.

### What an interviewer will push on

*"Storage costs are growing faster than revenue. What do you do?"* Show that views follow a power law and tier by it: full renditions and premium codecs for the head, few renditions for the tail with on-demand transcoding and originals in archive storage. Note that originals are never deleted, since everything else can be regenerated from them.

> **New words**
> - **Long tail:** the large number of items that each receive very little traffic.
> - **Storage tier:** a class of storage with its own price and access speed, such as standard or archive.
> - **Just-in-time transcoding:** producing a rendition when it is first requested and not in advance.

### Check yourself

**1. A rarely watched video has only a 480p rendition stored. Someone opens it on a TV. What happens?**
It plays at 480p immediately, and higher renditions are generated from the original on demand or in the background.

**2. Why promote videos to a higher tier quickly and demote them slowly?**
Popularity can spike within hours and viewers need good service at once. Demotion deletes renditions that cost compute to recreate, so it should happen only when the drop is sustained.

**3. Which stored object must never be deleted as a cost measure, and why?**
The original upload. All renditions can be regenerated from it and it cannot be regenerated from them without loss.
