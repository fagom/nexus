---
title: Socks before shoes
level: intermediate
minutes: 11
summary: "Some things have to come before others. Always take somebody who isn't waiting for anyone. If there's nobody left like that, you've found a circle, and that's just as useful."
outcomes:
  - Bring dependencies into a valid order
  - Detect circles, and name them
  - Say what can run at the same time
key_points:
  - Count for each how many are still in front of it. Zero means ready.
  - Whoever's finished releases those behind. Their number falls by one.
  - If fewer come out than went in, there's a circle.
  - The rounds show what can run in parallel, and how long it takes at least.
references:
  - {kind: docs, title: "Python: graphlib", url: "https://docs.python.org/3/library/graphlib.html", source: Python, minutes: 7, why: "TopologicalSorter is in the standard library, with support for parallel working."}
  - {kind: article, title: "Topological Sorting", url: "https://cp-algorithms.com/graph/topological-sort.html", source: CP-Algorithms, minutes: 8, why: "The second way with depth-first search, with the reason."}
  - {kind: course, title: "Topological Sort", url: "https://usaco.guide/gold/toposort", source: USACO Guide, minutes: 25, why: "Exercises, including longest paths in such graphs."}
  - {kind: article, title: "Directed Graphs", url: "https://algs4.cs.princeton.edu/42digraph/", source: "Sedgewick, Wayne", minutes: 25, why: "Finding circles, and strongly connected parts."}
interview:
  - q: How do you detect a cycle in a directed graph?
    level: intermediate
    a: "With Kahn, if at the end fewer nodes were processed than there are, the rest is in a cycle or behind one. With DFS I use three states, not visited, on the current path, finished. If I meet one that's on the current path, that's a cycle, and the path itself gives me the nodes for the error message. Just visited or not isn't enough, because in a directed graph two paths may lead to the same node without any cycle."
  - q: Tasks have durations and dependencies. When's everything finished at the earliest?
    level: advanced
    a: "That's the longest path. I go in topological order. The earliest start of a task is the maximum over the ends of all its predecessors, its end is that plus its duration. The answer's the largest end. The path that leads there is the critical one. Only making something on it shorter helps at all. In general graphs the longest path is hard, without cycles it's O(V plus E)."
---
Getting dressed: socks before shoes, shirt before tie, trousers before belt. There are several right orders, and some wrong ones.

The same thing with bigger consequences: which package gets installed first? Which table is created first? Which course can you take when?

## Always take one that isn't waiting

:::slides
title: "A before B and C, both before D, C before E, D and E before F"
frames:
  - {title: "A isn't waiting for anyone", step: 2, text: "Next to every node is how many are still in front of it. Only A has 0."}
  - {title: "B", step: 3, text: "A is done, so B and C fell to 0. Now B. D falls from 2 to 1."}
  - {title: "C", step: 4, text: "D falls to 0, E too."}
  - {title: "D", step: 5, text: "F falls to 1."}
  - {title: "E", step: 6, text: "F falls to 0."}
  - {title: "F", step: 7, text: "Finished: A B C D E F."}
:::

```python
from collections import deque

def order(nodes, edges):                 # (a, b): a must come before b
    after = {n: [] for n in nodes}
    waiting = {n: 0 for n in nodes}
    for a, b in edges:
        after[a].append(b)
        waiting[b] += 1
    ready = deque(n for n in nodes if waiting[n] == 0)
    out = []
    while ready:
        n = ready.popleft()
        out.append(n)
        for m in after[n]:
            waiting[m] -= 1
            if waiting[m] == 0:
                ready.append(m)
    return out if len(out) == len(nodes) else None      # None: circle
```

This is **Kahn's algorithm**. O(V + E): every node once, every edge once.

:::note
kind: warning
title: Which way round is the arrow?
text: "\"To take course 1 you need course 0\" is often given as `[1, 0]`. The arrow goes **from 0 to 1**. Write down a sentence such as \"a before b\" before you type. Turned round, you get the exact reverse order, and that sometimes even looks plausible."
:::

## If it doesn't work

A needs B, B needs C, C needs A. Nobody has 0. **Nobody can begin.**

:::slides
title: A circle
frames:
  - {title: "Everyone's waiting for everyone", step: 8, text: "`ready` is empty although not all have been done. That's the sign."}
  - title: "Only a part is stuck"
    text: "S is fine and comes out. The circle isn't, and **neither is whoever's waiting behind it** (T), although it isn't in the circle itself."
    viz:
      - type: graph
        directed: true
        nodes: {S: {x: 0, y: 1}, A: {x: 2, y: 0}, B: {x: 4, y: 0}, C: {x: 3, y: 2}, T: {x: 6, y: 1}}
        edges: [{from: S, to: A}, {from: A, to: B}, {from: B, to: C}, {from: C, to: A}, {from: B, to: T}]
        tones: {S: done, A: bad, B: bad, C: bad, T: dim}
:::

For a useful error message, you don't only want "there's a circle" but **which one**. For that, depth-first with three colours:

:::compare
title: Three colours
tabs:
  - label: White
    text: |
      Never been here.
  - label: Grey
    text: |
      On my **current path**. Entered but not left yet.

      If I meet a grey one, I've walked in a circle. The path from there to me is the circle.
  - label: Black
    text: |
      Finished, with everything behind it. If I meet it again, it's harmless: a second path to the same place.
  - label: Bonus
    text: |
      If you write each node down when it turns **black**, and reverse the list at the end, you get a valid order. That's the second well-known method.
:::

:::quiz
questions:
  - q: "Why isn't \"already visited\" (two colours) enough to find circles?"
    options: ["It is enough", "A → B, A → C, B → D, C → D: D is reached twice, and yet there's no circle", "Because of recursion", "Only with large graphs"]
    answer: 2
    why: "Two ways to the same place are normal in a directed graph. A circle only exists if you come across someone from whom you've come."
  - q: "You need the alphabetically **smallest** valid order. What do you change?"
    options: ["Take a heap instead of the queue for the ready ones", "Sort at the end", "Nothing", "Not possible"]
    answer: 1
    why: "At every moment, all the ready ones are allowed. Take the smallest. Sorting at the end would destroy the dependencies."
:::

## What can run at the same time?

Everyone who's at 0 at the same moment depends on nobody. So they can run **in parallel**. Process round by round, as in level order:

:::slides
title: Rounds
frames:
  - title: "Round 1: A"
    text: "Only one can begin."
    viz:
      - {type: map, title: "rounds", entries: [[1, [A]]]}
  - title: "Round 2: B and C"
    text: "Two workers busy."
    viz:
      - {type: map, title: "rounds", entries: [[1, [A]], [2, [B, C]]]}
  - title: "Four rounds in all"
    text: "Six tasks, but with enough workers it only takes four rounds. **Even a hundred workers don't make it faster.**"
    viz:
      - {type: map, title: "rounds", entries: [[1, [A]], [2, [B, C]], [3, [D, E]], [4, [F]]], tones: {"4": found}}
:::

If the tasks take different lengths of time, you calculate for each its earliest end:

```python
def earliest_finish(nodes, edges, minutes):
    end = {n: minutes[n] for n in nodes}
    after = {n: [] for n in nodes}
    for a, b in edges:
        after[a].append(b)
    for n in order(nodes, edges):
        for m in after[n]:
            end[m] = max(end[m], end[n] + minutes[m])
    return max(end.values())
```

The longest chain is called the **critical path**. Whoever wants to speed up a build should look only at this one. Shortening something beside it changes nothing.

:::sort
prompt: Topological order?
buckets: ["Yes", "No"]
items:
  - {text: "In which order do I run database migrations with dependencies?", into: "Yes", why: "Whoever's needed comes first."}
  - {text: "Which cells of a spreadsheet are recalculated, and when?", into: "Yes", why: "And a \"circular reference\" is the circle."}
  - {text: "Shortest way through a city", into: "No", why: "Roads often go both ways, so there are circles everywhere."}
  - {text: "Which steps of my CI can run in parallel?", into: "Yes", why: "The rounds."}
:::

:::video
youtube_id: EgI5nU9etnU
title: "Course Schedule - Graph Adjacency List - Leetcode 207"
channel: NeetCode
minutes: 15
why: "Solves it with depth-first search, so the other way. Compare the two."
:::

:::think
prompt: |
  You're given a list of words, sorted according to an **unknown alphabet**: `["wrt", "wrf", "er", "ett", "rftt"]`. Find the order of the letters. Where do the edges come from? And how do you recognise input that can't be right?
answer: |
  Compare each word with the **next** one. The first place where they differ says something, everything behind it says nothing.

  - wrt / wrf → t before f
  - wrf / er → w before e
  - er / ett → r before t
  - ett / rftt → e before r

  That's four edges: t→f, w→e, r→t, e→r. Topologically: **w e r t f**.

  ```python
  def alien_order(words):
      letters = sorted(set("".join(words)))
      edges = set()
      for a, b in zip(words, words[1:]):
          for x, y in zip(a, b):
              if x != y:
                  edges.add((x, y))
                  break
          else:
              if len(a) > len(b):
                  return None              # "abc" before "ab"
      out = order(letters, edges)
      return "".join(out) if out else None
  ```

  **Wrong input:**

  1. A circle: from z before x and x before z. `order` returns None.
  2. "abc" stands before "ab". No alphabet allows this, because the shorter always comes first. No edge results, so no circle. You have to check it separately, and almost everyone forgets this.

  Letters without any edge may stand anywhere, so the answer isn't always unique.

  The `set` for the edges matters if you count unique neighbours: whether you keep duplicates or not, the counter and the list of followers must agree. Removing them in one single place is the safest.
:::
