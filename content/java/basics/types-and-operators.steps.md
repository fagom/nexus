## 1
A local `int` holds the number itself, with no object around it. `int` covers about ±2.1 billion, `long` about ±9.2 quintillion, and `double` gives about 15 significant digits. Fields default to zero or `false`, but local variables have no default, and the compiler refuses to read one you have not assigned.

## 2
After `var b = a;` for a list, both names point to one object, so `b.add(1)` shows through `a`. `==` on references asks whether they are the same object, not whether they look alike. A reference can also be `null`, and calling a method on it throws `NullPointerException` at run time.

## 3
Arithmetic on `int` wraps around silently, so a counter or `(low + high) / 2` can turn negative. Use `long`, `Math.addExact` to throw on overflow, or `low + (high - low) / 2`. Integer division drops the remainder, and `0.1 + 0.2` is not exactly `0.3`, so keep money in `long` cents or `BigDecimal`.
