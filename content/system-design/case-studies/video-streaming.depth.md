## Decisions and trade-offs

- **How many renditions:** more adapt better to networks and cost storage and encoding.
- **Encode all up front or on demand:** popular titles deserve the best encoding; rarely watched ones can be done cheaply or later.
- **Segment length:** short adapts quickly and adds requests.

## In production

Make upload and transcoding resumable, with each segment job safe to repeat. Sandbox the transcoder, which parses hostile files. Watch what viewers feel: start-up time, rebuffering and failures by region and device, not only server errors. Delivery bandwidth dominates the bill, so cache close to viewers and use efficient codecs where devices support them. Plan moderation and copyright checks into the pipeline before publishing.
