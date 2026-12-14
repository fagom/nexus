## Start by looking

`df.info()`, `describe()`, `isna().sum()`, `value_counts(dropna=False)` and `duplicated()` show what is actually there. Look at the odd values, not just the averages: negative ages, dates in the future and placeholders such as `-1`, `999` or `"N/A"` are data problems wearing valid types.

## Text

Normalise before comparing: strip spaces, apply `str.casefold()`, collapse repeated whitespace and normalise Unicode. Keep the original column; a cleaned copy can always be rebuilt, and an overwritten one cannot.

## Missing and duplicated

Missing values can be dropped, filled with a constant or statistic, carried forward, or left and handled by the model. The right choice depends on why they are missing. If high earners decline to state income, filling with the mean biases the result; adding a flag column preserves the information.

`drop_duplicates(subset=keys, keep="last")` needs a definition of "same" and a rule for which to keep, after sorting by something meaningful such as update time.

## Dates and numbers

Parse with an explicit format and decide the time zone. Thousands separators and currency symbols need removing before conversion, and `1.234` means different things in different countries.

## Worked example: cleaning contacts

```python
import pandas as pd

def clean(contacts: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    out = contacts.copy()
    out["email_clean"] = out["email"].astype("string").str.strip().str.casefold()
    valid = out["email_clean"].str.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+").fillna(False).astype(bool)
    rejected = out[~valid]
    kept = (out[valid]
            .sort_values("updated_at")
            .drop_duplicates("email_clean", keep="last"))
    return kept, rejected
```

The function returns what it rejected as well as what it kept, so nothing disappears without a trace. The newest record wins because the rows are sorted before duplicates are removed. The pattern is deliberately loose: it catches obvious rubbish, and only sending a message proves an address works. The input is copied, so calling this twice on the same frame gives the same result.

## Knowing whether it worked

A cleaning step needs checks on its output, not only its code. Assert what must now be true: keys are unique, required columns have no gaps, values fall in range, categories belong to a known set. Run these checks in the pipeline and fail or quarantine when they break. Keep a profile of each load, such as row count, share missing per column and the most common values, and compare it with previous loads; a column that was 2% empty and is now 40% empty is a broken producer, even though nothing raised an error. When a rule changes, rerun it over a saved sample and review the differences before applying it to history.

## Decisions and trade-offs

- **Fix at source or downstream?** Fixing the form or producer stops the problem; downstream cleaning is needed for history.
- **Strict or lenient?** Rejecting protects consumers and may block a whole load over a few rows. Quarantining bad rows is a middle way.
- **Impute or keep missing?** Imputation simplifies later code and invents data.
- **One pipeline or many?** Cleaning rules repeated in several reports drift apart.

## How it fails

- Filling missing values with zero, turning "unknown" into a real measurement.
- Deduplicating on a column that is not unique, deleting distinct people.
- Parsing `03/04/2026` with the wrong day and month order, plausibly.
- Cleaning the training data and not the data seen at prediction time.
- A rule that silently drops everything from a new country or format.

## In production

Make cleaning a versioned, tested step with the same code for training, reporting and serving. Record counts of rows changed and rejected per rule, and alert when a rate moves. Keep raw data unchanged so a rule can be corrected and replayed. Be careful with personal data: rejected-row files and logs contain it too, so they need the same access controls and deletion rules as the source.

## Debugging it

Keep the raw data unchanged and make cleaning a sequence of steps you can re-run. Count what each step changes or drops, and look at a sample of the affected rows. A step that silently discards a third of the data looks like success until someone checks the totals. Parsing dates with mixed formats is a frequent source of quietly swapped days and months, so state the format.

## Testing it

Write tests from the ugly values actually found: empty strings, "N/A", currency symbols, thousands separators, impossible dates. Check that running the cleaning twice gives the same result, and add assertions about the output, such as unique keys and allowed ranges, so bad input next month fails loudly.

## Interview follow-ups

**Drop or fill missing values?** It depends on why they are missing. Dropping biases the data if missingness is not random; filling invents values. Record which you did, and keep a flag if it may matter.

**Where should validation live?** As close to the source as possible, with the rejected rows kept and counted, not thrown away.

**What makes two records the same?** A decision about keys and normalisation, which should be written down.

Treat the rules as part of the product. Record the counts of rejected and repaired rows on every run and alert when they move sharply: that is how you learn that an upstream team changed a format.

## Check yourself

A column holds "1,200", "n/a", "" and " 45 ". Say what each should become and how you would report the ones you could not convert.
