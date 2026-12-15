## 1
An `int[]` of a million elements is one block of four million bytes plus a small header. To read `a[500]`, the JVM adds 500 × 4 to the start address. There is no walking and no searching, so the first and last elements cost the same. The price is a fixed length: to grow, you allocate a bigger array and copy.

## 2
Memory reaches the CPU in lines of 64 bytes, so reading `a[0]` brings about sixteen neighbouring ints with it. A sequential loop therefore hits cache almost every time. An `Integer[]` or a linked list stores references to objects scattered over the heap, and the same loop can be several times slower.

## 3
`a[a.length]` throws `ArrayIndexOutOfBoundsException` instead of silently reading whatever lies beyond. The JIT can often remove the check inside a simple loop. The usual causes are `<=` where `<` was meant and forgetting that the last index is `length - 1`. Note that `length` is a field, while strings use `length()`.
