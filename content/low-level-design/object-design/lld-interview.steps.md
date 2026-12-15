## 1
Spend the first five minutes on questions: scale, the main actions, concurrency and what to skip. Confirm your list aloud. Designing the wrong system well is the most common way to fail this round.

## 2
From “a driver parks” comes `park(vehicle) -> Ticket`, on the object that knows the free spots. Writing actions first prevents a diagram full of classes with only getters and no behaviour.

## 3
A `Manager` or `Handler` class with no data of its own is often a sign that logic belongs elsewhere. Say each class's responsibility in one sentence; if it needs “and”, consider splitting it.

## 4
`PricingPolicy` and `SpotAllocator` are likely to vary, so they are interfaces with one implementation each. Do not add one for `Ticket`. Explain that you can extract an interface later when needed.

## 5
Implement the main path in code: find a free spot, mark it, issue the ticket, and raise `LotFull` otherwise. Working code for one path shows more than signatures for ten.

## 6
“Lot with one spot: car A parks, car B is refused, A leaves and pays 40, B parks.” Following your own code through that usually finds a spot never freed or a fee computed wrongly.

## 7
“Add electric charging” should mean a new spot attribute and a matching rule, not a rewrite. For two gates choosing one spot, name the critical section and lock it or use a conditional update.
