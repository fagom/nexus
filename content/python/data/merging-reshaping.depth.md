## Join types

`merge` matches rows on keys. `inner` keeps matches only, `left` keeps every left row, `outer` keeps both sides. Every matching pair appears, so duplicate keys on both sides multiply rows. `indicator=True` adds a column saying where each row came from, and `validate` raises when the relationship is not what you claimed.

## Keys must agree

Types and formatting must match: the number 7 and the text `"007"` do not join. Missing keys in pandas match each other, unlike in SQL, so drop them first if that is not wanted. `merge_asof` joins each row to the nearest earlier row in time, which is how to attach "the price at the moment of the order" without using a later one.

## Stacking and reshaping

`concat` stacks frames by rows or columns, aligning by name. `melt` turns columns into rows; `pivot` does the reverse and fails on duplicate index and column pairs, where `pivot_table` aggregates them instead.

## Worked example: a join that cannot inflate

```python
import pandas as pd

def enrich(orders: pd.DataFrame, customers: pd.DataFrame) -> pd.DataFrame:
    out = orders.merge(
        customers[["customer_id", "segment"]],
        on="customer_id",
        how="left",
        validate="many_to_one",
        indicator=True,
    )
    unmatched = (out["_merge"] == "left_only").mean()
    if unmatched > 0.01:
        raise ValueError(f"{unmatched:.1%} of orders have no customer")
    assert len(out) == len(orders)
    return out.drop(columns="_merge").fillna({"segment": "unknown"})
```

`validate="many_to_one"` turns a duplicated customer record into an immediate error rather than doubled revenue. A left join keeps every order. The share of unmatched rows is measured and bounded, because a sudden rise usually means a broken upstream load. Only the needed columns are taken from the right, which avoids accidental name clashes and suffixes.

## Performance and checking

A merge builds a hash table over the keys and materialises a new frame, so peak memory includes both inputs and the output. Select needed columns first, and make key types equal and compact: integers or categories join faster than long strings. When many small lookups use the same table, `map` with a Series indexed by key is simpler than a merge and fails if the index is not unique. To check a join, look at a handful of unmatched keys rather than only counting them; a trailing space, a different identifier scheme or a late-arriving reference table each look different, and each has its own fix.

## Decisions and trade-offs

- **Inner or left?** Inner silently discards; left keeps and leaves gaps to handle.
- **Denormalise once or join on demand?** A wide table is convenient and repeats data that can go stale.
- **Current or historical attributes?** A customer's segment today may differ from the one when they ordered. Reports need to choose.
- **Join in the database** when both sides are there.

## How it fails

- Row multiplication from duplicate keys, the classic cause of inflated totals.
- Keys differing in type or whitespace, giving an empty result.
- Leaking future information into training data through a join that ignores time.
- A `concat` of frames with slightly different column names, producing half-empty columns.
- Memory exhaustion from an unintended many-to-many join.

## In production

State the expected cardinality of every join and enforce it. Compare row counts and key coverage before and after. Test with a duplicate and a missing key in the fixture, because those are what real data contains. Where a join attaches sensitive attributes, take only the columns the consumer is allowed to see: a convenient `merge` of the whole customer table spreads personal data into every downstream file.

## Debugging it

Check row counts before and after every join. More rows means a key is duplicated on a side you thought was unique; fewer means unmatched keys in an inner join. `indicator=True` shows where each row came from, and `validate` makes pandas raise when the expected relationship does not hold. Keys of different types, such as text and integer, never match.

## Testing it

Include a duplicated key, an unmatched key on each side and a missing key in the test data. Assert totals are preserved where they should be. When reshaping, round-trip from long to wide and back and compare.

## Interview follow-ups

**Left, inner or outer?** Decide what must not be lost. A left join keeps every row of the main table and exposes gaps as missing values.

**Long or wide?** Long form suits grouping and plotting; wide form suits reading and some models.

**Why can a pivot fail?** Two rows map to the same cell, so you have to say how to aggregate them with `pivot_table`.

## At larger sizes

A join needs memory for both inputs and the result at once, so select the columns you need and filter before joining, not after. When one side is small, such as a lookup table, keep it small and unique. Very large joins belong in a database or a distributed engine, where one key with a huge number of rows can overload a single worker; look at the distribution of keys before joining. Write down the grain of each table, meaning what one row stands for, because most wrong joins mix grains.

## Check yourself

You join orders to customers and the revenue total rises. Name the likely cause, the one line that would have caught it, and the fix if duplicates in the lookup table are legitimate history.
