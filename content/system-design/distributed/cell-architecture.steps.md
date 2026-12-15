## 1
A single customer's huge request can exhaust a shared pool, and a bad migration affects all. However many instances you run, they share the same fate.

## 2
With 50 cells, each holds about 2% of customers and is sized to a tested maximum. Growth adds cells instead of making one bigger. Because cells share nothing, a bad query or full disk in one leaves the other 49 serving normally.

## 3
The router looks up a small cached table and forwards. No business logic belongs there, and it should keep working from its cache if the table's store fails.

## 4
The same applies to configuration changes and data fixes. Start with an internal or small cell and wait long enough for slow faults to show.

## 5
Global reports need data copied to a warehouse. Moving a large tenant means copying while they keep writing, then a short cutover. Start with cells only when a full outage costs more than this overhead, which small systems rarely reach.
