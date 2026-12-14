## 1
A dictionary of equal-length lists becomes columns. `read_csv` guesses types, so pass `dtype` for identifiers, or a code such as `007` loses its zeroes, and `parse_dates` for timestamps. For large files, read only the columns you need with `usecols`.

## 2
`head` shows sample rows, `dtypes` shows that a number column was read as text, and `describe` reveals impossible minimums and maximums. A minute here prevents hours later. Also check `df.shape` and whether the key you expect to be unique really is.

## 3
The multiplication happens on whole columns in compiled code, with rows matched by index. It is far faster than looping with `iterrows`, which builds a Series for every row. If you find yourself writing a loop, look for a vectorised method or `np.where` first.
