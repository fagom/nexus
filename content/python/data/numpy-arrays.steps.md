## 1
An array has one data type and a shape such as `(1000, 3)`. Values sit side by side in memory, which is why it is compact and fast. `reshape` usually changes only the view, not the data. Integer arrays truncate floats assigned into them, without warning.

## 2
`a[1:3, 0]` takes rows 1 and 2 of column 0, a mask keeps elements that satisfy a condition, and a list of indexes reorders. Slices are views, so writing to one changes the original; masks and index lists return copies. Use `.copy()` when you need independence.

## 3
The mean is subtracted from every element and the result divided by the standard deviation, in compiled loops, often fifty times faster than Python loops. The result has mean 0 and standard deviation 1. A constant column has zero deviation and produces NaN.
