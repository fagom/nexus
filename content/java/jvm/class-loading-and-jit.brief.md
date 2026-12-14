### What this is about
The JVM loads and initialises a class on first real use, and speeds up code that runs often. Knowing when initialisation happens lets you defer expensive setup.

### What you need to know
- The first rounds are slow while code is interpreted, then **JIT**-compiled.
- Using a static method or field initialises the whole class.
- A compile-time constant (`static final String`) does not.
- A nested **holder** class is initialised only when first touched.

### What you'll do
Run the first cell and watch the rounds speed up. Then do the task.

## Task 1
Change `Config` so the configuration (the constructor, which logs `"loaded config"`) is created:
- only on the first `Config.get()`, not when `NAME` or `version()` is used
- exactly once

`get()` always returns the same instance.
