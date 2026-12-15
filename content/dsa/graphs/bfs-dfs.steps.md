## 1
The graph has six nodes, with two routes from A to F: through B and D, or through C and E. Store it as an adjacency list, a map from node to neighbours. Without a visited set the search would bounce between neighbours forever. Both searches then cost O(V + E).

## 2
BFS starts by marking A with distance 0 and queueing it. Removing A discovers B and C at distance 1. Mark them now, not when they are removed, otherwise a node can be queued several times by different neighbours, which wastes work and can give wrong distances.

## 3
B is next in the queue and discovers D at distance 2. A is also a neighbour but already visited, so it is skipped. The queue now holds C and then D, so nodes at distance 1 are still processed before any node at distance 2.

## 4
C discovers E, also at distance 2. The queue never holds more than two adjacent distance values at once, which is the reason BFS finds shortest paths in unweighted graphs. Grids are graphs too: the neighbours are the four adjacent cells, with no list to build.

## 5
D discovers F at distance 3. If F were the target you could stop now, since the first discovery is along a shortest route. To rebuild that route, record for each node which neighbour discovered it, then walk those parents backwards from F to A.

## 6
E is removed and finds only visited neighbours, C and F. This edge offers a second route to F of the same length, but the first one recorded stays. Counting the number of shortest paths is a variation where you would add up the routes at this point.

## 7
F is removed, nothing new appears, and the empty queue ends the search. Every node was enqueued once and every edge looked at from both ends. If nodes remained unvisited, the graph would be disconnected, and you count components by restarting from each of them.

## 8
DFS uses a stack, usually the call stack. From A it takes one neighbour and goes on from there before considering the other. It does not compute shortest distances; its strength is structure: knowing what is still on the current path, which is how cycles are detected.

## 9
Moving to B, the search again picks an unvisited neighbour before looking at anything else. A is still waiting to try C. Each recursive call is a bookmark saying which neighbours remain, so the memory needed equals the length of the current path.

## 10
D is reached along the same branch, three nodes deep. In a directed graph, track three states: unseen, on the current path, and finished. An edge back to a node on the current path is a cycle; an edge to a finished node is harmless.

## 11
F is the end of this branch; from there the search continues to E and C. Python limits recursion to about 1,000 frames, so for large grids or long chains use an explicit stack, a change worth mentioning before the interviewer asks about very big inputs.
