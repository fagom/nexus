## 1
The string is `abcabdcb`. There are dozens of substrings, and checking each for repeats costs O(n³) if done naively. Instead keep one window `[l, r]` that is always valid, meaning no letter appears twice. A map from letter to its last index tells you instantly whether the new letter is already inside, and where.

## 2
The window is just `a`, so `l` and `r` are both 0 and the best length is 1. Length is always `r - l + 1`. The map now records that `a` was last seen at index 0. Each step of the outer loop adds exactly one letter on the right, so the loop runs n times.

## 3
`b` has not been seen, so the window grows to `ab` without moving `l`. Record `b` at index 1. Growing is the easy case; the whole difficulty of a variable window is deciding what to do when the new element breaks the rule, and proving that moving `l` forward never skips a better answer.

## 4
`abc` is valid and length 3 becomes the best. The answer is updated after the window has been made valid, never before. If the question asked for the shortest window satisfying something, you would instead record the answer while shrinking, which is the other common variable-window shape.

## 5
The new `a` clashes with the one at index 0, so move `l` to one past it, index 1. The window is now `bca`. There is no need to shrink one step at a time: the map tells you the exact jump. No window starting at 0 can ever include index 3, so that start is finished.

## 6
`b` was last at index 1, which is still inside the window, so `l` jumps to 2, giving `cab`. Guard the jump with `l = max(l, last[ch] + 1)`. Without the max, an old position left of the window would drag `l` backwards and readmit letters that must stay out. That is the classic bug.

## 7
`d` is new, so the window grows to `cabd`, length 4, a new best. Both pointers only ever move right: `r` moves n times and `l` at most n times in total, so the work is O(n) even though the window sometimes jumps. Memory is O(size of the alphabet) for the map.

## 8
`c` was at index 2, the left edge, so `l` moves to 3 and the window is `abdc`, still length 4. The final answer is 4. To return the substring itself, save `l` whenever the best improves. The same frame solves “at most k distinct characters” with a count map and a shrink loop.
