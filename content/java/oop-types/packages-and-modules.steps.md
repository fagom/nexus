## 1
### Packages: names and visibility

Think of a **large apartment complex in Pune** with towers A to F. Each tower has its own lobby, lifts and rules; residents of Tower A don't walk into Tower B's lobby, and the complex publishes a short list of what's shared: gym, clubhouse, parking gate. Names like "A-401" are unambiguous because the tower letter is part of the address. **Packages** are the towers of a Java codebase: they give classes unambiguous names and let a group of classes keep its internals to itself.

The caption: *"Group by feature (`orders`, `billing`), and expose as little as possible."* The picture shows one box: `your app (jar)`.

### What a package is

```java
package com.shop.orders;            // first line of the file

public class OrderService { ... }   // full name: com.shop.orders.OrderService
```

- A **package** is a namespace: a name prefix that stops two classes called `Order` in different libraries from clashing (`com.shop.orders.Order` vs `com.partner.api.Order`)
- Convention: **reverse domain name** + feature (`com.shop.orders`). The directory structure must match: `com/shop/orders/OrderService.java`
- `import com.shop.orders.OrderService;` lets you use the short name; `import java.util.*;` imports all names (avoid wildcards in shared code for clarity)
- `java.lang.*` is imported automatically (`String`, `Math`, `Object`)

### Visibility is the real power

From the classes lesson, the four access levels:

| Modifier | Same class | Same package | Subclass elsewhere | Everyone |
|---|---|---|---|---|
| `private` | ✓ | | | |
| *(package-private)* | ✓ | ✓ | | |
| `protected` | ✓ | ✓ | ✓ | |
| `public` | ✓ | ✓ | ✓ | ✓ |

**Package-private** (no modifier) is the underrated one: classes and methods visible only to their own package. A package can then have a **small public face** and many hidden helpers:

```
com.shop.orders
   OrderService          ← public: the entry point other packages use
   Order                 ← public record
   OrderRepository       ← package-private interface: an internal detail
   JdbcOrderRepository   ← package-private implementation
   PriceCalculator       ← package-private helper
```

Other code can use `OrderService` and `Order` and **cannot** reach `JdbcOrderRepository`, so you can rewrite it freely. This is encapsulation scaled up from the class to the feature.

### Organise by feature, not by layer

Two ways to split a codebase:

```
By layer (technical):                    By feature (domain):
  controllers/                             orders/
    OrderController                          OrderController
    PaymentController                        OrderService
  services/                                  OrderRepository
    OrderService                             Order
    PaymentService                         payments/
  repositories/                              PaymentController
    OrderRepository                          PaymentService
    PaymentRepository                        ...
  models/
    Order, Payment
```

By-layer forces everything to be `public` (the controller in one package must reach the service in another), so nothing is hidden, and a change to "orders" touches four packages. **By feature**, the classes that change together live together, most can be package-private, and the dependencies *between* features are few and visible. It's the same idea as a **bounded context** in domain-driven design and the first step towards splitting a monolith into services later.

### Dependencies between packages

Draw the arrows ("package A uses package B"). Healthy shapes:

- **No cycles:** if `orders` uses `payments` and `payments` uses `orders`, they can't be understood, tested or extracted separately. Break the cycle with an interface in one package implemented in the other, or by pulling the shared piece into a third package
- **Depend towards stability:** volatile feature code depends on stable shared code, not the reverse
- **Few public entry points per feature**

Tools to enforce this: **ArchUnit** (tests that fail the build on forbidden dependencies), **jdeps** (shows what depends on what), IDE dependency matrices, and Maven/Gradle module boundaries.

```java
@ArchTest
static final ArchRule orders_must_not_depend_on_billing_internals =
    noClasses().that().resideInAPackage("..orders..")
              .should().dependOnClassesThat().resideInAPackage("..billing.internal..");
```

### Modules (JPMS): packages with walls

Java 9 added the **module system** (Project Jigsaw). A `module-info.java` at the root of a jar declares:

```java
module com.shop.orders {
    requires com.shop.payments;            // explicit dependency
    requires java.sql;
    exports com.shop.orders.api;           // only this package is visible to other modules
    // com.shop.orders.internal is NOT exported: even `public` classes in it are unreachable
}
```

With modules, `public` no longer means "everyone": a public class in a non-exported package is hidden from other modules at compile *and* run time. The JDK itself is split into modules (`java.base`, `java.sql`, `java.net.http`...), and `jlink` can build a **minimal runtime** with only the modules your app needs (a 40 MB JRE instead of 200+ MB).

Adoption reality: most application code (especially Spring apps) still runs on the **classpath**, treating everything as one big module; JPMS shows up mostly in the JDK, some libraries and tools. But the **module idea** ("explicit exports, explicit dependencies") is valuable at every scale, and **Maven/Gradle multi-module** projects give you the same structure at build level:

```
shop/
  pom.xml
  orders/       (module: depends on common)
  payments/
  common/
  app/          (assembles everything)
```

A build module can only use classes of modules it depends on, so accidental cross-feature calls fail the build.

### Naming and layout conventions

| Convention | Example |
|---|---|
| Package names lower-case, no underscores | `com.shop.orders` |
| One top-level public class per file, named like the file | `OrderService.java` |
| Tests mirror the production package | `src/test/java/com/shop/orders/OrderServiceTest.java` (can see package-private members) |
| Maven layout | `src/main/java`, `src/main/resources`, `src/test/java` |
| `internal` or `impl` sub-packages for hidden code | `com.shop.orders.internal` |

### Reading the diagram

One box: `your app (jar)`. **Everything you wrote is inside this box, divided into packages; the next steps add the arrows from this box out to libraries.** Say which package in your last project you could have made package-private, and what that would have protected.

### What an interviewer will push on

*"How do you organise a Java codebase?"* "By feature rather than by technical layer, with a small public API per package and the rest package-private, no cyclic dependencies, and tests enforcing the architecture, for example with ArchUnit. At larger scale, Maven or Gradle modules (or JPMS) turn those boundaries into build-time rules."

*"What is package-private visibility good for?"* "It hides helpers and implementations inside a package so only the intended entry points are public, which lets me change internals without breaking other teams."

> **New words**
> - **Package:** a namespace grouping related classes.
> - **Package-private:** the default visibility, within the package only.
> - **Module (JPMS):** a named group of packages with explicit exports and requirements.
> - **`module-info.java`:** the module descriptor.
> - **`exports` / `requires`:** what a module offers / needs.
> - **ArchUnit:** a library for testing architecture rules.
> - **Bounded context:** a feature area with its own model and boundaries.
> - **`jlink`:** builds a trimmed custom runtime.

### Check yourself

**1. Why does organising by feature allow more package-private classes than organising by layer?**
Classes that work together sit in one package, so they needn't be public for each other to use.

**2. What does a module's `exports` declaration control?**
Which packages other modules may use, so public classes in unexported packages stay hidden.

## 2
### Dependencies: a graph, not a list

Now the outside world. The caption: *"Each library brings its own, often without you noticing."* The picture adds `library A (needs X 1.0)` and `library B (needs X 2.0)`: `your app → A → B`.

### Why dependencies exist

Nobody writes JSON parsers, HTTP clients or loggers from scratch. You declare dependencies in the build file:

```xml
<!-- Maven pom.xml -->
<dependency>
  <groupId>com.fasterxml.jackson.core</groupId>
  <artifactId>jackson-databind</artifactId>
  <version>2.17.2</version>
</dependency>
```
```kotlin
// Gradle
dependencies { implementation("com.fasterxml.jackson.core:jackson-databind:2.17.2") }
```

Coordinates: **groupId : artifactId : version** (the "GAV"), looked up in a repository (Maven Central, or your company's Artifactory/Nexus), downloaded to `~/.m2` or `~/.gradle`, and added to the classpath.

### Transitive dependencies

Jackson itself needs `jackson-core` and `jackson-annotations`. The build tool fetches **those too**, and *their* dependencies, and so on: the **transitive** closure.

```
your-app
 ├─ spring-boot-starter-web 3.3
 │   ├─ spring-web
 │   │   └─ spring-core → spring-jcl
 │   ├─ jackson-databind → jackson-core, jackson-annotations
 │   ├─ tomcat-embed-core → tomcat-annotations-api
 │   └─ logback-classic → logback-core, slf4j-api
 └─ some-sdk 4.1
     ├─ okhttp → okio → kotlin-stdlib
     └─ jackson-databind 2.9 (older!)
```

Add 10 direct dependencies and you can easily have **100–300 jars** on the classpath. Each is code you run in production with your users' data. That is both a convenience and a **supply-chain risk** (a vulnerable or malicious transitive dependency is your problem: Log4Shell in December 2021, a remote-code-execution flaw in `log4j-core`, hit thousands of companies that had never chosen Log4j directly).

### See the graph

```
mvn dependency:tree                      # full tree, showing versions and omissions
mvn dependency:tree -Dverbose            # includes conflicts and duplicates
./gradlew dependencies --configuration runtimeClasspath
./gradlew dependencyInsight --dependency jackson-databind
```

Make a habit of reading it before a release: "what does this app *actually* contain?"

### Scopes and configurations

| Maven scope / Gradle config | On compile classpath? | In the final artifact? | Use |
|---|---|---|---|
| `compile` / `implementation` | Yes | Yes | Normal libraries |
| `provided` / `compileOnly` | Yes | No | Supplied by the container (Servlet API) |
| `runtime` / `runtimeOnly` | No | Yes | JDBC drivers, logging backends |
| `test` / `testImplementation` | Test only | No | JUnit, Mockito |
| Gradle `api` vs `implementation` | `api` leaks to consumers, `implementation` hides | | Library authors: prefer `implementation` |

Keeping test libraries and tools out of production shrinks the attack surface.

### Keep dependencies under control

- **Fewer is better.** Each dependency costs: security patches, upgrade work, classpath conflicts, start-up time, jar size. Ask "can the JDK do this?" (`java.net.http.HttpClient`, `java.time`, `String.join`, streams) before adding a library for one function
- **Use a BOM** (bill of materials) to align related versions: `spring-boot-dependencies`, `jackson-bom`: import it once and omit individual versions
- **Pin versions** explicitly; avoid `LATEST` or dynamic ranges (`[1.0,)`) which make builds non-reproducible
- **Centralise** versions in the parent POM's `<dependencyManagement>` or a Gradle version catalog (`libs.versions.toml`)
- **Scan for vulnerabilities** in CI: OWASP Dependency-Check, GitHub Dependabot, Snyk, `mvn versions:display-dependency-updates`
- **Generate an SBOM** (CycloneDX or SPDX): a machine-readable list of everything shipped, which regulators and customers increasingly ask for
- **Check licences** (GPL/AGPL pulled into closed-source products is a legal problem)
- **Prefer maintained, widely used libraries**; avoid abandoned ones

### Shading, relocation and fat jars

A **fat/uber jar** bundles your code and all dependencies into one runnable jar (`spring-boot:repackage`, `maven-shade-plugin`, Gradle `shadowJar`). **Relocation** rewrites package names (`com.google.common` → `shaded.com.google.common`) so a library's private copy of a dependency can't clash with yours. Libraries that must live in many people's apps (like cloud SDKs or Hadoop clients) do this to avoid the next step's problem.

### Reading the diagram

Three boxes: `your app (jar)`, `library A (needs X 1.0)` and `library B (needs X 2.0)`. **Your app depends on A and B directly; both of them depend on X, but they ask for different versions.** Say which of your app's dependencies you can't see in your own build file but still ship.

### What an interviewer will push on

*"What are transitive dependencies and why do they matter?"* "Libraries your dependencies depend on, pulled in automatically. They make the real dependency graph far larger than the build file suggests, so they bring version conflicts and security exposure, as in Log4Shell. I inspect the tree, prune what I can, align versions with a BOM and scan in CI."

*"How would you reduce dependency risk?"* "Prefer the JDK for simple needs, pin and centralise versions, remove unused dependencies, scan for vulnerabilities and licences in CI, generate an SBOM and keep dependencies updated regularly in small steps."

> **New words**
> - **Dependency:** a library your code needs.
> - **Transitive dependency:** a dependency of a dependency.
> - **GAV (groupId:artifactId:version):** a library's coordinates.
> - **BOM (bill of materials):** a list of compatible versions.
> - **SBOM:** a software bill of materials for compliance.
> - **Supply-chain attack:** compromising software through its dependencies.
> - **Fat (uber) jar:** one jar containing all dependencies.
> - **Relocation (shading):** renaming packages to avoid clashes.

### Check yourself

**1. How can an app with 10 declared dependencies ship 200 jars?**
Each dependency brings its own dependencies, recursively (transitive dependencies).

**2. Which command shows the actual dependency tree in Maven?**
`mvn dependency:tree`.

## 3
### Conflicts: one version wins

The consequence. The caption: *"The build tool chooses; the loser's callers may break at run time."* The picture adds `classpath (one X wins)`.

### The diamond

```
your app ──▶ library A ──▶ X 1.0
         └─▶ library B ──▶ X 2.0
```

On a plain classpath there's room for **only one** `X`. When the JVM needs `com.x.Parser`, it searches the classpath in order and takes the **first** one it finds. Whichever version the build tool picks, one of A and B gets a version it wasn't built for.

### How tools decide

| Tool | Default rule |
|---|---|
| **Maven** | **Nearest definition wins** (the shallowest in the tree); ties broken by **first declaration** order |
| **Gradle** | **Highest version wins** among requested versions |
| **Direct declaration** | In either, putting the version in *your* build file overrides transitive requests (Maven: nearest = depth 1) |

So in the diamond: Maven picks whichever of A or B appears first in your `pom.xml`, even if that is the older X. Gradle picks X 2.0. Same project, different results: a classic source of "works on my machine".

### How it fails: at run time, not build time

The compiler only saw what the library authors compiled against; the mismatch bites later:

```
java.lang.NoSuchMethodError: com.x.Parser.parse(Ljava/lang/String;)Lcom/x/Doc;
java.lang.NoClassDefFoundError: com/x/NewFeature
java.lang.AbstractMethodError
java.lang.IncompatibleClassChangeError
java.lang.LinkageError: loader constraint violation
```

- **`NoSuchMethodError`:** A was compiled against X 2.0 (which has `parse(String)`), but the classpath has X 1.0, which doesn't
- **`NoClassDefFoundError`:** a class A needs doesn't exist in the chosen X
- Or, worse, **silently different behaviour**: same method name, changed semantics

Because these errors surface **only when that code path runs**, a bug can hide in a rarely used feature until production: *"the nightly export crashes with NoSuchMethodError"*. This phenomenon is **JAR hell** (or "dependency hell").

### Diagnosing

1. Read the **exact error**: it names the class and method signature
2. Find **which jar** a class actually came from:
```java
System.out.println(Parser.class.getProtectionDomain().getCodeSource().getLocation());
```
   or run with `-verbose:class` (JVM logs every class load with its jar)
3. See who asked for which version: `mvn dependency:tree -Dverbose -Dincludes=com.x:x`, `./gradlew dependencyInsight --dependency x`
4. Look for **duplicate** classes on the classpath: `mvn enforcer` plugin's `banDuplicateClasses`, `jdeps`, or an IDE inspection
5. Reproduce with the **same classpath as production** (the fat jar, not the IDE)

### Fixes, from simplest

| Fix | How | Note |
|---|---|---|
| **Align to one version** and test | Declare it directly or via BOM / `dependencyManagement` | Works when versions are backward compatible (semver minor/patch) |
| **Upgrade the old library** | Move A to a version built against X 2.0 | The cleanest long-term fix |
| **Exclude** the unwanted transitive | `<exclusions>` in Maven, `exclude group:` in Gradle | Make sure the remaining version works for both |
| **Force/constrain** a version | Gradle `constraints { }` / `resolutionStrategy.force`; Maven `dependencyManagement` | Document why |
| **Shade/relocate** inside the library | The library author bundles its own X under another package | Common for SDKs |
| **Isolate with class loaders** | Plugin systems, app servers, OSGi, JPMS layers: each component gets its own X | Powerful, complex |
| **Replace** one library | Choose one that doesn't need X | |

If the versions are **binary incompatible** (a major version jump, such as `javax.*` → `jakarta.*` in the Java EE → Jakarta EE 9 move, or Guava, Jackson 1 vs 2, Log4j 1 vs 2), you can't align: upgrade both sides, or isolate.

### Prevent it

- **Semantic versioning discipline:** MAJOR.MINOR.PATCH, where only a major bump may break compatibility (libraries don't always honour it)
- **`maven-enforcer-plugin`** with `dependencyConvergence` (fails the build when two paths request different versions of an artifact) and `banDuplicateClasses`
- **Gradle's dependency locking** and `failOnVersionConflict()` to make conflicts loud
- **Dependency updates in small, frequent steps** (Dependabot/Renovate): a monthly bump of 3 libraries is easier than a 2-year jump of 40
- **Integration tests that exercise real code paths** on the production classpath, so a `NoSuchMethodError` appears in CI
- **One BOM per ecosystem** (Spring Boot manages ~400 library versions known to work together; trust it, and override only deliberately)
- **Keep the app small** with fewer, well-chosen libraries

### Modules and class loaders, once more

The Java Platform Module System forbids two modules exporting the same package ("split packages") and checks the module graph at startup, which turns *some* classpath surprises into early, clear errors. Application servers and plugin architectures use **separate class loaders** to let each component have its own X (at the cost of complexity and `ClassCastException`s when types cross loader boundaries: "same class name, different loader = different class").

### Upgrading Java and dependencies together

A JDK upgrade (8 → 17 → 21) often exposes dependency problems: old libraries using removed internals (`sun.misc.Unsafe`, illegal reflective access blocked by strong encapsulation since Java 17), old bytecode manipulation libraries (ASM, ByteBuddy, cglib) that must support the new class file version. The "upgrading at scale" lesson later in the track covers an approach. The short version: scan for what must be upgraded **before** changing the JDK (`jdeps --jdk-internals`), and run tests on the target JDK in CI early.

### The whole answer, in one minute

> "Code is organised into packages by feature, with a small public API and package-private internals, no cyclic dependencies, and tests such as ArchUnit enforcing it; modules and multi-module builds turn those boundaries into build rules. Third-party libraries form a graph: each brings transitive dependencies, so a handful of declarations becomes hundreds of jars, which is both a maintenance burden and a security exposure, as Log4Shell showed. When two libraries need different versions of the same dependency, the classpath holds only one, chosen by the build tool, Maven's nearest-wins or Gradle's highest-wins, and the loser's callers fail at run time with `NoSuchMethodError` or `NoClassDefFoundError`, often on a rarely used path. I inspect the dependency tree, align versions with a BOM, fail the build on convergence problems, scan for vulnerabilities, keep dependencies few, and update in small steps."

### Reading the diagram

Four boxes: `your app (jar)`, `library A (needs X 1.0)`, `library B (needs X 2.0)` and `classpath (one X wins)`. **Both libraries point into the last box, which holds a single X: one of the two arrows ends in a version it wasn't built for.** Say which tool command you would run to find who requested each version.

### What an interviewer will push on

*"What is JAR hell and how do you fix it?"* "Two libraries need different versions of a third, only one fits on the classpath, and the other fails at run time with errors like `NoSuchMethodError`. I diagnose with the dependency tree and `-verbose:class`, then align versions with a BOM or upgrade the older library, exclude or constrain as needed, or isolate or shade if versions are incompatible, and I add an enforcer rule so it fails at build time next time."

*"Why does a dependency conflict show up at runtime rather than compile time?"* "Each library was compiled against its own version of the dependency; the final classpath's version is only chosen at packaging, and the JVM links method calls lazily, so the mismatch appears when that code path executes."

> **New words**
> - **Classpath conflict / JAR hell:** incompatible versions of one library.
> - **Nearest-wins / highest-wins:** Maven's / Gradle's version resolution.
> - **`NoSuchMethodError`:** a method existing at compile time is missing at run time.
> - **Dependency convergence:** all paths agreeing on one version.
> - **Exclusion:** removing a transitive dependency.
> - **Split package:** one package appearing in two modules.
> - **Semantic versioning:** MAJOR.MINOR.PATCH with defined compatibility rules.
> - **Enforcer plugin:** Maven plugin that fails builds on rule violations.

### Check yourself

**1. Why does a version conflict often show up only in production?**
The mismatched method is called only when that code path runs, so tests that don't exercise it pass.

**2. Name two ways to prevent conflicts from reaching production.**
For example the enforcer plugin's `dependencyConvergence`, Gradle's `failOnVersionConflict`, a BOM, or integration tests on the production classpath.
