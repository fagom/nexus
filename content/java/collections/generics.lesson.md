---
title: What does it say on the tiffin box?
level: intermediate
minutes: 11
summary: "The box doesn't care what's in it. The label says dal, rice or sweets, and whoever opens it isn't in for a surprise. Generics are these labels. With wildcards, which are simpler than their reputation."
outcomes:
  - Write generic classes and methods
  - Use bounds
  - Apply extends and super correctly
  - Know what's gone at runtime
key_points:
  - Generics move errors from runtime to compile time.
  - List<Integer> isn't a List<Number>.
  - Producer extends, consumer super.
  - At runtime the type parameter's gone.
  - Never use raw types.
references:
  - {kind: docs, title: "Generics", url: "https://dev.java/learn/generics/", source: dev.java, minutes: 30, why: "From the first generic class to wildcards and erasure."}
  - {kind: docs, title: "Collectors", url: "https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/stream/Collectors.html", source: Oracle, minutes: 8, why: "For practice: read the signatures. If you can explain groupingBy, you've understood generics."}
  - {kind: docs, title: "Comparator", url: "https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/Comparator.html", source: Oracle, minutes: 6, why: "A real interface full of ? super T, with a good reason."}
interview:
  - q: Why isn't List<Integer> a List<Number>?
    level: intermediate
    a: "Because otherwise one could put a Double in through the Number reference, and the list would contain something wrong. Reading would be harmless, writing isn't. If I only want to read, I take List<? extends Number>, then the compiler allows Integer lists and forbids adding. With arrays Java did allow it, and there it goes wrong only at runtime, with an ArrayStoreException."
  - q: What's type erasure?
    level: intermediate
    a: "Generics exist only for the compiler. In the bytecode T becomes Object or its bound, and casts are inserted. So at runtime I can't say new T() or instanceof List<String>, and two methods that differ only in the type parameter collide. The reason was compatibility with old code. When I need the type at runtime, for example for JSON, I pass a Class or a TypeReference."
---
A steel tiffin box. It doesn't care whether dal, rice or sweets are in it. Outside there's a **label**. Whoever writes "dal" on it and puts dal in, lets the other person open it without a surprise.

Before 2004 Java had boxes without labels:

```java
List box = new ArrayList();                 // a raw type, please don't
box.add("dal"); box.add(42);
String s = (String) box.get(1);             // ClassCastException, at lunch
```

With a label:

```java
List<String> tiffin = new ArrayList<>();
tiffin.add("dal");
tiffin.add(42);                             // does not compile
String t = tiffin.get(0);                   // no cast
```

The mistake's found in the kitchen, and not when eating.

## Your own labels

```java
record Page<T>(List<T> items, int total) {
    boolean hasMore(int offset) { return offset + items.size() < total; }
}
var p = new Page<>(List.of("a", "b"), 5);
p.hasMore(0)                                // true

<T> T firstOr(List<T> list, T fallback) { return list.isEmpty() ? fallback : list.get(0); }
firstOr(List.of(), "nothing")               // "nothing"
```

`T` is a placeholder: "some type, but everywhere the same one". The `<T>` in front of the method says: here I'm introducing it.

If you need to be able to do something with `T`, demand it:

```java
<T extends Comparable<T>> T largest(List<T> list) {
    T best = list.get(0);
    for (T x : list) if (x.compareTo(best) > 0) best = x;
    return best;
}
largest(List.of(3, 9, 4))                   // 9
```

"Any T, as long as it can be compared."

:::quiz
questions:
  - q: "`Object x = \"a\"` works. Why doesn't `List<Object> x = new ArrayList<String>()`?"
    options: ["A mistake in Java", "Performance", "Through x you could put in a 42, and the String list would be broken", "It does work"]
    answer: 3
    why: "A box labelled \"dal\" isn't a box \"any food\". Otherwise somebody puts rice in."
  - q: "What's wrong with `if (x instanceof List<String>)` when x is an Object?"
    options: ["Nothing", "It doesn't compile: at runtime a list no longer knows what was on the label", "It's always true", "It's slow"]
    answer: 2
    why: "`instanceof List<?>` works. What's in it, you have to look at element by element."
:::

## Read or write? extends or super

A method that adds up numbers should take `List<Integer>` **and** `List<Double>`:

```java
double sum(List<? extends Number> source) {
    double total = 0;
    for (Number n : source) total += n.doubleValue();
    return total;
}
sum(List.of(1, 2, 3)) + sum(List.of(0.5))   // 6.5
```

And a method that fills in numbers should take a `List<Integer>`, a `List<Number>` and a `List<Object>`:

```java
void fill(List<? super Integer> target) { for (int i = 0; i < 3; i++) target.add(i); }
var any = new ArrayList<Object>(List.of("start"));
fill(any);
any                                         // [start, 0, 1, 2]
```

:::diagram
title: PECS, producer extends, consumer super
nodes:
  a: dataset 0,0 List<Integer> | List<Double>
  m: worker 5.6,1.4 Your method
  b: dataset 11.2,0 List<Number> | List<Object>
links: ["a -> m: ? extends Number", "m -> b: ? super Integer"]
hot: [m]
caption: "Something gives you values: extends. You put values into it: super. Both: no wildcard at all."
:::

:::sort
prompt: "What do you write?"
buckets: ["? extends T", "? super T", T]
items:
  - {text: "Print a list of animals, dogs or cats", into: "? extends T", why: "Only reading."}
  - {text: "Copy results into a list that somebody passes in", into: "? super T", why: "Only writing."}
  - {text: "Sort a list (take out, put in)", into: T, why: "Both. For the comparator, though, `? super T`: a comparator for animals can compare dogs too."}
  - {text: "The return value of a method", into: T, why: "Never return wildcards. The caller would have to put up with them everywhere."}
:::

You mostly need this when writing helpers for others. In ordinary application code, `List<Order>` is almost always enough.

## Gone at runtime

:::slides
title: The label comes off
nodes:
  s: doc 0,1.4 List<String>
  c: worker 4.6,1.4 javac | checks
  b: note 9.2,1.4 List
frames:
  - title: "While compiling"
    text: "The compiler checks every label, very strictly."
    links: ["s ~> c"]
    hot: [c]
  - title: "In the bytecode"
    text: "The label's gone. There's only `List`, plus casts in the right places. That's called **erasure**, and was the price for old code to keep running."
    links: ["s -> c", "c ~> b"]
    hot: [b]
:::

The consequences: `new T()` and `new T[10]` aren't possible. If you need the type at runtime, let somebody give it to you: `<T> T read(String json, Class<T> type)`. That's why with JSON libraries it says `mapper.readValue(json, Order.class)`.

:::note
kind: warning
title: Take "unchecked" warnings seriously
text: "They mean: \"From here on I can't guarantee anything.\" The `ClassCastException` then comes at a completely different place, where nobody wrote a cast. Repair it, or if you're really sure, `@SuppressWarnings(\"unchecked\")` on the smallest possible spot, with a comment as to why."
:::

:::order
prompt: "Make a method generic"
items:
  - "Write it for one specific type first"
  - "A second case comes along"
  - "Replace the type by T"
  - "Does the compiler complain? Demand what's needed with extends"
  - "Only if callers trip over it: wildcards on the parameters"
why: "Generic from the start often becomes generic in the wrong place. With two real cases, you can see what really varies."
:::

:::video
youtube_id: K1iu1kXkVoA
title: "Generics In Java - Full Simple Tutorial"
channel: Coding with John
minutes: 18
why: "Classes, methods, bounds and wildcards, calmly and with one continuous example."
:::

:::think
prompt: |
  Read this signature aloud, in everyday words: `static <T, K> Map<K, List<T>> groupBy(Collection<? extends T> items, Function<? super T, ? extends K> key)`. What does it do? And why are there the question marks?
answer: |
  "For any two types T and K: give me a collection of T (or something narrower), and a rule that makes a K out of each T. You get back a map: for each K, the list of the Ts that belong to it."

  So: sort things into groups. A list of orders and `Order::city` gives `Map<String, List<Order>>`.

  ```java
  <T, K> Map<K, List<T>> groupBy(Collection<? extends T> items, java.util.function.Function<? super T, ? extends K> key) {
      var out = new HashMap<K, List<T>>();
      for (T x : items) out.computeIfAbsent(key.apply(x), k -> new ArrayList<>()).add(x);
      return out;
  }
  groupBy(List.of("tea", "rice", "dal"), String::length)      // {3=[tea, dal], 4=[rice]}
  ```

  The question marks:

  - `Collection<? extends T>`: we only **read**. A `List<Dog>` may be passed where T = Animal.
  - `Function<? super T, …>`: the rule **consumes** a T. A rule that works for any `Object` (such as `Object::toString`) will do as well.
  - `… ? extends K`: the rule **produces** a K.

  Without them it'd work too, only for fewer callers.

  The best way of learning it: don't start on the left with `<T, K>`, but at the return type. *What comes out?* Then the parameters. The angle brackets at the front come last.
:::
