// %% [lab] 40 | Size a service
// %%
class Main {
    public static void main(String[] args) {
        double rate = 2000, seconds = 0.05;
        System.out.println("in flight: " + rate * seconds);
    }
}
// %% [task] A capacity calculator
// `Capacity.instances(peakRps, perInstanceRps, utilisation, zones)`: enough instances to serve the peak
// at the target utilisation **even after losing one zone**, spread evenly (the answer is a multiple of
// `zones`). `zones` must be at least 2. `Capacity.minimumPool(threads, perThread)` is the deadlock-free
// minimum from the lesson.
// %% [starter]
class Capacity {
    static int instances(double peakRps, double perInstanceRps, double utilisation, int zones) {
        return (int) (peakRps / perInstanceRps);
    }

    static int minimumPool(int threads, int perThread) { return threads; }
}
// %% [hint]
// Needed after a loss: `ceil(peak / (rps * utilisation))`. Per surviving zone: `ceil(needed / (zones - 1))`.
// %% [solution]
class Capacity {
    static int instances(double peakRps, double perInstanceRps, double utilisation, int zones) {
        if (zones < 2) throw new IllegalArgumentException("need at least two zones");
        int needed = (int) Math.ceil(peakRps / (perInstanceRps * utilisation));
        int perZone = (needed + zones - 2) / (zones - 1);
        return perZone * zones;
    }

    static int minimumPool(int threads, int perThread) { return threads * (perThread - 1) + 1; }
}
// %% [check]
class Check {
    public static void main(String[] args) {
        Expect.equal(15, Capacity.instances(2000, 400, 0.5, 3), "10 needed, 5 per zone, any 2 zones give 10");
        Expect.equal(18, Capacity.instances(4400, 400, 1.0, 3), "11 needed, 6 per zone");
        Expect.equal(2, Capacity.instances(10, 400, 0.5, 2), "always survive a zone");
        try {
            Capacity.instances(100, 10, 0.5, 1);
            Expect.that(false, "one zone cannot survive losing one");
        } catch (IllegalArgumentException expected) { }
        Expect.equal(10, Capacity.minimumPool(3, 4), "3 * 3 + 1");
        Expect.equal(1, Capacity.minimumPool(50, 1), "one connection per thread cannot deadlock");
    }
}
