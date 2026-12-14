## Going deeper

Separate the steps: update build tools and libraries while still on the old version, then run on the new runtime with the old bytecode target, then raise the target. `jdeps` reports internal API use before you start. Flags accumulated over years should be reviewed, since removed ones stop the JVM from starting. Compare canaries on latency, CPU and memory, and keep the old image deployable.

## Harder questions, answered

**How do you persuade teams to upgrade?** Make it cheap with automated changes, show the measured gains and give the old version an end date backed by the platform.

**What if one library has no compatible version?** Replace it, fork it temporarily or isolate that service, with an owner and a deadline.

## A worked example

A plan for 200 services moving from Java 11 to 21:

1. Inventory: name, owner, Java version, frameworks, traffic.
2. Run the old bytecode on the new runtime in CI and fix what breaks.
3. Upgrade build plugins and libraries while still on 11, so those changes ship on their own.
4. Move five demanding services, canary each and compare for a week.
5. Automate the changes, open pull requests and track progress on one dashboard.
6. Remove the old runtime image on a published date.

Typical breakages are libraries that generate bytecode or reach into JDK internals, removed modules such as JAXB after Java 8, changed default collectors and flags that no longer exist and stop the JVM from starting.

## Common mistakes

- Upgrading runtime, framework and libraries in one release, so a regression cannot be located.
- No baseline metrics to compare with.
- Keeping old tuning flags.
- Leaving the long tail without owners or a deadline.
- Assuming tests cover production behaviour under load.

## What interviewers probe

This is a leadership question in technical form. Show how you reduce risk (small reversible steps, canaries, shared fixes), how you get teams to move (tooling that does most of the work, visible progress, a deadline with support) and how you justify the cost: security support, performance, and hiring. Give the decision rule for rolling back. Quote company figures only from their published accounts, and say they depend on the workload.

## Check yourself

**Why separate the compile target from the runtime?** You can run on the new JVM first and gain from it while libraries still target the old release, then raise the language level later.

**What would you compare in a canary?** Error rate, latency percentiles, CPU, memory, pause times and start-up time, against instances of the old version under the same traffic.

## Practice

Upgrade a small project of your own by one long-term release and write down everything that broke and why. Run `jdeps --jdk-internals` on the jar to find reliance on internal APIs, and compile with deprecation warnings on.

Then turn your notes into a one-page plan for twenty services: order, owners, checks, rollback and a date. Include what you will say to a team that has no time this quarter, what help the platform group offers, and what risk remains if they stay behind. Migrations fail far more often on ownership and priority than on the code itself.

## In one minute

List what runs, prove the riskiest services first, fix shared libraries once, automate the changes, canary each rollout and publish a date for retiring the old version.
