## 1
The input is `[-1, 0, 1, 2, -1, -4]`, and sorting it gives `[-4, -1, -1, 0, 1, 2]`. Sorting costs O(n log n), which is small next to the O(n²) search that follows. It buys two things: you can steer two pointers by comparing the sum with zero, and equal values sit side by side, so duplicate triples are easy to skip without a set.

## 2
Fix the first value at -4. Now the job is a two-sum: find two numbers to its right that add to 4. With `l` on -1 and `r` on 2 the total is -3, below zero. The only way to raise it is a larger left value, because `r` is already at the largest. So `l` moves right, and that -1 can never pair with -4.

## 3
`l` now sits on the second -1, so the total is still -4 + -1 + 2 = -3. We could skip equal values here, but it is not required: nothing is recorded on a miss, so duplicates cannot create repeated answers yet. The rule stays the same, too small means advance `l`. Each move permanently discards one candidate, which is why the inner scan is linear.

## 4
With `l` on 0 the total is -4 + 0 + 2 = -2, still short. Notice that we never move `r` while the sum is below zero: making the right value smaller would only push the total further down. This one-way reasoning is what sortedness gives you, and it is what an interviewer wants you to say out loud.

## 5
With `l` on 1 the total is -4 + 1 + 2 = -1. One more step makes the pointers meet, so no pair completes -4. In fact, once the two largest values cannot reach the target, you can stop this round early. Small prunes like this do not change the O(n²) bound but cut real work.

## 6
The first value is now -1. `l` takes the other -1 and `r` takes 2, giving zero, so `[-1, -1, 2]` is the first answer. After recording it, move **both** pointers: with one value fixed and one changed, the third is forced, so keeping either cannot produce a new triple. Then step past any copies of the values just used.

## 7
Now `l` is on 0 and `r` on 1: -1 + 0 + 1 = 0, a second answer, `[-1, 0, 1]`. The same first value can lead to several triples, so the scan continues until the pointers cross instead of stopping at the first hit. Returning early here is a common bug that loses answers.

## 8
The next position in the outer loop holds -1 again. Every triple that starts with it was already found when we fixed the first -1, so skip it with `if i > 0 and a[i] == a[i-1]: continue`. Compare with the previous element, not the next one, or you would wrongly reject `[-1, -1, 2]`, which needs both copies.

## 9
With 0 fixed, `l` and `r` point at 1 and 2 and the total is 3, too big, so `r` moves left and the pointers meet. When the fixed value is above zero you can stop entirely, since three positive numbers cannot sum to zero. Overall: n rounds of a linear scan, O(n²) time and O(1) extra space besides the sort and output.
