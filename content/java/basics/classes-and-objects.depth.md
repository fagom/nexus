## Going deeper

Field initialisers and constructors run top of the hierarchy first, so calling an overridable method from a constructor runs subclass code before the subclass's fields are set. `final` fields make an object easier to reason about and safe to publish to other threads, though a final reference to a list still permits changing the list; copy with `List.copyOf` to defend. Static state is shared by the whole process and makes tests depend on order. Objects are reclaimed when unreachable, so cleanup belongs in `close`, not in finalisers, which are deprecated.

## Harder questions, answered

**How do you make a class immutable?** Final class or private constructor, final private fields, no setters, and defensive copies of mutable inputs and outputs.

**Constructor or static factory?** A factory can have a descriptive name, return a cached instance or a subtype.

## A worked example

```java
public final class Account {
    private long cents;

    public Account(long opening) {
        if (opening < 0) throw new IllegalArgumentException("negative opening balance");
        this.cents = opening;
    }

    public void withdraw(long amount) {
        if (amount <= 0) throw new IllegalArgumentException("amount must be positive");
        if (amount > cents) throw new IllegalStateException("insufficient funds");
        cents -= amount;
    }

    public long balance() { return cents; }
}
```

The rule that a balance is never negative is enforced in two places, both inside the class. Callers cannot break it, so no other code needs to check it. Money is held as whole cents to avoid binary rounding. The two exception types say different things: one caller passed a bad argument, the other asked for something the current state does not allow.

## Common mistakes

- Generating a getter and setter for every field. That is a public field with extra steps, and the rules end up outside the class.
- Returning a mutable collection or date held inside the object.
- Using a `static` field for per-request data, which every object and thread then shares.
- Calling an overridable method from a constructor: the subclass runs before its own fields exist.

## What interviewers probe

Be ready to explain the difference between a class and an object, what `static` changes, why composition is often preferred to inheritance, and how you would make this account safe with several threads. The last one leads to `synchronized` around the check and the update together, since checking and then subtracting is two steps.

## Check yourself

**Two variables refer to one `Account`. You call `withdraw` through the first. What does the second see?** The new balance, because there is one object with two names. Copying a variable never copies the object. If you need an independent copy, write a constructor or factory that builds one, and decide whether nested objects are copied too.

**When should a field be `static`?** Only when it belongs to the class as a whole, such as a constant. A mutable static field is shared by every thread and test, which makes failures depend on what ran before.
