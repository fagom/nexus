---
title: Repainting every flat in the estate
level: advanced
minutes: 11
summary: "All 1,000 flats are to be repainted. Without a list of flats, without keys, and with people living in them. LinkedIn moved more than 1,000 applications to Java 11, Salesforce one single gigantic one to 17. Two very different ways, the same rules."
outcomes:
  - Plan a JDK upgrade
  - Automate mechanical changes
  - Choose the right pilots
  - Prepare a way back
key_points:
  - First the list. What have we got, on what version, who owns it?
  - Build tools and libraries first, then the runtime.
  - Compile for the old, run on the new. Two steps instead of one.
  - Pilots are the demanding services, not the easy ones.
  - Machines do the repetitive changes, metrics approve them.
references:
  - {kind: article, title: "LinkedIn's journey to Java 11", url: "https://engineering.linkedin.com/blog/2022/linkedin-s-journey-to-java-11", source: LinkedIn, minutes: 12, why: "The way with more than a thousand applications, with numbers and the order."}
  - {kind: article, title: "Behind Salesforce's JDK 11 to JDK 17 Migration", url: "https://engineering.salesforce.com/behind-salesforces-jdk-11-to-jdk-17-migration-lessons-for-modernizing-large-scale-java-applications/", source: Salesforce, minutes: 10, why: "The other extreme: one platform of gigantic size."}
  - {kind: docs, title: "OpenRewrite", url: "https://docs.openrewrite.org/", source: Moderne, minutes: 10, why: "Recipes that convert code safely, among other things for Java and Spring Boot upgrades."}
  - {kind: docs, title: "JDK 25", url: "https://openjdk.org/projects/jdk/25/", source: OpenJDK, minutes: 5, why: "The current destination."}
interview:
  - q: How do you upgrade 300 services to a new Java version?
    level: advanced
    a: "First an inventory: version, build tool, libraries, owner. Then the build tools and the common libraries to versions that support both. Then pilots, deliberately the ones with large heaps and high traffic, there the problems and also the gains are visible. From this comes a playbook and automation, OpenRewrite plus pull requests. Rolling out in waves with a metric comparison, and an easy way back. And at the end an end date for the old version."
  - q: What typically breaks from Java 8 or 11 to 17 and later?
    level: intermediate
    a: "Access to JDK internals, since 17 strongly encapsulated, so InaccessibleObjectException, usually in old versions of bytecode libraries such as Byte Buddy, Mockito, Lombok. From 8 on, additionally the removed modules such as JAXB. For Spring Boot 3 and later javax becomes jakarta. Removed GC flags, then the JVM doesn't even start. Most of it is solved with new library versions, not with add-opens."
---
A large housing estate decides: all 1,000 flats are to be repainted. You've got no list of flats, no keys, and people live in them. Do you start with the brush?

No. With a **notebook**.

Two companies have described how they did it, and their starting points couldn't be more different:

:::compare
title: Many small or one big
tabs:
  - label: LinkedIn, Java 8 → 11
    text: |
      More than **1,000 applications**, on over 320,000 hosts, from more than 2,000 repositories.

      The difficulty: the **number**. Each one's simple, but nobody wants to do it 1,000 times by hand.

      Result: none got worse, the best improved by up to 200%, mainly through newer garbage collectors.
  - label: Salesforce, 11 → 17
    text: |
      **One** core platform of about 15 GB.

      The difficulty: everything's connected with everything. Thousands of tests had to be adapted, and access to JDK internals removed.

      The solution: both versions **side by side** in operation, for months.
:::

## In this order

:::slides
title: From the inside to the outside
nodes:
  i: doc 0,1.4 List
  b: tool 3.8,1.4 Build tools
  l: panel 7.6,1.4 Libraries
  p: server 11.4,1.4 Pilots
  f: crowd 15.2,1.4 All
frames:
  - title: "The list"
    text: "Which service, which version, which libraries, **who owns it**? Half a day per hundred, if it's automatic. Whatever isn't on it will surprise you."
    hot: [i]
  - title: "The foundation"
    text: "Gradle or Maven, plugins, test tools, common libraries: to versions that run on the **old and new** JDK."
    links: ["i ~> b", "b ~> l"]
    hot: [b, l]
  - title: "Run, then compile"
    text: "First run the old code on the new JVM. That's possible and immediately brings the better GC. Only later use the new language features."
    links: ["i -> b", "b -> l", "l ~> p"]
    hot: [p]
  - title: "The rest"
    text: "With tools and experience from the pilots, wave by wave."
    links: ["i -> b", "b -> l", "l -> p", "p ~> f"]
    hot: [f]
:::

:::quiz
questions:
  - q: "Which service do you take first as the pilot?"
    options: ["The smallest, least important one", "One with a large heap and a lot of traffic, whose team wants to join in", "The oldest", "The one with the most code"]
    answer: 2
    why: "LinkedIn did it like that. The small one goes well and teaches you nothing. The demanding one shows problems **and** gains, and with \"30% less CPU\" you convince the others."
  - q: "`InaccessibleObjectException: Unable to make field private final byte[] java.lang.String.value accessible`. What's the best solution?"
    options: ["--add-opens for everything, permanently", "Go back to Java 8", "A newer version of the library that does this. add-opens only as a bridge, with a date", "Swallow the exception"]
    answer: 3
    why: "Since 17 the internals of the JDK are locked. Nearly all well-known libraries have long since adapted."
:::

## What usually breaks

:::sort
prompt: "When does it show up?"
buckets: [When starting, When compiling, Only under load]
items:
  - {text: "`Unrecognized VM option 'UseConcMarkSweepGC'`", into: When starting, why: "Switches that have been removed. Clear out the old list of flags, it's nearly always superfluous anyway."}
  - {text: "`javax.servlet` doesn't exist any more", into: When compiling, why: "With Spring Boot 3 and later: `jakarta.servlet`. A tool does that."}
  - {text: "The container uses more memory outside the heap", into: Only under load, why: "A different GC, different structures. That's why comparison under real load."}
  - {text: "Texts with ₹ in old files are broken", into: Only under load, why: "Since 18, UTF-8 is the default. Files written in a different encoding must be read explicitly."}
:::

## Let machines do it

`javax` → `jakarta` in 4,000 files: a person needs days and makes mistakes. **OpenRewrite** knows the structure of the code (not just the text), and has ready-made recipes: upgrade to Java 21 or 25, Spring Boot 3 to 4, JUnit 4 to 5.

```text
./mvnw org.openrewrite.maven:rewrite-maven-plugin:run \
  -Drewrite.recipeArtifactCoordinates=org.openrewrite.recipe:rewrite-migrate-java:RELEASE \
  -Drewrite.activeRecipes=org.openrewrite.java.migrate.UpgradeToJava21
```

For what no recipe covers, coding agents have become good: "Make the build green under JDK 25, change as little as possible." Their work comes as a pull request with tests, and a person reads it. The combination is strong: recipes for what's always the same, agents for the individual case, people for the decision.

:::order
prompt: "One wave"
items:
  - "The bot opens a pull request per service"
  - "Tests run under the old **and** the new version"
  - "The team approves"
  - "One copy with the new one, next to the old ones, same traffic"
  - "Compare: errors, 99th percentile, CPU, memory"
  - "All copies. The old image stays ready for a week"
why: "Step 4 is worth more than a hundred opinions. If the numbers are the same or better, go. If not, back within a minute."
:::

:::note
kind: insight
title: Why do it at all?
text: "**Security:** old versions eventually get no more updates, or only for money. **Costs:** newer garbage collectors and a better JIT often save CPU without a changed line of code. **People:** hardly anybody wants to work with a language from 2014. And the **distance** grows: from 21 to 25 is a small step, from 8 to 25 a project."
:::

:::cards
title: What you say to those who don't want to
items:
  - {front: "\"It's running, isn't it?\"", back: "Until the next security hole, for which there's no update for our version. Then we do it in three days under pressure."}
  - {front: "\"We have no time.\"", back: "Two days per service now. Or an average of two weeks in three years, since then Spring, database drivers and tests are out of date too."}
  - {front: "\"What's in it for me?\"", back: "Service X: −20% CPU, pauses from 200 to 2 ms. Here are the curves. (That's why you need the demanding pilot.)"}
:::

:::video
youtube_id: uViRlX-RahA
title: "Migrate to Java 21 using OpenRewrite"
channel: Moderne and OpenRewrite
minutes: 7
why: "A recipe at work, from the command to the finished diff."
:::

:::think
prompt: |
  120 services: 70 on 17, 30 on 11, 20 on 8. Six of them nobody knows any more. Your target: all on 25 by the end of the year, with two people on the platform team. How do you go about it, and what do you do with the six?
answer: |
  Two people can't convert 120 services. But they can make it so easy that the teams do it.

  1. **Weeks 1 and 2: the list**, automatic from the repositories, with owner and version, visible to all. A curve "share on 25".
  2. **Weeks 3 to 6: foundation.** Common libraries, base image, build template: capable of 17 and 25.
  3. **Weeks 5 to 10: three pilots**, one from each group. The one from Java 8 will hurt most, so begin with it early. After each, extend the instructions.
  4. **Then waves:** first the 70 from 17, since they're easy and the curve rises quickly. Bot, pull request, a morning's work each. Meanwhile the 30 from 11 begin.
  5. **The 20 from 8** need help: one of the two sits with the team for two days each. For each, also ask: is it still needed?

  **The six without an owner:** first look at whether anybody calls them (metrics, access logs). Announce it, then switch one off as a test for an hour, at 11 in the morning, when everybody's there. Often nobody comes forward: archive. If somebody does: now you know the owner. A service without an owner isn't an upgrade problem but a security risk.

  And the most important: **a date after which Java 8 no longer gets into production** (the build refuses), decided from above. Without it, 15 are left over at the end, and stay for five years. And after the end of the year not "finished", but: every two years, with the next LTS, again. Then it's small.
:::
