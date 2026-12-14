## 1
With thousands of candidates and 20 ms, the model must be small and features precomputed. An error that doubles the predicted probability doubles what the system thinks an advertiser should win.

## 2
Filter by country, device, budget and the advertiser's targeting, then a light model cuts to a few hundred. Only those get the expensive model. Cheap rule filters come first because they cost microseconds and remove most ads.

## 3
If predicted probability is 2% and the bid ₹10 per click, expected value is 20 paise. Calibrated means that of all impressions predicted 2%, about 2% are clicked. Ranking by click probability alone would ignore what the advertiser pays; ranking by bid alone would show irrelevant ads.

## 4
An impression is labelled positive if a click with its ID arrives within, say, an hour. Waiting longer is more accurate and delays training. The window length trades fresher training data against mislabelling late clicks as misses.

## 5
Clicks are under 1%, so keep all positives and a tenth of negatives. This inflates predicted probability, which a known formula corrects. Retrain often, since ads and interests change daily. Skipping the correction would make every auction overestimate value about tenfold at low rates.

## 6
A model can rank well and still be 20% too high for one country. Compare by segment, and if revenue or calibration moves beyond a limit, restore the previous model automatically.

## 7
Training on fresh data means some positives are still coming. Either delay labels, or log the negative and send a correction when the click lands. Measure how long clicks usually take, and choose the window from that distribution.

## 8
With a tenth of negatives, `p = q / (q + (1 − q) / 0.1)` recovers the true rate from the model's output `q`. Check the result against live traffic.
