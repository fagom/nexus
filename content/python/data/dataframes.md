## Types

Check `dtypes` early. A numeric column read as text is the commonest cause of odd results; convert with `pd.to_numeric(..., errors="coerce")`.

## Alignment

Adding two Series matches by index label, not position, and fills gaps with NaN.
