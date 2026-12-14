// %% [lab] 25 | Start, join, interrupt
// %%
class Main {
    public static void main(String[] args) throws Exception {
        var worker = new Thread(() -> {
            try {
                while (!Thread.currentThread().isInterrupted()) Thread.sleep(10);
            } catch (InterruptedException e) {
                System.out.println("interrupted, cleaning up");
            }
        }, "poller");
        worker.start();
        Thread.sleep(30);
        worker.interrupt();
        worker.join();
        System.out.println(worker.getName() + " finished");
    }
}
// %% [task] A worker that stops cleanly
// Write `Worker(Queue<String> source, List<String> done)`, a `Runnable` that repeatedly takes an item
// from the `BlockingQueue` and adds `item.toUpperCase()` to `done`. When interrupted it must finish
// whatever is already queued, then return.
// %% [starter]
import java.util.*;
import java.util.concurrent.*;

class Worker implements Runnable {
    private final BlockingQueue<String> source;
    private final List<String> done;

    Worker(BlockingQueue<String> source, List<String> done) { this.source = source; this.done = done; }

    public void run() {
        while (true) {
            try {
                done.add(source.take().toUpperCase());
            } catch (InterruptedException e) {
                // keep going
            }
        }
    }
}
// %% [hint]
// On interrupt, drain with `poll()` until it returns null, then restore the flag and return.
// %% [solution]
import java.util.*;
import java.util.concurrent.*;

class Worker implements Runnable {
    private final BlockingQueue<String> source;
    private final List<String> done;

    Worker(BlockingQueue<String> source, List<String> done) { this.source = source; this.done = done; }

    public void run() {
        try {
            while (!Thread.currentThread().isInterrupted()) done.add(source.take().toUpperCase());
        } catch (InterruptedException e) {
            // fall through to the drain
        }
        for (String item; (item = source.poll()) != null; ) done.add(item.toUpperCase());
        Thread.currentThread().interrupt();
    }
}
// %% [check]
import java.util.*;
import java.util.concurrent.*;

class Check {
    public static void main(String[] args) throws Exception {
        var queue = new LinkedBlockingQueue<String>();
        var done = Collections.synchronizedList(new ArrayList<String>());
        var thread = new Thread(new Worker(queue, done));
        thread.setDaemon(true);
        thread.start();
        queue.put("a");
        Thread.sleep(100);
        Expect.equal(List.of("A"), List.copyOf(done), "processes items as they arrive");
        synchronized (done) {
            queue.put("b");
            queue.put("c");
            queue.put("d");
            thread.interrupt();
        }
        thread.join(2000);
        Expect.that(!thread.isAlive(), "the worker must stop when interrupted");
        Expect.equal(List.of("A", "B", "C", "D"), List.copyOf(done), "nothing queued is lost");
    }
}
