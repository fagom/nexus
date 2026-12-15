## 1
List the flows, including failures: not enough money, sold out, no change, jammed item and cancel. In this problem the unhappy paths carry most of the marks.

## 2
States such as idle, accepting money, dispensing and returning change each define what `insert`, `select` and `cancel` do. A selection while dispensing is simply rejected by that state.

## 3
Never use floating point for money. To give ₹35 change you must have the right coins; taking the largest first can fail with limited stock, so check an actual combination before accepting the sale.

## 4
Telling the motor to turn does not mean the snack fell. Only the sensor confirms. Updating stock and cash on the command leaves the records wrong after every jam.

## 5
If the sensor is silent for three seconds, return the money, take the slot out of service and log the event with a time. An operator can then check the cash box against the log.

## 6
For cards, authorise first, capture only after the drop is confirmed and void otherwise. If power fails between the two, the hold expires by itself, so the customer is never charged for nothing.

## 7
A UPI payment implements the same `Payment` interface as coins. Promotions change the price calculation. Stock alerts subscribe to sales. None of these should add a state.
