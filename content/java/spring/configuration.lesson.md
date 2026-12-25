---
title: One room, many hotels
level: intermediate
minutes: 9
summary: "Every hotel in the chain has the same room standard. Goa additionally has beach towels, and guest 412 wants no feather pillow. Settings work in exactly these layers. And a wrong one should prevent the start, not surprise you at 3 at night."
outcomes:
  - Separate settings and code
  - Know which source wins
  - Bind settings to a checked record
  - Keep secrets out
key_points:
  - The same .jar for all environments. Only the settings differ.
  - The more specific beats the more general.
  - A record with @ConfigurationProperties instead of twenty @Value.
  - Check at the start. Better not started than wrongly started.
  - Never secrets in the repository.
references:
  - {kind: docs, title: "Externalized Configuration", url: "https://docs.spring.io/spring-boot/reference/features/external-config.html", source: Spring Boot, minutes: 25, why: "The complete order of the sources, and binding to records."}
  - {kind: docs, title: "Validation in Spring Boot", url: "https://docs.spring.io/spring-boot/reference/io/validation.html", source: Spring Boot, minutes: 5, why: "The annotations you use to check settings too."}
  - {kind: article, title: "The Twelve-Factor App: Config", url: "https://12factor.net/config", source: 12factor.net, minutes: 4, why: "The original idea, one page. With a good test: could you publish your code today?"}
interview:
  - q: In which order does Spring Boot apply settings?
    level: intermediate
    a: "From general to specific, and the later one wins. Roughly: application.yaml in the jar, then the profile file, files outside the jar, environment variables, and at the top command line arguments. So I can have sensible defaults in the jar and override single values per environment. If I don't know where a value comes from, the actuator's env endpoint shows me the source."
  - q: How do you deal with secrets?
    level: intermediate
    a: "Never in the repository, not in a private one either, they stay in the history. They come at runtime from a secret store such as Vault or the cloud provider's, as a file or environment variable. Locally each person has their own. If one got into the repository, deleting isn't enough, it has to be replaced. And I make sure that toString of my settings record doesn't print them."
---
A hotel chain. Every room: white sheets, kettle, wifi. In **Goa** additionally beach towels. And guest **412** wants an extra pillow and no minibar.

You don't write three complete room descriptions for this. You put layers on top of one another: standard, then location, then guest. **The more specific wins.**

:::slides
title: Where does the timeout come from?
frames:
  - title: "application.yaml, in the .jar"
    text: "The standard for all."
    viz:
      - {type: map, title: settings, entries: [[shop.timeout, "2s"], [shop.retries, "3"], [shop.url, "localhost"]], tones: {shop.timeout: blue, shop.retries: blue, shop.url: blue}}
  - title: "application-prod.yaml, profile \"prod\""
    text: "Overrides only what's different."
    viz:
      - {type: map, title: settings, entries: [[shop.timeout, "2s"], [shop.retries, "3"], [shop.url, "pay.example"]], tones: {shop.timeout: blue, shop.retries: blue, shop.url: amber}}
  - title: "Environment variable SHOP_TIMEOUT=5s"
    text: "The most specific. Wins."
    viz:
      - {type: map, title: settings, entries: [[shop.timeout, "5s"], [shop.retries, "3"], [shop.url, "pay.example"]], tones: {shop.timeout: found, shop.retries: blue, shop.url: amber}}
:::

The benefit: the **same** .jar that was tested goes into production. If you build a separate one for each environment, you've tested a different program from the one that's running.

:::quiz
questions:
  - q: "In the YAML it says `shop.timeout: 2s`, as an environment variable `SHOP_TIMEOUT=5s`. What applies?"
    options: ["2s", "Both", "Error", "5s: environment variables beat files"]
    answer: 4
    why: "`SHOP_TIMEOUT` and `shop.timeout` mean the same: capitals, and underscores instead of points."
  - q: "\"Somewhere there's a wrong value, but I don't know where it comes from.\" What helps?"
    options: ["The actuator endpoint /actuator/env: it names the source of each value", "Searching all the files", "Restarting", "Deleting the profile"]
    answer: 1
    why: "And make sure that it isn't publicly reachable."
:::

## A record instead of loose strings

:::compare
title: Two ways of reading
tabs:
  - label: "Scattered: @Value"
    text: |
      ```text
      @Value("${shop.timeout}") String timeout;
      @Value("${shop.retries:3}") int retries;
      ```
      In twelve classes. "2s" as a String: is it seconds? Who checks?
  - label: "Bundled: a record"
    text: |
      ```text
      @ConfigurationProperties("shop")
      @Validated
      record ShopSettings(
          @NotNull URI url,
          @DefaultValue("2s") Duration timeout,
          @Min(0) @Max(5) @DefaultValue("3") int retries) {}
      ```
      Typed, checked, in one place, and documented in passing. The IDE completes the names in the YAML.
:::

Under the bonnet it's a `Binder`, and you can watch it at work:

```java
import org.springframework.boot.context.properties.bind.*;
import org.springframework.boot.context.properties.source.*;
import java.time.Duration;
record ShopSettings(java.net.URI url, Duration timeout, @DefaultValue("3") int retries) {}
var source = new MapConfigurationPropertySource(Map.of("shop.url", "https://pay.example", "shop.timeout", "2s"));
new Binder(source).bind("shop", ShopSettings.class).get()
// ShopSettings[url=https://pay.example, timeout=PT2S, retries=3]
```

`2s` has become a `Duration`, and the missing `retries` the default.

## Better not started

`retries: -1`. The service starts happily, and the loop `for (i = 0; i <= retries; i++)` never runs. Not a single payment goes out, and nobody sees an error.

With `@Min(0)`: *"shop.retries must be greater than or equal to 0"*, the start breaks off, the deployment stops, the old version keeps running. **An error of ten seconds instead of an evening.**

:::sort
prompt: Where does it belong?
buckets: [In the code, In the settings, In the secret store]
items:
  - {text: "The address of the payment provider", into: In the settings, why: "A different one per environment."}
  - {text: "The database password", into: In the secret store, why: "Never in Git."}
  - {text: "\"An order has at least one item\"", into: In the code, why: "A rule and not a setting. It's the same everywhere."}
  - {text: "Time limits, sizes of pools", into: In the settings, why: "You want to be able to change them without a new build."}
  - {text: "The key for signing tokens", into: In the secret store, why: "Whoever has it can be anybody."}
:::

:::note
kind: warning
title: It's in the history
text: "A password that was once committed stays in the Git history, even if you delete it in the next commit. Bots search public repositories within minutes. There's only one repair: **make it invalid and create a new one**."
:::

## Profiles, sparingly

`SPRING_PROFILES_ACTIVE=prod` switches on `application-prod.yaml`. Good for a few: `local`, `test`, `prod`. Bad when they start to multiply (`prod-eu-new-customerX`), since then nobody knows any more which combination has ever been tested.

And no `if (profile.equals("prod"))` in the code. That's a path that runs in production for the first time. Better a setting that says what it's about: `shop.emails.enabled=false`.

:::order
prompt: "A new setting"
items:
  - "Does it have to be a setting at all? Who'd ever change it?"
  - "Into the record, with a type and a unit"
  - "A safe default"
  - "Limits for checking"
  - "Try what happens with a wrong value"
why: "Each setting doubles the number of possible states. 20 switches are a million combinations, of which you've tested two."
:::

:::cards
title: Small things that help
items:
  - {front: "Units", back: "`Duration` and `DataSize`: `2s`, `10MB`. Never `timeout: 2000`."}
  - {front: "Show it at the start", back: "Log the important values once, without secrets."}
  - {front: "`.env` locally", back: "In `.gitignore`. And a `.env.example` without values in the repository."}
  - {front: "`toString`", back: "A record prints everything. Override it for records with secrets."}
:::

:::video
youtube_id: P91tqdWUHE4
title: "Spring profiles explained - the right way to use Spring profiles in your applications"
channel: Java Brains
minutes: 17
why: "What profiles are meant for, and what they aren't."
:::

:::think
prompt: |
  A colleague changes the time limit for the payment provider in production from 2 s to 20 s, by environment variable, without a review ("it's only a setting"). Two hours later the entire shop's down. How are the two connected, and what do you change in the way you work?
answer: |
  The provider had been slow, so it was "solved" by waiting longer. Now each request holds a thread for up to 20 s instead of 2. With 100 payments a second: 100 × 20 = **2,000** at the same time instead of 200. The thread pool's empty, so is the connection pool. The home page, which has nothing to do with paying, gets no thread any more. Everything's down.

  A setting can do as much as a line of code. The colleague changed the behaviour in production, without a test, without a second person, and in the Git log there's nothing about it.

  What I'd change:

  1. **Settings are in Git** (except for secrets), and go the same way as code: pull request, second pair of eyes, automatic rollout. Then after an incident you can see what changed at 16:00.
  2. **Limits in the record.** `@DurationMax(seconds = 5) Duration timeout`. Whoever really wants 20 has to change the limit, and that gets talked about.
  3. **Roll out gradually**, first one copy, then all.
  4. In the incident report the first question is always: what changed? **Including settings.**

  And without blame. The system allowed a person to do this by typing one line. That's what gets repaired.
:::
