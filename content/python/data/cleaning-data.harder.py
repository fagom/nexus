# %% [task] Harder: keep the newest, keep the rejects
# Write `dedupe(df)` with columns `email` and `updated` (ISO dates). Compare e-mails ignoring case and
# spaces, keep the newest row for each, and return `(kept, rejected)` where rejected rows have a missing
# or `@`-less e-mail.
# %% [starter]
def dedupe(df):
    return df.drop_duplicates("email"), df.iloc[0:0]
# %% [solution]
def dedupe(df):
    key = df["email"].astype("string").str.strip().str.casefold()
    valid = key.str.contains("@", regex=False).fillna(False).astype(bool)
    kept = df[valid].assign(email=key[valid]).sort_values("updated").drop_duplicates("email", keep="last")
    return kept, df[~valid]
# %% [check]
import pandas as pd
df = pd.DataFrame({"email": [" A@x.io", "a@x.io ", None, "nope", "b@x.io"],
                   "updated": ["2026-02-01", "2026-01-01", "2026-01-01", "2026-01-01", "2026-01-05"]})
kept, rejected = dedupe(df)
got = dict(zip(kept["email"], kept["updated"]))
assert got == {"a@x.io": "2026-02-01", "b@x.io": "2026-01-05"}, got
assert len(rejected) == 2
