## 1
Suppose you get 100,000 queries over an array of 100,000 numbers. Adding each range again could cost ten billion operations. The array does not change between queries, so work done once can be reused. That is the signal for precomputation: many range questions over static data, where each answer is a sum, count or XOR.

## 2
For `[3, 4, -2, 5, 2]` the prefix array is `[0, 3, 7, 5, 10, 12]`. The leading 0 stands for the empty prefix and removes a special case for ranges starting at index 0. Building it is O(n), each query is one subtraction. If values change between queries, use a Fenwick tree instead.

## 3
The array may contain negative numbers, so a sliding window does not work: extending it does not always increase the sum. Instead, a subarray from i to r sums to 7 when `pre[r] - pre[i] = 7`. So count earlier prefixes equal to `running - 7`. Start the map with `{0: 1}` for subarrays beginning at index 0.

## 4
After reading 3 the running total is 3, and we ask how many earlier prefixes equal -4. None, so the answer stays 0. Then store that prefix 3 has occurred once. Query first, store second: storing first would let an empty subarray count itself when the target is 0.

## 5
Reading 4 makes the total 7, and 7 − 7 = 0 is in the map once, because of the starting entry. That is the subarray `[3, 4]`. Without `{0: 1}` it would be silently missed, which is the most common bug in this problem and worth testing with a match at the very start.

## 6
The -2 brings the total down to 5. We look for -2, which no prefix has had. Because totals can fall as well as rise, the same prefix value can appear several times, and each occurrence marks a different starting point. That is why the map stores counts and not just presence.

## 7
The total is 10, and 3 has been seen once, right after the first element. So the subarray after it, `[4, -2, 5]`, sums to 7, and the answer becomes 2. You never enumerate start positions; the map answers for all of them at once, in constant time.

## 8
The total is 12 and we look for 5, seen once, after the third element: the subarray `[5, 2]`. The answer is 3. Time O(n), memory O(n) for the prefix counts. The same template counts subarrays divisible by k, by storing `running % k`, or with equal numbers of zeros and ones.
