---
title: "Design: a payment system"
level: advanced
minutes: 18
summary: Here the aim isn't to be fast but right, even if someone pulls out the plug in the middle of it. With a bookkeeping method from the 15th century.
outcomes:
  - Follow a payment through its states
  - Handle the answer "I don't know" properly
  - Keep a ledger that reveals its own mistakes
key_points:
  - Every step can be repeated without harm. Without this property, everything else is worthless.
  - '"No answer" isn''t a "no". Ask, and only then act.'
  - Money never appears or disappears. Every entry has a counter-entry, and nothing is ever changed.
  - Compare daily with the provider. You will find differences.
references:
  - {kind: article, title: Accounting for developers, url: "https://www.moderntreasury.com/journal/accounting-for-developers-part-i", source: Modern Treasury, minutes: 15, why: "Double-entry bookkeeping explained without accountants' language. Fills a gap that nearly all developers have."}
  - {kind: article, title: "Ledger: Stripe's system for tracking and validating money movement", url: "https://stripe.dev/blog/ledger-stripe-system-for-tracking-and-validating-money-movement", source: Stripe, minutes: 15, why: "How a payment provider notices when a cent is missing somewhere."}
  - {kind: docs, title: The Payment Intents API, url: "https://docs.stripe.com/payments/payment-intents", source: Stripe, minutes: 10, why: "A payment as an object with states. A good model for your own."}
interview:
  - q: The call to the payment provider runs into a timeout. What do you do?
    level: advanced
    a: Never simply try again with a new request, and never tell the customer that it failed. I don't know. Before the call, I saved the payment with an idempotency key as "being processed". So I repeat with the same key, and get the original result if it went through. If that doesn't help, I ask for the status with my reference, or wait for the provider's message. The customer sees "being checked". A daily comparison catches whatever is still open after that.
  - q: Why a ledger, if every account has a balance?
    level: advanced
    a: A balance alone is an assertion without proof. If it's wrong, I can neither find when that happened nor why. In a ledger, there are only entries that are added, and each transaction has at least two that add up to zero. The balance is the sum of them and can be recalculated at any time. If somewhere the sum isn't zero, I know immediately that there's a bug. Corrections are new entries, so that the history remains traceable, for auditors as well.
---
If a like gets lost, nobody notices. If 40 euros get lost, someone rings up. If 40 euros are debited **twice**, someone rings their lawyer.

That's why this design is different from the others. It isn't about a million requests a second. 200 payments a second is already a lot. It's about each one being **right**, whatever happens.

## You don't handle cards

First of all, what you **don't** build. You leave card numbers to a payment provider. Their field is embedded in your page, and the number never touches your servers. Otherwise, you'd be subject to strict rules (PCI DSS) and would have a treasure in your house that you don't want.

What remains is still demanding enough: following each payment safely through its life.

:::slides
title: Mia pays 40 euros
nodes:
  m: user 0,1.5 Mia
  s: service 4,1.5 Payment
  d: db 4,4 Payments
  p: gateway 8.6,1.5 Provider
  l: db 8.6,4 Ledger
frames:
  - title: "First write it down"
    text: "Payment z7, 40 euros, state *created*. **Before** anybody is called. If the power now fails, you know that there was something."
    links: ["m ~> s: buy", "s ~> d: z7 created"]
  - title: "Then call"
    text: With the key z7. However often you call, it's only charged once.
    links: ["s ~> p: 40 €, key z7"]
  - title: "The answer"
    text: "\"Succeeded.\" State and ledger are changed together. Only now does the order go out."
    links: ["p ~> s: ok", "s -> d: z7 succeeded", "s -> l: entries"]
  - title: "Or: silence"
    text: 30 seconds, no answer. The state is **unknown**. Neither "failed" nor "again from the beginning".
    links: ["s ~> p", "p ..> s: …"]
    hot: [p]
  - title: "Find out"
    text: Ask again with the same key. Or the provider reports it by itself via webhook. Whichever comes first, the second changes nothing.
    links: ["s ~> p: what about z7?", "p ~> s: ok"]
:::

:::quiz
questions:
  - q: "After a timeout, the program says to Mia \"payment failed, please try again\". What's the danger?"
    options: ["None", "The provider blocks the shop", "The page is slow", "The first payment may have gone through, and the second attempt has a new key. Mia pays twice"]
    answer: 4
    why: "The commonest cause of double charges. \"We're checking your payment\" is the honest message."
  - q: "The webhook \"succeeded\" arrives before the answer to your own call. What has to happen?"
    options: ["Both paths lead to the same change of state, and only the first has an effect", "Discard the webhook", "Pay it back", "Restart the program"]
    answer: 1
    why: "Order isn't guaranteed. So change with a condition, \"from being processed to succeeded\", and whoever comes second finds nothing left to do."
:::

## The states

A payment isn't a yes or a no. It's a journey, and only certain steps are permitted.

:::order
prompt: The normal journey of a card payment
items:
  - Created
  - "Authorised (the bank reserves the money)"
  - "Captured (the money's really collected, for example on dispatch)"
  - "Settled (the provider transfers it to you, days later)"
why: "Between authorising and capturing there may be days. That's useful: if the goods aren't available, you release the reservation, and nothing has to be paid back. Later, a refund or a dispute can still come, even after months."
:::

Every change of state is a conditional write, "from A to B, if it's still at A". So "refunded" can never turn into "captured" because a message arrived late.

## The oldest data structure in the world

In 1494, an Italian monk wrote down how Venetian merchants kept their books. The method is still the best we have. It's called **double-entry bookkeeping**, and its basic idea fits into one sentence: *Money never appears from nowhere. It always comes from somewhere and goes somewhere.*

So each transaction has **at least two entries, and they add up to zero**:

:::compare
title: Three transactions in the ledger
tabs:
  - label: Mia pays 40
    text: |
      - Outstanding from the provider: **+40.00**
      - Revenue: **−38.80**
      - Provider's fees: **−1.20**

      Total: 0. (The signs are a convention. What matters is that they cancel out.)
  - label: The payout arrives
    text: |
      - Bank account: **+40.00**
      - Outstanding from the provider: **−40.00**

      Total: 0. Nobody has become richer. The money has only moved.
  - label: A mistake
    text: |
      Something was entered wrongly? **Never change the row.** Add the opposite, and then the right one.

      Then you can still see in five years what happened and when it was corrected.
:::

A mistake reveals itself. If a program forgets half of an entry, the total is no longer zero. A small job that checks "is the sum of everything zero?" is the best alarm system you'll ever write.

:::cards
title: Small rules with a big effect
items:
  - {front: "0.1 + 0.2", back: "Comes to 0.30000000000000004 in floating-point numbers. **Calculate money in cents as whole numbers**, always."}
  - {front: "40 what?", back: "An amount without a currency isn't an amount. And there are currencies without cents (yen) and with three decimal places (Kuwaiti dinar)."}
  - {front: "Splitting 10 euros among 3 people", back: "3.34 + 3.33 + 3.33. Decide who gets the remaining cent, or it will disappear."}
  - {front: "Who's allowed to trigger a refund?", back: "Nobody alone above a certain amount. The most expensive bugs have a staff card."}
:::

## Trust is good, comparing is better

Every night, you get a file from the provider with everything that happened. Every night, a job compares it with your ledger, row by row. This is called **reconciliation**.

:::sort
prompt: The comparison finds a difference. How bad?
buckets: [Will sort itself out, Look at it today]
items:
  - {text: "A payment from 23:59 is in our books, but not yet in the file", into: Will sort itself out, why: "It'll be in tomorrow's. Only if it's still missing after three days does somebody have to look."}
  - {text: "The provider has a payment that we don't know", into: Look at it today, why: "Somebody has paid and received nothing."}
  - {text: "We have \"succeeded\", and they have \"declined\"", into: Look at it today, why: "Goods sent out without money. Probably a bug, and it'll come again."}
  - {text: "The fee differs by 1 cent", into: Will sort itself out, why: "Rounding. But count how often, or a thousand cents will add up to a pattern."}
:::

You *will* find differences. The question is only whether you find them or your customers do.

:::note
kind: insight
title: Where strictness ends
text: "Not everything around a payment has to be so strict. The receipt by email, points for the customer card, statistics: they hang on an event after the fact (transactional outbox) and may come late. The strict part should be **small**. The less there is in it, the easier it is to check."
:::

## The bad day

The provider is down. If you have a second one, new payments can go there, but **never** one that's already begun and whose outcome you don't know. If you haven't, accept the order, say honestly that the payment is still open, and try later. Many customers would rather have that than a red error message.

And someone is trying out stolen cards on your page: hundreds of payments of 1 euro. That costs you fees and your reputation with the banks. Limit attempts by card, device and address, and look at the share of rejected ones. If it jumps from 5 to 60%, it isn't bad luck.

:::think
prompt: |
  A platform brokers craftspeople. The customer pays 500 euros, the craftsperson gets 450 two weeks after completion, and 50 stay with the platform. What does the ledger look like, and what questions come up that aren't about technology?
answer: |
  **When paying:** money received +500, liability to the craftsperson −450, commission −50. The 450 aren't the platform's money, although they're in its account. That's precisely what an ordinary "balance" field would hide and what the ledger makes visible. Whether the commission is already earned at this point or only on completion is a question for the accountant. In the ledger, it's one more account.

  **On payout:** liability +450, bank account −450. The payout itself is again a payment with states and a key, because a double payout is even worse than a double charge. You don't get that back so easily.

  **In a dispute:** the customer wants 200 back. If the craftsperson hasn't been paid yet, the liability falls. If they have, you now have a claim against them. That's the reason for the two weeks.

  And the questions that aren't technical: may a platform hold other people's money at all? In many countries, that needs a licence. That's why there are providers who do exactly this and whose accounts the money lies in. Anyone who clarifies this only after building starts again. And taxes: whose revenue is it, the 500 or the 50? Ask before the first line of code.
:::
