---
title: "Exercise: sharing expenses"
level: advanced
minutes: 13
summary: "Four friends, one trip, eleven bills. How a pile of expenses becomes \"you owe ₹1,400\", why nothing is ever deleted, and how three payments can replace many."
outcomes:
  - Store expenses as unchangeable facts
  - Divide amounts so that not a single paisa is lost
  - Derive balances and prove that they add up to zero
  - Settle debts with few payments
key_points:
  - An expense is a fact. Whatever's calculated from it can be calculated again.
  - Shares are calculated once and stored. Together they're exactly the total.
  - Corrections are new entries. That way every balance can be explained.
  - All balances together are always zero. That's your best test.
  - Fewer payments change who pays whom, and never how much someone owes.
references:
  - {kind: article, title: "Accounting for Developers, Part I", url: "https://www.moderntreasury.com/journal/accounting-for-developers-part-i", source: Modern Treasury, minutes: 15, why: "Double-entry bookkeeping explained for programmers. The basis for \"add only\"."}
  - {kind: article, title: "Patterns for Accounting", url: "https://martinfowler.com/eaaDev/AccountingNarrative.html", source: Martin Fowler, minutes: 20, why: "How events become entries, and how you make corrections."}
  - {kind: article, title: "Strategy", url: "https://refactoring.guru/design-patterns/strategy", source: Refactoring.Guru, minutes: 8, why: "The pattern behind the kinds of division."}
interview:
  - q: How do you divide ₹100 between three people?
    level: intermediate
    a: "In paise, so 10,000 by three is 3,333 with one left over. I give the remainder to the first ones in a fixed order, so 3,334, 3,333 and 3,333. What's important is that the sum is exact and that the same input always gives the same result. If I rounded each share by itself, one paisa would be missing, and in a year nobody could explain where it went."
  - q: Is your settling algorithm optimal?
    level: advanced
    a: "No, and I'd say so. It always lets the person with the largest debt pay the one with the largest claim. That needs at most n minus one payments. The true minimum is a hard problem, because you'd have to find subgroups that add up to zero among themselves. For groups of up to twenty people you could calculate it exactly, but nobody notices the difference of one payment."
---
Asha, Bilal, Chitra and Dev go to Coorg for the weekend. Asha pays for the homestay, ₹12,000. Bilal dinner, ₹3,200. Chitra petrol, ₹2,400. Dev snacks, ₹800. "We'll sort it out later."

Later comes. **Who owes whom how much?**

Everything together is ₹18,400, so ₹4,600 each. Asha has paid 12,000, so gets back 7,400. Bilal paid 3,200 and owes 1,400. Chitra owes 2,200, Dev 3,800.

+7,400 − 1,400 − 2,200 − 3,800 = **0**. Remember this zero.

## An expense is a fact

"Asha paid ₹12,000 for the homestay on Friday, for all four." That happened. It doesn't change any more, even if tomorrow a fifth person joins the group.

```python
@dataclass(frozen=True)
class Expense:
    id: str
    payer: str
    amount: int                    # in paise
    shares: dict[str, int]         # person -> share, already calculated
    note: str
    at: datetime
```

The shares are **in there, already calculated**. If you only stored "split equally" and calculated each time, the joining of a fifth person would change last year's bills.

:::quiz
questions:
  - q: "The group changes its rule from 'equally' to 'by income'. What happens to old expenses?"
    options: ["They're recalculated", "Nothing, their shares are stored", "They're deleted", "They're divided by the average"]
    answer: 2
    why: "A rule applies from now on. Last week's dinner was agreed under the old one."
:::

## Dividing without losing anything

"Equally", "fixed amounts", "by percentage": each is a small rule with the same shape. In goes an amount, out come shares.

₹100 among three is 33.333… Whoever rounds each share hands out ₹99.99. **Where's the paisa?**

```python
def split_equal(amount, people):
    base, left = divmod(amount, len(people))
    return {p: base + (1 if i < left else 0)
            for i, p in enumerate(sorted(people))}

def split_percent(amount, percent):              # {"asha": 40, "bilal": 60}
    if sum(percent.values()) != 100:
        raise ValueError("percentages must add up to 100")
    shares = {p: amount * pc // 100 for p, pc in percent.items()}
    left = amount - sum(shares.values())
    for p in sorted(percent)[:left]:
        shares[p] += 1
    return shares

split_equal(10_000, ["a", "b", "c"])   # {'a': 3334, 'b': 3333, 'c': 3333}
```

The remainder goes to the first in a **fixed** order. It's not perfectly fair, but the sum is right and it always gives the same result.

## Nothing gets deleted

Dev: "The snacks were ₹900, not ₹800." The obvious thing is to change the 800. But then the balances of all four have changed overnight, and nobody can say why.

Accountants have known this for centuries: **a wrong line is never erased. You write a new one.**

:::slides
title: A correction in the ledger
nodes:
  l1: doc 0,0 #4 Snacks 800
  l2: doc 0,1.6 #5 Reverses #4
  l3: doc 0,3.2 #6 Snacks 900
  b: db 7,1.6 Balances
frames:
  - title: "How it was"
    text: "Entry 4 is in the ledger. Dev +600 (paid 800, own share 200), and the others −200 each."
    links: ["l1 ~> b: Dev +600"]
    hot: [l1]
  - title: "Taken back"
    text: "Entry 5 is the exact opposite of entry 4. After it, everything's as if there had never been any snacks."
    links: ["l1 -> b", "l2 ~> b: Dev −600"]
    hot: [l2]
  - title: "Entered correctly"
    text: "Entry 6 with 900. Dev +675, the others −225 each. **Whoever asks sees the whole story.**"
    links: ["l1 -> b", "l2 -> b", "l3 ~> b: Dev +675"]
    hot: [l3]
:::

The balances are then nothing but the sum of the ledger. Because that would take a while with thousands of entries, you keep it alongside as a finished number, **changed in the same transaction**. If you ever doubt it, throw it away and calculate it again. The ledger is the truth, the balance is a memory aid.

```python
def balances(ledger):
    total = defaultdict(int)
    for e in ledger:
        total[e.payer] += e.amount
        for person, share in e.shares.items():
            total[person] -= share
    assert sum(total.values()) == 0        # always
    return total
```

:::sort
prompt: Fact or derived?
buckets: [Store it as a fact, Derive it]
items:
  - {text: "Asha paid ₹12,000 on Friday", into: Store it as a fact, why: "Can't be found out from anything else."}
  - {text: "Dev owes ₹3,800 overall", into: Derive it, why: "The sum of all entries. As a number alongside, only for speed."}
  - {text: "Chitra transferred ₹2,200 to Asha", into: Store it as a fact, why: "A payment is an entry like an expense, with Asha as the only participant."}
  - {text: "Dev should pay Asha ₹3,800", into: Derive it, why: "A suggestion. With the next expense, it's a different one."}
:::

## Few payments

In a group of ten, everyone owes everyone something. Paid one by one, that could be 45 transfers. But what matters is only **each person's balance**, not who they owe it to.

:::order
prompt: "Settle: always the largest with the largest"
items:
  - "Split people into those who owe and those who are owed"
  - "Take the largest debt and the largest claim"
  - "The smaller of the two amounts gets paid"
  - "At least one of the two is now at zero and drops out"
  - "Repeat until nobody's left"
why: "Each payment finishes at least one person, and the last one finishes two. So at most **n − 1** payments. For ten people, 9 in place of up to 45."
:::

```python
def settle(balances):
    owes = [(-b, p) for p, b in balances.items() if b < 0]
    gets = [(b, p) for p, b in balances.items() if b > 0]
    heapq.heapify_max(owes); heapq.heapify_max(gets)     # Python 3.14+
    payments = []
    while owes:
        d, debtor = heapq.heappop_max(owes)
        c, creditor = heapq.heappop_max(gets)
        paid = min(d, c)
        payments.append((debtor, creditor, paid))
        if d > paid: heapq.heappush_max(owes, (d - paid, debtor))
        if c > paid: heapq.heappush_max(gets, (c - paid, creditor))
    return payments
```

For the trip: Dev → Asha 3,800, Chitra → Asha 2,200, Bilal → Asha 1,400. Three payments.

:::note
kind: warning
title: Ask before you simplify
text: "Simplifying can mean that Dev suddenly owes money to somebody they've never borrowed anything from. Arithmetically it's right. But some people want to pay back the person who paid for them. Make it a switch for the group."
:::

## Follow-ups

:::cards
title: And what if…
items:
  - {front: "Tapped twice on 'save'?", back: "The app generates an ID for the expense **before** sending. If the same one arrives a second time, it's ignored. Without this, the homestay is in there twice."}
  - {front: "Two people edit the same expense?", back: "Each version has a number. \"Change version 3\" fails if it's already at 4, and the second person sees what's new."}
  - {front: "Dinner in Thai baht?", back: "Store the amount in baht **and** the rate on that day. Keep balances per currency and only convert when settling, or fix the converted amount straight away. Never use today's rate for an old bill."}
  - {front: "Someone leaves the group with debts?", back: "Only possible at a balance of zero, or the group forgives the debt. That's an entry too."}
:::

:::video
youtube_id: 6UeDb7ORVPI
title: "Splitwise Simplify Debt Algorithm | Optimal Account Balancing"
channel: "Concept && Coding"
minutes: 32
why: "Explains simplification with examples, including why the exact minimum is so much harder."
:::

:::think
prompt: |
  A flat share of four uses your app. After eight months somebody says: "The app says I owe ₹6,300. That can't be right." What does your design let you show? And which feature would have prevented the argument?
answer: |
  **Show:** every entry that touched this person, in order, with a running balance, like a bank statement. "12 March: internet ₹1,200, paid by Asha, your share ₹300, new balance −₹2,100." With corrections and by whom they were made. Because nothing was ever overwritten, the last line gives exactly ₹6,300. The argument is then no longer about the app but about **one** line: "I wasn't even there for that dinner."

  And that's put right with a reversal and a new entry with three participants.

  **What would have prevented it:** not letting it lie for eight months. A message for each expense in which you take part ("Asha entered internet, your share is ₹300. Not right?"), as long as everyone still remembers it. And a monthly settlement so that balances never get that big.

  The second is a product idea and not a class. In an interview, that kind of answer counts too.
:::
