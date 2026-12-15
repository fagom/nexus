## Real costs and memory

Very fast and compact: a bit per member. Watch signed shifts, integer width and Python's unlimited integers, which behave differently. Clever expressions need a comment.

## Where it is used

Permission flags, Bloom filters, bitmap indexes, compression and protocol headers.

## A worked example

The two numbers that appear once while all others appear twice:

```python
def two_singles(a):
    x = 0
    for v in a:
        x ^= v
    low = x & -x                  # a bit where the two differ
    p = q = 0
    for v in a:
        if v & low: p ^= v
        else: q ^= v
    return p, q
```

For `[1, 2, 1, 3, 2, 5]`, the total is 3 ^ 5 = 6. Its lowest set bit is 2. Splitting by that bit separates 3 from 5, and each pair stays together, so each group reduces to one value.

## The toolbox

| Task | Expression |
|---|---|
| Test bit i | `x >> i & 1` |
| Set it | `x \| (1 << i)` |
| Clear it | `x & ~(1 << i)` |
| Toggle it | `x ^ (1 << i)` |
| Drop lowest set bit | `x & (x - 1)` |
| Keep lowest set bit | `x & -x` |
| Power of two | `x > 0 and x & (x - 1) == 0` |

## Sets as integers

With up to about 20 items, a set is a number. Union is `|`, intersection `&`, and `mask & (1 << i)` tests membership. Subset dynamic programming uses the mask as the index, giving O(2ⁿ × n) instead of O(n!).

## Common mistakes

- Operator precedence: `x & 1 == 0` means `x & (1 == 0)`. Add brackets.
- Assuming fixed width. Python integers are unbounded and `~x` is `-x - 1`; mask with `0xFFFFFFFF` to imitate 32 bits.
- Confusing `>>` with the logical shift of other languages.
- Using tricks where a clear expression would do.

## What interviewers probe

Explain the XOR properties before using them. Common questions are counting bits for every number up to n, `bits[i] = bits[i >> 1] + (i & 1)`, finding the missing number by XOR of indexes and values, and adding without `+` using XOR for the sum and AND shifted for the carry. In systems, bitmaps represent large sets compactly, permission flags pack into one integer and Bloom filters set several bits per item.

## Check yourself

**Why does `x & (x - 1)` clear the lowest set bit?** Subtracting one flips that bit to 0 and all bits below it to 1, and the AND removes them all.

**How much memory is a bitmap of a billion flags?** About 125 MB.

## Practice problems

1. **Single number.** XOR everything.
2. **Count set bits.** Clear the lowest bit until zero.
3. **Power of two.** One set bit and positive.
4. **Missing number** from 0 to n: XOR all indexes, values and n.
5. **Reverse the bits** of a 32-bit word: shift the result left and take the lowest bit of the input, 32 times.
6. **Sum without plus.** XOR gives the sum without carries, AND shifted left gives the carries; repeat until no carry. In Python, mask to 32 bits and convert back for negatives.
7. **Single number where others appear three times.** Count each bit position modulo 3.
8. **Subsets by bitmask,** for mask from 0 to 2ⁿ − 1.

Write the binary form of small examples next to the code; bit problems are much easier to see than to reason about in decimal. For 12, `1100`: `x & (x - 1)` gives `1000` and `x & -x` gives `0100`.

Test zero, one, all ones and, where signs matter, negative numbers. Then say what width you assume. An answer that is correct for Python's unbounded integers may loop for ever on a negative value in a shift-until-zero loop, because the sign bits never run out.

## Before you move on

Write the four-bit forms of 5, 6 and their XOR, AND and OR from memory.

## In one minute

XOR cancels pairs, and x and x minus one drops a bit.
