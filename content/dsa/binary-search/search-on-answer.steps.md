## 1
With piles `[3, 6, 7, 11]`, a speed of `k` needs `sum(ceil(p / k))` hours, since you finish at most one pile per hour. There is no formula for the smallest `k` that fits in 8 hours. There is, however, a fast test for any guess, and that is all binary search needs: a range of candidates and a check.

## 2
The speed lies between 1 and 11, the largest pile, because anything faster gains nothing. If speed 4 finishes in time, 5 does too. This monotonic property must be true, or halving would discard valid answers. Look for wording such as “minimum capacity”, “smallest divisor” or “largest minimum distance”.

## 3
Speed 6 needs 1 + 1 + 2 + 2 = 6 hours, within 8. It works, but a slower speed might too, so set `hi` to it. In integer code, compute the ceiling as `(p + k - 1) // k`; floating-point division can round wrongly on very large values and give an answer that is off by one.

## 4
Speed 3 needs 1 + 2 + 3 + 4 = 10 hours, too slow. Then 3 and every speed below it fail, so `lo` moves past it. One failed check eliminated three candidates. Each check costs O(n) for n piles, and only about four checks are needed here instead of eleven.

## 5
Speed 5 needs 1 + 2 + 2 + 3 = 8 hours, exactly the limit, so it counts as feasible. Read the problem carefully: “within 8 hours” means `≤`. Keeping `hi` on a speed that is known to work means the final value needs no extra verification after the loop ends.

## 6
Speed 4 also takes 8 hours: 1 + 2 + 2 + 3. It works, so `hi` moves down to it. Speed 3 already failed, so the range is about to close. Notice that equal hour counts for 4 and 5 do not confuse the search, since it only asks whether the speed fits.

## 7
The answer is 4. The total cost is O(n log M), where M is the largest pile: for a million piles up to a billion, about 30 million simple operations, compared with up to 10¹⁵ for trying every speed. Write the feasibility check as its own function; it is the part worth testing.
