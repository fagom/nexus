---
title: Queues, piles and timetables
level: intermediate
minutes: 11
summary: "The queue at the ticket counter, the pile of plates, the emergency room, the timetable. Four everyday orders, four data structures. Whoever knows them by name solves many tasks with one line."
outcomes:
  - Choose the right structure for a question
  - Use ArrayDeque as a queue and as a stack
  - Process by urgency with PriorityQueue
  - Find the nearest value with TreeMap
key_points:
  - Set for "is it in there?", without duplicates.
  - ArrayDeque for both ends. Not Stack, not LinkedList.
  - PriorityQueue always gives the smallest. The rest isn't sorted.
  - TreeMap answers "the next one after …".
references:
  - {kind: docs, title: "The Collections Framework", url: "https://dev.java/learn/api/collections-framework/", source: dev.java, minutes: 25, why: "Sets, queues and sorted maps, each in a chapter of its own."}
  - {kind: docs, title: "Comparator", url: "https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/Comparator.html", source: Oracle, minutes: 6, why: "You need it as soon as \"urgent\" isn't the natural order."}
  - {kind: docs, title: "HashMap", url: "https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/HashMap.html", source: Oracle, minutes: 8, why: "A HashSet is a HashMap without values. Everything there applies here too."}
interview:
  - q: What do you use a PriorityQueue for, and what does it cost?
    level: intermediate
    a: "For always getting the smallest or most urgent while new ones arrive. Insert and remove cost log n, looking at the first is constant. Typical are schedulers, Dijkstra, and the top k of a large stream, there I keep a queue of size k and throw out the smallest. When iterating, the order isn't sorted, only the first one's guaranteed."
  - q: When TreeMap instead of HashMap?
    level: intermediate
    a: "If I need order, so the next larger key, a range, the first or last. For example which price tier applies at a quantity of 37, that's floorEntry. It costs log n instead of constant. If I only need it sorted for output at the end, I take a HashMap and sort once."
---
Four scenes from one day:

1. **Ticket counter:** whoever came first is served first.
2. **Pile of plates:** you take the one on top, which was put there last.
3. **Emergency room:** whoever's in greatest danger is next, no matter who came when.
4. **Timetable:** "What's the next train after 14:20?"

:::compare
title: And in Java
tabs:
  - label: Queue
    text: |
      ```java
      Deque<String> queue = new ArrayDeque<>();
      queue.addLast("Asha"); queue.addLast("Ravi");
      queue.pollFirst()                    // "Asha"
      ```
      Work off jobs, breadth-first search.
  - label: Stack
    text: |
      ```java
      Deque<String> stack = new ArrayDeque<>();
      stack.push("page 1"); stack.push("page 2");
      stack.pop()                          // "page 2"
      ```
      Undo, "back" in the browser, checking brackets. The old class `Stack` is slow, better not.
  - label: Priority queue
    text: |
      ```java
      record Patient(String name, int danger) {}
      var er = new PriorityQueue<Patient>(Comparator.comparingInt(Patient::danger).reversed());
      er.add(new Patient("Sprain", 2)); er.add(new Patient("Heart", 9)); er.add(new Patient("Cut", 4));
      er.poll().name()                     // "Heart"
      ```
  - label: Sorted map
    text: |
      ```java
      import java.time.LocalTime;
      var trains = new TreeMap<LocalTime, String>();
      trains.put(LocalTime.of(14, 5), "Pune Express");
      trains.put(LocalTime.of(14, 45), "Deccan Queen");
      trains.ceilingEntry(LocalTime.of(14, 20)).getValue()    // "Deccan Queen"
      ```
:::

`ArrayDeque` is an array in a circle, as in the lesson on arrays: front and back move, nothing's shifted.

## Set: is it in there?

```java
var seen = new HashSet<String>();
seen.add("a@x.in")                         // true: new
seen.add("a@x.in")                         // false: was already in there
seen.contains("b@x.in")                    // false
```

`add` tells you at once whether it was new. So finding duplicates is one line: `if (!seen.add(email)) …`.

With `retainAll` you get the intersection, with `removeAll` the difference. Both change the set, so work on a copy.

## PriorityQueue: only the first is certain

:::slides
title: A heap, not a sorted list
frames:
  - title: "In it: 9, 4, 2, 3"
    text: "A tree in which every parent is more urgent than its children. More isn't promised."
    viz:
      - {type: tree, values: [9, 4, 2, 3], tones: {0: found}}
  - title: "poll()"
    text: "9 out. The last one jumps to the top, and sinks to its place. Only log n steps."
    viz:
      - {type: tree, values: [4, 3, 2], tones: {0: found}}
  - title: "Printing"
    text: "With `System.out.println(queue)` or for-each, you see the tree's order, and **not** the sorted one. If you want that: `poll` until it's empty."
    viz:
      - {type: array, title: "for-each order", values: [4, 3, 2]}
:::

:::quiz
questions:
  - q: "From 10 million amounts you want the 100 largest. What do you do?"
    options: ["A PriorityQueue with the smallest at the front, never more than 100 in it: a new one in, the smallest out", "Sort all, take 100", "A TreeSet with everything", "Search 100 times for the maximum"]
    answer: 1
    why: "100 in memory instead of 10 million. The smallest of the best is at the front, whoever isn't larger doesn't get in."
  - q: "You put a Patient in the queue and then change their danger from 2 to 9. What happens?"
    options: ["They move forward", "Error", "It's re-sorted on the next poll", "Nothing: the queue only sorts when adding. Take out, and put in again"]
    answer: 4
    why: "As with the key in the HashMap: whatever lies in a structure mustn't be changed behind its back."
:::

## TreeMap: the nearest one

It keeps the keys sorted and can do what no HashMap can:

```java
var tier = new TreeMap<Integer, Integer>(Map.of(1, 100, 10, 90, 50, 80));   // from quantity → price
tier.floorEntry(37).getValue()             // 90
tier.headMap(50)                           // {1=100, 10=90}
tier.lastKey()                             // 50
```

`floor` ≤, `ceiling` ≥, `lower` <, `higher` >. Discount tiers, tax brackets, opening hours, log entries between two times: everything with "from", "to", "next".

:::sort
prompt: Which structure?
buckets: [HashSet, ArrayDeque, PriorityQueue, TreeMap]
items:
  - {text: "Which invoice numbers are in both files?", into: HashSet, why: "`retainAll`"}
  - {text: "The task with the nearest deadline first", into: PriorityQueue, why: "Smallest deadline at the front."}
  - {text: "Undo the last 50 steps", into: ArrayDeque, why: "On top in, on top out. At 51, throw out the oldest at the other end."}
  - {text: "Which tax rate applies at an income of 7.4 lakh?", into: TreeMap, why: "`floorEntry`"}
  - {text: "Work off print jobs in order", into: ArrayDeque, why: "A queue."}
:::

:::note
kind: warning
title: Queues between threads
text: "None of these is meant for several threads. For handing over between threads there are `ArrayBlockingQueue` and `LinkedBlockingQueue`. Always with an **upper limit**: an unlimited queue doesn't solve overload, it hides it until the memory's full."
:::

:::order
prompt: "Which question do you ask first when choosing?"
items:
  - "How do I ask it? (is it in? the next? the smallest? by position?)"
  - "Does the order matter?"
  - "May there be duplicates?"
  - "Several threads?"
  - "How many elements?"
why: "The question decides. With 30 elements, by the way, everything's fast enough, then take what's easiest to read."
:::

:::video
youtube_id: Xor0uh37PIM
title: "Java Tutorial For Beginners | Java TreeMap Explained | Java TreeMap Tutorial"
channel: SimpliCode
minutes: 8
why: "TreeMap with examples for first, last and ranges."
:::

:::think
prompt: |
  You're building reminders: "in 10 minutes", "tomorrow at 9", "in 3 seconds". Up to 100,000 open at the same time, constantly new ones, some are cancelled. Every second you need to know what's due. Which structure, and how do you deal with cancelling?
answer: |
  A `PriorityQueue`, sorted by due time. Every second:

  ```java
  record Reminder(long id, long dueAt, String text) {}
  var due = new PriorityQueue<Reminder>(Comparator.comparingLong(Reminder::dueAt));
  var cancelled = new HashSet<Long>();

  List<Reminder> collect(long now) {
      var out = new ArrayList<Reminder>();
      while (!due.isEmpty() && due.peek().dueAt() <= now) {
          var r = due.poll();
          if (!cancelled.remove(r.id())) out.add(r);
      }
      return out;
  }
  due.add(new Reminder(1, 100, "tea")); due.add(new Reminder(2, 50, "call")); due.add(new Reminder(3, 999, "sleep"));
  cancelled.add(2L);
  collect(100)                             // [Reminder[id=1, dueAt=100, text=tea]]
  ```

  If nothing's due, it's **one** look at the front. Not 100,000.

  Cancelling: `due.remove(x)` would search through the whole queue. Instead: only note "cancelled", and throw it away when it comes to the front. Cheap at both ends. This *lazy deleting* is a pattern you'll come across often.

  And the question that comes before the structure: what if the program restarts? Then everything's gone. Real reminders belong in the database with an index on `due_at`, and every second a query fetches what's due. An index is a sorted tree, the same idea, only it survives.
:::
