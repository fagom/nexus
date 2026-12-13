## Why this is a staff-level skill

Senior engineers design systems that work. Staff engineers are expected to design systems that work **at a predictable cost**, with enough **capacity** for peaks and failures, and to explain those numbers to leadership. In interviews, reasoning out loud about capacity and cost (even roughly) is one of the clearest staff signals.

## Step 1: forecast demand

Start from business drivers, not servers:

- **Users and activity**: DAU × actions per user per day → requests per day → average QPS (÷ 86,400) → **peak QPS** (× peak factor, often 2–5× average for consumer products; spikier for events and sales).
- **Growth**: plan for 12–18 months of growth (e.g. 3× in 18 months) for things that are slow to change (databases, data models); provision compute closer to current need, since it's quick to add.
- **Data growth**: bytes per item × items per day × retention, plus replicas, indexes and backups.
- **Known events**: launches, holidays, marketing campaigns.

## Step 2: size the fleet with headroom

For each tier, find the **per-unit capacity** from load tests (e.g. one API instance handles 800 req/s at p99 < 100 ms at 60% CPU). Then:

`instances = peak QPS ÷ per-instance capacity ÷ target utilisation × failure headroom`

- **Target utilisation**: run at 50–70% at peak, because latency rises sharply as utilisation approaches 100% (queueing).
- **Failure headroom (N+1 / N+2)**: with 3 zones, if one fails the other two take its traffic, so each zone needs 50% extra; across regions, likewise.
- **Deploy headroom**: rolling deploys take a fraction of instances out at a time.

**Example**: peak 60k req/s, 800 req/s per instance at the latency target. 60,000 ÷ 800 = 75 instances at full capacity. Allowing a 70% utilisation target gives 107. Surviving a zone loss (3 zones, so ×1.5) gives **~160 instances**, about 54 per zone.

## Step 3: find the bottleneck that isn't compute

Compute is usually easy to scale. Plan carefully for:

- **Databases**: write throughput, connection limits, storage and IOPS, replication lag. Sharding takes months, so start early.
- **Hot keys and partitions**: one celebrity, one big tenant.
- **Network**: cross-zone and egress bandwidth, NAT gateway limits.
- **Third-party quotas**: payment providers, SMS, LLM rate limits.
- **Cloud limits**: instance quotas, IPs per subnet, API rate limits.

## Step 4: model cost

Break total cost into a few big buckets and estimate each:

- **Compute**: instance-hours × price. Reduce with right-sizing, autoscaling, **reserved / committed-use** discounts for the steady baseline (30–60% off), **spot / preemptible** for fault-tolerant batch work (60–90% off), and better hardware (ARM instances are often 20–40% cheaper for the same work).
- **Storage**: GB-months by class, plus replicas and backups. Lifecycle old data to cheaper tiers; delete what you don't need.
- **Data transfer**: often the surprise. Internet egress, cross-region replication, and even **cross-zone traffic** are billed. CDNs, compression, zone-aware routing and keeping chatty services together help.
- **Managed services and licences**: per-request pricing (serverless, managed queues, LLM tokens) is great at low volume and can become the largest bill at high volume.
- **People**: operational toil is a cost. A managed service that costs more but needs no on-call can be cheaper overall.

Express cost as a **unit cost**, e.g. $ per 1,000 requests, per monthly active user, per GB stored, per order, so it can be compared with revenue per unit and tracked over time.

## Worked example: video-on-demand startup

- 2M daily viewers, average 40 minutes at 3 Mbps.
- Egress per day: 2M × 40 × 60 s × 3 Mb ÷ 8 ≈ **1.8 PB/day**. At a blended CDN price of ~$0.01–0.02/GB, that's roughly $18k–36k per day, i.e. **$0.5M–1M per month**, which dwarfs compute.
- Levers: better codecs (AV1/HEVC save 30–50% bandwidth at the same quality), adaptive bitrate tuned to devices, committed CDN contracts, and peering or embedded caches with ISPs.
- Transcoding: on spot instances, since the jobs are retryable.
- Unit cost: ~$0.30–0.50 per viewer-month in delivery, compared with subscription revenue. That's the number leadership cares about.

## Habits to show in interviews

- State assumptions, compute order-of-magnitude numbers, and **say what they imply** ("so a single Postgres primary handles the writes for 2 years").
- Point out the **dominant cost** and the one or two levers that move it.
- Mention headroom for failures and peaks explicitly.
- Revisit design choices in light of cost (e.g. "storing every event for 5 years is $X/month; do we need raw events past 90 days?").

## What interviewers probe

- **Senior:** QPS and storage estimates, instance counts, and caching to reduce load.
- **Staff:** headroom policy for zone and region loss, non-compute bottlenecks, unit economics, the dominant cost and its levers, commitment and spot strategies, and long-range capacity planning that drives architectural decisions.
