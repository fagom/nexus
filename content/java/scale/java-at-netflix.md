## What was described

In a 2023 QCon talk, Paul Bakker of Netflix's Java platform team described the company's use of Java. The points below are from InfoQ's report of that talk and Netflix's later note on garbage collection; details will have changed since.

- An earlier design had a Groovy API server calling backend services, with RxJava and Hystrix for parallel calls and fault tolerance. It meant a script per endpoint, and reactive code proved hard.
- It moved to **GraphQL federation**: a gateway combines schemas served by many services, which talk to each other over gRPC.
- About 2,800 Java applications used about 1,500 libraries, on Azul's OpenJDK build, built with Gradle.
- Moving from Java 8 to 17 gave about 20% better CPU use, mostly from G1 improvements.
- Netflix later switched to Generational ZGC by default on JDK 21 and later.

## Decisions and trade-offs

Federation removes a central bottleneck team and adds a gateway whose query planning, limits and failures everyone depends on. A shared platform speeds up upgrades and limits how different teams can be.

## How it fails

A single client query can fan out to many services, so one slow subgraph slows the screen, and an unbounded query is a denial of service. Query cost limits and timeouts per field matter.

## In production

You do not need this architecture at small scale. The transferable ideas are: treat upgrades as regular work, measure before adopting a feature, and prefer simple blocking code with virtual threads over complex reactive code where it is enough. Netflix's own caution was that virtual threads are "not a free lunch".
