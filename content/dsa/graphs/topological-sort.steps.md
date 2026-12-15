## 1
Think of courses with prerequisites or build targets with dependencies. A starts with no incoming edges, so it shows 0, while D and F each wait for two. Count these in-degrees in one pass over the edges, then put every zero-count node into a queue of ready work.

## 2
Take A from the queue and add it to the order. Each of its outgoing edges is now satisfied, so B and C drop to 0 and become ready. You never rescan the whole graph to find the next task; the counts tell you the moment something is unblocked.

## 3
B runs and lowers D from 2 to 1. D still waits for C, so nothing new joins the queue. That is the point of counting: a node becomes available only when its last prerequisite is done, however many it has and in whatever order they finish.

## 4
C runs, taking D to 0 and E to 0. The queue now has two items, and either order is valid, which shows that topological order is usually not unique. If the question asks for the smallest one alphabetically, replace the queue with a min-heap.

## 5
D runs and lowers F from 2 to 1. The nodes waiting in the queue at the same time could run in parallel on separate workers. That is how build systems and data pipelines schedule work, and the number of rounds equals the longest chain of dependencies.

## 6
E runs and F reaches 0, so it joins the queue. Each edge lowers one count exactly once, and each node is queued exactly once, so the whole algorithm is O(V + E). This version is known as Kahn's algorithm; a DFS that records finish order also works.

## 7
F runs and the order A, B, C, D, E, F contains all six nodes, so it is complete. Check the arrow direction carefully when building the graph from pairs like “to take X you need Y”: reversing it produces a neat-looking but backwards answer.

## 8
If A needed F as well, no node in that loop could ever reach zero. The queue would empty early and the output would be shorter than V. Compare the lengths and report a cycle; this one test answers “can all courses be finished?” with no extra work.
