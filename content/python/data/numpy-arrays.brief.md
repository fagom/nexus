### What this is about
NumPy applies one operation to a whole array, far faster than a Python loop. You standardise columns, a step before most machine learning.

### What you need to know
- `axis=0` works down the rows, giving one result per **column**.
- A slice is a **view** that shares data; picking with a list makes a **copy**.
- **Standardising**: subtract the mean, divide by the standard deviation.
- Dividing by zero gives `nan`; `np.where` avoids it.

### What you'll do
Run the first cells and watch what changes `a`. Then do both tasks, without Python loops.

## Task 1
Write `standardise(X)` so each column has mean 0 and standard deviation 1. A column with one repeated value becomes all zeros.

## Task 2
The same, with missing values: compute statistics with `np.nanmean` and `np.nanstd`, leave `NaN`s as `NaN`, keep constant columns at zero and do not modify `x`.
