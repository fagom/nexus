import java.util.concurrent.TimeUnit;
import java.util.concurrent.locks.ReentrantLock;

public class Main {
    static class Account {
        final int id;
        int balance;
        final ReentrantLock lock = new ReentrantLock();
        Account(int id, int balance) { this.id = id; this.balance = balance; }
    }

    static void transfer(Account a, Account b, int amount) {
        Account first = a.id < b.id ? a : b, second = a.id < b.id ? b : a;
        first.lock.lock();
        second.lock.lock();
        try {
            a.balance -= amount;
            b.balance += amount;
        } finally {
            second.lock.unlock();
            first.lock.unlock();
        }
    }

    public static void main(String[] args) throws Exception {
        Account x = new Account(1, 1000), y = new Account(2, 1000);
        Thread[] ts = new Thread[6];
        for (int i = 0; i < ts.length; i++) {
            Account src = i % 2 == 0 ? x : y, dst = i % 2 == 0 ? y : x;
            ts[i] = new Thread(() -> { for (int k = 0; k < 500; k++) transfer(src, dst, 1); });
            ts[i].start();
        }
        for (Thread t : ts) t.join();
        System.out.println("balances: " + x.balance + " " + y.balance + " total " + (x.balance + y.balance));
        System.out.println("tryLock with timeout on a free lock: " + x.lock.tryLock(100, TimeUnit.MILLISECONDS));
    }
}
