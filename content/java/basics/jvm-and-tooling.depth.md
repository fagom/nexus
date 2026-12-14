## Going deeper

`javac` produces bytecode, not machine code; the JVM interprets it and compiles hot parts at run time. The class path tells both where to find classes. A JAR is a zip of class files with a manifest, and a "fat" JAR bundles dependencies too. Maven and Gradle resolve dependencies, run tests and package, and both can use a wrapper script so every machine uses the same tool version. Set `--release` when compiling for an older runtime: it checks the API as well as the class file version, which `-source` and `-target` alone do not. `java Main.java` runs a single file directly, handy for scripts.

## Harder questions, answered

**Why did it compile and then fail with `NoSuchMethodError`?** A different version of a library is on the run-time class path than the one compiled against, usually through a transitive dependency. Print the dependency tree and pin one version.

**JDK or JRE in production?** Ship the smallest runtime that lets you diagnose problems. Removing tools such as `jcmd` saves space and costs you during an incident.
