## 1
`isna().sum()` shows missing values per column, and `value_counts(dropna=False)` reveals disguised ones such as `"N/A"`, `"-"` or `0` used as a placeholder. Decide per column whether to drop, fill or keep them, and record why, since filling with a mean changes the spread.

## 2
`pd.to_numeric(df.price, errors="coerce")` turns `"12,5"` or `"free"` into NaN instead of failing. Count how many became NaN before and after. A silent 30% loss usually means a format problem, such as thousands separators, that you should fix rather than discard.

## 3
Exact duplicates are easy; the hard part is deciding what identifies a record. With `subset=["email"]` and `keep="last"`, the newest row per email survives, provided you sorted by date first. Normalise case and spaces before comparing, or near duplicates will slip through.
