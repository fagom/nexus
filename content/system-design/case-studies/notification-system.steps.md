## 1
Ten million users and a few notifications each is a few hundred a second, with campaigns adding sharp spikes. Ask which messages are urgent and which channels are required.

## 2
A request carries a user, a template, data and an idempotency key. It is stored and answered with 202, so callers never wait for providers, and a retry is recognised.

## 3
Opt-outs are a legal matter for marketing messages. Check them at send time, not when queued, and apply quiet hours in the user's time zone, with security messages exempt.

## 4
An email outage fills the email queue only. Each channel's workers respect its provider's rate limits and can be scaled on queue age. Failed sends go back with backoff, and after several attempts to a dead-letter queue someone inspects.

## 5
Retry timeouts and 5xx responses with growing delays; do not retry an invalid number. Record each attempt, and use the provider's own idempotency support where it exists.

## 6
A campaign of five million emails would take hours to drain. If login codes share that queue, users are locked out. Separate queues and workers, not just a priority field, give a guarantee.

## 7
A login code delivered after ten minutes is useless and confusing, so drop it once expired. Monitor the time from request to provider acceptance for the urgent lane. Keep separate workers for that queue, so a campaign of ten million cannot use them all.

## 8
A circuit breaker moves urgent traffic to a second provider when errors rise. Invalid numbers are permanent failures: mark them and stop, or you pay to fail repeatedly.
