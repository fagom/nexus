---
title: Who belongs to whom?
level: intermediate
minutes: 10
summary: "Friendships arrive one after another, and in between somebody always asks whether two belong to the same circle. Twenty lines of code, practically constant time."
outcomes:
  - Merge groups, and ask whether two belong together
  - Explain both speed-ups
  - Recognise when it's better than searching
  - Build a minimal network with it
key_points:
  - Every group has a representative. Same representative, same group.
  - Hang the smaller group under the larger.
  - When searching, hang everyone passed directly further up.
  - If both already have the same representative, the new edge closes a circle.
  - It can merge but not separate.
references:
  - {kind: article, title: "Disjoint Set Union", url: "https://cp-algorithms.com/data_structures/disjoint_set_union.html", source: CP-Algorithms, minutes: 25, why: "Everything about it, up to tricks for undoing."}
  - {kind: article, title: "Case Study: Union-Find", url: "https://algs4.cs.princeton.edu/15uf/", source: "Sedgewick, Wayne", minutes: 25, why: "Develops it from the slow version to the fast, a model for how to improve an algorithm."}
  - {kind: docs, title: "VisuAlgo: UFDS", url: "https://visualgo.net/en/ufds", source: VisuAlgo, minutes: 10, why: "Watch how the paths get shorter."}
interview:
  - q: Union-find or BFS for connected components?
    level: intermediate
    a: "If the graph is there completely and I ask once, BFS or DFS, O(V plus E), simple. If the edges arrive one after the other and in between it's asked whether two are connected, union-find. With BFS I'd have to search anew each time. If edges are removed, neither helps directly. Sometimes I can then go through the events backwards, so that removing becomes adding."
  - q: Why is it almost constant?
    level: advanced
    a: "With merging by size alone, the depth is at most log n, because a node only goes deeper when its group at least doubles. With path compression in addition, the paths get flat when used. Together it's O of alpha of n on average, the inverse Ackermann function. For every number that occurs in practice, it's at most 4. So I say practically constant, but not truly O(1)."
---
An admin in Pune merges contacts. Asha and Ravi are in the family group. Ravi and Imran in the cricket group. So Asha and Imran are connected too. Messages of the kind "X knows Y" keep coming, and in between someone asks: **"Do these two belong together?"**

You could start a breadth-first search each time. But for a million questions, that's a million searches.

Instead: each group chooses a **representative**. Whoever wants to know whether two belong together asks both for their representative. The same? Then yes.

:::slides
title: Everyone points to somebody above
frames:
  - {title: "0 and 1", step: 2, text: "1 now points to 0. The 0 is the representative."}
  - {title: "2 and 3", step: 3, text: "A second group with representative 2."}
  - {title: "1 and 3", step: 4, text: "Two whole groups become one. **Only a single arrow changes**: representative 2 now points to representative 0."}
  - {title: "0 and 2?", step: 6, text: "Both have representative 0. They already belong together, nothing to do."}
:::

```python
class Groups:
    def __init__(self, n):
        self.parent = list(range(n))        # everyone's their own representative
        self.size = [1] * n
        self.count = n

    def find(self, x):
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]    # shorten the path
            x = self.parent[x]
        return x

    def union(self, a, b):
        a, b = self.find(a), self.find(b)
        if a == b:
            return False                    # already together
        if self.size[a] < self.size[b]:
            a, b = b, a
        self.parent[b] = a                  # small under large
        self.size[a] += self.size[b]
        self.count -= 1
        return True
```

Learn this class by heart. It's always the same.

## Two tricks

Without precautions, a long chain could form, and `find` would be O(n).

:::compare
title: Why it stays flat
tabs:
  - label: Small under large
    text: |
      If you hang the smaller one underneath, a node only gets one deeper when its group **at least doubles**. With a million, that's possible at most 20 times.

      With this alone: O(log n).
  - label: Shorten the path
    text: |
      Whoever's passed on the way up is hung further up at once. The next question is quicker.

      Like when someone keeps being sent on: at some point they note down the direct number.
  - label: Both
    text: |
      Practically constant. Strictly speaking it's a function that grows so slowly that it's at most 4 for every number in this universe.
:::

:::slides
title: Shortening
frames:
  - title: "Before"
    text: "find(3) goes 3 → 2 → 0."
    viz:
      - type: graph
        directed: true
        nodes: {"0": {x: 2, y: 0}, "1": {x: 0, y: 1.6}, "2": {x: 4, y: 1.6}, "3": {x: 4, y: 3.2}}
        edges: [{from: "1", to: "0"}, {from: "2", to: "0"}, {from: "3", to: "2"}]
        tones: {"3": active}
  - {title: "Afterwards", step: 7, text: "Everyone hangs directly on the representative. The group's the same, only the way there is shorter."}
:::

:::quiz
questions:
  - q: "In `union` you write `self.parent[b] = a` **before** calling `find` for both. What happens?"
    options: ["You hang a single node over and tear it out of its group. The rest of its group stays behind", "Nothing", "It gets slower", "Endless loop"]
    answer: 1
    why: "Always connect the **representatives**, never the nodes themselves. The most common mistake."
  - q: "There are 5 people. `union` returned True three times. How many groups are there?"
    options: ["5", "3", "1", "2"]
    answer: 4
    why: "Each successful merging makes one group fewer: 5 − 3 = 2. That's `count`."
:::

## What False tells you

If `union` returns `False`, the two were already connected. A further edge then closes a **circle**.

:::cards
title: What can you do with it?
items:
  - {front: "Which cable in the network is superfluous?", back: "The first edge for which union returns False."}
  - {front: "How many cables have to be re-plugged so that all computers are connected?", back: "count − 1, provided that there are enough superfluous ones."}
  - {front: "When was everyone connected for the first time?", back: "Go through the friendships by time. When count becomes 1."}
  - {front: "a == b, b == c, a != c. Contradiction?", back: "First merge all ==. Then check every !=: same representative means contradiction."}
:::

## The cheapest network

Connect all villages with roads as **cheaply** as possible. Every possible road has a price.

:::order
prompt: "Kruskal's algorithm."
items:
  - "Sort all possible roads by price"
  - "Take the cheapest not looked at yet"
  - "If both ends are already connected, leave it out"
  - "Otherwise build it, and merge the groups"
  - "Stop when there's only one group left"
why: "Surprisingly, being greedy is right here. A cheap road that joins two separate parts is never a mistake: they have to be connected sometime, and it won't be cheaper."
:::

```python
def cheapest_network(n, roads):              # (price, a, b)
    g, total = Groups(n), 0
    for price, a, b in sorted(roads):
        if g.union(a, b):
            total += price
    return total if g.count == 1 else None
```

:::sort
prompt: Union-find or search?
buckets: [Union-find, Search]
items:
  - {text: "Friendships arrive constantly, in between questions", into: Union-find, why: "Each only costs practically a constant."}
  - {text: "The shortest path between two people", into: Search, why: "Union-find only knows whether, not how."}
  - {text: "Connections **fall away**, are the two still connected?", into: Search, why: "Separating isn't possible. Unless you know all events beforehand and go through them backwards."}
  - {text: "Merge duplicate customer accounts: same email or same phone", into: Union-find, why: "Merge every account with its email and its phone. Groups are people."}
:::

:::video
youtube_id: ayW5B2W9hfo
title: "Union Find in 5 minutes — Data Structures & Algorithms"
channel: Potato Coders
minutes: 6
why: "The whole idea on one page. Good for repeating."
:::

:::think
prompt: |
  A list of accounts, each with a name and several email addresses. If two accounts share an address, they belong to the same person (over several steps too). Same names alone mean nothing. Merge them. What are the elements of your union-find, and where's the danger in real life?
answer: |
  The elements are the **accounts** (by number). For every address you remember the first account in which it occurred. If it turns up again: merge.

  ```python
  def merge_accounts(accounts):                   # [(name, [emails])]
      g, owner = Groups(len(accounts)), {}
      for i, (_, mails) in enumerate(accounts):
          for m in mails:
              if m in owner:
                  g.union(i, owner[m])
              else:
                  owner[m] = i
      out = {}
      for m, i in owner.items():
          out.setdefault(g.find(i), []).append(m)
      return [(accounts[r][0], sorted(ms)) for r, ms in out.items()]
  ```

  Practically linear in the number of addresses.

  **The danger:** "over several steps too" is merciless. One single wrong address links two strangers and everything attached to them. In real life there are `info@company.com`, `test@test.com`, or a family's shared address. Suddenly 10,000 customers are **one** person. And union-find can't separate.

  So:

  - Exclude addresses that occur in unusually many accounts.
  - Never merge automatically if a group exceeds a certain size, but show it to a human.
  - Never overwrite the original data. Store the grouping separately, so it can be calculated anew.
:::
