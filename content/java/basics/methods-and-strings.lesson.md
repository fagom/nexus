---
title: The slip with the address
level: beginner
minutes: 10
summary: "You give a friend a slip with the address of a shared document. They can change the document, but not your slip. That's exactly how Java passes arguments. And strings are documents that nobody can change at all."
outcomes:
  - Predict what a method can change
  - Work with immutable strings
  - Put long texts together efficiently
  - Avoid problems with encoding and upper and lower case
key_points:
  - Java always passes a copy. With objects, a copy of the reference.
  - Changing the object is visible outside. Reassigning the parameter isn't.
  - A string never changes. Every method returns a new one.
  - StringBuilder for loops, text blocks for several lines.
references:
  - {kind: docs, title: "Strings", url: "https://dev.java/learn/numbers-strings/strings/", source: dev.java, minutes: 15, why: "The most important methods with examples."}
  - {kind: docs, title: "JEP 400: UTF-8 by Default", url: "https://openjdk.org/jeps/400", source: OpenJDK, minutes: 8, why: "Why texts with ₹ and हिंदी used to break on Windows, and why they no longer do."}
  - {kind: docs, title: "Java Language Basics", url: "https://dev.java/learn/language-basics/", source: dev.java, minutes: 25, why: "For looking up types and expressions."}
interview:
  - q: Is Java pass by value or pass by reference?
    level: beginner
    a: "Always by value. With primitives the value's copied, with objects the reference. So a method can change the object that both point to, for example add something to a list. But if it assigns a new object to its parameter, the caller notices nothing. That's exactly the test, a swap(a, b) can't be written in Java."
  - q: Why are strings immutable?
    level: intermediate
    a: "So that they can be shared safely, between threads, as keys in maps, and in the pool of literals. The hash code can be stored. And security checks remain valid, nobody can change the file name after it's been checked. The price is that every change creates a new object, so in loops I use a StringBuilder."
---
You write the address of a shared document on a slip and give it to a friend.

- They open the document and add a line. **You see it.** There's only one document.
- They cross out the address on *their* slip and write down another. **Your slip doesn't care.**

Java always passes on such a copy of the slip. Never the original.

```java
void addGift(List<String> items) { items.add("sticker"); }        // changes the document
void replace(List<String> items) { items = new ArrayList<>(); }   // rewrites only their own slip

var cart = new ArrayList<>(List.of("tea"));
addGift(cart);
cart                               // [tea, sticker]
replace(cart);
cart                               // [tea, sticker]
```

:::slides
title: Two slips, one document
frames:
  - title: "The call"
    text: "The parameter `items` is a copy of the slip. Both lead to list #1."
    viz:
      - {type: map, title: slips, entries: [[cart, "→ #1"], [items, "→ #1"]], tones: {cart: blue, items: amber}}
      - {type: map, title: memory, entries: [["#1", "[tea]"]]}
  - title: "items.add(\"sticker\")"
    text: "Changes #1. Visible to both."
    viz:
      - {type: map, title: slips, entries: [[cart, "→ #1"], [items, "→ #1"]], tones: {cart: blue, items: amber}}
      - {type: map, title: memory, entries: [["#1", "[tea, sticker]"]], tones: {"#1": found}}
  - title: "items = new ArrayList<>()"
    text: "Only the second slip now points elsewhere. When the method ends, it's thrown away."
    viz:
      - {type: map, title: slips, entries: [[cart, "→ #1"], [items, "→ #2"]], tones: {cart: blue, items: bad}}
      - {type: map, title: memory, entries: [["#1", "[tea, sticker]"], ["#2", "[ ]"]]}
:::

:::quiz
questions:
  - q: "`void addTax(int price) { price = price + 18; }`. Afterwards, what's the caller's `price`?"
    options: ["Unchanged. The method changed its copy", "18 higher", "0", "Error"]
    answer: 1
    why: "A result is returned: `int withTax(int price) { return price + 18; }`."
  - q: "A method gets a list and sorts it with `list.sort(null)`. What should its caller know?"
    options: ["Nothing", "That THEIR list is now sorted. If this isn't in the name, it's a trap", "That it's a copy", "That it's slow"]
    answer: 2
    why: "Either say so (`sortInPlace`), or copy first: `var copy = new ArrayList<>(list)`."
:::

## Strings: nobody can change them

```java
String s = "chai";
s.toUpperCase();                   // returns "CHAI", and nobody picks it up
s                                  // "chai"
s = s.toUpperCase();               // now s points to the new one
s                                  // "CHAI"
```

Like a printed book: if you want another text, you print a new one. That has advantages. You can hand a string to anybody without worrying that they'll change it.

It has one price:

:::compare
title: Put 100,000 pieces together
tabs:
  - label: With + in the loop
    text: |
      ```java
      String slow(int n) {
          String out = "";
          for (int i = 0; i < n; i++) out += "x";
          return out;
      }
      ```
      In each round **everything so far is copied**. 100,000 rounds: five billion characters moved.
  - label: StringBuilder
    text: |
      ```java
      String fast(int n) {
          var out = new StringBuilder();
          for (int i = 0; i < n; i++) out.append("x");
          return out.toString();
      }
      ```
      A notebook in which you go on writing. Printed once at the end.
  - label: join
    text: |
      ```java
      String.join(", ", List.of("tea", "rice"))     // "tea, rice"
      ```
      The nicest, if you've got the parts anyway.
:::

For a single line, `"Hello " + name` is perfectly fine. The compiler makes something good of it.

## What you need every day

```java
"  Asha ".strip()                       // "Asha"
"tea,rice".split(",")                   // String[2] { "tea", "rice" }
"chai".contains("ha")                   // true
"".isEmpty()                            // true
"   ".isBlank()                         // true
"%s owes ₹%.2f".formatted("Ravi", 40.0) // "Ravi owes ₹40.00"
String json = """
    {"name": "Asha",
     "city": "Pune"}
    """;
json.lines().count()                    // 2
```

The three quotes are a **text block**: several lines, without `\n` and `\"`. Good for JSON and SQL.

## Two places at which text breaks

:::note
kind: warning
title: Never put SQL together with +
text: "`\"SELECT * FROM users WHERE name = '\" + name + \"'\"`. Somebody types `' OR '1'='1` as their name and gets all the users. Use placeholders (`?`), as you'll see with databases."
:::

**Encoding.** Bytes only become text through an encoding. Since Java 18, UTF-8 is the default everywhere. In older versions it depended on the operating system, and "₹" became "â‚¹". Say it explicitly anyway when reading other people's data: `new String(bytes, StandardCharsets.UTF_8)`.

**Upper and lower case.** In Turkish the capital of `i` isn't `I` but `İ`. On a Turkish server `"file".toUpperCase()` is therefore not `"FILE"`. For technical names: `toUpperCase(Locale.ROOT)`.

:::sort
prompt: Does it change the caller's object?
buckets: ["Yes", "No"]
items:
  - {text: "`list.add(x)` in the method", into: "Yes", why: "The same list."}
  - {text: "`name = name.trim()` in the method", into: "No", why: "A new string, own slip."}
  - {text: "`array[0] = 5` in the method", into: "Yes", why: "Arrays are objects too."}
  - {text: "`count++` with an int parameter", into: "No", why: "Copy of the value."}
:::

:::order
prompt: "Write a method that others like to use"
items:
  - "A name that says what comes out"
  - "Few parameters, no `true, false, true`"
  - "Check the inputs at the top"
  - "Return a result instead of changing something"
  - "If it does change something: say so in the name"
why: "`send(order, true, false)`, what's what? Two methods or an enum are clearer."
:::

:::video
youtube_id: -5NC5_sI-vQ
title: "Java is ALWAYS Pass By Value. Here's Why"
channel: Coding with John
minutes: 5
why: "Five minutes, one example, and the most-discussed question about Java is settled."
:::

:::think
prompt: |
  A class stores a list it's been given: `this.items = items;`. Later the shopping basket contains things nobody put in. How can that be? And why doesn't the same happen with a `String name`?
answer: |
  The class has stored the **slip**, not the document. The caller still has their own slip to the same list:

  ```java
  class Basket {
      private final List<String> items;
      Basket(List<String> items) { this.items = items; }
      int size() { return items.size(); }
  }
  var shared = new ArrayList<>(List.of("tea"));
  var basket = new Basket(shared);
  shared.add("motorbike");
  basket.size()                    // 2
  ```

  `final` doesn't help: it only forbids rewriting the slip.

  The solution: make a copy when accepting it.

  ```java
  // this.items = List.copyOf(items);   // a copy nobody can change
  ```

  And when giving it out as well: `List.copyOf(…)`, or return an unmodifiable view.

  With `String` that's all unnecessary, because nobody can change a string. This is the real advantage of immutable objects: you don't have to **trust** anybody. Remember it, it comes back with records and once more with threads.
:::
