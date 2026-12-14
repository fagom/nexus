## 1
Meetings run 0–30, 5–10, 15–20 and 16–25. The rooms needed equal the largest number running at one moment. That number only changes at starts and ends, so process those eight events in time order and keep a counter, ignoring all the time in between.

## 2
At time 0 the first meeting starts and the counter is 1. Each event is a pair of time and change. Sorting the pairs puts -1 before +1 at equal times, so a meeting ending at 10 frees its room for one starting at 10.

## 3
The 5–10 meeting starts while the long one is running, so two rooms are in use and the peak becomes 2. We never need to know which room hosts which meeting to answer the counting question.

## 4
At 10 one meeting ends and the counter drops to 1. The peak is a maximum over history, so it does not go down. Track both values: the current load changes in both directions, the answer only rises.

## 5
15–20 begins and the counter is back to 2. Another method keeps a min-heap of end times: pop rooms that have finished, then push the new end. The heap size gives the same answer and also tells you which room is free.

## 6
16–25 starts while two meetings are running, so three rooms are needed. This is the peak. In capacity planning the same sweep finds the maximum number of concurrent connections or jobs from a log of start and end times.

## 7
At 20 the 15–20 meeting ends, leaving two. From here on only end events remain, so the peak cannot change. You could stop early, though the overall cost is dominated by sorting, O(n log n), either way.

## 8
16–25 ends and one meeting remains. If the counter ever became negative, an end was processed before its start, which points to bad input or wrong tie-breaking. That is a handy assertion to mention. The answer is the largest value the counter reached, not its final value.

## 9
The last meeting ends, the counter returns to 0, and the answer is 3. When coordinates are small integers, a difference array does the same without sorting: add 1 at each start, subtract 1 at each end, and take prefix sums.
