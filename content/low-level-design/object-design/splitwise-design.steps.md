## 1
### Groups, expenses, balances

Four friends, Asha, Bilal, Chitra and Dev, go on a weekend trip to Coorg. Asha books the homestay (₹12,000), Bilal pays for dinner (₹3,200), Chitra fills petrol (₹2,400), and Dev buys snacks (₹800). Nobody wants to stop at every shop and settle. They say, "we'll sort it out later." Later, someone has to answer: *who owes whom, and how much?* That is the whole job of an expense-splitting app such as Splitwise.

It sounds like arithmetic, and it is, but it hides real design questions: how are costs divided, how do you keep the numbers from drifting by a rupee, how do you explain a balance when someone disputes it, and how do you minimise the number of payments at the end? The caption sets the scope: *"Add an expense with a split, see who owes whom, settle up. Currencies and receipts can wait."*

### Requirements, written down

```
Actors: member of a group
Actions:
  1. create a group, add members
  2. add_expense(payer, amount, participants, how-to-split)
  3. balances(group) → for each member: net amount they are owed (+) or owe (−)
  4. settle_up(group) → a short list of payments that clears everything
  5. record a payment between two members
Rules:
  - the sum of all balances in a group is always exactly zero
  - every rupee is explainable from a list of recorded entries
Out of scope: multiple currencies, receipts and photos, recurring bills (follow-ups later)
```

The second rule is the heart of the problem. If A owes B ₹100, then B is owed ₹100 by A. Across a whole group, **money owed equals money owing**, so the net balances must sum to **zero**. If your code ever shows a total of ₹0.01, a rupee has appeared from nowhere, and the design is wrong.

### A quick worked example

Trip costs (in rupees) and who paid: Asha 12,000, Bilal 3,200, Chitra 2,400, Dev 800. Total = 18,400. If everyone shares equally, each person's fair share is `18,400 / 4 = 4,600`.

```
member   paid     share    net (paid − share)
Asha    12,000   4,600    +7,400   (is owed)
Bilal    3,200   4,600    −1,400   (owes)
Chitra   2,400   4,600    −2,200   (owes)
Dev        800   4,600    −3,800   (owes)
                          ───────
                           0       ✓ sums to zero
```

Asha is owed 7,400; the other three owe 1,400 + 2,200 + 3,800 = 7,400. The books balance. Part of the work in this lesson is making that *always* true, even with awkward splits.

### Clarifying questions

- **Who can add an expense?** Any member? Only the payer?
- **Can an expense be edited or deleted?** (This decides the ledger design in step 4)
- **Do groups exist, or only friend-to-friend?** Groups are our assumption
- **Is simplification of debts required?** (Step 6)
- **One currency?** Yes for now; say what multi-currency would need

### The shape of what we'll build

```
member ──▶ group ──▶ Expense (who paid, shares)
                        └─ SplitStrategy (equal / exact / percent)
                        └─ ledger (append only)  ──▶ balances (cache)  ──▶ settle-up
```

### Reading the diagram

Two boxes: `member` and `group`, joined by `u>group`. **A person acts through a group; there is no standalone "expense" yet.** Each later box will hang off this one. Before the next step, compute by hand the net balance of each member if Asha's homestay were split only among herself and Bilal.

### What an interviewer will push on

*"Design Splitwise."* "I'd scope groups, adding an expense with a split, balances and settle-up, leaving currencies and receipts for later. The invariant I'd protect is that the balances in a group always sum to zero, because every rupee someone is owed is a rupee someone else owes."

*"What does 'balance' mean?"* "For a member, the total they've paid minus the total of their shares, so positive means they are owed money and negative means they owe."

> **New words**
> - **Expense:** a cost paid by one member and shared among others.
> - **Share:** the part of an expense one member is responsible for.
> - **Balance (net):** amount paid minus amount owed; positive means owed to you.
> - **Settle up:** make payments so that everyone's balance becomes zero.
> - **Invariant:** something that must always be true.

### Check yourself

**1. Why must all balances in a group sum to zero?**
Every amount owed to someone is owed by someone else, so credits and debts cancel exactly.

**2. In the Coorg trip, why is Asha's balance +7,400?**
She paid 12,000 and her share is 4,600, so she is owed 7,400.

## 2
### Expense: a fact that happened

What exactly *is* an expense, as an object? The caption: *"Who paid, how much, and each participant's share. Shares are computed once and stored, so later rule changes do not rewrite history."*

### What it records

```python
from dataclasses import dataclass
from datetime import datetime

@dataclass(frozen=True)
class Share:
    member_id: str
    amount: int            # paise, always an integer

@dataclass(frozen=True)
class Expense:
    id: int
    group_id: str
    payer_id: str
    total: int             # paise
    shares: tuple[Share, ...]
    description: str
    created_at: datetime
    created_by: str
```

For the homestay: `Expense(id=1, payer_id="asha", total=1_200_000, shares=(Share("asha", 300_000), Share("bilal", 300_000), Share("chitra", 300_000), Share("dev", 300_000)), ...)`. Amounts are in **paise** (₹12,000 = 1,200,000 paise), integers always. (The vending lesson explains why floating-point money goes wrong.)

### Why store the computed shares

You could store only the rule ("split equally among 4") and recompute the shares whenever someone asks. That feels economical, and it is a trap:

- **Rules change.** Suppose the app later changes how an odd paisa is allocated. Recomputing old expenses with the new rule would **silently change last month's balances**. People who had settled would suddenly owe money again
- **Membership changes.** "Split equally among the group" computed today includes the friend who joined *yesterday*, though they weren't on the trip
- **Auditing becomes impossible.** To explain a balance you'd need to replay old rules that may no longer exist

Instead, compute the shares **once, at the moment of the expense**, and store the numbers. An expense is a **fact that happened**, like a printed receipt. Receipts don't recalculate.

### The invariant inside an expense

Every expense must satisfy:

```
sum(share.amount for share in shares) == total
```

Check it on creation, and refuse to create an expense that breaks it. This single check keeps the group's books balanced forever:

```python
def make_expense(...):
    if sum(s.amount for s in shares) != total:
        raise ValueError("shares do not add up to the total")
    if any(s.amount < 0 for s in shares):
        raise ValueError("negative share")
    ...
```

Also: the payer needn't be a participant. If Asha pays for a dinner she didn't attend, her share is 0 and she's simply owed the whole amount.

### What an expense does to balances

For each expense, the effect on the group is:

```
payer:       balance += total
each member: balance −= their share      (the payer's own share is subtracted too)
```

Check with the homestay: Asha +1,200,000 − 300,000 = +900,000; Bilal, Chitra and Dev each −300,000. Sum: 900,000 − 900,000 = **0** ✓. It sums to zero by construction, because shares add up to the total.

### Who may create or change an expense

Keep it simple: any member of the group creates one (recorded as `created_by`). An edit is a delicate matter, so the next steps treat it as *adding a new entry*, not changing the old.

### The group

```python
class Group:
    def __init__(self, group_id, name):
        self.id = group_id
        self.name = name
        self.members: set[str] = set()
        self.expenses: list[Expense] = []

    def add_member(self, member_id): self.members.add(member_id)

    def add_expense(self, expense: Expense):
        involved = {expense.payer_id} | {s.member_id for s in expense.shares}
        if not involved <= self.members:
            raise ValueError("expense involves someone outside the group")
        self.expenses.append(expense)
```

The group checks that everybody named is actually a member: a tiny but real validation, catching a mistyped id.

### The diagram and what changed

The picture adds an `Expense` box between `member` and `group`: arrows `u>exp` (a member creates an expense) and `u>group` remain. **An expense belongs to a group and is created by a member.** The diagram shows no split logic yet; the next step adds it.

### Edge cases

- An expense with a zero total: reject, or allow as a note (pick one)
- A share for someone who isn't a member: reject
- A **payer who's also a participant** (the common case): both effects apply to the same person
- Very large amounts: Python integers don't overflow, but a database column might, so choose `BIGINT`

### Reading the diagram

Three boxes now: `member`, `Expense` and `group`. **The member acts on both the expense (creating it) and the group (belonging to it).** Say which two numbers on an `Expense` must always agree, and which line of code checks it.

### What an interviewer will push on

*"Why store each person's share rather than just the split rule?"* "An expense is a historical fact. If I stored only the rule, a later change to rounding or to the group's membership would silently change old balances. Computing shares once and storing them keeps history stable and auditable."

*"What invariant does an expense carry?"* "The shares sum exactly to the total, in integer paise. Checking that at creation keeps every group's balances summing to zero."

> **New words**
> - **Immutable record:** data that can't be changed after creation.
> - **Paise:** the smallest unit of the rupee (100 paise = ₹1).
> - **Payer:** the member who actually paid the bill.
> - **Participant:** a member who owes a share.
> - **Audit:** checking that records explain the outcome.

### Check yourself

**1. What check do you apply when creating an expense?**
That the shares are non-negative integers whose sum equals the total.

**2. Why not recompute shares from the rule when asked?**
Rule or membership changes would silently alter old balances.

## 3
### Splits: one strategy per method

"Split it equally" is the common case, but people also say "I owe 600, you owe 400", or "40% / 60%". The caption: *"Equal, exact amounts and percentages each produce a list of shares and validate that they total the expense."* Each *method of splitting* is a swappable rule, so use the **strategy pattern**.

### The interface

```python
from abc import ABC, abstractmethod

class SplitStrategy(ABC):
    @abstractmethod
    def shares(self, total: int, participants: list[str]) -> list[Share]:
        """Return shares whose amounts sum exactly to total."""
```

Three implementations:

```python
class EqualSplit(SplitStrategy):
    def shares(self, total, participants):
        n = len(participants)
        base, extra = divmod(total, n)               # base each, `extra` paise left over
        result = []
        for i, m in enumerate(sorted(participants)): # sorted → deterministic
            result.append(Share(m, base + (1 if i < extra else 0)))
        return result

class ExactSplit(SplitStrategy):
    def __init__(self, amounts: dict[str, int]):
        self._amounts = amounts
    def shares(self, total, participants):
        if sum(self._amounts.values()) != total:
            raise ValueError("exact amounts must add up to the total")
        return [Share(m, a) for m, a in self._amounts.items()]

class PercentSplit(SplitStrategy):
    def __init__(self, percents: dict[str, int]):    # whole percents, must total 100
        self._pct = percents
    def shares(self, total, participants):
        if sum(self._pct.values()) != 100:
            raise ValueError("percentages must add up to 100")
        shares = {m: total * p // 100 for m, p in self._pct.items()}
        leftover = total - sum(shares.values())      # paise lost to rounding down
        for m in sorted(shares)[:leftover]:          # hand them out, same order every time
            shares[m] += 1
        return [Share(m, a) for m, a in shares.items()]
```

### The callout: a cent is left over

*"100 split three ways leaves a cent. Decide who gets it and always the same way."* Take ₹100 (10,000 paise) split among three people. `10,000 / 3 = 3,333.33…`. We can't divide a paisa. `divmod(10000, 3)` gives `(3333, 1)`: each gets 3,333 paise (total 9,999) and **1 paisa is left over**. If you simply gave each person 3,333, the shares add to 9,999, not 10,000, and the group's books would be one paisa out *forever*, which violates the zero-sum invariant.

The rule: **hand the leftover paise out one at a time**, and do it **deterministically**:

```
EqualSplit(10_000, [asha, bilal, chitra]):
  base = 3333, extra = 1
  sorted order: asha, bilal, chitra
  asha   → 3333 + 1 = 3334
  bilal  → 3333
  chitra → 3333
  sum    = 10,000 ✓
```

Why *always the same way*? If the leftover went to a random person each time, your own tests would be flaky, two servers could compute different shares for the same expense, and a user refreshing the page might see different numbers. Sorting the participants (or rotating by expense id so the same person doesn't always pay the extra paisa) makes the result **reproducible**. A fairer variant: give the extra paise to the *payer's choice* or rotate with the expense id; the point is that the choice is a **rule**, not chance.

### A percentage trace

₹1,000 (100,000 paise) split 33% / 33% / 34%:

```
total * p // 100:  33,000 / 33,000 / 34,000   → sum = 100,000 ✓ (no leftover)
```

Now 1/3 each is not possible with whole percents, which is why most apps offer "equal" for that case. With 50%, 25%, 25% of ₹10.01 (1,001 paise): `500, 250, 250` = 1,000; leftover 1 → goes to the first in sorted order. The same leftover rule fixes every method.

### Using it

```python
def add_expense(group, payer, total, participants, strategy, description, now):
    shares = strategy.shares(total, participants)
    assert sum(s.amount for s in shares) == total          # the invariant
    expense = Expense(next_id(), group.id, payer, total, tuple(shares), description, now, payer)
    group.add_expense(expense)
    return expense
```

Callers choose the strategy: `EqualSplit()` for dinner, `ExactSplit({"asha": 150_000, "bilal": 50_000})` for "I had the expensive fish". The Expense class, the ledger and the balances **never learn** which method was used. The picture shows the new `SplitStrategy` box from `Expense` (`exp>split`); the `changes` line reads `+ SplitStrategy`.

### Other splits, same interface

| Split | Meaning |
|---|---|
| **Shares / weights** | "2 shares for me, 1 for you" (a couple and a single traveller) |
| **Adjustment** | "Equal, but Dev pays ₹200 extra for the cake" |
| **Itemised** | Each person tags the items they ate; tax and tip shared in proportion |
| **Payer-only (reimbursement)** | The whole amount is owed by one other person |

Each is one class. Adding "by weights" doesn't edit anything that exists, which is the open/closed principle.

### Testing the invariant with random inputs

A **property test** is ideal here: for many random totals and participant lists, every strategy's shares must sum to the total and never be negative:

```python
@given(total=st.integers(1, 10**9), n=st.integers(1, 12))
def test_equal_split_sums(total, n):
    shares = EqualSplit().shares(total, [f"m{i}" for i in range(n)])
    assert sum(s.amount for s in shares) == total
    assert max(s.amount for s in shares) - min(s.amount for s in shares) <= 1
```

The second assertion states fairness: nobody pays more than one paisa above anyone else.

### Reading the diagram

A new box, `SplitStrategy`, joins `Expense` through `exp>split`. **The expense asks a strategy for its shares once, then stores the result.** Say what `EqualSplit` returns for ₹10.01 among four people, and who receives the extra paisa.

### What an interviewer will push on

*"How do you support equal, exact and percentage splits?"* "A SplitStrategy interface that turns a total and participants into shares. Each method is a class that validates its own input and guarantees the shares add up to the total. New methods are new classes."

*"What about rounding?"* "Money is integer paise, so a total that doesn't divide evenly leaves a remainder. I give those paise out one at a time in a fixed, deterministic order, so the shares always sum exactly and the result is reproducible."

> **New words**
> - **Strategy:** a swappable rule behind an interface.
> - **`divmod`:** returns the quotient and remainder together.
> - **Remainder:** what's left after dividing evenly.
> - **Deterministic:** the same inputs always give the same output.
> - **Property test:** a test that checks a rule over many random inputs.

### Check yourself

**1. ₹100 is split equally among three. What are the three shares in paise?**
3,334, 3,333 and 3,333 (one paisa goes to the first in sorted order).

**2. Why must the leftover be handed out deterministically?**
So the same expense always gives the same shares, on any server and in any test.

## 4
### Ledger: append, never edit

Now, where do the expenses *live* so that balances can be explained? The caption: *"Entries are only added. A correction is a new entry, so the history explains every balance."* This is how accountants have worked for centuries, and why your bank statement never erases a line.

### The temptation to edit

Dev says, "that snack bill was ₹900, not ₹800." The tempting fix: `UPDATE expenses SET total = 900 WHERE id = 4`. Two problems:

1. **History vanishes.** Dev's friends settled up last week based on ₹800. A silent edit changes the balances *after the fact*, and nobody can say why their number moved
2. **Disputes can't be resolved.** "You said I owed ₹1,400, now it's ₹1,450." With no record of the change, it's one person's memory against another's

### The ledger

A **ledger** is an **append-only** list of entries. You add; you never change or delete. Each entry says **what happened to whom**:

```python
from enum import Enum

class EntryKind(Enum):
    EXPENSE = "expense"
    PAYMENT = "payment"          # a settle-up between two members
    REVERSAL = "reversal"        # cancels an earlier entry

@dataclass(frozen=True)
class LedgerEntry:
    seq: int                     # 1, 2, 3, ... assigned in order, never reused
    kind: EntryKind
    group_id: str
    deltas: tuple[tuple[str, int], ...]     # (member, change in balance), sums to zero
    ref: int | None              # which expense this belongs to, or which entry it reverses
    at: datetime
    by: str
    note: str
```

The key field is `deltas`: for each member, how much their balance moves. For the homestay: `(asha, +900_000), (bilal, −300_000), (chitra, −300_000), (dev, −300_000)`, which **sums to zero** by the invariant.

### Corrections are new entries

To fix the snack bill from ₹800 to ₹900:

```
seq 4  EXPENSE   snacks ₹800     (dev +600, others −200 each)             original
seq 9  REVERSAL  of seq 4        exact opposite deltas                    cancels it
seq 10 EXPENSE   snacks ₹900     new deltas                               the right one
```

The ledger now shows the **whole story**: the mistake, the cancellation, the correction, with who made each and when. Balances after seq 10 are the same as if ₹900 had been entered correctly, and every earlier "as of" total is still reproducible: *"on Friday after seq 8, your balance was −1,400."*

A deletion is the same: a **reversal** entry. Nothing is physically removed.

### Why this design scales to audits and bugs

- **Explainability:** a user taps their balance and sees the list of entries that add up to it
- **Reconstruction:** if the balance table is ever corrupted, you rebuild it from the ledger (step 5)
- **Time travel:** balance "as of" any `seq` or date is just a sum over a prefix
- **Concurrency:** appends from different users don't conflict on the same row; they're new rows
- **Debugging:** a bug that miscomputed shares leaves a trace you can find and compensate for

In an interview, call out the connection: this is the same idea as **event sourcing**, and the same reason databases have write-ahead logs.

### Database shape

```sql
CREATE TABLE ledger_entries (
  seq        BIGSERIAL PRIMARY KEY,          -- ordered, never reused
  group_id   TEXT NOT NULL,
  kind       TEXT NOT NULL,
  ref        BIGINT,
  at         TIMESTAMPTZ NOT NULL,
  by_member  TEXT NOT NULL,
  note       TEXT
);
CREATE TABLE ledger_deltas (
  seq        BIGINT REFERENCES ledger_entries(seq),
  member_id  TEXT NOT NULL,
  delta      BIGINT NOT NULL,                -- paise, may be negative
  PRIMARY KEY (seq, member_id)
);
-- Forbid UPDATE and DELETE with database permissions or triggers.
```

Enforce append-only **in the database** (revoke `UPDATE`/`DELETE` privileges for the app role), not just in code. Then even a buggy or malicious code path can't rewrite history.

You can also add a constraint test: for every `seq`, `SUM(delta) = 0`. A nightly check (or a deferred constraint trigger) catches any entry that breaks the invariant.

### What about "edit expense" in the UI?

The UI can still *show* an edit button. Behind it:

1. Create the reversal of the old entry
2. Create the new entry
3. Do both in **one transaction**, so nobody sees the half-state

Show the user an activity feed: *"Dev changed 'snacks' from ₹800 to ₹900"*. That feed *is* the ledger, read nicely.

### Reading the diagram

A new box `ledger(append only)` joins, with an arrow from the expense (`exp>led`). **Every expense becomes entries in the ledger; the ledger is where the truth lives.** Say how you would show a balance "as of last Friday" using only the ledger.

### What an interviewer will push on

*"Should users be able to edit an expense?"* "I'd model an edit as a reversal of the old entry plus a new entry, in one transaction. The ledger is append-only, so history explains every balance, past totals stay reproducible, and disputes can be settled from the record."

*"How do you enforce append-only?"* "In the database, by removing update and delete privileges on the ledger tables or adding triggers, not just by convention in code. I'd also add a check that every entry's deltas sum to zero."

> **New words**
> - **Ledger:** an ordered, append-only record of financial entries.
> - **Append-only:** new rows may be added; existing rows never change.
> - **Reversal:** an entry that cancels an earlier one with opposite amounts.
> - **Delta:** the change an entry makes to one member's balance.
> - **Event sourcing:** deriving current state from a log of events.

### Check yourself

**1. How do you correct a wrong expense in an append-only ledger?**
Add a reversal of the old entry and a new correct entry, in one transaction.

**2. Name two benefits of keeping the full history.**
Explaining any balance to a user, and rebuilding or auditing balances (also balances "as of" a past date).

## 5
### Balances: a cache of the ledger

To show a user "you owe ₹1,400", must you add up thousands of ledger rows every time the page loads? The caption: *"Keep a net figure per member for fast reads, updated in the same transaction and rebuildable from scratch."*

### Two ways to know a balance

1. **Compute from the ledger** on demand: `SELECT member, SUM(delta) FROM ledger_deltas WHERE group = ? GROUP BY member`. Always right, but slow for a group with 50,000 entries, repeated every time someone opens the app
2. **Store a running total** per member, updated whenever an entry is added. Fast (one row read), but now you have the same truth in two places, and they could disagree

The answer is to do both, with a clear hierarchy: **the ledger is the source of truth; the balance table is a cache derived from it.**

```sql
CREATE TABLE balances (
  group_id   TEXT,
  member_id  TEXT,
  net        BIGINT NOT NULL,           -- paise: positive = is owed, negative = owes
  as_of_seq  BIGINT NOT NULL,           -- last ledger entry included
  PRIMARY KEY (group_id, member_id)
);
```

### Updating in the same transaction

When an entry is appended, update the balances **in the same database transaction**:

```python
def append_entry(db, entry):
    with db.transaction():
        seq = db.insert_entry(entry)                          # 1. append to ledger
        for member, delta in entry.deltas:
            db.execute("""
              INSERT INTO balances (group_id, member_id, net, as_of_seq)
              VALUES (%s, %s, %s, %s)
              ON CONFLICT (group_id, member_id)
              DO UPDATE SET net = balances.net + EXCLUDED.net, as_of_seq = EXCLUDED.as_of_seq
            """, (entry.group_id, member, delta, seq))        # 2. adjust cache
        # commit: both or neither
```

**Same transaction** is the key phrase. If the ledger insert succeeded and the balance update failed (a crash between them), the cache would be wrong forever. A transaction guarantees *all or nothing*.

The `net + EXCLUDED.net` form adds the delta **inside the database** (an atomic read-modify-write for that row), instead of "read the balance in Python, add, write back", which would **lose updates** when two entries are added at the same moment.

### Rebuildable from scratch

Because the balance is only a cache, you can always throw it away and recompute:

```python
def rebuild_balances(db, group_id):
    with db.transaction():
        db.execute("DELETE FROM balances WHERE group_id = %s", (group_id,))
        db.execute("""
          INSERT INTO balances (group_id, member_id, net, as_of_seq)
          SELECT group_id, member_id, SUM(delta), MAX(seq)
            FROM ledger_deltas JOIN ledger_entries USING (seq)
           WHERE group_id = %s GROUP BY group_id, member_id
        """, (group_id,))
```

Run it after a bug fix, a migration, or as a **nightly verification**: compute the totals from the ledger and compare with the cache. A mismatch is an alert, not a mystery.

### A worked check

After the Coorg trip's four expenses, ledger deltas sum to:

```
asha:   +740,000 paise (₹7,400)
bilal:  −140,000
chitra: −220,000
dev:    −380,000
sum = 0 ✓
```

The `balances` table holds exactly these four rows. Opening the app is four row reads, not 40,000 additions.

### The pairwise view

Users also ask "how much do I owe *Asha* in particular?" A net balance alone doesn't say. Two options:

- **Per-pair balances:** keep a second cache `(group, from, to) → amount`, updated the same way from the entry's shares (each participant owes the payer their share)
- **Compute on demand** from the ledger for that pair, if groups are small

Splitwise-style apps show per-person debts because it feels concrete. Mention the trade-off: **per-pair balances grow as n², net balances as n**.

### Cache invalidation, avoided

The usual headache with caches, "when do I refresh?", doesn't appear here, because updates are **written through in the same transaction** as the source change. No expiry guessing, no stale reads (assuming reads use the same database). That's a strong argument for putting the cache in the **same database** as the ledger, not in a separate store like Redis, where "update both atomically" is much harder.

### Reading the diagram

A new box, `balances`, hangs off the ledger via `led>bal`. **The ledger feeds the balances, never the reverse.** Say what you'd do if a nightly check found that `balances.net` for Chitra differs from the ledger's sum.

### What an interviewer will push on

*"How do you serve balances quickly?"* "I keep a per-member net balance table as a cache of the ledger, updated in the same transaction as each new entry, using an atomic increment in SQL. It's always rebuildable from the ledger, and a nightly job compares the two."

*"Why the same transaction?"* "So the ledger and the cache can't disagree after a crash: both changes commit together or neither does."

> **New words**
> - **Source of truth:** the record trusted when two disagree.
> - **Cache (derived data):** a stored result computed from the source.
> - **Transaction:** a group of database changes that commit all together or not at all.
> - **Upsert (`ON CONFLICT ... DO UPDATE`):** insert a row or update it if it exists.
> - **Lost update:** two concurrent writers overwrite each other's change.
> - **Reconciliation job:** a check that two records agree.

### Check yourself

**1. What happens if the ledger insert and the balance update are in different transactions?**
A crash between them leaves the cache permanently out of step with the ledger.

**2. How do you repair a corrupted balances table?**
Delete it and recompute from the ledger's sums.

## 6
### Settle: fewer payments

Back to the trip. After all expenses, the balances are: Asha +7,400, Bilal −1,400, Chitra −2,200, Dev −3,800. The naive way to settle would be for every debtor to pay every creditor separately. Here there's only one creditor, so three payments. But in a group of ten with tangled debts, the naive method yields many pointless payments, such as A pays B, who pays C, who pays D, where A could just pay D. The caption: *"Match the largest creditor with the largest debtor until everyone is zero. A heap on each side does it."*

### The key insight: only balances matter

Who originally paid whom no longer matters; only each member's **net** does. If Bilal owes Chitra ₹500 and Chitra owes Dev ₹500, then Chitra's net from these two is zero and Bilal can pay Dev directly. Working with the net balances automatically collapses such chains.

### The algorithm

1. Split members into **creditors** (net > 0) and **debtors** (net < 0)
2. Take the **largest creditor** and the **largest debtor**
3. The debtor pays the creditor `min(credit, debt)`
4. Reduce both; the one who reaches zero is removed; repeat until nobody is left

Using two **max-heaps** (largest on top, found in O(log n)):

```python
import heapq

def settle(balances: dict[str, int]) -> list[tuple[str, str, int]]:
    creditors = [(-amt, m) for m, amt in balances.items() if amt > 0]    # negate for a max-heap
    debtors   = [(amt, m)  for m, amt in balances.items() if amt < 0]    # amt is negative → most negative first
    heapq.heapify(creditors)
    heapq.heapify(debtors)
    payments = []

    while creditors and debtors:
        neg_credit, creditor = heapq.heappop(creditors)
        debt, debtor = heapq.heappop(debtors)
        credit = -neg_credit                      # positive
        pay = min(credit, -debt)
        payments.append((debtor, creditor, pay))  # debtor pays creditor
        if credit > pay:
            heapq.heappush(creditors, (-(credit - pay), creditor))
        if -debt > pay:
            heapq.heappush(debtors, (debt + pay, debtor))
    return payments
```

### Trace: the trip

Balances (rupees): Asha +7,400; Bilal −1,400; Chitra −2,200; Dev −3,800.

```
creditors: [Asha 7400]            debtors: [Dev −3800, Chitra −2200, Bilal −1400]
round 1: Asha 7400 vs Dev 3800   → Dev pays Asha 3800.    Asha has 3600 left.   Dev done.
round 2: Asha 3600 vs Chitra 2200→ Chitra pays Asha 2200. Asha has 1400 left.   Chitra done.
round 3: Asha 1400 vs Bilal 1400 → Bilal pays Asha 1400.  Both zero.
Result: 3 payments, everyone at zero.
```

### A trickier example

Net balances: A +50, B +30, C −40, D −25, E −15. Total credit 80 = total debt 80.

```
largest creditor A(50) vs largest debtor C(40): C pays A 40.  A has 10 left.  C done.
creditors: A 10, B 30.   debtors: D 25, E 15.
largest creditor B(30) vs D(25): D pays B 25.  B has 5 left. D done.
creditors: A 10, B 5.    debtors: E 15.
A(10) vs E(15): E pays A 10.  A done. E owes 5 more.
B(5)  vs E(5):  E pays B 5.   done.
Result: 4 payments for 5 people.
```

### How good is it?

For `n` people with non-zero balances, this greedy method uses **at most `n − 1` payments**: each payment zeroes at least one person, and the last payment zeroes two. That's much better than "everyone pays everyone".

Be honest in an interview: **the minimum possible number of payments is NP-hard in general** (it's a variant of the subset-sum / partition problem: if a subset of debtors exactly matches a subset of creditors, you can settle that subset on its own with fewer payments). The greedy method isn't always optimal, but it is simple, fast (O(n log n)) and at most `n − 1` payments, which is what apps actually use. Mention the exact approach exists (group into zero-sum subsets) only if asked.

### Check the invariant at the end

After producing the payments, verify:

```python
assert sum(p[2] for p in payments if p[1] == m) - sum(p[2] for p in payments if p[0] == m) == balances[m]
```

for each member `m`: the payments received minus paid equals their balance. A cheap safeguard against off-by-one errors.

### Recording the settlement

Paying is itself an **entry** in the ledger: kind `PAYMENT`, deltas `(payer +amount, receiver −amount)`, since paying down a debt *raises* the debtor's balance toward zero and lowers the creditor's. After all three payments in the example, every balance is zero. Don't edit anything; append. The suggested payments are just *advice* until the users confirm they actually paid.

### Determinism again

Ties (two debtors with the same debt) should break in a fixed order (by member id) so the app shows the same suggestions on every refresh. The heap tuples above include the member id as the second element, which gives that tie-break for free.

### Reading the diagram

A new box, `settle-up`, joins from `balances` via `bal>simp`. **Settle-up reads only the net balances, never the individual expenses.** Say what the output would be for balances A +10, B −10.

### What an interviewer will push on

*"How do you minimise the number of payments?"* "Work from net balances. Keep creditors and debtors in two max-heaps, repeatedly pair the largest creditor with the largest debtor, and have the debtor pay the smaller of the two amounts. Someone reaches zero each time, so there are at most n − 1 payments, in O(n log n)."

*"Is that optimal?"* "Not always. The true minimum is NP-hard, because it relates to partitioning into zero-sum subsets. The greedy method is a standard practical choice."

> **New words**
> - **Creditor:** a member who is owed money.
> - **Debtor:** a member who owes money.
> - **Max-heap:** a structure that always gives the largest item first.
> - **Greedy algorithm:** repeatedly taking the best-looking option.
> - **NP-hard:** at least as hard as problems with no known fast exact solution.
> - **Net balance:** total paid minus total owed.

### Check yourself

**1. Balances A +50, B +30, C −40, D −25, E −15: how many payments does the greedy method produce?**
Four.

**2. Why work with net balances rather than the original expenses?**
Chains of debts cancel in the net, so fewer payments are needed.

## 7
### Recap: follow-ups

The design is in place: immutable expenses with stored shares, split strategies, an append-only ledger, a derived balance cache, and heap-based settling. Interviewers now push on harder situations. The caption: *"Multiple currencies need a rate captured at the time of the expense. Concurrent edits need a version number on the expense."* And the callout: *"Money systems need idempotency keys: a retried 'add expense' must not double-charge the group."*

### Multiple currencies

On a trip to Bali, Asha pays 1,500,000 IDR. The group's books are in INR. What's the INR amount, and what happens when the exchange rate changes next week?

Rule: **capture the rate at the time of the expense and store it.**

```python
@dataclass(frozen=True)
class Expense:
    ...
    currency: str            # "IDR"
    original_total: int      # in the currency's smallest unit
    rate_to_group: Fraction  # e.g. 0.0052 INR per IDR, as an exact fraction or a decimal string
    total: int               # converted, in the group's currency (INR paise), computed once
```

Convert once, store the converted `total` and shares, and keep the original amount and rate for display and audit. Exactly like shares: **an expense is a fact; it doesn't re-price itself**. If you instead stored only IDR and converted using *today's* rate, last week's balances would drift day by day, and people who've already settled would owe again. Rounding after conversion uses the same remainder rule as splits, so the shares still sum to the converted total.

Settling in a foreign currency is more complex: either settle in the group's base currency, or keep balances **per currency** and settle each one separately. Say both and ask which one the interviewer prefers.

### Concurrent edits

Two members open the same expense. One changes the amount; another changes the description. Whoever saves last would silently overwrite the other. The fix is **optimistic concurrency**: give each expense a **version number**.

```
Alice loads expense 7 (version 3).        Bob loads expense 7 (version 3).
Alice saves: UPDATE ... WHERE id=7 AND version=3 → ok, now version 4.
Bob saves:   UPDATE ... WHERE id=7 AND version=3 → 0 rows: conflict!
```

Bob's save is **rejected** with "this expense changed; reload". With our ledger design, an "edit" is a reversal plus a new entry that references the expense version it replaces; the new entry fails if that version is no longer the latest. Same result, safe.

### Idempotency: a retried request must not double-charge

The callout deserves care. On a flaky mobile network, the user taps "Save", the request reaches the server and **succeeds**, but the response is lost. The app retries, and the group now has **two** identical dinner expenses: everyone is charged twice.

The fix: the client generates a unique **idempotency key** (a UUID) per user action and sends it with the request. The server stores the key with the result:

```sql
CREATE TABLE idempotency (
  key        TEXT PRIMARY KEY,
  group_id   TEXT,
  result_seq BIGINT,
  created_at TIMESTAMPTZ
);
```

```python
def add_expense_once(db, key, expense):
    with db.transaction():
        existing = db.get("SELECT result_seq FROM idempotency WHERE key = %s", (key,))
        if existing:
            return existing.result_seq                  # a retry: return the original result
        seq = append_entry(db, expense_entry(expense))
        db.execute("INSERT INTO idempotency VALUES (%s, %s, %s, now())", (key, expense.group_id, seq))
        return seq
```

The `PRIMARY KEY` also guards a race between two simultaneous retries: only one insert wins, the other fails and re-reads. Expire old keys after, say, 24 hours.

### Other follow-ups, one line each

| Follow-up | Answer |
|---|---|
| **Recurring expenses** (rent) | A schedule that creates expenses with the stored split; each instance is still an immutable fact |
| **Receipts and attachments** | Store files in object storage; keep a reference on the expense |
| **Permissions** | Only members add; maybe only the creator edits; admins can delete (as reversal) |
| **Notifications** | Publish an event after commit (observer or outbox); never inside the transaction |
| **Large groups** | Net balances scale as n; pairwise balances as n²; settle on net |
| **Debt simplification across groups** | A person's cross-group net; be careful about privacy |
| **Offline mobile use** | Queue operations with idempotency keys; sync later; conflicts resolved with versions |
| **Import from other apps** | Generate entries with a fixed key per source row, so re-importing is safe |

### Testing strategy

- **Invariant tests:** after any random sequence of expenses, reversals and payments, every entry sums to zero and total balances sum to zero
- **Rebuild test:** `balances` equals the recomputed result from the ledger
- **Property tests:** split strategies always sum and never go negative
- **Settlement test:** applying the suggested payments leaves every balance at zero
- **Idempotency test:** submitting the same key twice creates exactly one entry
- **Concurrency test:** two threads add entries to the same group; the final balances equal the sequential result

### A tidy summary of the design

```
Group ──▶ Expense (immutable: payer, total, stored shares)
              └─ SplitStrategy (equal / exact / percent): validates, remainder rule
Ledger (append only, entries sum to zero; corrections are reversals)
   └─▶ balances (cache, same transaction, rebuildable)
        └─▶ settle-up (two heaps, ≤ n−1 payments)
Safety: integer paise, versions for edits, idempotency keys for retries
```

### The whole answer, in one minute

> "I scope groups, expenses with splits, balances and settle-up, and protect one invariant: balances in a group always sum to zero. An expense is an immutable fact with the payer, the total in integer paise, and each participant's share, computed once by a split strategy for equal, exact or percentage splits, with any leftover paisa handed out in a fixed order. Entries go into an append-only ledger, and a correction is a reversal plus a new entry, so history explains every balance. A per-member balance table is a cache of the ledger, updated in the same transaction and rebuildable. To settle up I work from net balances with a max-heap of creditors and one of debtors, pairing the largest of each, which gives at most n−1 payments. For follow-ups: capture the exchange rate at the time of the expense, version expenses for concurrent edits, and require idempotency keys so a retried add never double-charges the group."

### Reading the diagram

The full picture: `member`, `Expense`, `SplitStrategy`, the append-only `ledger`, `balances`, `settle-up` and the `group`. **Each follow-up touches one box:** currencies add fields to `Expense`, versions guard the `Expense` edit path, idempotency keys guard the entry into the ledger. Pick two follow-ups and name the box each changes.

### What an interviewer will push on

*"How do you handle multiple currencies?"* "I capture the exchange rate when the expense is created, convert once, and store the original amount, rate and converted shares, so later rate changes never alter old balances. Rounding uses the same remainder rule so shares still sum to the converted total."

*"Two people edit the same expense at once?"* "I give each expense a version, and a save only succeeds if the version it started from is still the latest. A stale save is rejected and the user reloads. It's optimistic concurrency."

*"A mobile app retries 'add expense' after a timeout. What happens?"* "The client sends an idempotency key. The server records the key with the result in the same transaction as the entry, so a retry returns the original result instead of creating a second expense."

> **New words**
> - **Exchange rate (captured):** the conversion rate fixed when the expense was recorded.
> - **Optimistic concurrency:** save only if the version you read is still current.
> - **Idempotency key:** a unique token that makes a repeated request safe.
> - **Outbox:** saving an event in the same transaction so it can be published reliably.
> - **Offline-first:** an app that works without a connection and syncs later.

### Check yourself

**1. Why store the converted total instead of recomputing with today's rate?**
Old balances would otherwise change as rates move, re-opening settled debts.

**2. How does an idempotency key stop a double charge?**
The server remembers the key with its result, so a retry returns that result instead of adding a second entry.

**3. What does a version number on an expense prevent?**
One person silently overwriting another's concurrent edit.
