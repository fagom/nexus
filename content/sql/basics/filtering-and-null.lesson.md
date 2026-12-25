---
title: Filters, and the unknown
level: beginner
minutes: 12
summary: NULL means "I don't know". Once you take that literally, its odd behaviour makes sense, and one of the most common SQL bugs disappears.
outcomes:
  - Filter with IN, BETWEEN, LIKE and combinations of them
  - Predict what a comparison with NULL returns
  - Avoid the traps with NOT IN and with "not equal"
key_points:
  - NULL means unknown. Comparing anything with it gives unknown, and not true or false.
  - WHERE keeps only rows whose condition is true. Unknown is thrown out.
  - Use IS NULL and IS DISTINCT FROM, never = NULL.
  - NOT IN with a NULL in the list returns nothing at all. NOT EXISTS is safer.
references:
  - {kind: docs, title: Comparison functions and operators, url: "https://www.postgresql.org/docs/current/functions-comparison.html", source: PostgreSQL docs, minutes: 7, why: "The exact rules, including IS DISTINCT FROM."}
  - {kind: article, title: Three-valued logic, url: "https://modern-sql.com/concept/three-valued-logic", source: Modern SQL, minutes: 12, why: "The clearest explanation of true, false and unknown, with every consequence."}
  - {kind: article, title: "Don't do this", url: "https://wiki.postgresql.org/wiki/Don%27t_Do_This", source: PostgreSQL wiki, minutes: 18, why: "A list of common mistakes from the community. NOT IN and BETWEEN with timestamps are both on it."}
interview:
  - q: A query with WHERE city <> 'Pune' is missing customers. Why?
    level: beginner
    a: Customers without a city are missing. For them the comparison gives unknown, and WHERE keeps only true. Depending on what's wanted, use city IS DISTINCT FROM 'Pune' or add OR city IS NULL.
  - q: What's the difference between COUNT(*) and COUNT(city)?
    level: beginner
    a: COUNT(*) counts rows. COUNT(city) counts rows in which city isn't NULL. The difference between the two is the number of missing values, which makes for a quick check of data quality.
---
A colleague asks: "Is the new neighbour older than forty?" You've never seen them. You don't answer yes. You don't answer no. You say: "I don't know."

SQL has exactly this third answer. It's called **NULL**, and it causes more wrong reports than any other word in the language.

## The everyday filters

First the easy part. These four cover most of it:

```sql
WHERE status IN ('paid', 'open')            -- one of several
WHERE price BETWEEN 4 AND 24                -- both ends included
WHERE name LIKE 'No%'                       -- starts with No
WHERE name ILIKE '%pot%'                    -- contains pot, in any case (Postgres)
```

In `LIKE`, `%` stands for any number of characters and `_` for exactly one.

:::note
kind: warning
title: BETWEEN and points in time
text: |
  `ordered_at BETWEEN '2026-03-01' AND '2026-03-31'` loses nearly the whole of the last day. `'2026-03-31'` means midnight at the **start** of the 31st. Write it half-open, and it's right for every month: `ordered_at >= '2026-03-01' AND ordered_at < '2026-04-01'`.
:::

## The third answer

Our customers: Asha and Divya from Pune, Ben from Leeds, Emil from Oslo. And Chen, whose city we don't know. Now the question: "Who does **not** live in Pune?"

```sql
SELECT name FROM customers WHERE city <> 'Pune';
```

```text
 name
------
 Ben
 Emil
```

Chen is missing. That isn't a fault. Does Chen live in Pune? Unknown. And `WHERE` lets only those rows through for which the answer is a clear **true**.

:::slides
title: Row by row through WHERE city <> 'Pune'
frames:
  - title: Clear cases
    text: "Pune isn't different from Pune: false. Leeds is: true. Only true gets through."
    viz:
      - type: table
        cols: [name, city, "city <> 'Pune'", "stays?"]
        cells: [[Asha, Pune, "false", "no"], [Ben, Leeds, "true", "yes"], [Chen, "NULL", "", ""], [Divya, Pune, "", ""], [Emil, Oslo, "", ""]]
        tones: {"0,2": bad, "1,2": found, "1,3": found}
  - title: The unclear case
    text: "NULL <> 'Pune' isn't true and isn't false. It's NULL: unknown."
    viz:
      - type: table
        cols: [name, city, "city <> 'Pune'", "stays?"]
        cells: [[Asha, Pune, "false", "no"], [Ben, Leeds, "true", "yes"], [Chen, "NULL", "NULL", "no"], [Divya, Pune, "", ""], [Emil, Oslo, "", ""]]
        tones: {"2,1": amber, "2,2": amber}
  - title: The result
    text: "Two rows. Chen also doesn't appear in the opposite question, city = 'Pune'. Both queries together return four of five customers."
    viz:
      - type: table
        cols: [name, city, "city <> 'Pune'", "stays?"]
        cells: [[Asha, Pune, "false", "no"], [Ben, Leeds, "true", "yes"], [Chen, "NULL", "NULL", "no"], [Divya, Pune, "false", "no"], [Emil, Oslo, "true", "yes"]]
        tones: {"1,3": found, "4,3": found, "2,3": amber}
:::

If you want Chen included, say so:

```sql
WHERE city IS DISTINCT FROM 'Pune'      -- treats NULL like an ordinary value
WHERE city IS NULL                      -- only those without a city
```

`city = NULL` never finds anything, by the way. "Is this unknown thing equal to that unknown thing?" Who knows?

## Calculating with the unknown

It's logical if you replace NULL with "I don't know" in your head:

| Expression | Result | In words |
|---|---|---|
| `NULL = NULL` | NULL | Two unknowns. The same? No idea. |
| `true OR NULL` | true | One half is true, and that's enough |
| `false OR NULL` | NULL | Now it depends on the unknown half |
| `5 + NULL` | NULL | Five and something |

`COALESCE(city, 'unknown')` returns the first value that isn't NULL. Good for display. `COUNT(city)`, `SUM` and `AVG` skip NULLs. For our customers `COUNT(*)` gives 5 and `COUNT(city)` gives 4.

## The trap that returns nothing

"Which products have never been ordered?" It reads like this:

```sql
SELECT name FROM products
WHERE id NOT IN (SELECT product_id FROM order_items);
```

It works until `product_id` is NULL in a single row. Then the result is **empty**. Always. No error message.

:::think
prompt: |
  Why does `5 NOT IN (1, 2, NULL)` give no clear "true"? Say it in words.
answer: |
  The question is: "Is 5 different from 1, **and** from 2, **and** from something unknown?" The first two are true. For the third the answer is "I don't know", because the unknown thing could be a 5. True and true and unknown makes unknown, and `WHERE` throws the row out. That goes for every row, so nothing's left.
:::

The safe version asks: "does a matching row exist?" That's always a clear yes or no:

```sql
SELECT p.name FROM products p
WHERE NOT EXISTS (
  SELECT 1 FROM order_items i WHERE i.product_id = p.id
);
```

:::sort
prompt: Which rows does WHERE keep?
buckets: [Kept, Thrown out]
items:
  - {text: "city = NULL, for a customer without a city", into: Thrown out, why: "A comparison with NULL gives unknown, even for NULL itself."}
  - {text: "city IS NULL, for a customer without a city", into: Kept, why: "IS NULL is the right question and gives a clear true."}
  - {text: "city IS DISTINCT FROM 'Pune', for a customer without a city", into: Kept, why: "This operator treats NULL like a value, and it's different from Pune."}
  - {text: "price > 10 OR price IS NULL, for a product without a price", into: Kept, why: "The first half is unknown, the second is true. One true is enough for OR."}
  - {text: "NOT (city = 'Pune'), for a customer without a city", into: Thrown out, why: "Not unknown is still unknown."}
:::

## Fewer NULLs is a decision

The best way to deal with NULL is not to let it in where it has no meaning. Every order has a customer, so the column is `NOT NULL`. For the city it makes sense: not everybody tells you theirs. When you design a table, the question for each column is: "Can this really be unknown?"

:::quiz
questions:
  - q: "100 customers. city = 'Pune' finds 30, city <> 'Pune' finds 55. What's true of the other 15?"
    options: ["The index is damaged", "They live in several cities", "Their city is NULL", "They were deleted in the meantime"]
    answer: 3
    why: For them, both comparisons give unknown. Neither the question nor its opposite catches them.
  - q: "Which one finds all orders from March 2026, including the last evening?"
    options: ["ordered_at BETWEEN '2026-03-01' AND '2026-03-31'", "ordered_at >= '2026-03-01' AND ordered_at < '2026-04-01'", "ordered_at LIKE '2026-03%'", "ordered_at <= '2026-03-31'"]
    answer: 2
    why: Half-open, from the first moment of March to just before the first moment of April. LIKE is meant for text, and the others lose the 31st or include February.
:::
