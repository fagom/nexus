import java.util.concurrent.*;
import java.util.concurrent.atomic.*;

public class Main {
    static final int STOP = -1;

    public static void main(String[] args) throws Exception {
        var jobs = new ArrayBlockingQueue<Integer>(4);
        var count = new AtomicInteger();
        var sum = new AtomicLong();
        Thread[] consumers = new Thread[3];
        for (int c = 0; c < consumers.length; c++) {
            consumers[c] = new Thread(() -> {
                try {
                    for (int j = jobs.take(); j != STOP; j = jobs.take()) {
                        count.incrementAndGet();
                        sum.addAndGet((long) j * j);
                    }
                } catch (InterruptedException e) {
                    Thread.currentThread().interrupt();
                }
            });
            consumers[c].start();
        }
        for (int i = 0; i < 20; i++) jobs.put(i);
        for (int c = 0; c < consumers.length; c++) jobs.put(STOP);
        for (Thread t : consumers) t.join();
        System.out.println(count.get() + " results, sum " + sum.get());
    }
}
