## The idea

`pre[0] = 0` and `pre[i+1] = pre[i] + nums[i]`. Any contiguous sum is a difference of two prefixes. The same works for any operation with an inverse: XOR, counts of a character, or products without zeros.

## Why not a sliding window?

A window relies on the sum growing when it gets longer and shrinking when it gets shorter. **Negative numbers break that.** Prefix sums with a hash map don't care about signs.

## Variations

- **2-D prefix sums:** `S[r][c]` covers the rectangle from the origin; any rectangle is four lookups.
- **Difference arrays:** to add v to a whole range many times, add v at l and subtract it at r+1, then take one prefix pass.
- **Divisible by k:** store prefix remainders instead of prefixes.
- **Updates between queries:** a Fenwick tree or segment tree gives O(log n) for both.
