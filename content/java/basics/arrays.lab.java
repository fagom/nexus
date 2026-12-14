// %% [lab] 20 | Arrays, copies and locality
// %%
import java.util.Arrays;

class Main {
    public static void main(String[] args) {
        int n = 2048;
        var grid = new int[n][n];
        long sum = 0;
        long start = System.nanoTime();
        for (int r = 0; r < n; r++) for (int c = 0; c < n; c++) sum += grid[r][c];
        System.out.println("by row:    " + (System.nanoTime() - start) / 1_000_000 + " ms");
        start = System.nanoTime();
        for (int c = 0; c < n; c++) for (int r = 0; r < n; r++) sum += grid[r][c];
        System.out.println("by column: " + (System.nanoTime() - start) / 1_000_000 + " ms");
        System.out.println(Arrays.toString(new int[] {3, 1, 2}) + " sum=" + sum);
    }
}
// %% [task] A ring buffer of recent values
// Write `Recent(int capacity)` with `add(int)` and `int[] values()` returning the last `capacity`
// values, oldest first. Changing the returned array must not change the buffer. Reject a capacity
// below 1.
// %% [starter]
class Recent {
    private final int[] data;
    private int count;

    Recent(int capacity) { data = new int[capacity]; }

    void add(int value) { data[count++] = value; }

    int[] values() { return data; }
}
// %% [hint]
// Write at `count % capacity`; to read, start `min(count, capacity)` places back.
// %% [solution]
class Recent {
    private final int[] data;
    private long count;

    Recent(int capacity) {
        if (capacity < 1) throw new IllegalArgumentException("capacity must be at least 1");
        data = new int[capacity];
    }

    void add(int value) { data[(int) (count++ % data.length)] = value; }

    int[] values() {
        int size = (int) Math.min(count, data.length);
        var out = new int[size];
        for (int i = 0; i < size; i++) out[i] = data[(int) ((count - size + i) % data.length)];
        return out;
    }
}
// %% [check]
import java.util.Arrays;

class Check {
    public static void main(String[] args) {
        var r = new Recent(3);
        Expect.equal("[]", Arrays.toString(r.values()), "empty to start");
        for (int i = 1; i <= 5; i++) r.add(i);
        Expect.equal("[3, 4, 5]", Arrays.toString(r.values()), "last three, oldest first");
        r.values()[0] = 99;
        Expect.equal("[3, 4, 5]", Arrays.toString(r.values()), "return a copy");
        try {
            new Recent(0);
            Expect.that(false, "reject capacity 0");
        } catch (IllegalArgumentException expected) { }
    }
}
