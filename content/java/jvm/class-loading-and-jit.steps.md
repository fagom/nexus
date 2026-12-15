## 1
Loading happens lazily: the class is found on the classpath, verified, linked and initialised, running static blocks once. If an initialiser throws, you get `ExceptionInInitializerError`, and later uses report `NoClassDefFoundError`, so look for the first failure in the logs.

## 2
Code starts in the interpreter, which counts method calls and loop back-edges. Past a threshold the quick C1 compiler produces machine code that still gathers profiles; the hottest methods are recompiled by C2 with far more optimisation. This tiering balances early speed against peak speed.

## 3
If a call site has only ever seen `ArrayList`, the compiler inlines that method and adds a cheap type check. When a `LinkedList` shows up, the check fails, the code is deoptimised back to the interpreter and compiled again. This is invisible apart from a brief latency bump.
