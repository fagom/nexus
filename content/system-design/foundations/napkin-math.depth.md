## Decisions and trade-offs

- **Precision:** round hard. The aim is to choose between designs, and a factor of two rarely changes the choice while a factor of a hundred does.
- **Average or peak:** size for the peak, which for consumer traffic is often several times the average; cost follows the average if you can scale down.
- **What to estimate:** only numbers that decide something, such as whether data fits on one machine.

## How it fails

The common errors are unit slips (bits for bytes, per day for per second), forgetting replication and indexes, which can multiply storage several times, and ignoring growth, so the design fits today only. Another is computing a precise figure and then not using it. An estimate that does not lead to a decision wasted the time.

## In production

The same arithmetic is capacity planning and cost control. Write the assumptions next to the result so they can be checked against real measurements a month after launch. Track the two or three quantities that drive the bill, typically requests, stored bytes and bytes sent out, and alert when growth departs from the forecast. Re-estimate before adding a feature that multiplies fan-out or keeps data for longer.
