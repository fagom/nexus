## 1
### Inspect: count the gaps

Before cooking dal, you **pick over the lentils**: pebbles out, husks out, a quick rinse. Nobody enjoys it but everybody knows the meal is ruined without it. Real data arrives with the equivalent of pebbles: blank cells, "N/A" written four different ways, numbers stored as text, dates in two formats, names with stray spaces, the same customer entered twice. Analysts often say 60–80% of a data project is this cleaning. A model or a report built on dirty data gives wrong answers with great confidence, so cleaning is not a chore before the real work; it *is* the real work.

The caption: *"`df.isna().sum()` and `value_counts(dropna=False)`."* The picture shows one box: `raw`.

### A deliberately messy table

```python
import pandas as pd

raw = pd.DataFrame({
    "name":   [" Asha ", "BALA", "asha", None, "Chitra"],
    "amount": ["250", "₹300", "n/a", "275", "-5"],
    "date":   ["2026-01-05", "05/01/2026", "2026-01-07", "bad", "2026-01-09"],
    "city":   ["Pune", "pune ", "PUNE", "Delhi", None],
})
```

Look at it as a data detective. Problems visible by eye:

| Column | Problem |
|---|---|
| `name` | Stray spaces (`" Asha "`), inconsistent case (`BALA`, `asha`), a missing value; is `Asha` the same person as `asha`? |
| `amount` | All text! A `₹` symbol, `"n/a"`, and a negative `-5` that may be a refund or an error |
| `date` | Two formats (`2026-01-05` and `05/01/2026`, which is 5 January in India but 1 May in the US) and an invalid entry `"bad"` |
| `city` | `Pune`, `pune `, `PUNE` are really one city; one missing |

With five rows we can see this. With five million you need **counts**.

### Counting what's missing

```python
print(raw.isna().sum().to_dict())
# {'name': 1, 'amount': 0, 'date': 0, 'city': 1}
```

`isna()` returns a same-shaped table of True/False (True where the value is missing); `.sum()` adds the Trues per column. Watch for the trap in the output: `amount` shows **0 missing**, yet `"n/a"` is plainly a missing value. Pandas treats only real `None`/`NaN` as missing; the *text* `"n/a"` is just a string. This is why we also look at actual values:

```python
print(raw["city"].value_counts(dropna=False).to_dict())
# {'Pune': 1, 'pune ': 1, 'PUNE': 1, 'Delhi': 1, nan: 1}
```

`value_counts` lists each distinct value and its count; `dropna=False` includes the missing ones. Here it exposes that "Pune" appears as three different spellings (one with a trailing space), and that one city is missing. Run it on every categorical column; it finds typos, case differences, whitespace, placeholders like `"unknown"`, `"-"`, `"0"` or `"9999"`, and rare junk values.

### The inspection checklist

| Check | Tool |
|---|---|
| How many missing, per column | `df.isna().sum()`, or as a share: `df.isna().mean()` |
| Rows with any gap | `df[df.isna().any(axis=1)]` |
| Distinct values and spellings | `value_counts(dropna=False)`, `df["col"].unique()` |
| Types that don't match meaning | `df.dtypes`, `df.info()` |
| Numeric range sanity | `df.describe()`: a negative age, a price of 0, a quantity of 10⁶ |
| Duplicates | `df.duplicated().sum()` and `df.duplicated(subset=[...]).sum()` |
| Text hygiene | `df["name"].str.len()`, `.str.strip() != original` |
| Placeholder strings | `df.isin(["n/a", "NA", "null", "-", "", "?"]).sum()` |

### Missing-value markers: tell pandas when reading

The cheapest fix happens at load time:

```python
df = pd.read_csv("sales.csv", na_values=["n/a", "NA", "-", "?"], keep_default_na=True)
```

Now `"n/a"` becomes a real `NaN`, and `isna()` counts it. Pandas already treats `""`, `"NaN"`, `"null"`, `"NA"` as missing by default.

### Why missing data isn't just "empty"

Missing values come in kinds, and the kind decides the fix:

| Kind | Meaning | Example | Typical handling |
|---|---|---|---|
| **Missing completely at random** | No pattern | A sensor glitch | Drop rows or fill with a typical value |
| **Missing by design** | The field doesn't apply | `coupon_code` for orders with no coupon | Don't fill; the blank *is* the information (use a flag) |
| **Missing not at random** | Missing because of the value itself | High earners skipping the income question | Dangerous: filling hides bias; investigate |
| **Placeholder disguised as data** | `-1`, `0`, `9999`, `"unknown"` | Age `0` for "didn't say" | Convert to NaN first, then handle |

Always ask **why** it's missing before deciding what to do.

### Count, don't guess: a data-quality report

```python
def quality_report(df):
    return pd.DataFrame({
        "missing": df.isna().sum(),
        "missing_pct": (df.isna().mean() * 100).round(1),
        "distinct": df.nunique(),
        "dtype": df.dtypes.astype(str),
    })
print(quality_report(raw))
```

Running a function like this on every new dataset (and on the output of each cleaning step) makes problems visible and gives you something to assert on later.

### Reading the diagram

One box: `raw`. **The raw table is the starting state, untrusted; every later box is a transformation that earns trust, and nothing should be changed before you've measured what is wrong.** Say why `isna().sum()` can report zero missing values for a column that obviously contains "n/a".

### What an interviewer will push on

*"How do you start cleaning a new dataset?"* "I profile it first: shape, dtypes, `isna().sum()`, `value_counts(dropna=False)` on categorical columns, `describe()` for impossible ranges, and duplicate counts, looking especially for placeholders disguised as values, before deciding what to fix."

*"Why is missing data not simply something to drop?"* "The reason it's missing matters: dropping rows can bias the sample if the gaps aren't random, some blanks carry meaning, and some values like 0 or 'unknown' are hidden placeholders; I decide per column whether to drop, fill, flag or investigate."

> **New words**
> - **Data cleaning:** fixing errors and inconsistencies before analysis.
> - **Missing value (`NaN`, `None`):** a blank in the data.
> - **Placeholder:** a fake value standing for 'unknown' (0, -1, 'n/a').
> - **Profiling:** measuring data quality before changing it.
> - **`na_values`:** extra strings read as missing.
> - **`value_counts(dropna=False)`:** counts including missing values.
> - **Missing at random:** gaps with no pattern.
> - **Data-quality report:** a summary of gaps, types and distinct counts.

### Check yourself

**1. Why does `isna()` not catch the text "n/a"?**
It is an ordinary string; only real `None` or `NaN` count as missing, unless `na_values` is set.

**2. What does `value_counts(dropna=False)` reveal that `isna()` doesn't?**
The actual distinct values, including inconsistent spellings and placeholders.

## 2
### Convert: coerce bad values

The caption: *"Turn unparseable text into NaN and then decide."* The picture adds `parse types` and `dedupe`: `raw → parse types → dedupe`.

### The strategy: coerce, then decide

When a column should be numeric but contains junk, you have two choices: crash on the first bad value, or **convert what you can and mark the rest as missing**. The second lets you *count* the failures, inspect them, and decide what to do, instead of one bad cell stopping the whole job.

```python
raw["amount_num"] = pd.to_numeric(
    raw["amount"].str.replace("₹", "", regex=False),   # remove the currency symbol first
    errors="coerce",                                      # unparseable → NaN
)
print(raw["amount_num"].tolist())      # [250.0, 300.0, nan, 275.0, -5.0]
```

Step by step: `"250"` → 250.0; `"₹300"` → strip the symbol → 300.0; `"n/a"` can't be a number → `NaN`; `"275"` → 275.0; `"-5"` → -5.0. The `errors` options:

| `errors=` | Behaviour |
|---|---|
| `"raise"` (default) | Stop with an error at the first bad value |
| `"coerce"` | Replace bad values with `NaN` (or `NaT` for dates) |
| `"ignore"` (deprecated) | Leave the input untouched if anything fails |

**Always count what you coerced**, so you notice if a parsing rule is silently discarding half your data:

```python
bad = raw["amount_num"].isna() & raw["amount"].notna()
print(bad.sum(), raw.loc[bad, "amount"].tolist())      # 1 ['n/a']
```

### Text hygiene: `.str` methods

Most "different" values are the same value written untidily:

```python
raw["city_c"] = raw["city"].str.strip().str.title()
print(raw["city_c"].tolist())      # ['Pune', 'Pune', 'Pune', 'Delhi', nan]

raw["name_c"] = raw["name"].str.strip().str.title()
print(raw["name_c"].tolist())      # ['Asha', 'Bala', 'Asha', nan, 'Chitra']
```

`strip()` removes leading and trailing whitespace, `title()` (or `lower()`) normalises case, and now `Pune`, `pune ` and `PUNE` are one value, and `" Asha "` and `asha` are one name. The missing entries stay missing (the `.str` methods pass `NaN` through).

Other common text tools:

| Need | Tool |
|---|---|
| Replace characters | `.str.replace(",", "", regex=False)` |
| Regular-expression clean-up | `.str.replace(r"\s+", " ", regex=True)` (collapse runs of spaces) |
| Extract part | `.str.extract(r"(\d+)")` (first digit group) |
| Split | `.str.split(",", expand=True)` |
| Map synonyms | `.replace({"Bengaluru": "Bangalore", "Bombay": "Mumbai"})` |
| Remove accents / odd characters | `unicodedata.normalize` (standard library) applied with `.map` |

Cleaning is destructive, so **keep the raw column** and write the cleaned values to a new column (as above) until you're confident; it makes debugging easy.

### Dates

Dates stored as text sort alphabetically and can't be subtracted. Convert them:

```python
raw["d"] = pd.to_datetime(raw["date"], format="%Y-%m-%d", errors="coerce")
print(raw["d"].tolist())
# [Timestamp('2026-01-05 00:00:00'), NaT, Timestamp('2026-01-07 00:00:00'), NaT, Timestamp('2026-01-09 00:00:00')]
```

`NaT` ("not a time") is the date version of `NaN`. With the strict format `%Y-%m-%d`, `"05/01/2026"` and `"bad"` both failed, and we know exactly which rows to look at. Notice the safety of **naming the format**: without it, pandas guesses, and `"05/01/2026"` could be read as 1 May (month first) or 5 January (day first) depending on settings and values, a genuine source of silent errors. For data you know is day-first use `dayfirst=True`, or better, parse each known format explicitly:

```python
iso = pd.to_datetime(raw["date"], format="%Y-%m-%d", errors="coerce")
dmy = pd.to_datetime(raw["date"], format="%d/%m/%Y", errors="coerce")
raw["d"] = iso.fillna(dmy)           # take the first that parses
print(raw["d"].isna().sum())          # 1   only "bad" is left
```

Once you have real datetimes, `.dt.year`, `.dt.month`, `.dt.day_name()` and subtraction (`(end - start).dt.days`) work, and the time-series lesson builds on them. Mind **time zones**: store timestamps in UTC and convert for display.

### Choosing a type that fits

| Data | Good dtype | Why |
|---|---|---|
| Whole numbers that may have gaps | `Int64` (nullable) | Stays integer with `<NA>` |
| Money | Integer paise/cents, or `Decimal`, rarely `float` | Avoids float rounding (the values lesson's warning) |
| Few distinct labels (city, status) | `category` | Smaller and faster |
| Yes/No | `boolean` or `bool` | Not the strings "Y"/"N" |
| Identifiers (phone, pincode, order id) | **string**, not number | Leading zeros are real; you never average them |
| Dates | `datetime64` | Date arithmetic and resampling |

```python
s = pd.Series([1, None, 3], dtype="Int64")
print(s.tolist())                    # [1, <NA>, 3]    still integers
```

A common bug: pincode `"012345"` read as the number 12345 and the leading zero lost. Pass `dtype={"pincode": "string"}` to `read_csv`.

### Deciding what to do with the gaps

Now that bad values are `NaN`, choose per column:

| Option | Code | Use when |
|---|---|---|
| **Drop rows** with missing in key columns | `df.dropna(subset=["name"])` | The row is useless without that field, and the gaps are few |
| **Drop everything with any gap** | `df.dropna()` | Rarely: here it keeps only 2 of the 5 rows |
| **Fill with a constant** | `df["city"].fillna("Unknown")` | A label makes sense |
| **Fill with a statistic** | `df["amount"].fillna(df["amount"].median())` | Numeric, roughly random gaps; median resists outliers |
| **Forward/backward fill** | `df["price"].ffill()` | Ordered data (time series) where the last value persists |
| **Interpolate** | `df["temp"].interpolate()` | Smoothly changing measurements |
| **Add a flag, then fill** | `df["amount_missing"] = df["amount"].isna()` | The *fact* it was missing may predict something |
| **Leave it** | | Many methods ignore NaN; "missing" may be an honest answer |

```python
median = raw["amount_num"].median()        # 262.5   (of 250, 300, 275, -5 → sorted -5, 250, 275, 300 → mean of middle two)
print(raw["amount_num"].mean())            # 205.0   the -5 drags the mean down
raw["amount_f"] = raw["amount_num"].fillna(median)
print(raw["amount_f"].tolist())            # [250.0, 300.0, 262.5, 275.0, -5.0]
print(raw.dropna(subset=["name"]).shape, raw.dropna().shape)   # (4, 9) (2, 9)
```

Check the arithmetic: the four known amounts sorted are −5, 250, 275, 300; the median of an even count is the mean of the middle two, (250 + 275) ÷ 2 = 262.5. The mean is (250 + 300 + 275 − 5) ÷ 4 = 205. Notice how one odd value (−5) pulls the mean far from the others; the median is the more robust choice for filling. And `dropna()` with no arguments keeps only fully complete rows, here just two of five (the others each have a missing name, city or date), a stark reminder not to drop blindly.

**Never fill before you split** data for machine learning: computing the median on all rows leaks information from the test set into training. Fit the filler on training data only (the sklearn lesson's imputers and pipelines do this safely).

### Outliers and impossible values

The `-5` is a business question: a refund, or a typo? Rules:

```python
raw[raw["amount_num"] < 0].shape[0]               # 1   count suspicious values
raw["amount_num"].clip(lower=0).tolist()          # [250.0, 300.0, nan, 275.0, 0.0]   cap at 0 (changes the data!)
```

Prefer to **flag** (`raw["suspect"] = raw["amount_num"] < 0`) and confirm the rule with whoever owns the data, over silently changing it. Statistical tools (z-scores, the IQR rule: beyond 1.5 × the interquartile range from the quartiles) find unusual values, but whether they are *wrong* is a domain judgement.

### Reading the diagram

Three boxes: `raw`, `parse types` and `dedupe`. **The middle box is this step: text becomes numbers, dates and tidy labels, with failures turned into explicit missing values that can be counted, and only after that is it safe to deduplicate and fill.** Say what `errors="coerce"` does and why you should count the values it coerced.

### What an interviewer will push on

*"How do you convert a messy text column to numbers?"* "Strip symbols and whitespace with `.str.replace`, then `pd.to_numeric(errors='coerce')` so unparseable entries become NaN, count how many were coerced, and then decide whether to drop, fill or investigate them."

*"Mean or median for filling missing numeric values?"* "Usually the median, because outliers distort the mean; in the example one −5 pulls a mean of about 275 down to 205. I'd also consider a missing-indicator flag, and for ML I'd fit the fill value on the training split only to avoid leakage."

> **New words**
> - **`to_numeric` / `to_datetime`:** parse text into numbers / dates.
> - **`errors="coerce"`:** turn failures into NaN or NaT.
> - **`NaT`:** the missing-datetime marker.
> - **Normalise text:** make spellings, case and spacing consistent.
> - **Imputation:** filling missing values.
> - **Median:** the middle value; robust to outliers.
> - **Nullable dtype (`Int64`):** an integer type that holds `<NA>`.
> - **Data leakage:** test information influencing training.

### Check yourself

**1. What is the median of 250, 275, 300 and −5?**
262.5, the mean of the middle two values (250 and 275).

**2. Why store a pincode as text rather than a number?**
Leading zeros matter and you never do arithmetic on it.

## 3
### Dedupe: identity

The caption: *"`drop_duplicates(subset=[...], keep="last")`."* The picture's last box: `clean`.

### What is a duplicate?

Imagine a college registering students: Ravi fills the form on Monday, and again on Thursday because he wasn't sure it went through. Counting heads from the forms says 2 Ravis, and the class looks bigger than it is. In data, duplicates inflate counts, double revenue, skew averages, and break one-to-one joins. But a "duplicate" is **not one thing**; deciding what counts as the same entity is a **business decision about identity**.

| Kind | Example | Handling |
|---|---|---|
| **Exact duplicate rows** | Every column identical (a file loaded twice, a retry that wrote twice) | Drop all but one |
| **Same entity, different details** | Same `customer_id`, two rows with different emails and timestamps | Keep the **latest** (or merge fields) |
| **Different entity, similar-looking** | Two real customers named "A. Sharma" in Pune | Do **not** drop; the key must be a real identifier |
| **Near duplicates** | "Asha Rao" vs "Asha  Rao" vs "Aasha Rao" | Normalise first, then match; fuzzy matching for the rest |

### Finding them

```python
dup = pd.DataFrame({
    "id": [1, 1, 2, 3, 3],
    "v":  ["a", "b", "c", "d", "e"],
    "ts": [1, 2, 1, 1, 2],
})

print(dup.duplicated().sum())                    # 0     no fully identical rows
print(dup.duplicated("id").tolist())             # [False, True, False, False, True]
```

`duplicated()` marks a row True when an **earlier** row has the same values. With no arguments it compares every column and finds nothing (all five rows differ in `v`). With `subset` (here `"id"`), only that identifying key is compared, and now the second `id` 1 and the second `id` 3 are flagged. Choosing the **subset** is the identity decision: which columns together define "the same thing"?

Useful views while investigating:

```python
dup[dup.duplicated("id", keep=False)]            # show ALL the rows involved, not just the repeats
dup.groupby("id").size().loc[lambda s: s > 1]    # how many times each repeated key appears
```

`keep=False` marks every member of a duplicate group, which is what you want when you're reading them to understand what differs.

### Dropping them: `keep` decides who survives

```python
print(dup.drop_duplicates("id", keep="last"))
#    id  v  ts
# 1   1  b   2
# 2   2  c   1
# 4   3  e   2
```

| `keep=` | Survivor |
|---|---|
| `"first"` (default) | The earliest row in the *current order* |
| `"last"` | The last row in the current order |
| `False` | None: remove every row that has a duplicate (useful to isolate unique-only rows) |

**"First" and "last" mean position in the table, not time.** If the table isn't sorted by time, `keep="last"` may keep an older record. The robust pattern is to sort explicitly by the field that defines "latest", then drop:

```python
latest = (
    dup.sort_values("ts")                 # oldest first, newest last
       .drop_duplicates("id", keep="last")
)
print(latest)
#    id  v  ts
# 2   2  c   1
# 1   1  b   2
# 4   3  e   2
```

Same rows survive, now in sorted order; the logic ("newest timestamp per id") is explicit, and doesn't depend on how the file happened to be ordered. When *which* row to keep needs more judgement (prefer the row with the most non-missing fields, or combine them), use `groupby("id").agg(...)` or `groupby.first()` to merge field by field.

### Deduplicate after normalising

Duplicates hide behind inconsistent text, so **clean before you dedupe**:

```python
people["email_key"] = people["email"].str.strip().str.lower()
people = people.drop_duplicates("email_key", keep="last")
```

Run in the wrong order, `"Asha@x.com"` and `"asha@x.com "` look different and both survive. The pipeline is therefore: **parse types → normalise text → dedupe → fill gaps** (each step makes the next one reliable). Notice this is the order of the picture's boxes.

### Prove the result

After deduplicating, assert what must now be true:

```python
assert latest["id"].is_unique
assert len(latest) == dup["id"].nunique()      # one row per distinct id
print(len(dup) - len(latest), "rows removed")  # 2 rows removed
```

Also log how many rows each cleaning step removed or changed. A step that silently removes 40% of your data is a bug you want to see on day one, not discover in a quarterly report.

### Referential and sanity checks

Cleaning also covers rules that cross columns or tables:

| Check | Code |
|---|---|
| Value in an allowed set | `df["status"].isin({"paid", "pending", "refunded"}).all()` |
| Numeric range | `df["qty"].between(1, 1000).all()` |
| Date order | `(df["delivered"] >= df["ordered"]).all()` |
| Unique key | `df["order_id"].is_unique` |
| Foreign keys exist | `orders["customer_id"].isin(customers["id"]).all()` |
| No negative totals | `(df["total"] >= 0).all()` |

Wrap them as functions or tests so they run each time the data refreshes (the Python testing lesson applies to data, too; tools like Great Expectations and pandera formalise this).

### A cleaning pipeline in one place

```python
def clean_orders(raw: pd.DataFrame) -> pd.DataFrame:
    df = raw.copy()                                            # never mutate the caller's data
    df["name"] = df["name"].str.strip().str.title()
    df["city"] = df["city"].str.strip().str.title()
    df["amount"] = pd.to_numeric(
        df["amount"].str.replace("₹", "", regex=False), errors="coerce"
    )
    df["date"] = pd.to_datetime(df["date"], format="%Y-%m-%d", errors="coerce")
    df["suspect"] = df["amount"] < 0
    df = df.dropna(subset=["name"])
    return df.reset_index(drop=True)

clean = clean_orders(raw[["name", "amount", "date", "city"]])
print(clean.shape)             # (4, 5)    four rows kept: the nameless row was dropped; one new flag column
```

Five original rows, minus the one with no name, gives four, and the new `suspect` column makes five columns. A **function** (rather than a notebook of ad-hoc cells) means you can re-run it on tomorrow's file, test it on a tiny example, and review changes in version control.

### Principles

1. **Measure before and after**: row counts, null counts, distinct counts
2. **Never overwrite raw data**: keep the original file or column
3. **Make rules explicit** (and agreed with the data owner), not buried in a one-off edit
4. **Prefer flagging to deleting** when unsure
5. **Make it repeatable**: one function or script, same output every time
6. **Fix at the source when possible**: a form validation rule beats a nightly scrub

### The whole answer, in one minute

> "I clean in stages. First I profile: `isna().sum()`, `value_counts(dropna=False)`, `describe` and `duplicated` counts, hunting for placeholders like 'n/a' or 0 that hide missing data. Then I convert types, stripping symbols and using `to_numeric` and `to_datetime` with `errors='coerce'` and explicit formats so failures become countable NaN or NaT, and I normalise text with `strip`, `lower` or `title`. Next I deduplicate on a well-chosen subset that defines identity, sorting by timestamp and using `keep='last'` so the newest record survives, and I do this after normalising text. Finally I decide per column whether to drop, fill with a median or constant, flag or leave gaps, remembering to fit fill values on training data only, then assert the invariants (unique keys, ranges, valid categories), log how many rows each step changed, keep the raw data and package it all as a repeatable function."

### Reading the diagram

Four boxes: `raw`, `parse types`, `dedupe` and `clean`. **The order of the boxes is the order of the work: types and text are normalised first so that equal things look equal, duplicates are then removed on a deliberate identity key, and the final box is a table you have verified rather than assumed.** Say why you must normalise text before calling `drop_duplicates`.

### What an interviewer will push on

*"How do you remove duplicates and keep the latest record?"* "Decide the identity columns, sort by the timestamp that defines latest, then `drop_duplicates(subset=keys, keep='last')`, because first and last refer to row position, not time; then assert the key is unique and log how many rows were removed."

*"What's the danger in dropping duplicates blindly?"* "Rows that look alike may be different real entities, so a weak key like a name destroys real data, and rows that are the same entity may differ in fields I'd lose; so I pick a genuine identifier, inspect the groups with `keep=False` first, and sometimes merge fields instead of discarding rows."

> **New words**
> - **Duplicate:** a row representing the same entity as another.
> - **`duplicated` / `drop_duplicates`:** flag / remove duplicates.
> - **`subset`:** the columns that define identity.
> - **`keep`:** which duplicate survives.
> - **Normalisation:** making equivalent values textually identical.
> - **Invariant:** a condition that must always hold after cleaning.
> - **Fuzzy matching:** matching near-identical strings.
> - **Idempotent pipeline:** safe to re-run with the same result.

### Check yourself

**1. What does `keep="last"` mean if the table isn't sorted by time?**
It keeps the last row by position, which may not be the newest record; sort first.

**2. Why dedupe after normalising text?**
Otherwise equal values with different case or spacing look distinct and survive.
