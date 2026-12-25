---
title: Only via the counter
level: beginner
minutes: 10
summary: "You can't write a new balance into your passbook yourself. You go to the counter, and the clerk checks. An object is this counter: it protects its data and only allows what makes sense."
outcomes:
  - Write a class that can never be in an invalid state
  - Say what private is good for
  - Tell static from ordinary
  - Recognise a class without behaviour
key_points:
  - Data and the rules that apply to it belong together.
  - The constructor checks. Either a valid object, or none.
  - private by default. Whatever's public is a promise.
  - Tell the object what to do instead of taking its data out.
  - Changeable static is a global variable.
references:
  - {kind: docs, title: "Classes and Objects", url: "https://dev.java/learn/classes-objects/", source: dev.java, minutes: 25, why: "Fields, constructors, access, step by step."}
  - {kind: article, title: "TellDontAsk", url: "https://martinfowler.com/bliki/TellDontAsk.html", source: Martin Fowler, minutes: 4, why: "Short, on where a piece of logic belongs. And when the rule doesn't apply."}
  - {kind: docs, title: "Records", url: "https://dev.java/learn/records/", source: dev.java, minutes: 12, why: "For classes that really are only data. Comes next module."}
interview:
  - q: What's encapsulation good for?
    level: beginner
    a: "That a rule is in one place. If the balance is private and only withdraw changes it, then the check against going into the red can't be forgotten anywhere. And I can change the inside, for example paise instead of rupees, without touching the callers. Getters and setters for every field aren't that, the rule would be with the callers again."
  - q: What's the problem with static mutable state?
    level: intermediate
    a: "It exists once per JVM, so all threads and all tests share it. Tests influence one another depending on the order, and without synchronisation there are races. In addition the dependency's invisible, it isn't in the constructor. I use static for constants and pure functions, and otherwise pass objects in."
---
You want to pay ₹5,000 into your savings account. You don't simply write a new number in the passbook. You go to the **counter**. The clerk checks: is the amount positive? When withdrawing: is there enough in it? Then they enter it.

You can't get behind the counter. It isn't unfriendly, it's the reason why the balance is always right.

```java
class Account {
    private final String owner;
    private long balance;                       // in paise

    Account(String owner, long opening) {
        if (owner == null || owner.isBlank()) throw new IllegalArgumentException("owner is missing");
        if (opening < 0) throw new IllegalArgumentException("opening balance: " + opening);
        this.owner = owner;
        this.balance = opening;
    }

    void withdraw(long amount) {
        if (amount <= 0) throw new IllegalArgumentException("amount: " + amount);
        if (amount > balance) throw new IllegalStateException("only " + balance + " available");
        balance -= amount;
    }

    long balance() { return balance; }
}
var a = new Account("Asha", 10_000);
a.withdraw(4_000);
a.balance()                                     // 6000
a.withdraw(9_000)                               // IllegalStateException: only 6000 available
```

The **class** is the building plan, `a` an **object** built from it. There can be a thousand of them, each with its own balance.

:::diagram
title: One way in
nodes:
  u: user 0,1.4 Your code
  w: guardrail 4.8,0 withdraw() | checks
  g: guardrail 4.8,2.8 balance() | only reads
  b: lock 9.8,1.4 balance | private
links: ["u -> w", "u -> g", "w -> b", "g -> b"]
hot: [b]
caption: "Whoever wants to know how the balance could become negative needs to look at 20 lines. Not the whole program."
:::

## Valid from birth

The constructor has one job: an object that exists is **right**. If something doesn't fit, it throws, and there's no object.

The alternative is seen often:

```java
class Loose { String owner; long balance; }
var l = new Loose();               // owner == null, and nobody complains
```

Now *every* method that gets a `Loose` has to ask itself: is there an owner? With `Account` nobody needs to ask.

`final` on `owner` additionally says: it's set once, never again. Make fields `final` whenever that's possible.

:::quiz
questions:
  - q: "A class has 8 private fields, and for each a getter and a setter. Is it encapsulated?"
    options: ["Yes, everything's private", "Hardly. Anyone can put anything in, the rules are again with the callers", "Yes, setters check", "Only with 10 fields"]
    answer: 2
    why: "`setBalance(-500)` is as open as a public field, only with more text. Write methods that say what **happens**: withdraw, deposit, close."
  - q: "You change `long balance` (paise) internally to `BigDecimal`. How many other classes do you have to change?"
    options: ["All that use Account", "Only the tests", "The database", "None, as long as `balance()` keeps returning a long"]
    answer: 4
    why: "What isn't visible can be changed. That's why everything's private until there's a reason."
:::

## Tell, don't ask

:::compare
title: Where does the rule live?
tabs:
  - label: Asked
    text: |
      ```java
      void pay(Account a, long amount) {
          if (a.balance() >= amount) {
              a.withdraw(amount);
          }
      }
      ```
      Rule outside. In the next place somebody forgets it, or writes `>` instead of `>=`.
  - label: Told
    text: |
      ```java
      boolean tryPay(Account a, long amount) {
          try { a.withdraw(amount); return true; }
          catch (IllegalStateException e) { return false; }
      }
      ```
      "Withdraw 4,000." The account knows itself whether that's possible. The rule exists once.
:::

## static: belongs to the class

```java
class Money {
    static final int PAISE_PER_RUPEE = 100;                       // constant: fine
    static long toPaise(long rupees) { return rupees * PAISE_PER_RUPEE; }   // pure function: fine
    static int transfers = 0;                                     // changeable: trouble
}
Money.toPaise(50)                  // 5000
```

`transfers` exists **once** in the whole program. All threads write to it at once, all tests share it. Test A passes by itself, and fails if test B ran before it.

:::sort
prompt: static?
buckets: [static fits, Belongs to the object]
items:
  - {text: "The number π", into: static fits, why: "A constant."}
  - {text: "The balance", into: Belongs to the object, why: "Each account has its own."}
  - {text: "`Math.max(a, b)`", into: static fits, why: "Needs no state."}
  - {text: "The current user", into: Belongs to the object, why: "On a server there are a thousand at the same time. As static, user A sees user B's data!"}
:::

:::note
kind: tip
title: What does the class do?
text: "If you need \"and\" for the answer (\"loads orders **and** calculates tax **and** sends emails\"), there are several classes in it. Names such as `OrderManager` or `Utils` are often a hint of that."
:::

:::order
prompt: "Design a class"
items:
  - "What may never be the case? (balance below zero, no owner)"
  - "What should one be able to do with it?"
  - "From this, the methods, named after what happens"
  - "Which fields do they need? All private, final if possible"
  - "Check in the constructor"
  - "Add a getter only if somebody needs it"
why: "Most people start with the fields and generate getters and setters for them. Then you get a data container and the rules spread out."
:::

:::video
youtube_id: YbqneqDIZh8
title: "#40 Encapsulation in Java"
channel: Telusko
minutes: 12
why: "Live from a class with open fields to one that protects them."
:::

:::think
prompt: |
  An `Order` has the fields `status`, `paidAt`, `trackingNumber`, each with a setter. In the database you find orders with status SHIPPED, without a tracking number and without a payment date. How could it come to this, and how do you prevent it?
answer: |
  Somewhere somebody called `setStatus(SHIPPED)` and forgot the other two. The class allowed it. With three independent setters, **every combination** is possible, also the nonsensical ones.

  Instead of setters, methods for what really happens:

  ```java
  class Order {
      enum Status { NEW, PAID, SHIPPED }
      private Status status = Status.NEW;
      private java.time.Instant paidAt;
      private String tracking;

      void pay(java.time.Instant when) {
          if (status != Status.NEW) throw new IllegalStateException("cannot pay when " + status);
          status = Status.PAID; paidAt = when;
      }
      void ship(String trackingNumber) {
          if (status != Status.PAID) throw new IllegalStateException("cannot ship when " + status);
          if (trackingNumber == null || trackingNumber.isBlank()) throw new IllegalArgumentException("tracking number");
          status = Status.SHIPPED; tracking = trackingNumber;
      }
      Status status() { return status; }
  }
  new Order().ship("T1")           // IllegalStateException: cannot ship when NEW
  ```

  Now there's no path that leads to "shipped without a payment". Not because everyone's careful but because it can't be written.

  And as a second net the same rule in the database (`CHECK`), since there are also imports, scripts, and that one colleague with SQL access.
:::
