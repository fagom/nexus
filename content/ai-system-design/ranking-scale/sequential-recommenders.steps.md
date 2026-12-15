## 1
Order and recency carry intent that an average over months erases. The sequence of actions is therefore itself the main input.

## 2
A skip after two seconds is a strong signal. The sequence is updated as events arrive. Delays of minutes would miss the current session.

## 3
The model learns that the last cooking videos matter for this choice and last month's football does not. Attention weights also give a rough hint of why something was suggested.

## 4
A single vector is cheap for retrieval; comparing each candidate with the history is more accurate and used in ranking. Some systems use both, one at each stage.

## 5
Each item is a short sequence of codes that similar items share, so new items fit in without their own learned ID. The codes come from the item's text or image, not from clicks.

## 6
A training example at 10:00 may use only events before 10:00, or offline results will be far too good. Check the split by timestamp before believing any large gain.

## 7
Keep recent actions in full, summarise older ones and cache state so each new event is cheap. Measure whether long histories improve results enough to pay for them.
