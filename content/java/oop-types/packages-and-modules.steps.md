## 1
With packages by feature, everything about orders sits in one folder, and classes without a modifier are visible only there. Packaging by layer (`controllers`, `services`) forces most classes public, so anything can call anything. Java modules go further: `module-info.java` exports chosen packages and hides the rest at compile time and run time.

## 2
You declare five libraries and the build resolves eighty. Each transitive one can carry a security flaw or a licence you did not intend to accept. Run `mvn dependency:tree` or `gradle dependencies` to see who brought what, and remove unused entries. Every dependency is code you ship and have to upgrade.

## 3
If library A needs version 1 of a parser and B needs version 2, only one ends up on the classpath. Maven picks the nearest declaration, Gradle the newest by default. The loser fails with `NoSuchMethodError`, often on a rare path. Pin versions with a bill of materials so the choice is deliberate.
