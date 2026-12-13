## Questions to ask first

Which payment methods and currencies, what volume, who holds card data, and how are refunds, disputes and reconciliation handled today?

## 1. Requirements

**Functional**

- Buyers pay for orders by card or wallet through external payment service providers (PSPs).
- Refunds, full and partial.
- Sellers are paid out daily.
- Finance can see every money movement and reconcile it with bank and PSP records.

**Non-functional**

- 10M payments a day, with sales peaks.
- **Correctness beats latency**: money is never lost, and no buyer is charged twice.
- Every change is auditable, forever.
- Keep **PCI DSS** scope as small as possible.

## 2. Estimates

- 10M/day ≈ **115 payments/s** on average; plan for 10× during sales, about **1,200/s**.
- Each payment produces several state changes and 4–8 ledger rows → ~60M rows a day, roughly 20B a year. Partition by time and archive old partitions; never delete them.
- At ~500 bytes a row that is ~30 GB a day. This is a modest load for a relational database. The hard part is correctness, not scale.

## 3. API

```
POST /v1/payments          Idempotency-Key: <uuid>
     {order_id, amount_minor: 4999, currency: "EUR", payment_method_token}
     → 201 {payment_id, status}
GET  /v1/payments/{id}
POST /v1/payments/{id}/refunds   Idempotency-Key: <uuid>   {amount_minor}
```

Amounts are **integers in minor units** (cents) with a currency code. Never floating point.

## 4. Data model

- `payments`: id, order_id, amount, currency, **status**, psp, psp_reference, idempotency_key (unique), version.
- `ledger_entries`: entry id, transaction id, account, debit/credit, amount, currency, created_at. **Append-only.**
- `accounts`: buyer clearing, seller payable, platform fees, PSP receivable, bank.
- `outbox`: events written in the same transaction as the state change.

A relational database with transactions and constraints is the right tool.

## 5. The payment state machine

```
created → authorising → authorised → captured → (partially) refunded
                     ↘ failed
                     ↘ unknown → (resolved by status query or webhook)
```

Each transition is a conditional update (`WHERE status = 'authorising' AND version = 7`), so two workers cannot both move the same payment.

## 6. Deep dive: never charge twice

- The client sends an **idempotency key**. The server stores it with a unique constraint and the response; a repeat returns the stored result.
- Calls to the PSP carry **our payment id as their idempotency key**, so a retried request is recognised there too.
- A **timeout is not a failure**. The PSP may have charged the card. Mark the payment `unknown`, then query the PSP's status API and wait for its **webhook**. Never retry with a new key.
- Webhooks arrive late, twice or out of order. Verify their signature, store the event id, and apply them through the same state machine.
- A sweeper job picks up payments stuck in `authorising` or `unknown` for more than a few minutes.

## 7. Deep dive: the double-entry ledger

Every movement is recorded as entries that **sum to zero**. A €100 sale with a €3 fee:

| Account | Debit | Credit |
|---|---|---|
| PSP receivable | 100 | |
| Seller payable | | 97 |
| Platform fees | | 3 |

Mistakes are corrected with **new, reversing entries**, never updates. Balances are derived from entries (with periodic snapshots for speed). The ledger rows are written **in the same database transaction** as the payment's state change, and it is the source of truth for payouts.

## 8. Provider integration and PCI

Card numbers go from the browser **directly to the PSP** through hosted fields, and you store only a token. That removes most systems from PCI scope.

Run **two or more PSPs** for resilience: route by country, cost and approval rate, with a circuit breaker on each. Failing over is only safe for payments you know were **not** accepted by the first provider.

## 9. Reconciliation and payouts

- Each day, match the ledger against **PSP settlement files and bank statements**. Classify mismatches (missing on our side, missing on theirs, different amount) and send them to an operations queue.
- The payout job sums seller payable balances up to a cutoff, creates a payout record with a unique key per seller per day, debits the ledger, and sends the bank transfer idempotently.

## 10. Reliability and trade-offs

- Events leave through the **transactional outbox**; consumers are idempotent.
- Synchronous replication across zones; point-in-time recovery; tested restores.
- **Fraud scoring** before authorisation, with step-up authentication (3-D Secure) for risky payments.
- When in doubt, **stop and reconcile** instead of guessing. A delayed payment is recoverable; a double charge damages trust.

## In production

Stripe's API shows the idempotency contract concretely: the client sends a key, the result of the first execution is stored and returned to retries, reusing a key with different parameters is an error, and keys are eventually removed. See [Idempotent requests](https://docs.stripe.com/api/idempotent_requests).

## Worked capacity

10M payments a day is about 115 per second, perhaps 1,000 at peak. That is small: a sharded relational database is plenty. **Correctness**, auditability and availability are the hard parts, so choose strong consistency and do not reach for exotic scale.

## Deep dive: the unknown outcome

A call to the provider times out. It may have charged. Mark the payment **pending**, never "failed", and resolve it by querying the provider with your idempotency key or waiting for its webhook. Retrying with the same key is safe; retrying with a new one can charge twice.

## Deep dive: publishing events without losing them

Writing the payment and publishing an event are two systems. Write the event into an **outbox** table in the same transaction and have a relay publish it at least once. Consumers deduplicate by event id.

## Deep dive: webhooks

Verify the signature, record the event id, accept duplicates and out-of-order delivery, and apply state changes only if the transition is valid from the current state.

## Failure modes

| Failure | Effect | Response |
|---|---|---|
| Provider outage | payments fail | second provider for new attempts only |
| Lost webhook | stuck pending | poll and daily reconciliation |
| Ledger imbalance | money wrong | entries must sum to zero; alert |
| Double click | duplicate charge | idempotency key from the client |

## Rollout and cost

Move traffic between providers gradually and compare approval rates. Never auto-retry an old payment at a different provider while the first outcome is unknown. Fees dominate cost, so routing by success rate and price matters.

## Reconciliation as a daily system

Your records and the provider's will differ: a timeout where the charge succeeded, a refund issued in their dashboard, a settlement fee, a duplicate webhook. Every day, import the provider's settlement reports and match each entry against the ledger. Sort mismatches into automatic repairs and a queue for people, with an owner and an age limit. The size and age of the unreconciled set is the most honest health metric of a payment system.

## Debugging an unknown outcome

When a call to the provider times out, the state is unknown, not failed. Mark the payment pending, query by your idempotency key, and only retry with the same key. A job sweeps pending payments older than a threshold. Show the user an honest "processing" state; telling them it failed invites a second payment.

## Controls

Card data should never touch your servers: use the provider's hosted fields or tokens, which keeps most of the compliance burden away. Separate the duties of creating and approving manual adjustments, make the ledger append only, and log who did what. Test failure paths deliberately, including duplicate and out-of-order webhooks, since verifying signatures and processing each event once are both required.

## Harder follow-ups, answered

**Two providers for resilience: how do you avoid charging twice?** Never fail over an unknown outcome. Retry elsewhere only after the first provider confirms failure.

**Balances under heavy write load for one merchant.** Append entries and update the balance asynchronously or across sub-accounts, keeping the ledger the source of truth.

## The two-minute answer

"An API accepts intents with idempotency keys, records state, calls a provider, processes signed webhooks once, and writes double-entry ledger rows. Unknown outcomes are queried, never assumed. Daily reconciliation closes the gap with the provider, and card data stays out of our systems."

## Follow-up questions

**How do refunds work?** A new transaction with its own entries; history is never edited.

**Exactly once?** At-least-once delivery plus idempotent processing.

## What interviewers look for

- **Mid level:** a payment service, a PSP, a database, idempotency keys.
- **Senior:** the state machine, unknown outcomes on timeout, webhooks, a double-entry ledger, the outbox, reconciliation.
- **Staff:** ledger design as the source of truth, multi-PSP routing, PCI scope, operational handling of mismatches, multi-currency and regulatory concerns.
