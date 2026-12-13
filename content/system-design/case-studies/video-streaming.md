## Questions to ask first

Is this on-demand or live, who uploads, what devices must play it, and which regions matter? How soon after upload must a video be watchable, and what rebuffering rate is acceptable on a mobile network?

## 1. Requirements

**Functional**

- Creators upload videos (up to several GB).
- Videos are processed into multiple resolutions and formats.
- Viewers stream videos on web, mobile and TV, with seeking; playback adapts to bandwidth.
- Basic metadata: title, description, thumbnails, view counts.

**Non-functional**

- 500k uploads/day; 1B views/day.
- Playback start < 2 s; minimal rebuffering.
- Upload processing: most videos available within minutes.
- High durability of originals; high availability of playback.

## 2. Estimates

- Uploads: 500k/day, average 10 minutes, ~1 GB original → **500 TB/day** of originals.
- Transcoded renditions (e.g. 6 resolutions, 2 codecs) add roughly 1–1.5× the original size → total ~1 PB/day before replication; storage tiering is essential.
- Views: 1B/day × average 5 minutes watched at ~3 Mbps → 1B × 300 s × 3 Mb ÷ 8 ≈ **112 PB/day** of egress (~10 Tbps average). Delivery cost dwarfs everything else → CDN with high cache hit rates, efficient codecs.
- Transcoding compute: 500k × 10 min = 5M minutes of video/day; at ~1 CPU-minute per video-minute per rendition (it varies hugely by codec) × 12 renditions → ~60M CPU-minutes/day ≈ **42k CPU cores** busy continuously — large but parallelisable; spot instances or GPUs/hardware encoders cut cost.

## 3. Upload path

1. Client requests an upload session: `POST /v1/uploads {size, filename}` → upload id and pre-signed URLs for parts.
2. **Resumable, chunked upload** directly to object storage (multi-part, e.g. 8–64 MB parts, parallel, retried per part). Mobile networks drop; never restart a 2 GB upload from scratch.
3. On completion, an event triggers the **processing pipeline**; metadata service records the video as `processing`.

## 4. Processing pipeline (a DAG)

```
validate/probe → split into segments → transcode (resolutions × codecs, in parallel)
               → package (HLS/DASH manifests) → thumbnails → content checks → publish
```

- **Split and parallelise**: cut the video into ~10-second chunks at keyframes; transcode chunks in parallel across many workers, then stitch. A 1-hour video processes in minutes instead of hours.
- **Ladder**: e.g. 240p, 360p, 480p, 720p, 1080p, 4K (if source allows), in H.264 (compatibility) plus AV1/HEVC/VP9 (efficiency — 30–50% less bandwidth for the same quality, more compute to encode). Encode efficient codecs first for popular videos; lazily for the long tail.
- **Orchestration**: a workflow engine tracks the DAG; tasks are idempotent and retried; failures send the video to an error state with reasons.
- **Content moderation and copyright checks** (fingerprinting) run as steps before publishing.
- Output: segments (2–6 s each) and manifests in object storage.

## 5. Playback: adaptive bitrate streaming

- The player fetches a **manifest** (HLS `.m3u8` or DASH `.mpd`) listing renditions and segment URLs.
- It downloads segments sequentially, measuring throughput and buffer level, and **switches rendition per segment** — dropping to 480p when bandwidth falls, returning to 1080p when it recovers. This is what keeps rebuffering low on variable networks.
- Seeking = request the segment containing the target time.
- Fast start: begin with a lower rendition, small first segments, and prefetch the first segments of likely-next videos.

## 6. Delivery: CDN

- Segments are immutable → perfect for caching. Serve through CDNs with edge caches close to viewers; popular videos achieve >95% hit rates.
- Long tail: many videos are rarely watched; they're served from origin or regional mid-tier caches. **Origin shielding** (a mid-tier cache) protects object storage from many edges missing at once.
- Large platforms place caches inside ISP networks (embedded appliances) to cut transit costs.
- Signed URLs/tokens for private or paid content; DRM for licensed content.

## 7. Metadata and views

- Video metadata (title, owner, status, renditions) in a sharded database; served via cache.
- View counts: clients send playback events → stream aggregation (approximate, near-real-time counts) with fraud filtering for fake views; exact counts reconciled in batch.

## 8. Cost and trade-offs

- Delivery egress is the dominant cost: efficient codecs, per-title encoding (tune the bitrate ladder to each video's complexity — cartoons need far fewer bits than sports), and CDN contracts are the main levers.
- Storage: move renditions of cold videos to cheaper tiers; delete rarely-used renditions and re-create on demand (just-in-time transcoding) for the very long tail.
- Transcoding: trade encode cost vs delivery savings — spend more compute on popular videos.

## Worked capacity

500 hours uploaded a minute is 30,000 minutes of video per minute. Encoding into several resolutions and codecs may take a few CPU-minutes per minute of video, so on the order of 100,000 cores, run as interruptible batch work. At 1 GB per source hour and a few renditions, storage grows by around a petabyte a week; viewing is far larger still: 1B hours a day at 3 Mbps is over 1,000 PB of egress daily, nearly all from CDN edges.

## API and data model

```
POST /uploads → upload_id            PUT /uploads/{id}/parts/{n}
GET /videos/{id}/manifest.m3u8       segments are immutable files
video(id, owner, state, renditions[], captions[])
```

## Deep dive: chunked transcoding

Split at key frames into segments and encode them in parallel, so an hour of video finishes in minutes. Failed segments are retried alone. A scheduler orders work by expected demand: publish a fast low-resolution rendition first, then spend the expensive codec on videos that prove popular.

## Deep dive: player adaptation

The player estimates bandwidth and buffer level and picks the next segment's quality. Short segments adapt faster and add overhead; a larger buffer hides variation and delays live playback.

## Deep dive: the long tail

A few videos get most views and live at the edge. The rest are fetched from a regional shield on demand, and very cold ones keep only some renditions, re-encoding on request.

## Failure modes

| Failure | Effect | Response |
|---|---|---|
| Upload interrupted | restart from zero | resumable parts |
| Poison video | workers crash repeatedly | retry limit, quarantine |
| Edge miss storm at release | origin overload | shield, pre-warm |
| CDN outage | no playback | second CDN, player failover |

## Rollout and cost

Egress dominates, so better codecs pay back in bandwidth what they cost in compute, for popular videos only. Roll a new codec out to devices that support it and compare rebuffering and quality.

## Debugging buffering

"It keeps stopping" is measured on the client: time to first frame, rebuffering ratio, average bitrate and errors, tagged with network, device, region, delivery network and server. Group by those to localise: one delivery provider's location, one device's player version, or one badly encoded title. A player that can switch delivery providers mid-stream turns an outage into a brief quality dip. Keep segment requests traceable to the edge that served them and whether it was a cache hit.

## The launch problem

A popular release concentrates demand on new files that no cache holds. Push them to edge locations before release, stagger availability by time zone if the product allows, and protect the origin with a shield layer so that thousands of misses for one segment become one request. Encode the most popular titles with more effort, since the saving in delivery bandwidth is multiplied by every view, while rarely watched ones get a cheaper ladder. That single observation about where to spend compute usually impresses.

## Uploads and safety

Accept resumable uploads in parts, scan and validate before processing, run transcoding in isolated workers because media parsers are a known attack surface, and make each step retryable so one failed rendition does not restart a two-hour job.

## Harder follow-ups, answered

**How does a player choose quality?** From measured throughput and buffer level: conservative when the buffer is low, stable when it is comfortable, avoiding rapid switching that viewers notice more than a slightly lower rate.

**Storage costs are growing faster than views. What do you do?** Delete or regenerate rarely used renditions on demand, move originals to cold storage and encode the long tail lightly.

## The two-minute answer

"Uploads are resumable and land in object storage; a pipeline validates, splits and transcodes them in parallel into a ladder of renditions and segments, with a manifest. Playback fetches segments from a CDN and adapts quality to bandwidth and buffer. Metadata, recommendations and view counting are separate services. Popular content is pre-positioned and protected by an origin shield; the long tail is encoded cheaply and stored cold. I measure startup time and rebuffering by provider, region and device, and can switch CDN. Cost is dominated by delivery bandwidth, so encoding effort goes where views are."

## What interviewers look for

- **Mid level:** upload to object storage, transcoding to multiple resolutions, CDN delivery.
- **Senior:** resumable chunked uploads, parallel chunked transcoding DAG, HLS/DASH adaptive bitrate, segment caching and origin shielding, quantified egress.
- **Staff:** cost model dominated by delivery and the levers (codecs, per-title encoding, ISP caches), lazy transcoding for the long tail, moderation and copyright in the pipeline, view-count integrity.
