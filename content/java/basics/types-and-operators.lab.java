// %% [lab] 20 | Overflow, division and money
// %%
class Main {
    public static void main(String[] args) {
        System.out.println(Integer.MAX_VALUE + 1);
        System.out.println(7 / 2 + " " + -7 % 3 + " " + Math.floorMod(-7, 3));
        System.out.println(0.1 + 0.2);
        Integer a = 127, b = 127, c = 128, d = 128;
        System.out.println((a == b) + " " + (c == d) + " " + c.equals(d));
    }
}
// %% [task] Split a bill without losing a cent
// Write `Money.split(long cents, int people)` returning each share. Shares must add up exactly to
// `cents`, differ by at most one cent, and the larger shares come first. Reject zero or fewer people
// and negative amounts with `IllegalArgumentException`.
// %% [starter]
class Money {
    static long[] split(long cents, int people) {
        var shares = new long[people];
        java.util.Arrays.fill(shares, cents / people);
        return shares;
    }
}
// %% [hint]
// `cents % people` shares get one extra cent.
// %% [solution]
class Money {
    static long[] split(long cents, int people) {
        if (people <= 0 || cents < 0) throw new IllegalArgumentException("need people > 0 and cents >= 0");
        var shares = new long[people];
        for (int i = 0; i < people; i++) shares[i] = cents / people + (i < cents % people ? 1 : 0);
        return shares;
    }
}
// %% [check]
import java.util.Arrays;

class Check {
    public static void main(String[] args) {
        Expect.equal("[34, 33, 33]", Arrays.toString(Money.split(100, 3)), "100 cents among 3");
        Expect.equal(10_000_000_001L, Arrays.stream(Money.split(10_000_000_001L, 7)).sum(), "large amounts must add up");
        for (int people : new int[] {0, -1}) {
            try {
                Money.split(10, people);
                Expect.that(false, "reject " + people + " people");
            } catch (IllegalArgumentException expected) { }
        }
    }
}
