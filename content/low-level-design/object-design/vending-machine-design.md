## Why this prompt is popular

It is small enough to finish and rich enough to show discipline: a lifecycle, money, inventory and unreliable hardware. It rewards candidates who think about what can go wrong between two steps.

## Objects

`Machine` coordinates. `Inventory` maps a slot to a product, price and count. `CashBox` holds denominations and can compute change. `Dispenser` drives the motor and reports whether something dropped. `PaymentMethod` abstracts coins, notes and cards.

## The state machine

| State | insert money | select | cancel | drop confirmed | timeout |
|---|---|---|---|---|---|
| idle | has money | show price | — | — | — |
| has money | add | dispensing, if stock, funds and change allow | refund → idle | — | refund → idle |
| dispensing | reject coin | ignore | ignore | commit, give change → idle | refund, fault the slot |
| out of service | return coin | ignore | — | — | — |

Writing the table first exposes the cases people forget, such as a coin inserted during dispensing. In code, either one class per state or a dictionary of allowed actions works; choose by how much behaviour each state has.

## Validate, then mutate

`select` checks stock, balance and change availability before changing anything. If a check fails, the balance stays so the customer can choose again. This ordering removes a whole class of half-completed sales.

## Change

With unlimited coins of a normal currency, greedy (largest first) gives the fewest coins. With limited counts it can fail even though change exists: with one 25 and three 10s, making 30 greedily takes the 25 and gets stuck, while three 10s work. A small dynamic programme over available coins fixes it. Mentioning this counter-example is a good sign.

## Hardware and crashes

Treat actuators as requests that may fail. Record "dispensing slot A3, amount 150" durably before starting the motor. On restart, an unfinished record means the outcome is unknown: refund, flag the slot and let an operator reconcile. For cards, authorise before and capture after; capturing first creates refunds, which are slow and expensive.

## Concurrency

One customer uses the keypad, yet the operator app, a card reader callback and a timeout can all arrive at once. Put events into a queue handled by one loop, so transitions never interleave.

## Extensions

Promotions belong in a pricing rule. Remote monitoring subscribes to events such as sold, low stock and fault. A machine that also serves hot drinks has a longer dispensing sequence, which argues for the dispenser being its own small state machine. In each case the machine's main table should barely change.
