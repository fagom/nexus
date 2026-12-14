## Going deeper

Interfaces describe capability and allow multiple inheritance of type, with `default` methods for adding behaviour without breaking implementers. Fields are never overridden, only hidden. Overriding must not narrow access or throw broader checked exceptions, and `@Override` makes the compiler check that you really are overriding. A class not designed for extension should be `final`: once others override your methods, internal calls between them become part of your contract.

## Harder questions, answered

**Why composition over inheritance?** A subclass depends on how its parent calls its own methods. The classic case is a counting collection that counts twice because `addAll` calls `add`.

**Abstract class or interface?** An abstract class for shared state and a partial implementation among closely related types; an interface for a role any class may play.
