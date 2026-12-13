import java.util.concurrent.locks.ReentrantReadWriteLock;

public class Main {
    static class Account {
        private int balance;
        private final ReentrantReadWriteLock lock = new ReentrantReadWriteLock();

        Account(int balance) { this.balance = balance; }

        boolean withdraw(int amount) {
            lock.writeLock().lock();
            try {
                if (amount > balance) return false;
                balance -= amount;
                return true;
            } finally {
                lock.writeLock().unlock();   // always in finally
            }
        }

        int balance() {
            lock.readLock().lock();          // many readers may hold this together
            try { return balance; } finally { lock.readLock().unlock(); }
        }
    }

    public static void main(String[] args) throws Exception {
        Account a = new Account(100);
        Thread[] ts = new Thread[10];
        for (int i = 0; i < ts.length; i++) { ts[i] = new Thread(() -> a.withdraw(30)); ts[i].start(); }
        for (Thread t : ts) t.join();
        System.out.println("balance after ten withdrawals of 30: " + a.balance());
    }
}
