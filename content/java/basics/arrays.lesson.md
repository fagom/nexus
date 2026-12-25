---
title: Lockers in a row
level: beginner
minutes: 9
summary: "Locker 7 isn't searched for but calculated: beginning plus seven times the width. That's why arrays are so fast, and why their size is fixed. You'll also see how the order of two loops makes one version more than twice as fast."
outcomes:
  - Create arrays and use them safely
  - Say why access is so fast
  - Avoid mistakes when copying and comparing
  - Decide between array and list
key_points:
  - One unbroken block. Element i is a calculation, not a search.
  - The length is fixed. Need more? A new array, or a list.
  - "a == b and a.equals(b) don't compare the contents. Arrays.equals does."
  - Going through memory in order is much faster than jumping.
references:
  - {kind: docs, title: "Creating Arrays in Your Programs", url: "https://dev.java/learn/language-basics/arrays/", source: dev.java, minutes: 10, why: "Create, fill, copy, and the helper class Arrays."}
  - {kind: article, title: "Gallery of Processor Cache Effects", url: "https://igoro.com/archive/gallery-of-processor-cache-effects/", source: Igor Ostrovsky, minutes: 12, why: "Seven small experiments that make the cache visible. A classic."}
  - {kind: docs, title: "JVM Anatomy Quarks", url: "https://shipilev.net/jvm/anatomy-quarks/", source: Aleksey Shipilëv, minutes: 20, why: "For the curious: short pieces on what the JVM really does."}
interview:
  - q: Why's an array faster than a linked list, even when both visit all elements?
    level: intermediate
    a: "The array lies in one piece. The processor always fetches 64 bytes at once, so sixteen ints, and guesses what comes next. With the linked list each node can lie somewhere else, so there may be a wait for main memory for each element, that's around a hundred times slower than the first cache. Both are O(n), but the constant is very different."
  - q: How do you copy an array?
    level: beginner
    a: "Arrays.copyOf or clone. An assignment only copies the reference. Both are shallow, with an array of objects the copies point to the same objects. With int[][] too, since that's an array of arrays, I'd have to copy each row."
---
At the station there are lockers, numbered from 0, all 40 cm wide, side by side. Where's number 7? You don't walk and count. **7 × 40 cm** from the beginning. Number 5,000 is just as quick.

That's an array: same-sized slots, in one piece, with a fixed number.

```java
int[] marks = new int[5];               // five zeros
int[] scores = {72, 85, 90, 64};
scores[0]                               // 72
scores.length                           // 4
scores[3] = 70;
```

:::slides
title: Why access costs nothing
frames:
  - title: "Side by side"
    text: "An `int` takes 4 bytes. Say the array begins at address 1000."
    viz:
      - {type: array, title: scores, values: [72, 85, 90, 64], notes: {0: "1000", 1: "1004", 2: "1008", 3: "1012"}}
  - title: "scores[2]"
    text: "1000 + 2 × 4 = 1008. One multiplication, one addition, there."
    viz:
      - {type: array, title: scores, values: [72, 85, 90, 64], tones: {2: found}, notes: {2: "1008"}}
  - title: "scores[4]"
    text: "Doesn't exist. Java checks each time and throws `ArrayIndexOutOfBoundsException`. In C you'd read or overwrite somebody else's memory, one of the most common causes of security holes."
    viz:
      - {type: array, title: scores, values: [72, 85, 90, 64, "?"], tones: {4: bad}}
:::

The first is number 0, the last is `length - 1`. "Off by one" is the most common mistake, so prefer the loop without a number: `for (int s : scores)`.

## Neighbours come for free

The processor's fast, main memory slow (around a hundred times). So it never fetches one number but always **64 bytes** at once: your number and its 15 neighbours. If you go through in order, the next one's already there.

```java
int n = 2048;
int[][] grid = new int[n][n];

long byRow() { long s = 0; for (int r = 0; r < n; r++) for (int c = 0; c < n; c++) s += grid[r][c]; return s; }
long byCol() { long s = 0; for (int c = 0; c < n; c++) for (int r = 0; r < n; r++) s += grid[r][c]; return s; }
```

Both add up the same four million numbers. Only the order of the loops is different. The second jumps to a different row each time, so to a completely different place in memory.

:::bars
title: Adding up four million numbers
unit: ms
caption: "Measured with JDK 21 in a container, best of 60 runs after warming up. The exact numbers depend on the machine, the direction doesn't."
items:
  - {label: "Row by row", value: 2.4}
  - {label: "Column by column", value: 5.7}
:::

:::quiz
questions:
  - q: "`int[] a = {1, 2}; int[] b = {1, 2};` What's `a.equals(b)`?"
    options: ["true", "Error", "false", "It depends"]
    answer: 3
    why: "Arrays have no content comparison of their own, equals asks here whether it's the same object. `Arrays.equals(a, b)` is what you want."
  - q: "`System.out.println(scores)` prints `[I@6d06d69c`. Why?"
    options: ["Arrays don't have a readable toString. Take Arrays.toString(scores)", "The array's broken", "The memory address, on purpose", "Encoding error"]
    answer: 1
    why: "`[I` means \"array of int\". You'll see it in logs, now you know where it comes from."
:::

## Copy, sort, search

```java
int[] same = scores;                    // NOT a copy: the same array
int[] copy = Arrays.copyOf(scores, scores.length);
copy[0] = 0;
scores[0]                               // 72, untouched
same[0] = 1;
scores[0]                               // 1 !

int[] sorted = {30, 10, 20};
Arrays.sort(sorted);
Arrays.toString(sorted)                 // "[10, 20, 30]"
Arrays.binarySearch(sorted, 20)         // 1
```

`binarySearch` only works on a **sorted** array. Otherwise it returns some number without complaining.

:::note
kind: warning
title: Two-dimensional means an array of arrays
text: "`grid.clone()` copies only the outer one. The rows are still the same. For a real copy: `Arrays.stream(grid).map(int[]::clone).toArray(int[][]::new)`."
:::

## Array or list?

:::sort
prompt: What do you take?
buckets: [Array, ArrayList]
items:
  - {text: "The basket of a customer", into: ArrayList, why: "Grows and shrinks."}
  - {text: "The pixels of an image", into: Array, why: "Millions of numbers, fixed size. As a list, each number would be an object of its own."}
  - {text: "The number of days per month", into: Array, why: "Always 12. (Although: Java already knows them.)"}
  - {text: "Search results that are passed on", into: ArrayList, why: "Or simply as `List`. Practical methods, and it's what others expect."}
:::

In everyday programmes you'll nearly always take lists. Arrays are inside them, as you'll see soon. You need arrays yourself when it's about many numbers: `int[]` with a million numbers takes 4 MB, `List<Integer>` around 16 to 20 MB, and its neighbours aren't really side by side.

:::order
prompt: "How does a list grow that consists of a fixed array?"
items:
  - "It has room for 10, and 10 are in it"
  - "Number 11 comes"
  - "Create a new array that's half as large again"
  - "Copy the ten over"
  - "Put in number 11"
  - "The old one's cleared away"
why: "That's exactly what ArrayList does. That's why it's worth telling it the size, if you know it: `new ArrayList<>(10_000)`."
:::

:::video
youtube_id: 247cXLkYt2M
title: "Memory, Cache Locality, and why Arrays are Fast (Data Structures and Optimization)"
channel: SimonDev
minutes: 10
why: "Shows with measurements why the same number of steps doesn't take the same amount of time."
:::

:::think
prompt: |
  You want to keep the last 100 temperature readings, one new one comes each second. A colleague uses an `int[100]`, and with each new one shifts all 99 others forward by one. How do you do it without shifting?
answer: |
  Leave the values where they are, and move the **starting point**. Like a clock face: after 59 comes 0 again.

  ```java
  class Recent {
      private final int[] data;
      private long count;
      Recent(int size) { data = new int[size]; }
      void add(int v) { data[(int) (count++ % data.length)] = v; }
      int[] values() {
          int size = (int) Math.min(count, data.length);
          int[] out = new int[size];
          for (int i = 0; i < size; i++) out[i] = data[(int) ((count - size + i) % data.length)];
          return out;
      }
  }
  var r = new Recent(3);
  for (int v : new int[] {10, 11, 12, 13}) r.add(v);
  Arrays.toString(r.values())      // "[11, 12, 13]"
  ```

  The new value simply overwrites the oldest. `% length` brings you back to the beginning. That's called a **ring buffer**, and you'll find it in sound cards, network cards and logging systems.

  Notice, by the way: `values()` returns a **copy**. If it handed out `data` itself, the caller could change our readings, and the order would be wrong too.

  With 100 values, shifting wouldn't have been a tragedy. With 100,000 values and a thousand per second, it would. It's good to know both and to take the simpler one as long as it's enough.
:::
