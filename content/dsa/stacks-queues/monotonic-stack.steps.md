## 1
Temperatures are `[73, 74, 75, 71, 69, 72, 76, 73]`, and each day wants the number of days until a warmer one. Scanning forward from every day is O(n²). Instead, process days once and keep the unanswered ones on a stack. Store indices rather than temperatures, because the answer is a distance between positions.

## 2
Day 0, at 73°, has nothing to compare with, so it is pushed. The stack holds days still waiting for something warmer. The answer array starts at 0, which is already correct for any day that never finds one, so there is no cleanup step after the loop.

## 3
74° is warmer than day 0, so pop it and record 1 − 0 = 1. Then push day 1. The popping loop is `while stack and temps[stack[-1]] < t`. Use a strict comparison: an equal temperature is not warmer, so equal days must stay on the stack and keep waiting.

## 4
75° resolves day 1 the same way, with a distance of 1. After each push the temperatures on the stack never increase from bottom to top. That invariant is why you only look at the top: if today is not warmer than it, today cannot be warmer than anything beneath it.

## 5
71° is colder than 75°, so nothing is popped and day 3 is pushed on top of day 2. The stack now has two waiting days. A long cooling spell makes the stack grow up to n, which is the worst-case memory use of the method.

## 6
69° is colder still, so it is pushed as well. The stack reads 75, 71, 69 from bottom to top. No work is wasted re-reading earlier days: they are parked until a day arrives that can actually answer them, and it will reach the nearest one first.

## 7
72° is warmer than 69 and 71, so both are popped: day 4 waited 1 day and day 3 waited 2. It is not warmer than 75, so day 2 stays. One new element can resolve many old ones, yet each day is pushed once and popped at most once.

## 8
76° beats 72 and 75, so day 5 gets 1 and day 2 gets 4. The stack empties before day 6 is pushed. Counting all the operations gives at most 2n pushes and pops, which is O(n) even though there is a loop inside a loop.

## 9
73° is colder than 76, so it just waits. The loop ends with days 6 and 7 unresolved, and their answer stays 0. The same skeleton solves next greater element, stock span and largest rectangle in a histogram; only the comparison and what you record change.
