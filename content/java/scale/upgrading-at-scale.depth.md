## Going deeper

Separate the steps: update build tools and libraries while still on the old version, then run on the new runtime with the old bytecode target, then raise the target. `jdeps` reports internal API use before you start. Flags accumulated over years should be reviewed, since removed ones stop the JVM from starting. Compare canaries on latency, CPU and memory, and keep the old image deployable.

## Harder questions, answered

**How do you persuade teams to upgrade?** Make it cheap with automated changes, show the measured gains and give the old version an end date backed by the platform.

**What if one library has no compatible version?** Replace it, fork it temporarily or isolate that service, with an owner and a deadline.
