---
title: The right pigeonhole
level: intermediate
minutes: 10
summary: "In the sorting office, a letter goes into a compartment according to the first digits of the PIN code, and only there do you look closely. HashMap does the same with hashCode and equals. Whoever breaks the rule between the two loses objects that are still there."
outcomes:
  - Explain the contract between equals and hashCode
  - Write both correctly, or have them written
  - Avoid changeable keys
  - Compare entities sensibly
key_points:
  - Equal objects must have the same hash code. Not the other way round.
  - Always both, from the same fields.
  - Whatever's in the map as a key must no longer change.
  - Use a record if possible. Then it's right.
references:
  - {kind: docs, title: "Object: equals and hashCode", url: "https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/lang/Object.html", source: Oracle, minutes: 8, why: "The contract word for word. Short enough to read once."}
  - {kind: docs, title: "Records", url: "https://dev.java/learn/records/", source: dev.java, minutes: 15, why: "The simplest way of getting both right."}
  - {kind: docs, title: "HashMap", url: "https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/HashMap.html", source: Oracle, minutes: 8, why: "What the map does with your hash code."}
interview:
  - q: What's the contract between equals and hashCode?
    level: beginner
    a: "If two objects are equal by equals, they must return the same hashCode. The other way round isn't required, different objects may have the same one, that's a collision. If I override only equals, two equal keys land in different buckets of a HashMap, and it doesn't find the entry. On top of that equals must be reflexive, symmetric and transitive, and return false for null."
  - q: What happens if you change an object that's a key in a HashMap?
    level: intermediate
    a: "It stays in the old bucket, but its hash code now points to a different one. get and remove don't find it any more, even with the same object, but it still shows up when iterating, and it can't be cleared away by the garbage collector. So keys have to be immutable, strings, records, enums, numbers."
---
A sorting office, a lakh of letters. Nobody looks through them all to find the ones for Pune. A clerk looks at the first three digits of the PIN code (411…) and throws the letter into **one of a thousand compartments**. Whoever's looking for a letter goes straight to the right compartment, and only there compares the full address.

Two steps:

1. **`hashCode()`** says: which compartment?
2. **`equals()`** says: is it exactly this one?

:::slides
title: map.get(key)
frames:
  - title: "Put in"
    text: "`hashCode` of the key gives compartment 2. In it goes."
    viz:
      - {type: array, title: compartments, values: ["", "", "Asha → 41", ""], tones: {2: found}}
  - title: "Look for it with an equal key"
    text: "Same content → same hash code → compartment 2 → `equals` says yes. Found."
    viz:
      - {type: array, title: compartments, values: ["", "", "Asha → 41", ""], tones: {2: found}, pointers: {get: 2}}
  - title: "Without a hashCode of your own"
    text: "The second object has a different hash code, by default it depends on the object and not the content. Compartment 0 is empty. \"Not there\", although it's in number 2."
    viz:
      - {type: array, title: compartments, values: ["", "", "Asha → 41", ""], tones: {0: bad, 2: dim}, pointers: {get: 0}}
:::

```java
class Seat {
    final String row; final int number;
    Seat(String row, int number) { this.row = row; this.number = number; }
    @Override public boolean equals(Object o) {
        return o instanceof Seat s && s.number == number && s.row.equals(row);
    }
    // hashCode is missing!
}
new Seat("A", 1).equals(new Seat("A", 1))           // true
var booked = new HashMap<Seat, String>();
booked.put(new Seat("A", 1), "Asha");
booked.get(new Seat("A", 1))                        // null
```

(With an incredible amount of luck both land in the same compartment. Then the test's green, and operation is red.)

The rule: **equal objects must have the same hash code.** From exactly the same fields:

```text
@Override public int hashCode() { return Objects.hash(row, number); }
```

Or, much better, don't write it yourself at all:

```java
record SeatR(String row, int number) {}
var booked2 = new HashMap<SeatR, String>();
booked2.put(new SeatR("A", 1), "Asha");
booked2.get(new SeatR("A", 1))                      // "Asha"
```

:::quiz
questions:
  - q: "`hashCode() { return 1; }` for all objects. Is that allowed?"
    options: ["Yes, the contract's fulfilled. But everything lands in one compartment, and the map becomes slow", "No, compile error", "Yes, and it's fast", "Only for records"]
    answer: 1
    why: "Correct, but it's like throwing all letters into one box. Java saves what can be saved (a tree per compartment), it's still bad."
  - q: "Two different objects have the same hash code. What does the map do?"
    options: ["Overwrites the first", "Throws an exception", "Both lie in the same compartment, and equals keeps them apart", "Rejects the second"]
    answer: 3
    why: "That's a collision, and perfectly normal. Hence there's `equals` in addition."
:::

## When the key changes

```java
class Tag {
    String name;
    Tag(String name) { this.name = name; }
    @Override public boolean equals(Object o) { return o instanceof Tag t && t.name.equals(name); }
    @Override public int hashCode() { return name.hashCode(); }
}
var t = new Tag("sale");
var tags = new HashSet<Tag>(List.of(t));
t.name = "winter";
tags.contains(t)                                    // false
tags.size()                                         // 1
```

The object's in it, you're holding it in your hand, and the set says: not there. It lies in the compartment for "sale", and is looked for under "winter".

As though somebody had changed the address on the letter **after** sorting.

:::note
kind: warning
title: Keys must be immutable
text: "Strings, numbers, enums, records with immutable fields. Never a list to which something's still being added, never an object with setters."
:::

## Immutable means: no worries

:::compare
title: What you get for it
tabs:
  - label: As a key
    text: |
      Always lies in the right compartment.
  - label: Sharing
    text: |
      Pass it on without a copy. Nobody can change it.
  - label: Threads
    text: |
      Any number of threads may read at the same time. No locks. You'll come to appreciate this in the module on concurrency.
:::

An immutable class: all fields `final` and `private`, no setters, copy lists on the way in, instead of changing return a new one. So, a record.

## What about things with an identity?

:::sort
prompt: What does "equal" mean here?
buckets: [Same values, Same identity]
items:
  - {text: "Two amounts: ₹50 and ₹50", into: Same values, why: "It doesn't matter which fifty-rupee note."}
  - {text: "Two customers, both called \"Ravi Kumar\"", into: Same identity, why: "Two people. What counts is the customer number."}
  - {text: "A customer before and after moving house", into: Same identity, why: "The same person, although the values differ."}
  - {text: "Two coordinates", into: Same values, why: "The same point."}
:::

For things with an identity (customer, order), compare only by the ID, if at all. With database entities there's a trap: before saving, the ID's still empty. Whoever puts such an entity in a `HashSet` and then saves has the Tag problem again.

:::order
prompt: "`contains` says no, but the object's in there. What do you check?"
items:
  - "Is there an `equals` at all? With `@Override`?"
  - "Is there a `hashCode` from the same fields?"
  - "Was a field changed after it was put in?"
  - "Do the types match? (`Long` 1 isn't equal to `Integer` 1)"
  - "Is one of the fields an array?"
why: "The last one also hits records: arrays are compared by identity, so two records with equal arrays aren't equal."
:::

:::video
youtube_id: 4X5Kgi2VltI
title: "Equals and Hashcode Contract in Java [Important Java Interview Question]"
channel: Code Decode
minutes: 13
why: "Plays through what happens if one of the two is missing."
:::

:::think
prompt: |
  In your online shop, a `Product` is in the basket twice instead of once with quantity 2. The class has `equals` over `id`, `name` and `price`. On Monday it worked. What happened on Tuesday, and what's the right way?
answer: |
  On Tuesday the price was changed. The customer put the product in the basket on Monday (₹100) and again on Tuesday (₹110). By `equals` these are two different products: same ID, other price.

  The question "are these the same?" was answered wrongly. The product is a thing **with an identity**. Name and price are its current properties.

  ```java
  record ProductId(String value) {}
  record Line(ProductId product, int quantity) {}

  var basket = new LinkedHashMap<ProductId, Integer>();
  basket.merge(new ProductId("p7"), 1, Integer::sum);
  basket.merge(new ProductId("p7"), 1, Integer::sum);
  basket                           // {ProductId[value=p7]=2}
  ```

  The key of the basket is the **ID**, not the entire product. The price is looked up when displaying, and fixed when ordering.

  That's the better way in general: use as a key the smallest thing that makes it unique. Then a new field in `Product` changes nothing about the basket. Whoever puts entire objects in as keys has every one of their fields as a possible source of errors.
:::
