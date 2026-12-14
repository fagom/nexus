## Going deeper

Three built-in loaders (bootstrap, platform, application) delegate upwards, and frameworks add their own for plugins or reloading. A class is identified by its name and its loader. Tiered compilation starts with the interpreter, then a fast compiler that gathers profiles, then the optimising one. A call site that sees one type is inlined; one that sees many stays virtual. On-stack replacement compiles a long loop while it runs.

## Harder questions, answered

**Why does class metadata grow on each redeploy?** Something outside still references the old loader, such as a thread local or a driver registration, so none of its classes can be unloaded.

**How do you cut start-up time?** Do less at start-up, use class data sharing, or compile ahead of time with a native image, trading build time and some dynamic features.
