## 1
Running `javac Hello.java` produces `Hello.class`. Bytecode is not tied to any processor, which is why the same jar runs on an x86 laptop and an ARM server. The compiler catches missing methods and type mismatches here, but not null dereferences or bad array indexes, which only appear when the program runs.

## 2
`java Hello` starts a virtual machine, finds the class on the classpath and calls `main`. Classes load lazily, so a missing library may only fail an hour later, when the code path first needs it, with `NoClassDefFoundError`. Verification checks that the bytecode cannot corrupt the machine before executing it.

## 3
The first calls are interpreted and slow. After thousands of calls, a method is compiled, with small methods inlined and unused branches removed based on real behaviour. This is why a benchmark that runs once measures the interpreter, and why a newly deployed service shows higher latency for its first minutes.

## 4
A service that runs for weeks gains far more from the JIT than it loses at start-up. A command-line tool running for 200 ms may spend most of that starting the JVM. Class data sharing reduces the cost, and ahead-of-time native images start in milliseconds, trading away some peak performance and reflection convenience.
