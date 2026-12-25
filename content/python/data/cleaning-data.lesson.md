---
title: Sorting the lentils
level: intermediate
minutes: 12
summary: "Before cooking dal, you pick out the stones. Nobody likes it, and everyone knows the meal is ruined without. Missing values, spelling variants, dates that lie. In the right order."
outcomes:
  - Handle missing values on purpose
  - Turn text into numbers and dates without silent errors
  - Unify spellings
  - Recognise real duplicates
key_points:
  - First ask why something's missing, then decide.
  - "errors='coerce' makes gaps out of rubbish. Always count them afterwards."
  - Never let pandas guess with dates. Give the format.
  - Clean first, then look for duplicates.
  - The raw data stays untouched. Cleaning is a script, not handiwork.
references:
  - {kind: docs, title: "Working with missing data", url: "https://pandas.pydata.org/docs/user_guide/missing_data.html", source: pandas, minutes: 15, why: "What NA is, and how to fill and drop."}
  - {kind: docs, title: "Working with text data", url: "https://pandas.pydata.org/docs/user_guide/text.html", source: pandas, minutes: 15, why: "Everything behind .str, including regular expressions."}
  - {kind: paper, title: "Tidy Data", url: "https://vita.had.co.nz/papers/tidy-data.pdf", source: Hadley Wickham, minutes: 45, why: "The classic. What a tidy table is, and the five most common ways of being untidy."}
interview:
  - q: How do you handle missing values?
    level: intermediate
    a: "First the reason. Is it missing by chance, because it doesn't apply, or because something's broken? For doesn't apply, I keep the gap or use a category of its own. Chance and rare, I leave the rows out or fill with the median, and add a column that says that it was filled, since missing itself is often a signal. For a model, I learn the fill value only from the training data. What I don't do is fill everything with zero, as zero is a value."
  - q: How do you make sure the cleaning is still right next month?
    level: intermediate
    a: "It's a script that goes from raw to clean, and I never overwrite the raw data. After every step I check assumptions, the ID is unique, prices are positive, at most two percent couldn't be converted, the row count is plausible. If one fails, it stops, rather than silently passing on bad data. For regular pipelines I use a tool such as pandera or dbt tests."
---
Before you cook lentils, you spread them out on a plate. Stones out, husks out, rinse. Nobody enjoys it. Everyone knows what happens if you leave it out.

Real data looks like this:

```python
import pandas as pd

raw = pd.DataFrame({
    "id":    ["1", "2", "2", "3", "4"],
    "city":  ["Mumbai", " mumbai", "Mumbai ", "Pune", "n/a"],
    "price": ["₹1,200", "950", "950", "unknown", "40"],
    "date":  ["05/01/2026", "06/01/2026", "06/01/2026", "07/01/2026", "31/02/2026"],
})
```

Five rows, and it contains nearly everything that occurs in practice.

## 1. What's missing, and why?

```python
raw.isna().sum()                               # all 0. Really?
raw = raw.replace({"n/a": pd.NA, "": pd.NA})   # they were in disguise
raw["city"].isna().sum()                       # 1
```

`"n/a"`, `"-"`, `"unknown"`, `999`, `1900-01-01`: gaps like to disguise themselves as values. (With `read_csv`, there's `na_values=["n/a", "-"]` for that.)

And then the question that decides everything: **why?**

:::compare
title: What to do depends on the reason
tabs:
  - label: Doesn't apply
    text: |
      "Date of cancellation" is empty because nobody cancelled. **Leave the gap.** It is the information.
  - label: Forgotten
    text: |
      Rare and by chance. Leave out the rows, or fill with something harmless (median, "unknown"). And note that it was filled:

      ```python
      df["age_missing"] = df["age"].isna()
      df["age"] = df["age"].fillna(df["age"].median())
      ```
  - label: Broken
    text: |
      From March on, *all* are missing. A sensor failed, a form was changed. **Don't fill.** Find the cause.
  - label: Never just like that
    text: |
      `df.fillna(0)`. A temperature of 0, a price of 0, an age of 0 aren't "nothing" but wrong statements. The average then goes down, and nobody knows why.
:::

## 2. Text to numbers

```python
raw["price"].astype(float)              # ValueError: could not convert string to float

p = raw["price"].str.replace(r"[₹,\s]", "", regex=True)
raw["price"] = pd.to_numeric(p, errors="coerce")
raw["price"].tolist()                   # [1200.0, 950.0, 950.0, nan, 40.0]
```

`errors="coerce"` turns everything unreadable into a gap. That's practical and dangerous: **always count what was lost.**

```python
lost = raw.loc[raw["price"].isna(), "id"]
len(lost)                               # 1: number 3
```

If it's 3 out of 10,000, carry on. If it's 4,000, the comma was perhaps a decimal comma.

## 3. Dates lie

`05/01/2026`. 5 January or 1 May? In India the former, in the USA the latter. pandas can't know. If you let it guess, something always comes out, only sometimes something wrong.

```python
raw["date"] = pd.to_datetime(raw["date"], format="%d/%m/%Y", errors="coerce")
raw["date"].isna().sum()                # 1: there's no 31 February
```

:::note
kind: warning
title: "dayfirst=True isn't a solution"
text: "With `format=\"mixed\", dayfirst=True`, pandas reads `05/01/2026` correctly as 5 January. But then it also turns `2026-01-05` into **1 May**! Tried out with pandas 3.1. Mixed formats? Split them by pattern, and give each group its own `format`."
:::

:::quiz
questions:
  - q: "In a column with dates, no day is ever greater than 12, but some months are. What does it tell you?"
    options: ["Day and month have been swapped", "Pure chance", "Data is missing", "Nothing"]
    answer: 1
    why: "Months greater than 12 don't exist. So what you take for the month is the day. A quick check: `df[\"date\"].dt.day.max()` should be 31."
  - q: "After `to_numeric(errors=\"coerce\")`, 38% of the values are missing. What do you do?"
    options: ["Fill with the median", "Delete the rows", "Look at the values that were lost, before anything else", "Carry on"]
    answer: 3
    why: "`raw.loc[p_num.isna(), \"price\"].value_counts().head()`. Usually it's one single pattern, repaired in one line."
:::

## 4. One spelling

```python
raw["city"] = raw["city"].str.strip().str.title()
raw["city"].value_counts()              # Mumbai 3, Pune 1
```

Trim, one case, then translate the known variants: `.replace({"Bombay": "Mumbai"})`. For "Banglore", "Bengaluru" and "Bangalore", you need such a list. Write it down in the script, that's knowledge about your data.

## 5. Now the duplicates

Why only now? **Before** the cleaning, `" mumbai"` and `"Mumbai "` were different.

```python
raw.duplicated().sum()                          # exactly the same rows: 1
clean = raw.drop_duplicates(subset=["id"], keep="last")
len(clean)                                      # 4
```

:::slides
title: What's a duplicate?
frames:
  - title: "Completely the same"
    text: "Exported twice. Away with it."
    viz:
      - {type: table, rows: ["r1", "r2"], cols: [id, city, price], cells: [[2, Mumbai, 950], [2, Mumbai, 950]], tones: {"1,0": bad, "1,1": bad, "1,2": bad}}
  - title: "Same ID, different content"
    text: "A correction, or two people? **Think, before you throw away.** Usually the newest counts: sort by time, `keep=\"last\"`."
    viz:
      - {type: table, rows: ["Mon", "Thu"], cols: [id, city, price], cells: [[2, Mumbai, 950], [2, Pune, 990]], tones: {"1,1": active, "1,2": active}}
  - title: "Same content, different ID"
    text: "Two people each bought a chai. **Not** a duplicate, although it looks like one."
    viz:
      - {type: table, rows: ["r1", "r2"], cols: [id, city, price], cells: [[7, Pune, 15], [8, Pune, 15]], tones: {"0,0": found, "1,0": found}}
:::

The question's always: *which columns make a row unique?* If you can't answer that, ask someone who knows the data.

:::order
prompt: "The order of cleaning"
items:
  - "Copy or leave the raw data untouched"
  - "Unmask disguised gaps"
  - "Unify text (spaces, upper and lower case)"
  - "Convert types, and count what was lost"
  - "Remove duplicates"
  - "Decide on the gaps, last"
why: "Each step makes the next possible. If you fill gaps first, you hide that a conversion has gone wrong."
:::

## Check that it stays right

```python
assert clean["id"].is_unique
assert (clean["price"].dropna() > 0).all()
assert clean["price"].isna().mean() < 0.3
```

Three lines that shout when next month's file looks different.

:::sort
prompt: Clean up or ask?
buckets: [Clean up, Ask first]
items:
  - {text: "Spaces around names", into: Clean up, why: "Harmless and unambiguous."}
  - {text: "Orders with a negative amount", into: Ask first, why: "Probably refunds. Deleting would falsify the turnover."}
  - {text: "An age of 214", into: Ask first, why: "Typo, or months? As a gap, if nobody knows."}
  - {text: "`Yes`, `yes`, `Y`, `1`", into: Clean up, why: "A small table for translating."}
:::

:::video
youtube_id: bDhvCp3_lYw
title: "Data Cleaning in Pandas"
channel: Alex The Analyst
minutes: 38
why: "Takes a messy customer list and cleans it column by column."
:::

:::think
prompt: |
  In a column "salary", 20% are missing. You fill with the median and train a model that predicts whether someone pays back a loan. Why might the fact **that** it's missing be the most important piece of information? What do you do?
answer: |
  People don't leave out their salary by chance. Perhaps they've just lost their job, or are self-employed. Among those without an answer, more might not pay back. By filling in the median, you make them look like perfectly average earners, and the signal's gone.

  So keep both:

  ```python
  df["salary_missing"] = df["salary"].isna().astype(int)
  df["salary"] = df["salary"].fillna(train_median)
  ```

  - `train_median` calculated **only from the training data**. Otherwise information from the test flows in (more on that in the scikit-learn lesson).
  - Some models (`HistGradientBoosting`, XGBoost) can deal with gaps themselves and learn which side they belong to. Then don't fill at all.

  And a look beyond the technique: is it **fair and allowed** to reject someone because they haven't answered a question? If the form said "optional", then hardly. That a model finds something useful doesn't mean that you may use it.
:::
