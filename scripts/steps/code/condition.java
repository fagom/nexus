public class Main {
    static class Latch {
        private int count;
        Latch(int count) { this.count = count; }
        synchronized void done() { if (--count == 0) notifyAll(); }
        synchronized void await() throws InterruptedException {
            while (count > 0) wait();   // releases the monitor while asleep
        }
    }

    public static void main(String[] args) throws Exception {
        Latch latch = new Latch(3);
        Thread starter = new Thread(() -> {
            try {
                latch.await();
                System.out.println("all ready, starting");
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
            }
        });
        starter.start();
        for (int i = 0; i < 3; i++) {
            int id = i;
            new Thread(() -> { System.out.println("worker " + id + " ready"); latch.done(); }).start();
        }
        starter.join();
    }
}
