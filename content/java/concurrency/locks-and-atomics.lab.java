// %% [lab] 35 | Transfers without deadlock
// %%
import java.util.concurrent.atomic.*;

class Main {
    public static void main(String[] args) {
        var max = new AtomicInteger();
        for (int v : new int[] {3, 9, 2}) max.accumulateAndGet(v, Math::max);
        System.out.println(max.get());
    }
}
// %% [task] A safe transfer
// Write `Bank.transfer(Account from, Account to, long cents)`: move money atomically, throw
// `IllegalStateException` if funds are short (changing nothing), and never deadlock, however many
// threads transfer in opposite directions.
// %% [starter]
class Account {
    final int id;
    long balance;
    Account(int id, long balance) { this.id = id; this.balance = balance; }
}

class Bank {
    static void transfer(Account from, Account to, long cents) {
        synchronized (from) {
            Thread.yield();
            synchronized (to) {
                if (from.balance < cents) throw new IllegalStateException("insufficient funds");
                from.balance -= cents;
                to.balance += cents;
            }
        }
    }
}
// %% [hint]
// Lock the account with the smaller id first.
// %% [solution]
class Account {
    final int id;
    long balance;
    Account(int id, long balance) { this.id = id; this.balance = balance; }
}

class Bank {
    static void transfer(Account from, Account to, long cents) {
        var first = from.id < to.id ? from : to;
        var second = first == from ? to : from;
        synchronized (first) {
            synchronized (second) {
                if (from.balance < cents) throw new IllegalStateException("insufficient funds");
                from.balance -= cents;
                to.balance += cents;
            }
        }
    }
}
// %% [check]
class Check {
    public static void main(String[] args) throws Exception {
        var a = new Account(1, 10_000);
        var b = new Account(2, 10_000);
        Runnable ab = () -> { for (int i = 0; i < 5000; i++) Bank.transfer(a, b, 1); };
        Runnable ba = () -> { for (int i = 0; i < 5000; i++) Bank.transfer(b, a, 1); };
        var threads = new Thread[] {new Thread(ab), new Thread(ba), new Thread(ab), new Thread(ba)};
        for (var t : threads) { t.setDaemon(true); t.start(); }
        for (var t : threads) {
            t.join(10_000);
            Expect.that(!t.isAlive(), "deadlock: a transfer never finished");
        }
        Expect.equal(20_000L, a.balance + b.balance, "no money created or lost");
        try {
            Bank.transfer(a, b, 1_000_000);
            Expect.that(false, "reject an overdraft");
        } catch (IllegalStateException expected) { }
        Expect.equal(20_000L, a.balance + b.balance, "a rejected transfer changes nothing");
    }
}
