## 1
### Contract: code to the interface

Think of the **electrical socket** in your home. The socket promises one thing: "put a three-pin plug in me and I'll supply 230 V". It doesn't care whether you plug in a fan, a phone charger or a mixer grinder, and the fan doesn't care whether the power comes from a coal plant in Chandrapur or a solar farm in Rajasthan. The **socket's shape is the contract**; both sides depend on the shape, never on each other.

An **interface** in Java is that socket shape. The caption: *"The caller knows only what a `Sender` can do."* The picture shows one box: `caller (uses Sender)`.

### A first interface

```java
public interface Sender {
    void send(String to, String message);
}
```

It lists *what* can be done, with no *how*. A caller uses it like this:

```java
class OrderService {
    private final Sender sender;                         // type is the interface, not a concrete class

    OrderService(Sender sender) { this.sender = sender; }

    void confirm(Order order) {
        sender.send(order.customerEmail(), "Your order " + order.id() + " is confirmed");
    }
}
```

`OrderService` has no idea whether it sends email, SMS or a WhatsApp message. It never mentions `EmailSender`. That ignorance is a strength, called **loose coupling**.

### Why depend on contracts, not classes

| If `OrderService` depends on... | Then... |
|---|---|
| `EmailSender` (a concrete class) | Switching to SMS means editing `OrderService`; testing it means sending real email or fighting a mocking tool |
| `Sender` (an interface) | Switching is a one-line change where you create `OrderService`; tests pass a fake |

This is the **Dependency Inversion Principle** from the SOLID lesson: high-level code (the order logic) should not depend on low-level details (how email works); both should depend on an abstraction.

### What an interface can contain

```java
public interface Sender {
    void send(String to, String message);               // abstract method: implementers must provide it

    default void sendAll(List<String> to, String m) {     // default method (Java 8+): a ready-made body
        for (String t : to) send(t, m);
    }

    static Sender noop() { return (to, m) -> {}; }        // static helper

    int MAX_LENGTH = 1_000;                                // constants (implicitly public static final)
}
```

- **Abstract methods:** the contract
- **Default methods:** let you add a method to an interface without breaking existing implementers (the reason `List.sort` and `Map.forEach` could be added in Java 8)
- **Static methods:** helpers that belong with the interface
- **Private methods** (Java 9+): share code between default methods

A class can implement **many** interfaces (`class Foo implements A, B, C`), but extend only **one** class. That solves the "diamond problem" Java's designers wanted to avoid: if two interfaces provide the same default method, the class must say which one wins.

### Functional interfaces: contracts of one method

An interface with exactly one abstract method is a **functional interface**, and can be implemented with a **lambda**:

```java
Sender consoleSender = (to, message) -> System.out.println(to + ": " + message);
```

`Runnable`, `Comparator`, `Function`, `Predicate` are all functional interfaces. A later lesson explores lambdas.

### The principle in the standard library

```java
List<String> names = new ArrayList<>();      // declare as List; construct an ArrayList
Map<String, Integer> counts = new HashMap<>();
Set<Long> ids = new TreeSet<>();
```

Declaring the variable by interface (`List`, `Map`, `Set`) means you can swap `ArrayList` for `LinkedList` or an immutable list without touching other code. A method signature `void process(Collection<Order> orders)` accepts a list, a set, or a queue: the *most general type that does the job*.

### Contracts have rules beyond signatures

A signature says what a method takes and returns; the **contract** also includes behaviour: "`send` must not return until the message is accepted"; "`compare` must be consistent"; "`close` must be idempotent". Document them in Javadoc, and encode them in **contract tests** (one test suite that every implementation must pass). The **Liskov Substitution Principle** says any implementation must be usable wherever the interface is expected, without surprising the caller. An implementation that throws `UnsupportedOperationException` for half the methods violates it.

### Reading the diagram

One box: `caller (uses Sender)`. **The caller points only at the interface name; there is no box yet for any real implementation.** Say which line of `OrderService` would have to change if it were tied to `EmailSender` instead.

### What an interviewer will push on

*"Why program to an interface?"* "It decouples callers from implementations, so I can swap, extend or fake the implementation without changing the caller: easier testing, easier evolution. It follows the dependency inversion principle."

*"What are default methods for?"* "To add behaviour to an interface without breaking classes that already implement it, and to supply convenient shared behaviour built on the abstract methods."

> **New words**
> - **Interface:** a type declaring a set of methods, a contract.
> - **Implementation:** a class that fulfils an interface.
> - **Loose coupling:** parts depend on contracts, not on each other's internals.
> - **Default method:** an interface method with a body.
> - **Functional interface:** an interface with a single abstract method.
> - **Liskov Substitution Principle:** subtypes must be usable wherever the supertype is.
> - **Dependency Inversion:** depend on abstractions, not concretions.

### Check yourself

**1. Why does `OrderService` take a `Sender` rather than an `EmailSender`?**
So any implementation (email, SMS, a test fake) can be supplied without changing the service.

**2. How many interfaces can a class implement?**
Any number, though it can extend only one class.

## 2
### Implement: many implementations

The caption: *"Email, SMS and a fake for tests all satisfy the same contract."* The picture adds `Sender (interface)` and `EmailSender (implements)`: `caller → Sender → EmailSender`.

### Several classes, one contract

```java
public class EmailSender implements Sender {
    private final SmtpClient smtp;
    public EmailSender(SmtpClient smtp) { this.smtp = smtp; }

    @Override
    public void send(String to, String message) {
        smtp.deliver(to, "Notification", message);
    }
}

public class SmsSender implements Sender {
    private final SmsGateway gateway;
    public SmsSender(SmsGateway gateway) { this.gateway = gateway; }

    @Override
    public void send(String to, String message) {
        gateway.text(to, message.length() > 160 ? message.substring(0, 157) + "..." : message);
    }
}

public class FakeSender implements Sender {                 // for tests
    public final List<String> sent = new ArrayList<>();
    @Override public void send(String to, String message) { sent.add(to + ": " + message); }
}
```

`@Override` asks the compiler to verify you're really overriding an interface or parent method: a typo in the name becomes a compile error instead of a silently unused method.

### Choosing the implementation

The decision happens **in one place**, at the program's edge (often called the *composition root*, or in a Spring configuration):

```java
Sender sender = config.useSms() ? new SmsSender(gateway) : new EmailSender(smtp);
var service = new OrderService(sender);
```

Everything else just receives a `Sender`. That's **dependency injection**: giving an object its collaborators instead of letting it create them (`new EmailSender()` inside `OrderService` would lock it in). Frameworks like Spring automate the wiring, but the idea is plain constructor parameters.

### Testing becomes easy

```java
@Test
void confirmSendsOneMessageToTheCustomer() {
    var fake = new FakeSender();
    var service = new OrderService(fake);

    service.confirm(new Order("A100", "asha@example.com"));

    assertEquals(List.of("asha@example.com: Your order A100 is confirmed"), fake.sent);
}
```

No network, no SMTP server, no flakiness, and the test runs in microseconds. A hand-written fake like this is often clearer than a mocking framework.

### Polymorphism: the mechanism

When you call `sender.send(...)`, which code runs? The one belonging to the **actual object** at run time, not the declared type. This is **polymorphism** ("many forms"), implemented by **dynamic dispatch**: each object carries a pointer to its class, which has a table (**vtable**) of its method implementations; the call looks up `send` there. Cost: tiny, and the JIT removes it when only one implementation is seen (monomorphic inlining, from the JVM lesson).

```java
Sender s = new SmsSender(gateway);        // declared type Sender, actual type SmsSender
s.send("98xxxxxx", "hi");                  // runs SmsSender.send
```

### Classes: inheritance (extends)

A class can also extend another class, inheriting its fields and methods:

```java
class Animal {
    protected String name;
    void eat() { System.out.println(name + " eats"); }
}
class Dog extends Animal {
    void bark() { System.out.println(name + " barks"); }
    @Override void eat() { super.eat(); System.out.println("(wags tail)"); }
}
```

Rules: single inheritance (one parent), a subclass can **override** non-`final` methods, `super` refers to the parent, and constructors chain upward (`super(...)` runs first). `final` on a class forbids extending it (`String` is final); `abstract` classes can't be instantiated and may leave methods for subclasses:

```java
abstract class Shape {
    abstract double area();                       // subclasses must implement
    String describe() { return getClass().getSimpleName() + " area " + area(); }   // shared code
}
```

### Interface or abstract class?

| | Interface | Abstract class |
|---|---|---|
| Multiple per class | Yes | No: one parent only |
| Instance fields | No (constants only) | Yes |
| Constructors | No | Yes |
| Shared state | No | Yes |
| Typical use | A role or capability (`Comparable`, `Closeable`) | A partial implementation with shared state, a template |

Default choice: **an interface for the contract**, optionally with an abstract skeleton class for shared code (like `AbstractList` implementing parts of `List`).

### `instanceof` and casts: a smell if frequent

```java
if (sender instanceof SmsSender sms) { sms.setSenderId("MYSHOP"); }   // pattern matching (Java 16+)
```

Occasional checks are fine, but a method full of `instanceof` chains means behaviour belongs *in* the types (polymorphism) or the hierarchy should be sealed with a switch (next lessons).

### Overriding rules to remember

- The signature must match; the return type may be a subtype (covariant); access can't be reduced; checked exceptions can't be broadened
- You can't override `static`, `private` or `final` methods (static ones are *hidden*, which confuses)
- `equals`/`hashCode`/`toString` are overridden from `Object`, which every class extends
- Calling an overridable method from a constructor is dangerous (the subclass part isn't initialised yet)

### Reading the diagram

Three boxes: `caller (uses Sender)`, `Sender (interface)` and `EmailSender (implements)`. **The caller's arrow ends at the interface, and the interface's arrow ends at one implementation; adding SmsSender or FakeSender adds boxes on the right and leaves the left unchanged.** Say which box you'd add for a Slack sender, and which boxes you'd not touch.

### What an interviewer will push on

*"What is polymorphism?"* "Calling a method through a supertype and getting the behaviour of the actual object, selected at run time via dynamic dispatch. It lets the caller work with any implementation of a contract."

*"Abstract class or interface?"* "An interface for a contract or capability, since a class can implement many; an abstract class when implementations share state or a skeleton algorithm. Often both: an interface plus an abstract base for convenience."

> **New words**
> - **`implements` / `extends`:** declares fulfilling an interface / inheriting from a class.
> - **`@Override`:** asks the compiler to check an override.
> - **Polymorphism:** one call, behaviour chosen by the actual object.
> - **Dynamic dispatch:** run-time method selection (vtable).
> - **Composition root:** the place where objects are created and wired.
> - **Dependency injection:** supplying collaborators from outside.
> - **Abstract class:** a partially implemented class that can't be instantiated.
> - **Fake:** a simple working substitute used in tests.

### Check yourself

**1. If `Sender s = new SmsSender(...)`, which `send` does `s.send(...)` run?**
`SmsSender.send`, chosen at run time from the actual object.

**2. Why is a hand-written `FakeSender` often a good test double?**
It's simple, deterministic and lets the test assert on what was sent, without network or a mocking framework.

## 3
### Compose: add behaviour by wrapping

Inheritance is the first tool people reach for, and often the wrong one. The caption: *"A retrying sender holds another sender. No subclass per combination."* The picture adds `RetryingSender (wraps it)`.

### The inheritance explosion

Suppose you need email, SMS, plus optional **retrying**, optional **logging**, optional **rate limiting**. With subclasses:

```
EmailSender, SmsSender
RetryingEmailSender, RetryingSmsSender
LoggingEmailSender, LoggingSmsSender, LoggingRetryingEmailSender, ...
```

2 transports × 2³ optional features = **16 classes**, and adding a feature doubles the count. And each subclass is welded to its parent at compile time.

### Composition: wrap, don't extend

A **decorator** *implements the same interface* and *holds another instance of it*:

```java
public class RetryingSender implements Sender {
    private final Sender delegate;
    private final int attempts;

    public RetryingSender(Sender delegate, int attempts) {
        this.delegate = delegate;
        this.attempts = attempts;
    }

    @Override
    public void send(String to, String message) {
        RuntimeException last = null;
        for (int i = 1; i <= attempts; i++) {
            try {
                delegate.send(to, message);
                return;
            } catch (RuntimeException e) {
                last = e;
                sleepQuietly(100L * i);                // simple back-off
            }
        }
        throw new SendFailedException("gave up after " + attempts + " attempts", last);
    }
}

public class LoggingSender implements Sender {
    private final Sender delegate;
    public LoggingSender(Sender delegate) { this.delegate = delegate; }
    @Override public void send(String to, String message) {
        log.info("sending to {}", to);
        delegate.send(to, message);
        log.info("sent to {}", to);
    }
}
```

Combine at run time, like Lego:

```java
Sender sender = new LoggingSender(new RetryingSender(new EmailSender(smtp), 3));
```

Now **N features need N small classes, in any combination and order**. The caller still sees just a `Sender`. The picture shows exactly this: `RetryingSender` wraps the implementation, so it sits after `EmailSender` in the chain.

```
caller ──▶ LoggingSender ──▶ RetryingSender ──▶ EmailSender ──▶ SMTP
           (logs)            (retries on fail)   (does the work)
```

Order matters: logging *outside* retry logs one line per logical send; logging *inside* logs each attempt. You choose by how you stack them.

### Why composition beats inheritance (usually)

The classic advice (from *Effective Java*, Item 18): **favour composition over inheritance.** Reasons:

1. **Inheritance breaks encapsulation.** A subclass depends on the parent's *implementation details*. Famous example: a `HashSet` subclass that counts added elements by overriding `add` and `addAll`; because `HashSet.addAll` internally calls `add`, each element gets counted **twice**. The subclass author had to know the parent's internals
2. **The parent can change under you** (the fragile base class problem): a new internal call in a library upgrade silently changes your subclass's behaviour
3. **It's static.** Behaviour is fixed at compile time; composition lets you pick at run time (config, feature flags, tests)
4. **Single inheritance** limits you to one parent; you can compose many collaborators
5. **Testing:** a composed object can be tested with fake collaborators; a deep hierarchy drags in everything above it
6. **Liskov risk:** subclasses that can't honour the parent's contract cause surprises

Inheritance is right when there's a true **is-a** relationship, the parent is **designed for extension** (documented, with protected hooks), and the subclass is a genuine substitutable specialisation (`ArrayList extends AbstractList`). Otherwise, use **has-a**: hold a collaborator and delegate.

### Composition patterns you'll meet

| Pattern | Idea | Java example |
|---|---|---|
| **Decorator** | Same interface, adds behaviour | `BufferedInputStream(new FileInputStream(f))`, `Collections.unmodifiableList` |
| **Adapter** | Different interface, converts | `InputStreamReader` (bytes → characters) |
| **Proxy** | Controls access (lazy, remote, secured) | JDK dynamic proxies, Spring AOP |
| **Strategy** | Swap an algorithm | `Comparator` passed to `sort` |
| **Delegation** | Forward calls to a helper | `class Stack { private final Deque d; ... }` |
| **Chain of responsibility** | Pass along until handled | Servlet filters, Spring Security filter chain |

All of them are "hold an interface-typed object, call it". They're how the pattern chapters of the LLD track become concrete.

### The wrapper idiom: spotting the cross-cutting concern

Retry, logging, caching, metrics, timeouts, authorisation, circuit breaking: **cross-cutting concerns** that apply to many operations. Decorating the interface keeps each concern in one small class, tested alone, switched on in configuration. Frameworks automate this (Spring AOP, interceptors), but the manual wrapper is the clearest way to see it.

```java
Sender sender = new MetricsSender(
                  new CircuitBreakingSender(
                    new RetryingSender(
                      new SmsSender(gateway), 3)), registry);
```

### Delegation in the other direction: using the standard classes

When tempted to `extends ArrayList<Order>` to get list behaviour plus a few extras, instead hold one:

```java
class OrderBook {
    private final List<Order> orders = new ArrayList<>();       // has-a
    void add(Order o) { ... validation ... orders.add(o); }
    List<Order> all() { return List.copyOf(orders); }
}
```

You expose only what you want (not 30 inherited methods that could break your invariants), and can change the internal structure later.

### Cost of composition

More small classes and some boilerplate forwarding. Languages help: Kotlin has `by` delegation; Java has records, lambdas and Lombok's `@Delegate` (use cautiously). A lambda can be a decorator too:

```java
Sender logging = (to, msg) -> { log.info("to {}", to); real.send(to, msg); };
```

### Reading the diagram

Four boxes: `caller (uses Sender)` → `Sender (interface)` → `EmailSender (implements)` → `RetryingSender (wraps it)`. **The wrapper holds the real implementation inside it: the caller sees one `Sender`, with extra behaviour hidden between it and the transport.** Say how you'd add logging on top without writing a new subclass of any existing class.

### What an interviewer will push on

*"Composition versus inheritance?"* "I default to composition: hold a collaborator behind an interface and delegate. Inheritance couples a subclass to the parent's implementation, is fixed at compile time and doesn't scale to combinations of features, whereas decorators combine at run time. I use inheritance only for a real is-a relationship in a class designed for extension."

*"Give an example of the decorator pattern in the JDK."* "`BufferedReader` wrapping an `InputStreamReader` wrapping a `FileInputStream`: each layer implements the same abstraction and adds one behaviour. Similarly `Collections.unmodifiableList`."

### The whole answer, in one minute

> "I code to interfaces: callers depend on a contract like `Sender`, so the implementation can be email, SMS or a test fake, chosen in one place and injected through the constructor, which makes the code loosely coupled and easy to test. At run time dynamic dispatch runs the actual object's method. To add behaviour such as retries, logging or metrics I compose rather than inherit: a decorator implements the same interface and wraps another one, so any combination is built by stacking small classes instead of a subclass per combination. I reserve inheritance for genuine is-a relationships in classes designed for extension, because subclasses depend on the parent's internals and are fixed at compile time."

> **New words**
> - **Composition:** building behaviour by holding other objects.
> - **Decorator:** a wrapper with the same interface that adds behaviour.
> - **Delegation:** forwarding a call to a held object.
> - **Fragile base class problem:** parent changes break subclasses.
> - **Cross-cutting concern:** behaviour needed across many operations (logging, retry).
> - **Adapter / Proxy / Strategy:** patterns for converting, controlling and swapping behaviour.
> - **Is-a / has-a:** inheritance relationship / composition relationship.

### Check yourself

**1. Why does a `RetryingSender` take a `Sender` in its constructor?**
It wraps any implementation, adding retries without needing a subclass for each transport.

**2. Name two problems with inheriting from a concrete class like `HashSet`.**
It couples you to the parent's internals (e.g. `addAll` calling `add`), and a parent change can silently break your subclass.
