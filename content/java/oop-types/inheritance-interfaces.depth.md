## Going deeper

Interfaces describe capability and allow multiple inheritance of type, with `default` methods for adding behaviour without breaking implementers. Fields are never overridden, only hidden. Overriding must not narrow access or throw broader checked exceptions, and `@Override` makes the compiler check that you really are overriding. A class not designed for extension should be `final`: once others override your methods, internal calls between them become part of your contract.

## Harder questions, answered

**Why composition over inheritance?** A subclass depends on how its parent calls its own methods. The classic case is a counting collection that counts twice because `addAll` calls `add`.

**Abstract class or interface?** An abstract class for shared state and a partial implementation among closely related types; an interface for a role any class may play.

## A worked example

```java
interface Sender { void send(Message m); }

final class RetryingSender implements Sender {
    private final Sender next;
    private final int attempts;

    public void send(Message m) {
        for (int i = 1; ; i++) {
            try { next.send(m); return; }
            catch (TransientException e) { if (i >= attempts) throw e; }
        }
    }
}
```

The retry logic knows nothing about email. It works for any sender, including the fake in a test, where you make the first call fail and assert that the second succeeds. Real retries also need a delay with jitter, and the operation must be safe to repeat, or a message could be delivered twice.

## Common mistakes

- Extending a class only to reuse a helper method.
- Creating an interface with one implementation and no test double, which adds a file and no flexibility.
- Fat interfaces that force implementers to throw `UnsupportedOperationException`.
- Forgetting `@Override`, so a typo silently creates a new method.

## What interviewers probe

Expect abstract class versus interface. Interfaces can have default methods but no instance state; an abstract class can hold fields and constructors and is used when subclasses genuinely share state. You may be asked for the substitution principle: a subtype must work wherever the parent is expected, without surprising the caller. The classic violation is a square that extends a rectangle and changes both sides when one is set.

## Check yourself

**Why is a fake often better than a mock?** A fake is a small working implementation, so the test checks outcomes, such as which messages were recorded, instead of the exact calls made. It keeps passing when you refactor the internals.

**What happens if two interfaces give the same default method?** The class will not compile until it overrides the method and says which behaviour it wants, using `InterfaceName.super.method()` if it wants one of them.

## Before you move on

Name one place where you would still use inheritance, and why composition would be worse there.

## In one minute

Depend on interfaces and add behaviour by wrapping.
