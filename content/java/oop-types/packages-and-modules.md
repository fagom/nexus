## Packages

A package is a namespace and an access boundary. Organising by feature keeps related classes together and lets most of them stay package-private. Organising by layer (`controllers`, `services`, `repositories`) forces everything to be public.

## Modules

`module-info.java` declares what a module `requires` and `exports`. The JDK itself is modular, which is why `jlink` can build a small runtime with only the modules an application needs. Most applications still run on the classpath.

## Dependencies

Maven and Gradle resolve a graph of transitive dependencies. When two ask for different versions of a library, one is chosen (Maven: the nearest; Gradle: the newest). A bill of materials (BOM), such as Spring Boot's, pins a tested set.

## Decisions and trade-offs

- **Add a library or write it?** A library saves time but brings transitive code, licences and upgrades. For twenty lines of logic, write them.
- **Monorepo or many repositories?** One repository makes cross-cutting changes atomic but needs tooling; many give team independence and version drift.
- **Version ranges** make builds non-reproducible. Pin versions and upgrade deliberately, with a bot proposing the changes.

## How it fails

- `ClassNotFoundException` or `NoSuchMethodError` only on a rarely used path, in production.
- A vulnerable transitive library nobody knew was there. The 2021 Log4j vulnerability was found in many applications only by scanning their full dependency trees.
- Circular dependencies between your own packages, which make any change ripple.

## In production

Generate a software bill of materials in the build, scan it continuously, and be able to answer "where do we run version N of library L?" in minutes. Fail the build on duplicate classes. Keep your public API package small and everything else internal.
