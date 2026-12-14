### What this is about
Ad systems bid real money on predicted click probability, so the number must be **right**, not just well ordered. Training on a sample of non-clicks inflates it; you correct that and check it.

### What you need to know
- **Downsampling**: keeping all clicks and a fraction `w` of non-clicks.
- Correction: `p / (p + (1 - p) / w)`.
- **eCPM** `= 1000 × bid per click × click probability`; the highest wins.
- **Calibration**: among ads predicted at 2%, about 2% should be clicked.

### What you'll do
Run the first cell, which also shows **feature hashing** into buckets. Then do both tasks.

## Task 1
Write `recalibrate(p, w)` and `ecpm(bid_per_click, p)` with the formulas above.

Write `auction(ads, w)`, where `ads` is `{name: (bid, p)}` with uncorrected `p`: recalibrate each and return the name with the highest eCPM.

## Task 2
Write `calibration(labels, scores, bins=10)`: split 0 to 1 into equal bins (a score of exactly 1.0 goes in the last).

**Return**, for each non-empty bin from low to high, `(mean score, click rate, count)`. Raise `ValueError` for unequal lengths or a score outside 0 to 1.
