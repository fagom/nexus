## Going deeper

`javac` produces bytecode, not machine code; the JVM interprets it and compiles hot parts at run time. The class path tells both where to find classes. A JAR is a zip of class files with a manifest, and a "fat" JAR bundles dependencies too. Maven and Gradle resolve dependencies, run tests and package, and both can use a wrapper script so every machine uses the same tool version. Set `--release` when compiling for an older runtime: it checks the API as well as the class file version, which `-source` and `-target` alone do not. `java Main.java` runs a single file directly, handy for scripts.

## Harder questions, answered

**Why did it compile and then fail with `NoSuchMethodError`?** A different version of a library is on the run-time class path than the one compiled against, usually through a transitive dependency. Print the dependency tree and pin one version.

**JDK or JRE in production?** Ship the smallest runtime that lets you diagnose problems. Removing tools such as `jcmd` saves space and costs you during an incident.

## A worked example

```
javac -d out src/com/shop/Main.java
java -cp out com.shop.Main
jar --create --file shop.jar --main-class com.shop.Main -C out .
java -jar shop.jar
```

The first line writes class files under `out`, mirroring the package as folders. The second needs the fully qualified name, not a file path. The third packs them into a jar with a manifest naming the entry point. Real projects let Maven or Gradle do these steps and also fetch dependencies and run tests, but knowing the underlying commands is how you debug a build that goes wrong.

To look inside, `javap -c -cp out com.shop.Main` prints the bytecode. `jshell` lets you try an expression without writing a class. In a running service, `jps` lists processes and `jcmd <pid> Thread.print` shows what every thread is doing.

## Common mistakes

- Confusing the JDK, which includes the compiler, with a runtime that can only execute.
- Compiling with a newer Java than production runs, which fails with `UnsupportedClassVersionError`. Set `--release`.
- Trusting a benchmark timed with `System.currentTimeMillis` around one loop. Use JMH.

## What interviewers probe

Typical questions: what happens between `java Main` and the first line of `main`; why Java is called both compiled and interpreted; and how class loading affects start-up. A strong answer names loading, verification, initialisation, interpretation and then tiered compilation, and gives one practical consequence, such as warming up a service before sending it full traffic.
