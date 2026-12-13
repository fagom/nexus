import java.util.concurrent.atomic.AtomicInteger;

public class Main {
    static int plain = 0;
    static final AtomicInteger safe = new AtomicInteger();

    public static void main(String[] args) throws Exception {
        Thread[] threads = new Thread[8];
        for (int i = 0; i < threads.length; i++) {
            threads[i] = new Thread(() -> {
                for (int k = 0; k < 1000; k++) {
                    int seen = plain;        // read
                    Thread.yield();
                    plain = seen + 1;        // write: a race
                    safe.incrementAndGet();  // one indivisible step
                }
            });
            threads[i].start();
        }
        for (Thread t : threads) t.join();
        System.out.println("plain:  " + plain + " of 8000");
        System.out.println("atomic: " + safe.get() + " of 8000");
    }
}
