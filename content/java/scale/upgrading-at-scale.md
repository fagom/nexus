## LinkedIn: Java 8 to 11

LinkedIn's 2022 write-up reports over 1,000 Java applications on more than 320,000 hosts, and over 2,000 repositories to change. Build tooling (Gradle 5 or later) came first. Early adopters were chosen for large heaps, host count and request rate, across stateless and stateful services. No application degraded; the best cases improved latency and throughput by up to 200%, mostly with newer collectors. Automation made the small team's job possible.

## Salesforce: JDK 11 to 17

Salesforce describes migrating a core platform of about 15 GB. JDK 17's stronger encapsulation broke access to internal APIs; libraries such as Byte Buddy and Mockito had to be updated, and thousands of tests were updated or rewritten. Parallel infrastructure let JDK 11 and 17 run side by side.

## Decisions and trade-offs

- **All at once or service by service?** Gradual limits damage and prolongs supporting two versions.
- **Compile target:** raise the runtime first, then the language level, so rollback stays possible.

## How it fails

Reflection into internals that now throws; a removed module such as the Java EE APIs dropped in 11; different default collector or locale data changing behaviour; a performance test that used too little load.

## In production

Keep dependencies current all year so the upgrade itself is small. Track the fleet's versions on a dashboard and set a date for the old one to end.
