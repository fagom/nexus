## 1
### Inventory: know what you run

Imagine being asked to **repaint every flat in a large housing society** with no list of flats, owners or keys. You'd start by walking the corridors with a notebook. A fleet-wide JDK upgrade is the same: before changing anything you need a trustworthy list of *what exists*, *what it depends on* and *who to ask*.

The caption: *"Applications, libraries, frameworks and their owners."* The picture shows one box: `build tools (first)`.

A note on sources: companies such as LinkedIn and Salesforce have described large Java upgrades in public talks and engineering posts. I don't have inside knowledge or exact figures, so this lesson teaches the *method* that those accounts share, with illustrative numbers clearly marked as examples.

### Why upgrade at all

| Reason | Detail |
|---|---|
| **Security patches** | Old JDKs stop receiving free fixes; vulnerabilities pile up |
| **Performance and memory** | Newer JVMs bring better garbage collectors (G1 improvements, ZGC, Shenandoah), faster string handling, compact objects, better JIT, container awareness |
| **Language features** | Records, sealed types, pattern matching, text blocks, virtual threads (the lessons of this track) |
| **Ecosystem** | New library and framework versions require a minimum JDK (Spring Framework 6 / Boot 3 need Java 17) |
| **Hiring and cost** | Engineers don't want to work on 2014 technology; better GC means fewer, smaller instances |
| **Support windows** | LTS releases (8, 11, 17, 21, 25…) have defined end dates; staying behind means paying for extended support |

The cost of *not* upgrading compounds: skipping versions makes each future jump larger and riskier.

### What changes between versions (and breaks)

The language is carefully backward compatible, yet real upgrades break things, mostly through the **platform** underneath:

| Break | Example |
|---|---|
| **Removed APIs and modules** | Java EE/CORBA modules removed in 11 (`javax.xml.bind`, `javax.annotation`): add Jakarta dependencies |
| **Strong encapsulation of JDK internals** | In 16/17, reflective access to `sun.misc`, `java.base` internals is denied by default: libraries using `--illegal-access` hacks fail (`InaccessibleObjectException`); fix with updated libraries or `--add-opens` |
| **Class loader changes** | Casting the system class loader to `URLClassLoader` fails since 9 |
| **Version string parsing** | Code that assumed `"1.8.0"` meets `"17.0.2"` |
| **Garbage collector defaults** | The default collector and flags change (G1 became default in 9); old tuning flags are removed or ignored (CMS removed in 14: JVM refuses to start with `-XX:+UseConcMarkSweepGC` on newer releases) |
| **Behaviour changes** | `String.split`, locale data (CLDR default in 9+) changing date/number formats, TLS defaults (TLS 1.0/1.1 disabled, weak ciphers removed), default charset becoming UTF-8 (18+), `SecurityManager` deprecation |
| **Bytecode and agents** | Tools that rewrite bytecode (Mockito, Byte Buddy, ASM, Lombok, Jacoco, APM agents) need versions supporting the new class-file format |
| **Build tooling** | Maven/Gradle plugins, compilers, the test runner must support the new JDK |

### The inventory

Build a living catalogue answering:

1. **Which applications run on which JDK version and vendor** (Oracle, Temurin, Corretto, Zulu…)? Pull from deployment metadata, container image tags, `java -version` reports, or the runtime telemetry (`jvm.info` metrics)
2. **Which libraries and frameworks** do they use, at which versions? Generate software bills of materials from the build (`mvn dependency:tree`, Gradle dependency reports, CycloneDX/SPDX SBOMs) and store them centrally so you can ask "who uses library X below version Y?"
3. **Who owns each application?** (team, on-call, chat channel). Orphaned services are the hardest to move
4. **How is each built and deployed?** (Maven/Gradle, wrapper versions, base images, CI template, JVM flags per service)
5. **How important and how risky is each?** (traffic, revenue, data sensitivity, state, latency sensitivity)
6. **What JVM flags and agents are in use?** (a flag removed in the new JDK will stop the JVM from starting)
7. **Which native components and JNI libraries** exist?

Illustrative output (made-up numbers to show the idea): of 3,000 services, 2,400 on Java 8, 450 on 11, 150 on 17; 90% are Spring Boot; 12 use a removed GC flag; 40 depend on a library with no compatible release; 200 have no named owner.

### Dependencies: the long pole

Applications are mostly *other people's code*. The upgrade is blocked by the slowest dependency, so work from the bottom of the dependency graph up (the picture's first box is `build tools (first)`, then libraries):

```
1. Build tools: Maven/Gradle versions, compiler plugins, test runners, code-coverage agents, static analysers
2. Shared internal libraries and the platform framework: make them build and test on the new JDK (ideally multi-release: compile for old and new)
3. Third-party libraries: upgrade to versions supporting the new JDK; replace abandoned ones; shade or fork as a last resort
4. Applications
```

A useful technique is **dual-compiling in CI**: build and test the same code on both the old and the new JDK for a period. Failures show up in the pipeline long before any production change, and the fix (usually a version bump) lands while still running the old JDK. Compile with `--release 8` (or `--release 17`) so the *bytecode target* stays the same while the *runtime* moves: separating "upgrade the JVM" from "use new language features" is the single most effective de-risking trick. Do the runtime move first; adopt new language features later, one at a time.

### Tools that find problems early

- **`jdeps --jdk-internals`**: lists uses of removed or encapsulated JDK internals in your jars
- **`jdeprscan`**: finds uses of deprecated or removed APIs
- **OpenRewrite recipes** (`UpgradeToJava17`, `JavaxMigrationToJakarta`): automated code migration
- **Startup log scan** with `-Xlog:disable -Xlog:all=warning` or running tests with `--illegal-access`-related flags to reveal reflection hacks
- **Dependency analysis**: `mvn versions:display-dependency-updates`, Dependabot/Renovate for automated upgrade pull requests
- **Compatibility matrices** from library vendors (Spring, Hibernate, Jackson, Netty publish minimum Java versions)

### Reading the diagram

One box: `build tools (first)`. **Build tools are placed first because nothing else can be tested on the new JDK until the compiler, plugins and test runners work on it; the inventory tells you which of those every project uses.** Say two items the inventory must record so that a removed JVM flag doesn't surprise you in production.

### What an interviewer will push on

*"How would you start a JDK upgrade across a big organisation?"* "Build an inventory first: which applications run which JDK and flags, their dependency trees from SBOMs, their owners and criticality. Then work bottom-up: build tools, shared libraries, third-party dependencies, applications, with CI building on both JDKs and tools such as `jdeps`, `jdeprscan` and OpenRewrite finding problems early."

*"What breaks most often in upgrades from Java 8?"* "Removed modules like `javax.xml.bind`, strong encapsulation of JDK internals that libraries reached into by reflection, bytecode-manipulating tools and agents lacking support, removed or changed GC flags, and behaviour changes in TLS defaults, locale data and charsets."

> **New words**
> - **LTS (long-term support):** a release supported for years.
> - **SBOM:** a software bill of materials listing dependencies.
> - **`jdeps` / `jdeprscan`:** JDK tools finding internal / deprecated API use.
> - **OpenRewrite:** automated code refactoring recipes.
> - **Strong encapsulation:** blocking reflective access to JDK internals.
> - **`--add-opens`:** a flag permitting specific reflective access.
> - **`--release N`:** compile for a target API/bytecode level.
> - **Dual-compile:** building on old and new JDKs in CI.

### Check yourself

**1. Why separate "upgrade the runtime" from "use new language features"?**
It limits risk: the fleet can move to the new JVM while code still targets the old bytecode, and features are adopted gradually.

**2. Why start with build tools?**
Nothing can be built or tested on the new JDK until the compiler, plugins and test runners support it.

## 2
### Pilot: the demanding ones first

The caption: *"Large heaps and high traffic reveal problems early."* The picture adds `libraries (compatible)` and `early services (measure)`: `build tools → libraries → early services`.

### Pick pilots deliberately

A common instinct is to start with the easiest, smallest, least important service. That teaches you little: it will pass. A better strategy uses **two kinds of pilots**:

| Pilot kind | Purpose | Examples |
|---|---|---|
| **Easy, low-risk, well-tested** | Prove the mechanics and the tooling (build, deploy, rollback) | A stateless internal tool with good tests and an attentive owner |
| **Demanding, representative** | Find the hard problems while the blast radius is controlled | Large heaps (tens of GB), high request rates, latency-sensitive paths, heavy native or off-heap use, unusual GC settings, big thread counts, services with many dependencies |

Large-heap, high-traffic services reveal GC-related, JIT-related and concurrency-related problems that unit tests never will (the GC lessons showed that pause behaviour depends on heap size, allocation rate and live set). Putting such a service early means you meet the worst surprises while a few people are focused on them, not while 500 teams are mid-migration.

Pick *owners who want to help*: an engaged team that will report findings and fix bugs, rather than a disengaged one.

### What to measure: before and after

The upgrade must be **proved safe with data**, using the same careful method as the profiling lesson: baseline, change one thing, compare under comparable load.

| Area | Metrics to compare (old vs new JDK) |
|---|---|
| **Correctness** | Error rate, exception counts by type, 5xx, business success metrics (orders completed), log error volume, test results |
| **Latency** | p50/p95/p99/p99.9 per endpoint, tail behaviour (GC pauses show here) |
| **Throughput** | Requests per second at the same CPU; max sustainable load in a load test |
| **CPU** | Utilisation at equal load; JIT compiler thread usage (higher warm-up CPU is normal) |
| **Memory** | Heap after GC, RSS/working set, metaspace, direct buffers, code cache |
| **GC** | Pause p99/max, GC time share, allocation rate, collection frequency, promotion rate |
| **Start-up and warm-up** | Time to ready, time to steady-state latency, first-minute error rates |
| **Threads and pools** | Thread counts, pool queue depth |
| **Cost** | Instances needed for the same load: better GC/JIT can cut fleet size |

Run old and new **side by side** on the *same* traffic: a **canary** of the new JDK beside the old (same service version, only the runtime differs), or shadow traffic in staging. Same code, same load, one variable changed: any difference is attributable to the JDK. Roll the canary through 1% → 10% → 50% → 100% with automatic rollback on regression.

Typical findings (illustrative, as teams commonly report them):

- **GC choice changes behaviour:** moving from Parallel to G1 trades some throughput for shorter pauses; moving to ZGC trades some CPU/memory for sub-millisecond pauses; old tuned flags no longer apply and need re-evaluation (usually *remove* old flags and start from defaults, then tune with data)
- **Memory footprint shifts:** metaspace, code cache, and thread stacks differ; container limits may need adjustment (the container lesson)
- **Library bugs:** an old library using a JDK internal fails under strong encapsulation; a TLS handshake fails against a legacy peer after weak protocols were disabled
- **Performance usually improves** for the same code (better JIT, GC, string and collection implementations), sometimes enough to reduce instance counts, which is a strong business argument for the programme
- **Rare regressions** exist (an intrinsic missing for an architecture, a different default): discovered by metrics, reported upstream or worked around

### Feed learning back

Each pilot produces a **playbook entry**: "symptom → cause → fix" (e.g. `InaccessibleObjectException: module java.base does not open java.lang` → upgrade library X to ≥ 2.3 or add `--add-opens java.base/java.lang=ALL-UNNAMED` as a stopgap). Keep these in a central, searchable place and fold the automated fixes into the migration tooling, so the 100th team doesn't rediscover what the 3rd found.

### Handle the very large single application

Not all upgrades are thousands of small services. Some companies, Salesforce being a public example of a very large Java codebase, face the opposite shape: **one enormous application** (millions of lines, many teams committing to one repository, deployed together). The strategies differ:

| | Many small services | One huge application |
|---|---|---|
| Risk unit | Each service independently | The whole thing at once: one regression affects everyone |
| Strategy | Pipeline automation and canaries per service | **Incremental compatibility**: make the code build and pass tests on both JDKs for months before switching; fix categories of failure in bulk |
| Testing | Each team's tests | A giant test suite (hours): needs sharding, flaky-test management, and a "green on both JDKs" gate |
| Rollout | Service by service | **Gradual by instance, region or customer cohort**: run a small percentage of production nodes on the new JDK, compare to the rest, expand |
| Coordination | Platform + owners | A dedicated upgrade team + liaisons across component teams, with a freeze on adding incompatible code |

The central techniques are the same: dual-build in CI, automated code fixes, canary by cohort, metric comparison and fast rollback.

### Don't forget the human side

- **Communicate:** timeline, what's expected of teams, how to get help, office hours, a channel
- **Make it cheap to participate:** automated pull requests that already pass CI; teams only review and merge
- **Set deadlines tied to real support end dates** and enforce them with escalation, because voluntary migrations stall at 80%
- **Celebrate wins and publish numbers** (instances saved, pause times reduced) to maintain momentum
- **Keep versions to a minimum:** skip non-LTS releases in production fleets, or build the pipeline so well that moving every six months is routine

### Reading the diagram

Three boxes: `build tools (first)`, `libraries (compatible)` and `early services (measure)`. **The early services box has the word measure for a reason: the decision to continue rests on comparing metrics against the old runtime, using services demanding enough to expose problems.** Say why a service with a very large heap makes a better pilot than a tiny one.

### What an interviewer will push on

*"Which services would you upgrade first and why?"* "A mix: an easy, well-tested one to prove the tooling, and demanding representative ones such as large-heap, high-traffic, latency-sensitive services with engaged owners, because they expose GC, JIT and concurrency issues early under controlled blast radius."

*"How do you prove an upgraded JVM is safe?"* "Run it as a canary beside the old runtime on the same traffic, change only the JDK, compare error rates, tail latency, GC pauses, CPU, memory, throughput and start-up, and keep an automatic rollback; each finding goes into a shared playbook."

> **New words**
> - **Pilot:** an early, closely watched migration.
> - **Canary:** a small share of instances running the new version.
> - **Baseline:** measurements from the old version.
> - **Playbook:** documented symptom–cause–fix entries.
> - **Shadow traffic:** copies of live requests sent to a test deployment.
> - **Blast radius:** how much a failure affects.
> - **Warm-up:** the period before JIT and caches reach steady state.
> - **Regression:** a worsening compared with the baseline.

### Check yourself

**1. Why not pilot only on small, easy services?**
They pass trivially and reveal none of the GC, JIT or concurrency issues that large, busy services expose.

**2. What must stay the same between canary and baseline to attribute differences to the JDK?**
The application version and the traffic, with only the runtime changed.

## 3
### Roll out: automate and verify

The caption: *"Scripts make the changes; metrics approve them."* The picture's last box: `fleet (automate)`.

### From pilots to the whole fleet

After pilots, the playbook is solid and the tooling works. Now the rollout must be **cheap per service**, because the fleet is large. The principle: **machines do the changing, metrics do the approving, humans handle exceptions.**

### Automate the change

Typical mechanical edits for a JDK move:

| Edit | Tool |
|---|---|
| Bump the compiler target, toolchain, Maven/Gradle wrapper | Build-plugin or script |
| Swap the base image tag (`eclipse-temurin:17-jre`) | Image/Dockerfile templating |
| Update library versions to compatible ones | Dependabot/Renovate or an internal bot, driven by the BOM |
| Replace `javax.*` with `jakarta.*` imports | **OpenRewrite** recipe |
| Remove obsolete JVM flags, add `--add-opens` where needed | Config rewriter reading each service's flag file |
| Adjust CI to build on the new JDK | CI template change in one place |
| Fix common code patterns | Recipes, `sed`-like codemods, IDE refactorings run in bulk |

A bot opens a **pull request per repository** containing the mechanical changes, with a description (what changed, why, how to roll back, where to ask for help). The service's own CI runs its tests on the new JDK. Most pull requests pass untouched; owners review and merge. Those that fail are triaged: a known playbook entry (auto-fixed on the next bot run), or a genuine problem (an owner or the upgrade team fixes it).

```
for each service in inventory (ordered by risk tier and dependency level):
    bot: open PR with mechanical changes
    CI: build + unit + integration tests on JDK N
    on green: owner merges → pipeline deploys a CANARY on JDK N
    metrics gate: compare canary vs baseline for ≥ 1 business cycle (error, latency, GC, CPU, memory)
    on pass: promote 10% → 50% → 100%;   on fail: automatic rollback + ticket with the metric diff
```

### Verify with metrics: the automated gate

A rollout gate converts the measurements from the pilot step into an automatic decision (Netflix's Kayenta, Spinnaker and Argo Rollouts-style automated canary analysis are public examples of this idea):

```
Compare canary vs baseline on: error rate, p99 latency, GC pause p99, CPU, memory, restarts
Score each metric (statistical test against a tolerance, e.g. canary p99 ≤ 1.1 × baseline)
Overall pass if no critical metric fails and the aggregate score ≥ threshold; otherwise rollback
```

Include **business metrics** (orders per minute, payment success), not just infrastructure, and run the canary long enough to cover daily peaks and background jobs (a service that runs a heavy job at 2 a.m. must be observed through 2 a.m.).

### Order and pacing

Roll out by **risk tier and blast radius**:

1. Internal tools, batch jobs, non-critical services (build confidence, find playbook gaps)
2. Mid-tier services, in waves of tens or hundreds
3. Customer-facing, high-traffic services, in smaller waves with closer monitoring and not during peak events or change freezes
4. Stateful and special cases (databases clients, services with native libraries, long-running jobs): individually, with owners
5. **Stragglers:** the last 5–10% always take the most effort: orphaned services, ancient frameworks, services whose owners left. Decide for each: migrate, rewrite, or retire

Avoid rolling everything out in the same region at once; stagger by region or availability zone so a regional problem is contained. Respect the usual operational calendar: no mass changes before holidays or peak-sale days.

### Defend against regressions after the fact

- **Keep rollback cheap:** the old image stays available; a one-click revert; the previous JDK version flag retained for a period
- **Watch the long tail:** some problems appear after days (a slow native-memory leak, a certificate expiry, a monthly batch job)
- **Update the golden path:** the new project template, base image and CI default to the new JDK so new services start modern
- **Add guardrails:** CI checks that fail if a service pins an unsupported JDK; dashboards of version distribution per team; a policy that images older than N months are rebuilt automatically
- **Use the upgrade to pay down debt:** remove obsolete flags, dead dependencies and forked libraries; document findings

### Business case and outcomes

Programmes like these are justified by measurable results. Teams commonly report (varies by workload; treat as illustrative, not as promises):

| Benefit | How it appears |
|---|---|
| **Lower GC pauses** (e.g. moving to a modern concurrent collector) | Tail latency down, fewer timeout-related errors |
| **Higher throughput per core** | Fewer instances for the same traffic; cloud cost savings |
| **Lower memory use** | Smaller containers, higher bin-packing density |
| **Security compliance** | Supported JDKs receive vulnerability fixes; audit findings closed |
| **Developer productivity** | Modern language features, better tooling, faster builds in some cases |
| **Easier future upgrades** | The pipeline, inventory and playbook make the next upgrade routine |

The best argument is the *cost of staying put* (rising security exposure, blocked framework upgrades, extended-support fees, difficulty hiring) set against a pipeline that, once built, makes every future upgrade cheap.

### The whole answer, in one minute

> "I'd treat a JDK upgrade as a pipeline, not a project. First an inventory: every application's JDK, flags and agents, dependency trees from SBOMs, owners and criticality. Then work bottom-up: build tools, shared libraries and third-party dependencies, with CI building on both JDKs, `jdeps`, `jdeprscan` and OpenRewrite finding breakage, and the bytecode target kept the same so the runtime move is separated from adopting new language features. I pilot on a mix of easy services and demanding ones, large heaps and high traffic with engaged owners, running canaries beside the old runtime on the same traffic and comparing errors, tail latency, GC, CPU and memory, and I record every finding in a playbook. For the fleet, bots open pull requests with the mechanical changes, each service's CI validates them, canary deploys are approved or rolled back automatically by a metric gate that includes business metrics, in waves by risk tier and region, with stragglers handled individually. A very large single application follows the same ideas with dual-JDK builds, bulk fixes and cohort rollout. Afterwards I update the golden path and guardrails, so the next upgrade is routine."

### Reading the diagram

Four boxes: `build tools (first)`, `libraries (compatible)`, `early services (measure)` and `fleet (automate)`. **Each box makes the next one possible: working tools, then compatible libraries, then evidence from early services, and finally scripts that repeat the proven change across every remaining service, with metrics deciding whether each step stands.** Say who or what makes the change in the last box and who or what approves it.

### What an interviewer will push on

*"How do you roll a JDK upgrade out to thousands of services?"* "Automation makes the change, metrics approve it: bots open pull requests with mechanical edits, each service's CI validates them, a canary on the new runtime is compared with the baseline by an automated metric gate including business metrics, then promoted in waves by risk tier and region with automatic rollback, and humans handle the exceptions and stragglers."

*"How do you justify the effort?"* "Weigh the cost of staying put (security exposure, blocked framework upgrades, extended-support fees) against measurable gains such as lower pauses, higher throughput per core and smaller instances, and note that the pipeline built makes every later upgrade cheap."

> **New words**
> - **Automated canary analysis:** statistical comparison of canary and baseline metrics.
> - **Mechanical change:** an edit a script can apply safely.
> - **Wave:** a batch of services upgraded together.
> - **Straggler:** a service that lags behind the migration.
> - **Guardrail:** an automated check preventing regression to old versions.
> - **Golden path:** the default template for new services.
> - **Change freeze:** a period when risky changes are avoided.
> - **Risk tier:** a classification of services by criticality.

### Check yourself

**1. Who approves each service's move to the new JDK in a mature pipeline?**
An automated metric gate comparing the canary against the baseline, with humans only handling exceptions.

**2. Why observe a canary through a full business cycle?**
Some problems only appear at daily peaks or during scheduled background jobs.
