---
title: The receipt
level: beginner
minutes: 9
summary: "A receipt has an item, an amount and a date. Nothing more. Two with the same content mean the same. For such things Java has records: one line instead of fifty. And enums for everything of which there are only a few."
outcomes:
  - Create records and check their values
  - Avoid the trap with lists in records
  - Give enums behaviour and data
  - Decide between a record and a class
key_points:
  - A record is its data. Constructor, equals, hashCode and toString come free.
  - Check in the compact constructor.
  - Copy lists on the way in with List.copyOf.
  - Enums are real classes. They may have fields and methods.
  - Never store the ordinal.
references:
  - {kind: docs, title: "Using Record to Model Immutable Data", url: "https://dev.java/learn/records/", source: dev.java, minutes: 15, why: "From the first record to the compact constructor."}
  - {kind: docs, title: "JEP 395: Records", url: "https://openjdk.org/jeps/395", source: OpenJDK, minutes: 15, why: "Why records are the way they are, and what they deliberately can't do."}
  - {kind: article, title: "Data-Oriented Programming in Java", url: "https://www.infoq.com/articles/data-oriented-programming-java/", source: "Brian Goetz, InfoQ", minutes: 20, why: "What records, sealed types and pattern matching are good for together. From the language's architect."}
interview:
  - q: When do you use a record, when a class?
    level: beginner
    a: "Record if the thing consists only of its values and two with the same values are the same, such as an amount, coordinates, a request body. A class if there's an identity that lasts although the values change, such as an account, or if the inside is to be hidden. Records can't extend a class and their fields are final, so as JPA entities they don't fit."
  - q: Is a record immutable?
    level: intermediate
    a: "Only on the surface. The fields are final, but if one of them is a list, its contents can be changed. So in the compact constructor I make a List.copyOf. That also rejects null elements. For arrays I'd have to clone in the accessor as well, therefore I prefer not to put arrays in records."
---
A receipt: *samosa, ₹20, 5 January*. It doesn't do anything. It only holds facts together. And two receipts with the same facts say the same.

In old Java you needed some fifty lines for that: fields, constructor, getters, `equals`, `hashCode`, `toString`. Today:

```java
record Receipt(String item, long amount) {}

var r = new Receipt("samosa", 20);
r.item()                           // "samosa"
r                                  // Receipt[item=samosa, amount=20]
r.equals(new Receipt("samosa", 20))    // true
```

:::cards
title: What you get for one line
items:
  - {front: "Constructor", back: "With all fields, in this order."}
  - {front: "Accessors", back: "`r.item()`, without \"get\". There are no setters."}
  - {front: "`equals` and `hashCode`", back: "Compare all the fields. So it works as a key in a map."}
  - {front: "`toString`", back: "Readable. Your logs will thank you. (Watch out with passwords as a field!)"}
:::

## Checking: the compact constructor

```java
record Money(long amount, String currency) {
    Money {
        if (amount < 0) throw new IllegalArgumentException("amount: " + amount);
        currency = currency.toUpperCase(Locale.ROOT);
    }
    Money plus(Money other) {
        if (!currency.equals(other.currency)) throw new IllegalArgumentException("mixed currencies");
        return new Money(amount + other.amount, currency);
    }
}
new Money(20, "inr").plus(new Money(30, "INR"))      // Money[amount=50, currency=INR]
```

No parameter list, no assignment. It runs **before** the fields are set, so you can check and tidy up. And `plus` doesn't change anything but returns a new one, like with strings.

:::slides
title: The hole in the record
frames:
  - title: "record Order(List<String> items)"
    text: "`final` protects the slip, not the list. The caller still has a slip of their own."
    viz:
      - {type: map, title: slips, entries: [["order.items", "→ #1"], ["list (caller)", "→ #1"]], tones: {"list (caller)": bad}}
      - {type: map, title: memory, entries: [["#1", "[tea]"]]}
  - title: "list.add(\"motorbike\")"
    text: "Your \"immutable\" record has changed."
    viz:
      - {type: map, title: slips, entries: [["order.items", "→ #1"], ["list (caller)", "→ #1"]], tones: {"list (caller)": bad}}
      - {type: map, title: memory, entries: [["#1", "[tea, motorbike]"]], tones: {"#1": bad}}
  - title: "items = List.copyOf(items)"
    text: "A copy of its own, that nobody can change. One line in the compact constructor."
    viz:
      - {type: map, title: slips, entries: [["order.items", "→ #2"], ["list (caller)", "→ #1"]], tones: {"order.items": found}}
      - {type: map, title: memory, entries: [["#1", "[tea, motorbike]"], ["#2", "[tea]"]], tones: {"#2": found}}
:::

```java
record Order(String id, List<String> items) {
    Order { items = List.copyOf(items); }
}
```

:::quiz
questions:
  - q: "How do you change the amount of a record?"
    options: ["r.setAmount(30)", "r.amount = 30", "Not at all. You create a new one: new Receipt(r.item(), 30)", "With reflection"]
    answer: 3
    why: "Often a small method helps: `Receipt withAmount(long a) { return new Receipt(item, a); }`."
  - q: "`record User(String name, String password)` ends up in a log line. What's in the log?"
    options: ["Both, in plain text. toString contains all the fields", "Only the name", "Nothing", "The hash"]
    answer: 1
    why: "Override `toString`, or don't put secrets into records that travel through the program."
:::

## Enums: a few, and no more

There are four suits in a deck of cards. Not five, and none called "haerts".

```java
enum Shipping {
    NORMAL(50, 5), EXPRESS(120, 1), PICKUP(0, 0);

    final long price;
    final int days;
    Shipping(long price, int days) { this.price = price; this.days = days; }

    boolean fasterThan(Shipping other) { return days < other.days; }
}
Shipping.EXPRESS.price                               // 120
Shipping.EXPRESS.fasterThan(Shipping.NORMAL)         // true
Shipping.valueOf("PICKUP")                           // PICKUP
```

With `String shipping`, "express", "Express" and "xpress" would all be allowed. With the enum the typing error is a compile error. And the price is where it belongs, and not in a `switch` somewhere.

For maps with enum keys: `EnumMap`, for sets `EnumSet`. Faster and in a fixed order.

:::note
kind: warning
title: Never store ordinal()
text: "`NORMAL` has number 0, `EXPRESS` 1. If somebody inserts a new one at the front, all numbers shift, and the old orders in the database suddenly mean something else. Store the **name**. (With JPA: `@Enumerated(EnumType.STRING)`, the default is the number!)"
:::

## Record, enum or class?

:::sort
prompt: Record, enum or class?
buckets: [record, enum, class]
items:
  - {text: "Latitude and longitude", into: record, why: "Only values, and two equal ones are the same place."}
  - {text: "Days of the week", into: enum, why: "Seven, fixed."}
  - {text: "A bank account with deposits", into: class, why: "Remains the same account, even if the balance changes."}
  - {text: "The JSON of a request", into: record, why: "Comes in, gets checked, gets read."}
  - {text: "Categories that the shop owner creates themselves", into: class, why: "Not known when writing the program, so data in a table. Not an enum."}
:::

:::order
prompt: "Turn an old data class into a record"
items:
  - "Are there setters that are really used?"
  - "If so: replace them by creating a new one"
  - "`record` with the same fields"
  - "Checks into the compact constructor"
  - "Lists with `List.copyOf`"
  - "`getName()` becomes `name()` in the callers"
why: "Step 1 decides. If something's constantly being changed on it, it isn't a record but an object with a life."
:::

:::video
youtube_id: gJ9DYC-jswo
title: "Records In Java - Full Tutorial - The Best New Java Feature You're Not Using"
channel: Coding with John
minutes: 14
why: "Sets the old form of fifty lines next to the new one, and shows the compact constructor."
:::

:::think
prompt: |
  In the code there's `void transfer(String from, String to, long amount, String currency)`. Last week somebody mixed up `from` and `to`, and nobody noticed until the evening. How can records help here, and what do they cost?
answer: |
  The compiler sees two `String`s. Which is which, it can't know. Give each a type of its own:

  ```java
  record AccountId(String value) {
      AccountId { if (!value.matches("[A-Z]{2}\\d+")) throw new IllegalArgumentException("account id: " + value); }
  }
  record Transfer(AccountId from, AccountId to, Money amount) {
      Transfer { if (from.equals(to)) throw new IllegalArgumentException("same account"); }
  }
  new Transfer(new AccountId("IN1"), new AccountId("IN2"), new Money(500, "INR"))
  ```

  - An order number can no longer get in where an account number's expected. The compiler rejects it.
  - The format's checked **once**, on creation. Whoever has an `AccountId` has a valid one.
  - Amount and currency can't be separated any more.

  But honestly: `from` and `to` are still both `AccountId` and can still be swapped! Against that only names at the call help, for example a small builder (`Transfer.of(money).from(a).to(b)`), or a test that checks the direction.

  The cost: one more line per type, and unpacking at the edges (`id.value()`). Don't do it for everything. For IDs, money and units of measurement, so everywhere where a mix-up is expensive, it pays for itself on the first day.
:::
