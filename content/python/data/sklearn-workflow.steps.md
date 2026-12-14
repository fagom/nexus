## 1
The model learns from one part and is scored on rows it never saw. `stratify=y` keeps the class proportions in both, important when one class is rare, and a fixed seed makes runs repeatable. For time series, split by time instead, never at random.

## 2
The pipeline fits the scaler on training data only and applies the same numbers to new data. Scaling before splitting lets test statistics leak into training and flatters the score. The whole object can be saved and served, so preparation cannot drift between training and production.

## 3
Five folds give five scores, say 0.78 to 0.84. The spread tells you whether a difference of 0.01 between two models means anything. Keep a final test set aside and touch it once, or repeated tuning against it turns it into training data.
