// %% [lab] 25 | An object that protects its own rules
// %%
class Main {
    static final class Counter {
        private static int created;
        private int value;
        Counter() { created++; }
        void increment() { value++; }
    }

    public static void main(String[] args) {
        var a = new Counter();
        var b = new Counter();
        a.increment();
        System.out.println(a.value + " " + b.value + " created=" + Counter.created);
    }
}
// %% [task] A bank account
// Write `Account` with `deposit(long)`, `withdraw(long)`, `long balance()` and `List<String> history()`.
// Amounts must be positive (`IllegalArgumentException`); withdrawing more than the balance throws
// `IllegalStateException` and changes nothing. History records `+50` and `-20` style entries and
// cannot be changed by the caller.
// %% [starter]
import java.util.*;

class Account {
    long total;
    final List<String> entries = new ArrayList<>();

    void deposit(long amount) { total += amount; entries.add("+" + amount); }
    void withdraw(long amount) { total -= amount; entries.add("-" + amount); }
    long balance() { return total; }
    List<String> history() { return entries; }
}
// %% [solution]
import java.util.*;

class Account {
    private long total;
    private final List<String> entries = new ArrayList<>();

    void deposit(long amount) {
        requirePositive(amount);
        total = Math.addExact(total, amount);
        entries.add("+" + amount);
    }

    void withdraw(long amount) {
        requirePositive(amount);
        if (amount > total) throw new IllegalStateException("insufficient funds");
        total -= amount;
        entries.add("-" + amount);
    }

    long balance() { return total; }

    List<String> history() { return List.copyOf(entries); }

    private static void requirePositive(long amount) {
        if (amount <= 0) throw new IllegalArgumentException("amount must be positive");
    }
}
// %% [check]
class Check {
    static boolean throwsA(Class<? extends Exception> type, Runnable action) {
        try {
            action.run();
            return false;
        } catch (Exception e) {
            return type.isInstance(e);
        }
    }

    public static void main(String[] args) {
        var a = new Account();
        a.deposit(50);
        a.withdraw(20);
        Expect.equal(30L, a.balance(), "balance");
        Expect.that(throwsA(IllegalStateException.class, () -> a.withdraw(31)), "cannot overdraw");
        Expect.that(throwsA(IllegalArgumentException.class, () -> a.deposit(-5)), "deposits must be positive");
        Expect.that(throwsA(IllegalArgumentException.class, () -> a.withdraw(0)), "withdrawals must be positive");
        try {
            a.history().add("+1000000");
        } catch (UnsupportedOperationException expected) { }
        Expect.equal("[+50, -20]", a.history().toString(), "history is protected and records only successes");
        Expect.equal(30L, a.balance(), "failed operations change nothing");
    }
}
