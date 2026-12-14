## Going deeper

A package is a namespace and an access boundary: without a modifier, a member is visible only inside its package, which is a useful way to hide implementation classes. The module system (Java 9) adds `module-info.java`, stating what a module requires and exports, and it enforces encapsulation even against reflection unless a package is opened. Most applications still run from the class path, where modules are ignored, while the JDK itself is modular, which is why old libraries that reach into internals need `--add-opens`. `jlink` builds a runtime containing only the modules you use.

## Harder questions, answered

**What happens with two versions of one library on the class path?** The first class found wins, so behaviour depends on ordering. Build tools resolve to one version; check the dependency tree and use a bill of materials to align families of libraries.

**How do you organise a large service?** By feature rather than by layer, so that most classes can stay package private and a change touches one place. Enforce the direction of dependencies with a test or with build modules.
