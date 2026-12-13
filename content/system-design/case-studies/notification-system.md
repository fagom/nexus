## Questions to ask first

Which channels, what volume and urgency classes, who may send, and what preferences and quiet hours must be honoured?

## 1. Requirements

**Functional**

- Internal services send notifications to users through **push** (iOS/Android), **email** and **SMS** (and in-app).
- Templates with localisation and personalisation.
- User preferences: opt in/out per channel and category (marketing vs transactional), quiet hours, frequency caps.
- Scheduled and bulk campaigns (e.g. "notify 20M users at 9am local time").
- Delivery tracking: sent, delivered, opened, failed.

**Non-functional**

- Transactional notifications (password reset, payment receipt, 2FA code) fast: < 5 s end to end, reliably delivered.
- Marketing can be slower but must respect preferences and rate limits.
- **No duplicates** for important notifications; no lost notifications.
- Scale: ~500M notifications/day, with campaign spikes.

## 2. Estimates

- 500M/day ≈ **6k/s** average; campaigns push peaks of **100k/s** for short periods.
- Mix: 70% push, 25% email, 5% SMS (SMS is expensive: ~$0.005–0.05 per message depending on country, so it's reserved for critical messages).
- Notification log: 500M × ~500 bytes ≈ 250 GB/day; keep 90 days hot.

## 3. API

```
POST /v1/notifications
{ "idempotency_key": "order-8812-shipped",
  "user_id": "u_123", "template": "order_shipped",
  "data": {"order_id": "8812", "eta": "Thu"},
  "category": "transactional", "channels": ["push", "email"], "priority": "high" }
→ 202 {notification_id}
```

Plus campaign APIs (audience query, schedule) and preference APIs for the settings page.

## 4. High-level design

1. **Notification API** validates the request, dedupes by `idempotency_key` (stored with TTL), and writes a record to the notification log.
2. **Router / orchestrator**: loads user preferences and contact info (device tokens, email, phone), applies rules (opt-outs, quiet hours, frequency caps, channel priority), renders templates in the user's language, and enqueues one job per channel.
3. **Per-channel queues** (Kafka topics or SQS queues), separated by **priority**: transactional queues never wait behind a 20M-user marketing blast.
4. **Channel workers** call providers: APNs and FCM for push, an email provider (or own MTA), SMS aggregators. They enforce provider rate limits, retry with backoff, and record results.
5. **Feedback ingestion**: delivery receipts, bounces, unsubscribes, invalid device tokens come back via provider webhooks and update status and contact data.

## 5. Deep dive: reliability and deduplication

- Queues give **at-least-once** delivery; worker retries can cause duplicates. Use the notification_id + channel as an idempotency key in the worker's "sent" record, checked before calling the provider; some providers also accept idempotency keys.
- A worker may crash after the provider accepted the message but before recording it → a rare duplicate is still possible. For critical messages (OTP codes) that's acceptable; for marketing it's minor. True exactly-once to a phone isn't achievable; state the trade-off.
- **Retries** with exponential backoff for transient errors (provider 5xx, timeouts); **no retry** for permanent errors (invalid token → remove the token; hard bounce → suppress the email address).
- **Dead-letter queues** for jobs that exhaust retries; alert on DLQ growth.
- **Provider failover**: two email/SMS providers; a circuit breaker switches traffic when one degrades.

## 6. Deep dive: preferences, caps and quiet hours

- Preferences stored per user × category × channel; cached heavily (read on every notification).
- **Frequency caps** (e.g. max 3 marketing pushes/day) use per-user counters with TTL in Redis.
- **Quiet hours** in the user's time zone: defer non-urgent notifications to a scheduler (delay queue or a time-bucketed store) and release them later.
- **Legal compliance**: unsubscribe links and list-unsubscribe headers in marketing email, consent records for SMS, regional rules.

## 7. Deep dive: campaigns at scale

A 20M-user campaign at 9am local time:

- Resolve the audience from the warehouse/segment service in advance; split it into time-zone buckets.
- A scheduler releases each bucket at its local 9am, **throttled** to protect providers and downstream systems (e.g. app servers hit by users opening the app) — spread over 10–20 minutes.
- Marketing traffic uses its own queues and worker pools, so transactional latency is unaffected.

## 8. Observability

Track per channel and template: send rate, provider latency, success/failure codes, delivery and open rates, DLQ depth, end-to-end latency for transactional messages (SLO: 99% < 5 s). Alert on sudden drops in delivery rate (often a provider or certificate problem — e.g. an expired APNs key).

## 9. Trade-offs and staff-level concerns

- Build vs buy: managed services (e.g. cloud notification services or CPaaS vendors) reduce work but cost more and limit control; many companies build orchestration in-house and buy delivery.
- Cost control: SMS is the main variable cost — prefer push/email, use SMS only for critical cases, and verify phone numbers.
- User trust: over-notification drives uninstalls and unsubscribes; central caps and relevance ranking across teams are an organisational, not just technical, decision — the platform should enforce global budgets per user.
- Multi-region: process near the user; keep preference data replicated; providers are global.

## Worked capacity

1B notifications a day is about 12,000 per second on average, but campaigns create spikes of millions in minutes. Size queues for the backlog and workers for the provider limits, which are usually the real ceiling.

## API and data model

```
POST /notify {user_id, type, data, dedup_key, priority, expires_at}
preferences(user, type, channel, enabled, quiet_hours, timezone)
delivery(id, dedup_key, channel, provider_id, state, attempts)
```

## Deep dive: priority and expiry

A login code and a weekly digest must not share a queue. Separate queues per priority and channel, so a campaign cannot delay security messages. Every message carries an **expiry**: delivering a one-time code ten minutes late is worse than dropping it.

## Deep dive: provider behaviour

Providers throttle and fail. Use per-provider rate limits, retry with exponential backoff and jitter, stop retrying on permanent errors such as an invalid token (and delete the token), and use a second provider for critical SMS and email. Provider callbacks update delivery state.

## Deep dive: exactly once, as far as it goes

The dedup key, recorded before sending with a unique constraint, stops repeats from retries. A crash between the provider accepting and your recording still allows a duplicate, so pass an idempotency key to providers that support one, as payment APIs like [Stripe](https://docs.stripe.com/api/idempotent_requests) do.

## Rollout and cost

Send a campaign to a small percentage first and watch opt-outs and complaints. SMS costs money per message and email reputation is easy to damage, so cap frequency per user across all teams, not per team.

## Debugging "I did not get it"

Record each notification's states: requested, suppressed (and why), queued, sent to the provider, accepted or rejected by the provider, and opened where known. Most reports resolve to a preference, a quiet-hours rule, a rate cap, an expired device token or a spam folder. Acceptance by a provider is not delivery, so say what you can and cannot know. Remove tokens the provider reports as invalid, and monitor bounce and complaint rates, since a poor sending reputation harms every message, including password resets.

## Protecting users and yourself

A bug in a calling service can send millions of messages in minutes and cannot be taken back. Put guards at the platform: per-user and per-template rate caps, a required deduplication key, a volume anomaly check that pauses a campaign, approval for large sends, and a stop button. Separate transactional from marketing traffic into different queues and sending identities, so a campaign can never delay a security code. Send large campaigns over a window instead of at once, which also protects the services that users click through to.

## Ordering and timing

Events can arrive out of order, so a "your order shipped" message should be checked against current state before sending. Store the recipient's time zone, apply quiet hours at send time, and give each notification an expiry, because a reminder delivered after the meeting is worse than none.

## Harder follow-ups, answered

**Send one announcement to 200 million users in an hour.** That is about 55,000 a second. Expand the audience in partitions, respect each provider's rate limits, spread by time zone and watch the services that taps will hit.

**Exactly once to the phone?** Not guaranteed by push providers. Deduplicate on your side and use collapse keys so repeats replace each other.

## The two-minute answer

"Events enter a queue, preferences and rate caps are applied, templates rendered, and channel workers send through providers with retries, deduplication and expiry. Transactional and bulk traffic are separated, every state is recorded, and large campaigns are throttled and stoppable."

## Follow-up questions

**How do you respect quiet hours across timezones?** Schedule by the recipient's timezone and re-check preferences at send time.

**How do you know it arrived?** Provider receipts where available; opens are a weak signal.

## What interviewers look for

- **Mid level:** API, queues per channel, workers calling providers, templates.
- **Senior:** idempotency and dedupe, retries vs permanent failures, DLQs, preferences and quiet hours, priority isolation between transactional and marketing, provider rate limits and failover.
- **Staff:** cost and user-trust governance (global caps), campaign throttling and downstream protection, compliance, build vs buy, observability with SLOs.
