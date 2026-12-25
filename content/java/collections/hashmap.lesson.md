---
title: The cloakroom at the wedding
level: intermediate
minutes: 11
summary: "300 guests, 16 racks. The attendant doesn't search, they calculate from your name which rack it is. How HashMap works inside, what happens when it's full, and which methods save you half your code."
outcomes:
  - Describe the way from key to entry
  - Explain what collisions and growing cost
  - Use merge, computeIfAbsent and getOrDefault
  - Choose between HashMap, LinkedHashMap and TreeMap
key_points:
  - hashCode chooses the bucket, equals finds the entry.
  - On average constant, no matter how large.
  - At 75% full the number of buckets doubles.
  - The order is not guaranteed.
  - Not for several threads at once. For that there's ConcurrentHashMap.
references:
  - {kind: docs, title: "Using Maps to Store Key Value Pairs", url: "https://dev.java/learn/api/collections-framework/maps/", source: dev.java, minutes: 15, why: "Including merge and compute."}
  - {kind: docs, title: "HashMap", url: "https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/HashMap.html", source: Oracle, minutes: 8, why: "Load factor, order, and the warning about threads."}
  - {kind: docs, title: "JVM Anatomy Quarks", url: "https://shipilev.net/jvm/anatomy-quarks/", source: Aleksey Shipilëv, minutes: 20, why: "If you want to know what objects really weigh in memory."}
interview:
  - q: How does HashMap work inside?
    level: intermediate
    a: "An array of buckets, the length is a power of two. The key's hashCode is mixed once, the upper half with the lower, and the lowest bits give the bucket. In it lies a short list, which is searched with equals. If one gets longer than eight and the table has at least 64 buckets, it becomes a red-black tree, so at worst it's logarithmic. If the map's more than 75 percent full, the table's doubled and the entries redistributed."
  - q: What happens if several threads write to a HashMap?
    level: intermediate
    a: "Updates get lost, the size is wrong, and during resizing entries can disappear for readers. There's no reliable exception. In old versions it could even end up in an endless loop. I take ConcurrentHashMap, and its atomic operations such as merge and computeIfAbsent, since get and put one after the other isn't safe even there."
---
A wedding, 300 guests, a cloakroom with 16 racks. You hand in your coat. The attendant doesn't write a list to search through later. They have a **rule**: turn the name into a number, divide by 16, the remainder is the rack. "Asha" → rack 7.

When you come back, they apply the same rule: 7. At rack 7 there are perhaps three coats. They look at the labels, and yours is there. Whether there are 30 guests or 3,000 (with more racks) makes no difference.

:::slides
title: put and get
frames:
  - title: "put(\"Asha\", 41)"
    text: "`hashCode` → mix → remainder → bucket 2. Empty, so put it in."
    viz:
      - {type: array, title: buckets, values: ["", "", "Asha", "", "", "", "", ""], tones: {2: found}}
  - title: "put(\"Ravi\", 17)"
    text: "Also bucket 2: a **collision**. No drama, both hang there one after the other."
    viz:
      - {type: array, title: buckets, values: ["", "", "Asha → Ravi", "", "", "", "", ""], tones: {2: amber}}
  - title: "get(\"Ravi\")"
    text: "Straight to bucket 2. `equals` with Asha? No. With Ravi? Yes. Two comparisons instead of 3,000."
    viz:
      - {type: array, title: buckets, values: ["", "", "Asha → Ravi", "", "", "", "", ""], tones: {2: found}, pointers: {get: 2}}
:::

If very many end up in the same bucket (more than 8), Java turns the chain into a small tree. Then even the worst case is still bearable.

## When it gets full

From 75% on (12 entries in 16 buckets), the map doubles its buckets and redistributes. That costs a moment, but seldom: on average `put` stays constant.

If you know that 100,000 are coming: `HashMap.newHashMap(100_000)` (since Java 19). With `new HashMap<>(100_000)`, the number means the buckets and not the entries, and it still grows once.

The hash code therefore decides about speed. If it's spread well, there are hardly more than one or two entries in a bucket. If it always returns the same number, everything hangs in one bucket, and your map is a slow list. With strings, numbers, enums and records you get a good one for free.

## Half as much code

The old, long way to count:

```java
var count = new HashMap<String, Integer>();
for (String w : "to be or not to be".split(" ")) {
    if (count.containsKey(w)) count.put(w, count.get(w) + 1);
    else count.put(w, 1);
}
```

Three look-ups per word. Better:

```java
var count2 = new HashMap<String, Integer>();
for (String w : "to be or not to be".split(" ")) count2.merge(w, 1, Integer::sum);
count2.get("be")                                          // 2

var byCity = new HashMap<String, List<String>>();
byCity.computeIfAbsent("Pune", k -> new ArrayList<>()).add("Asha");
byCity.computeIfAbsent("Pune", k -> new ArrayList<>()).add("Ravi");
byCity                                                    // {Pune=[Asha, Ravi]}
byCity.getOrDefault("Goa", List.of())                     // []
```

:::cards
title: Four methods for everyday life
items:
  - {front: "`merge(k, 1, Integer::sum)`", back: "Counting, adding up. Not there → 1, otherwise old + 1."}
  - {front: "`computeIfAbsent(k, f)`", back: "Grouping, caching. Creates only if it's missing, and returns it."}
  - {front: "`getOrDefault(k, d)`", back: "Reading without null. Doesn't put anything in."}
  - {front: "`putIfAbsent(k, v)`", back: "The first one wins. Returns the old value, or null."}
:::

:::quiz
questions:
  - q: "`map.get(\"x\")` returns null. What do you know?"
    options: ["x isn't there", "Either x isn't there, or it's there with the value null. containsKey tells", "The map is empty", "An error"]
    answer: 2
    why: "Better never put in null. With `Map.of` and `ConcurrentHashMap` it's forbidden, fortunately."
  - q: "Your test checks `map.toString()`. After an update it suddenly fails. Why?"
    options: ["The map is broken", "The numbers are wrong", "toString is forbidden", "The order of a HashMap is chance, and may change at any time"]
    answer: 4
    why: "Compare maps with `equals`. If you need an order, take one that promises it."
:::

## Which map?

:::sort
prompt: Choose
buckets: [HashMap, LinkedHashMap, TreeMap, ConcurrentHashMap]
items:
  - {text: "Find a customer by ID", into: HashMap, why: "The normal case."}
  - {text: "JSON fields in the order in which they came", into: LinkedHashMap, why: "Remembers the order of insertion."}
  - {text: "The next departure after 14:20", into: TreeMap, why: "Sorted: `ceilingKey(…)`."}
  - {text: "Counters that 200 threads write to", into: ConcurrentHashMap, why: "With `merge`, atomic."}
  - {text: "Forget the least recently used ones", into: LinkedHashMap, why: "With access order and `removeEldestEntry`: a small LRU cache in five lines."}
:::

:::note
kind: warning
title: A map without a limit is a memory leak
text: "`static Map<String, User> cache = new HashMap<>()`, and nobody ever deletes anything. Grows until the memory's full, typically on the third day. A cache needs an upper limit and an expiry. For that there's the library Caffeine."
:::

:::order
prompt: "What happens with `map.get(key)`, exactly?"
items:
  - "`key.hashCode()`"
  - "Mix the upper bits into the lower ones"
  - "The lowest bits give the bucket"
  - "In the bucket: compare the hash first"
  - "If the hash is equal: `equals`"
  - "Return the value, or null"
why: "The mixing is there because only the lowest bits count. Without it, keys that differ only at the top would all land in the same bucket."
:::

:::video
youtube_id: 1CJbB6SzjVw
title: "How HashMap Internally Works in Java With Animation"
channel: Java Techie
minutes: 10
why: "Puts in entries one after the other, with buckets, collisions and growing in the picture."
:::

:::think
prompt: |
  Two lists: 50,000 orders (each with a customer ID) and 20,000 customers. For each order you want the customer's name. A nested loop takes about half a minute. Write it so that it takes a few milliseconds, and say how many steps each needs.
answer: |
  Nested: 50,000 × on average 10,000 = 500 million comparisons.

  Build a map once, then look up:

  ```java
  record Customer(long id, String name) {}
  record Order(String no, long customerId) {}

  List<String> names(List<Order> orders, List<Customer> customers) {
      Map<Long, String> byId = HashMap.newHashMap(customers.size());
      for (Customer c : customers) byId.put(c.id(), c.name());
      return orders.stream().map(o -> byId.getOrDefault(o.customerId(), "unknown")).toList();
  }
  names(List.of(new Order("a", 2), new Order("b", 9)), List.of(new Customer(2, "Ravi")))   // [Ravi, unknown]
  ```

  20,000 + 50,000 = 70,000 steps. That's **7,000 times fewer**.

  It's the most common speed-up of all: *turn a search into a look-up*. A database does precisely the same thing and calls it a hash join.

  Two questions along the way:

  - What if there's no customer? `getOrDefault`, or better, deliberately report it. An order without a customer is a data problem that somebody should know about.
  - Why's it in the program at all? If both are in the same database, `JOIN` is shorter and saves transporting them.
:::
