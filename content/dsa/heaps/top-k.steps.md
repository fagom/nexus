## 1
You want the three largest of `[5, 1, 9, 3, 7, 8, 2]`, and in real systems the stream may never end. A heap limited to k items holds the best seen so far. It is a min-heap on purpose: the item you need to find quickly is the weakest winner, the one a newcomer must beat.

## 2
5 goes in. While the heap has fewer than k items, everything is accepted, because anything is currently in the top three. The heap stores at most three values however long the stream is, so memory is O(k): three slots for a billion events if that is what you ask for.

## 3
1 is accepted too, and it becomes the root because it is the smallest of the winners. Its place is precarious. In Python use `heapq.heappush` while the size is below k, and afterwards `heapq.heappushpop` or `heapreplace`, which do the removal and insertion in one sift.

## 4
9 fills the third slot, and the heap is now full: {1, 5, 9}. From here on, each new value needs one comparison with the root. If it is not larger, it cannot belong in the top three, and you discard it in constant time without touching the structure.

## 5
3 is larger than the root 1, so 1 is evicted and 3 enters, leaving {3, 5, 9}. The new root is 3. An evicted value can never return to the top three, because later arrivals only raise the bar. That is why forgetting it is safe.

## 6
7 beats 3, giving {5, 7, 9}. The replacement costs O(log k), just a couple of comparisons here. For the largest words by frequency, push `(count, word)` pairs, and think about how ties should be broken, because tuple comparison will look at the word next.

## 7
8 beats 5, so the winners are {7, 8, 9}. Sorting the whole input would have produced the same three but needed every value in memory and O(n log n) time. The heap does O(n log k), which matters when n is huge and k is small.

## 8
2 is smaller than the root 7, so it is ignored. Most items in a long stream end this way, so the typical cost is close to one comparison each. For the k smallest, flip the idea: keep a max-heap of size k and evict the largest.

## 9
The root, 7, is the third largest, and the heap holds the top three in no particular order; sort them if order matters. When all data fits in memory and you need it once, quickselect averages O(n), worth mentioning as the alternative with its O(n²) worst case.
