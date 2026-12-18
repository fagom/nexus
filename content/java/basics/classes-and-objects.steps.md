## 1
### Object: state with its rules

Think of a **passbook savings account** at a bank counter. The balance isn't a number you scribble on yourself; you can only *ask the clerk* to deposit or withdraw. The clerk checks the rules ("minimum balance, no negative amounts"), updates the ledger and stamps the passbook. You can't walk behind the counter and edit the ledger. The account is **state** (the balance) bundled with **behaviour** (deposit, withdraw) that guards it.

That bundle is an **object**, and a **class** is the blueprint it's made from. The caption: *"Fields hold the state; methods are the only way to change it."* The picture shows one box: `caller (deposit(50))`.

### A first class

```java
public class Account {
    private long balancePaise;                 // state: a field, hidden from outsiders

    public void deposit(long paise) {          // behaviour: a method
        balancePaise += paise;
    }

    public long balance() {
        return balancePaise;
    }
}

Account a = new Account();                    // create an object (an instance)
a.deposit(5_000);                              // call a method
System.out.println(a.balance());               // 5000
```

Vocabulary:

- **Class:** the blueprint (`Account`): a type with fields and methods
- **Object / instance:** one real thing built from the blueprint (`a`)
- **Field:** a variable belonging to an object (`balancePaise`), also called an *instance variable*
- **Method:** a function belonging to the class that works on the object's fields
- **`new`:** allocates the object on the heap, sets fields to defaults and runs the constructor
- **`this`:** inside an instance method, the object being operated on

Each object has **its own copy of the fields** (two accounts have separate balances); methods are shared code.

### Why bundle?

Without objects you'd have a bare `long balance` floating around, and any code could set it to anything. With the bundle:

```
caller ──deposit(50)──▶ [ method: checks rules ] ──▶ [ private state ]
```

All changes go through a few methods that can enforce **invariants**: statements that must always be true of the object (e.g. "balance is never negative", "an order's total equals the sum of its lines"). If the only code that can touch `balancePaise` is inside `Account`, then to prove the invariant you only read `Account`. If any code anywhere can touch it, you'd have to read the whole program. This is the practical meaning of **encapsulation**.

### Static versus instance

```java
class Account {
    private static int totalAccounts = 0;          // ONE copy, shared by the class
    private final long id;                         // one per object

    Account() { id = ++totalAccounts; }            // careful: not thread-safe!
    static int count() { return totalAccounts; }   // called as Account.count()
}
```

`static` members belong to the **class**, not to any object. Use them for constants (`static final`), pure utility functions (`Math.max`) and factory methods; avoid mutable static state, which is global state in disguise (hard to test, unsafe with threads).

### Objects in memory

```
stack                          heap
┌────────────┐               ┌──────────────────────────┐
│ a ─────────┼─────────────▶ │ Account                   │
└────────────┘               │  header (12–16 B)         │
                             │  balancePaise: 5000 (8 B) │
                             └──────────────────────────┘
```

The variable `a` holds a **reference**; the object lives on the heap, sized by its header plus fields. `Account b = a;` makes a second reference to the *same* account, not a copy.

### Methods that tell versus methods that ask

A healthy design leans towards methods that **do something meaningful** (`deposit`, `ship`, `cancel`) rather than exposing raw fields and letting callers manipulate them (`account.setBalance(account.getBalance() + 50)`). The second style, with getters and setters for everything, makes the class a dumb bag of data and moves the rules to every caller ("anaemic domain model"). The principle is often called **Tell, Don't Ask**.

### Equality and `toString`

Two objects with the same contents aren't `==`: `==` is identity. A class meant to be compared by value defines `equals` and `hashCode` (a later lesson, or use a **record**). It's also kind to override `toString` so logs show something useful:

```java
@Override public String toString() { return "Account[balance=" + balancePaise + "]"; }
```

### Reading the diagram

One box: `caller (deposit(50))`. **The caller's only handle is a method call; there is no arrow to the balance itself yet.** Say what `deposit(50)` is allowed to see and change, and what the caller never sees.

### What an interviewer will push on

*"What's the difference between a class and an object?"* "A class is the blueprint: it declares fields and methods. An object is an instance created with `new`, with its own copy of the fields, allocated on the heap and referenced by variables."

*"What is encapsulation and why does it matter?"* "Keeping state private and exposing behaviour, so the class alone can enforce its invariants. That makes the object easy to reason about and lets me change internals without breaking callers."

> **New words**
> - **Class:** a blueprint for objects.
> - **Object / instance:** a concrete thing built from a class.
> - **Field:** a variable stored in each object.
> - **Method:** a function defined in a class.
> - **Invariant:** a condition that must always hold for the object.
> - **Encapsulation:** hiding state behind a controlled interface.
> - **Static member:** belongs to the class itself, not to objects.
> - **Tell, Don't Ask:** give objects commands instead of pulling out their data.

### Check yourself

**1. Do two `Account` objects share their `balancePaise`?**
No. Each object has its own copy of every instance field.

**2. Why keep the field private and expose `deposit`?**
So only the class can change the balance, and it can enforce its rules (invariants) on every change.

## 2
### Construct: valid from birth

The caption: *"Check arguments in the constructor and throw on bad ones."* The picture adds `method (checks rules)` and `state (private)`: `caller → method → state`.

### The constructor

A **constructor** is a special method that runs when you call `new`. It has the class's name and no return type, and its job is to put the new object into a **valid** state.

```java
public class Account {
    private final String owner;
    private long balancePaise;

    public Account(String owner, long openingPaise) {
        if (owner == null || owner.isBlank())
            throw new IllegalArgumentException("owner is required");
        if (openingPaise < 0)
            throw new IllegalArgumentException("opening balance cannot be negative: " + openingPaise);
        this.owner = owner;
        this.balancePaise = openingPaise;
    }
}
```

If the arguments are bad, **`new Account(...)` throws**, and no object is returned. So the rest of the program can **never hold an invalid `Account`**. This is "valid from birth": a clerk who refuses to open a passbook for a blank name.

Compare the two-step style that's common but fragile:

```java
var a = new Account();        // empty, invalid object exists now
a.setOwner("Asha");           // maybe the caller forgets this...
a.setBalance(-50);            // ...or sets nonsense
```

Between `new` and the last setter, the object is half-built, and any code that sees it in that window (another thread, a log statement, an exception handler) sees garbage. With constructor validation, the half-built state never leaks.

### `this`, overloading and chaining

```java
public Account(String owner) {
    this(owner, 0);               // call the other constructor: avoids duplicated checks
}
```

If you declare **no** constructor, Java adds a default no-argument one. As soon as you declare any, the default disappears.

### `final` fields: immutability by construction

```java
private final String owner;      // must be assigned exactly once, in the constructor
```

A `final` field is set once and can't be changed. A class whose fields are all `final` (and whose fields are themselves immutable) is **immutable**: its state can't change after construction. Immutable objects are the easiest to reason about: no invariants to defend after `new`, safe to share between threads, safe as map keys.

```java
public final class Money {
    private final long paise;
    private final String currency;
    public Money(long paise, String currency) {
        if (currency == null || currency.length() != 3) throw new IllegalArgumentException("currency");
        this.paise = paise;
        this.currency = currency;
    }
    public Money plus(Money other) {                          // returns a NEW object
        requireSameCurrency(other);
        return new Money(Math.addExact(paise, other.paise), currency);
    }
}
```

**Records** (Java 16+) do all this in one line: `record Money(long paise, String currency) {}` creates final fields, a constructor, accessors, `equals`, `hashCode` and `toString`; a **compact constructor** adds validation:

```java
record Money(long paise, String currency) {
    Money {                                                   // compact canonical constructor
        if (currency == null || currency.length() != 3) throw new IllegalArgumentException("currency");
    }
}
```

### Validation inside methods: the same rules

Every method that changes state checks its arguments and the current state **before** changing anything, so a failure leaves the object unchanged:

```java
public void withdraw(long paise) {
    if (paise <= 0) throw new IllegalArgumentException("amount must be positive");
    if (paise > balancePaise) throw new InsufficientFundsException(balancePaise, paise);
    balancePaise -= paise;                       // change only after every check has passed
}
```

This is **failure atomicity**: an operation either completes fully or has no effect. Check first, change last. If a method must change several fields, make sure no exception can occur midway (or restore state in a `finally`).

### Static factories, builders

When construction is complex, constructors aren't always the best entry point:

| Technique | Use for | Example |
|---|---|---|
| **Constructor** | Few simple parameters | `new Account(owner, 0)` |
| **Static factory method** | Named creation, caching, returning subtypes, hiding the constructor | `Account.open(owner)`, `List.of(...)`, `Instant.now()` |
| **Builder** | Many optional parameters | `Order.builder().item(x).coupon(c).build()` |
| **Copy / "with" method** | Changing one field of an immutable object | `money.withCurrency("USD")` |

A private constructor plus a static factory lets you validate and give meaningful names (`Money.ofRupees(5)`, `Money.ofPaise(500)`), avoiding the ambiguity of `new Money(500, ...)` (500 what?).

### What not to do in a constructor

- **Don't call overridable methods** (a subclass's override runs before the subclass's fields are initialised, seeing nulls and zeros)
- **Don't let `this` escape** (registering `this` as a listener, starting a thread) before construction finishes: another thread may see a half-built object
- **Don't do I/O or heavy work**; use a factory
- **Don't swallow validation:** fail fast with a clear message

### Initial values and initialisation order

When you call `new`: memory is zeroed → the superclass constructor runs → field initialisers and instance initialiser blocks run in textual order → the constructor body runs. Static fields are initialised once when the class loads. In a deep hierarchy this order explains many mysterious `null`s.

### Reading the diagram

Three boxes: `caller (deposit(50))`, `method (checks rules)` and `state (private)`. **The middle box stands between the caller and the data; the constructor and each method are that gate.** Say what the gate does with `deposit(-50)`.

### What an interviewer will push on

*"How do you make sure an object is never in an invalid state?"* "Validate in the constructor and throw on bad input, make fields `final` where possible, keep state private, and have every mutating method check preconditions before changing anything so failures leave the object unchanged. Records and immutable classes make this simplest."

*"Why not use a no-arg constructor plus setters?"* "The object exists half-built, callers can forget fields or set inconsistent combinations, and other code or threads may observe it in between. Constructors give a single moment where the invariants are established."

> **New words**
> - **Constructor:** code that initialises a new object.
> - **`final` field:** assigned once and never changed.
> - **Immutable class:** all state fixed at construction.
> - **Record:** a concise immutable data class.
> - **Compact constructor:** a record constructor that only validates.
> - **Failure atomicity:** an operation either fully succeeds or leaves no trace.
> - **Static factory:** a named static method that creates objects.
> - **Builder:** a helper for assembling objects with many options.

### Check yourself

**1. What happens if the constructor throws?**
No object is returned from `new`, so an invalid instance never exists.

**2. Why check conditions before changing state in `withdraw`?**
So that a failure leaves the object unchanged (failure atomicity).

## 3
### Hide: small public surface

The caption: *"What you do not expose you can change later."* The picture adds `invalid (rejected)`: the red path for bad input.

### Access modifiers

| Modifier | Visible to |
|---|---|
| `private` | Only the same class |
| *(none)*: package-private | Same package |
| `protected` | Same package and subclasses |
| `public` | Everyone |

A good default: **make everything `private` and widen only when needed.** Each public member is a **promise** to every caller, now and forever. Change a private field's type or name and nobody notices; change a public method's signature and you break every caller (maybe in other teams, other repositories, customers' code).

### An example of changing internals freely

Version 1 stores the balance in a `long`:

```java
public class Account {
    private long balancePaise;
    public long balance() { return balancePaise; }
}
```

Version 2 needs an audit trail, so the balance becomes the **sum of ledger entries**:

```java
public class Account {
    private final List<Entry> ledger = new ArrayList<>();
    public long balance() { return ledger.stream().mapToLong(Entry::paise).sum(); }
}
```

Every caller of `balance()` keeps working unchanged. Had `balancePaise` been a public field, dozens of callers reading and writing it directly would all need rewriting, and some would have written invalid values in the meantime.

### Getters and setters are not encapsulation

```java
public long getBalancePaise() { ... }
public void setBalancePaise(long p) { ... }      // anyone can set any balance: what's the point of private?
```

Auto-generated getters and setters for every field expose the representation and drop the rules. Prefer:

- **Behavioural methods** named for the domain (`deposit`, `close`, `markShipped`)
- **Read-only access** where callers legitimately need to look (`balance()`), returning immutable values or copies
- **No setters** by default; add one only when callers genuinely need to set that value and it can keep the invariant

### Don't leak mutable internals

```java
public List<Entry> ledger() { return ledger; }                     // BAD: caller can add fake entries
public List<Entry> ledger() { return List.copyOf(ledger); }        // OK: snapshot, immutable
public List<Entry> ledger() { return Collections.unmodifiableList(ledger); }   // read-only live view
```

Same on the way in: store a copy of any mutable argument. (From the methods lesson: defensive copying.)

### Interfaces: hide the class itself

Callers often needn't know *which class* they hold, only what it can do:

```java
public interface Notifier { void send(String user, String message); }

class EmailNotifier implements Notifier { ... }
class SmsNotifier implements Notifier { ... }

class OrderService {
    private final Notifier notifier;                 // depends on the interface, not the class
    OrderService(Notifier notifier) { this.notifier = notifier; }
}
```

Now you can swap implementations, use a fake in tests, and change the concrete class without touching callers. **Program to an interface, not an implementation.** The packages-and-modules lesson shows how to hide whole classes with package-private visibility or module exports.

### Keep classes small and cohesive

Signs a class is exposing or doing too much:

- Many fields that are used by only some methods (split the class)
- Methods that mostly manipulate another object's data (move them there: **feature envy**)
- Long chains `a.getB().getC().getD()` (**Law of Demeter**: talk to your direct collaborators; have `a` offer a method that does the job)
- "Manager", "Util", "Helper" classes with unrelated static methods
- A constructor with a dozen parameters (introduce a builder or parameter object)

The Single Responsibility Principle, from the LLD track: *a class should have one reason to change.*

### Rejection as part of the contract

The final box, `invalid (rejected)`, shows what bad input meets: an exception. Document it: "throws `IllegalArgumentException` if `paise <= 0`". Design the exceptions well (a later lesson covers checked vs unchecked). The point: a **small, well-guarded surface** means the invalid case has exactly one door, and the door is locked.

### A tiny review checklist for any class

- [ ] Are all fields `private` (and `final` when possible)?
- [ ] Does the constructor establish every invariant?
- [ ] Does every mutator validate first, change last?
- [ ] Do accessors return immutable values or copies?
- [ ] Are the public methods named for behaviour, not for fields?
- [ ] Is the class final, or designed for inheritance (documented hooks)? **Prefer `final`**: Effective Java's advice, "design and document for inheritance or else prohibit it"
- [ ] Could a record replace this class?

### Class design with records and sealed types

Modern Java encourages **data as records** (immutable, concise), **behaviour in small classes behind interfaces**, and **alternatives as sealed hierarchies** (previous lesson). For example, a payment method is a `sealed interface` of three records, and a service class applies behaviour through a `switch`.

### The whole answer, in one minute

> "A class bundles state with the behaviour that guards it: fields are private and the only way in is through methods that enforce the object's invariants. The constructor establishes validity from birth, checking arguments and throwing on bad ones so an invalid object can never exist; fields are `final` wherever possible, and mutating methods check first and change last, so failures leave state untouched. I keep the public surface small and behavioural, not a getter and setter for every field, copy mutable data on the way in and out, and depend on interfaces, so I can change internals without breaking callers. Records cover the immutable data cases with validation in a compact constructor."

### Reading the diagram

Four boxes: `caller (deposit(50))`, `method (checks rules)`, `state (private)` and `invalid (rejected)`. **The valid path runs left to right into the state; the invalid path ends at the rejected box and never reaches it.** Say which line of `withdraw` sends a request to the `invalid (rejected)` box.

### What an interviewer will push on

*"Why are getters and setters on every field not real encapsulation?"* "They expose the representation and let any caller set any value, so the class can't protect its invariants. Real encapsulation exposes meaningful operations and keeps representation free to change."

*"How do you keep a class's internals safe when it holds a list?"* "Copy the list in the constructor, return an immutable copy or unmodifiable view from accessors, and expose operations like `addEntry` that validate instead of exposing the list itself."

> **New words**
> - **Access modifier:** controls who can see a member.
> - **Package-private:** visible within the package only (the default).
> - **Public API:** the members outsiders depend on.
> - **Law of Demeter:** only talk to your direct collaborators.
> - **Feature envy:** a method that mostly uses another class's data.
> - **Program to an interface:** depend on abstractions, not concrete classes.
> - **Unmodifiable view:** a read-only wrapper over a live collection.
> - **Cohesion:** how closely a class's parts belong together.

### Check yourself

**1. Why does a `private` field let you change the implementation safely?**
No code outside the class depends on it, so only the class's own code needs updating.

**2. What's wrong with returning the internal `List` from a getter?**
Callers can modify it directly, bypassing the class's rules and breaking its invariants.
