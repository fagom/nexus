# %% [lab] 30 | From raw to usable
# %%
import pandas as pd

raw = pd.DataFrame({
    "email": [" Ada@x.com", "lin@x.com ", "ada@x.com", None],
    "age": ["36", "n/a", "36", "29"],
    "joined": ["2025-01-05", "2025-02-30", "2025-01-05", "2025-03-01"],
})
raw.isna().sum(), raw.dtypes
# %%
pd.to_numeric(raw.age, errors="coerce"), pd.to_datetime(raw.joined, errors="coerce")
# %% [task] Clean the table
# Write `clean(df)`: strip and lowercase `email`, drop rows with no email, make `age` numeric and `joined`
# datetime (bad values become missing), then keep one row per email (the first) and reset the index.
# %% [starter]
def clean(df):
    return df
# %% [solution]
def clean(df):
    out = df.assign(email=df.email.str.strip().str.lower(),
                    age=pd.to_numeric(df.age, errors="coerce"),
                    joined=pd.to_datetime(df.joined, errors="coerce"))
    return out.dropna(subset=["email"]).drop_duplicates("email").reset_index(drop=True)
# %% [check]
out = clean(raw)
assert list(out.email) == ["ada@x.com", "lin@x.com"], list(out.email)
assert out.age.iloc[0] == 36 and pd.isna(out.age.iloc[1]), "n/a becomes missing"
assert pd.isna(out.joined.iloc[1]), "30 February is not a date"
assert raw.email.iloc[0] == " Ada@x.com", "Leave the input alone"
