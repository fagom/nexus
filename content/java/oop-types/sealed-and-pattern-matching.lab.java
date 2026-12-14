// %% [lab] 25 | Closed hierarchies
// %%
class Main {
    sealed interface Shape {}
    record Circle(double r) implements Shape {}
    record Rect(double w, double h) implements Shape {}

    static String describe(Shape s) {
        return switch (s) {
            case Circle(var r) when r > 10 -> "big circle";
            case Circle(var r) -> "circle of " + r;
            case Rect(var w, var h) -> "rectangle " + w + " x " + h;
        };
    }

    public static void main(String[] args) {
        System.out.println(describe(new Circle(2)) + ", " + describe(new Rect(3, 4)));
    }
}
// %% [task] A payment state machine
// States: `Pending()`, `Charged(String receipt)`, `Rejected(String reason)`. Write
// `Payments.apply(state, event)` where events are the strings `"ok:<receipt>"` and `"no:<reason>"`.
// Only a pending payment changes; any event on a settled payment returns it unchanged (events can be
// delivered twice). An unknown event throws `IllegalArgumentException`.
// %% [starter]
sealed interface Payment {}
record Pending() implements Payment {}
record Charged(String receipt) implements Payment {}
record Rejected(String reason) implements Payment {}

class Payments {
    static Payment apply(Payment state, String event) {
        return new Charged(event.substring(3));
    }
}
// %% [solution]
sealed interface Payment {}
record Pending() implements Payment {}
record Charged(String receipt) implements Payment {}
record Rejected(String reason) implements Payment {}

class Payments {
    static Payment apply(Payment state, String event) {
        if (!event.startsWith("ok:") && !event.startsWith("no:")) {
            throw new IllegalArgumentException("unknown event " + event);
        }
        return switch (state) {
            case Pending p -> event.startsWith("ok:") ? new Charged(event.substring(3)) : new Rejected(event.substring(3));
            case Charged c -> c;
            case Rejected r -> r;
        };
    }
}
// %% [check]
class Check {
    public static void main(String[] args) {
        var charged = Payments.apply(new Pending(), "ok:r1");
        Expect.equal(new Charged("r1"), charged, "pending to charged");
        Expect.equal(new Rejected("funds"), Payments.apply(new Pending(), "no:funds"), "pending to rejected");
        Expect.equal(charged, Payments.apply(charged, "ok:r2"), "a duplicate must not charge again");
        Expect.equal(charged, Payments.apply(charged, "no:late"), "settled payments do not change");
        try {
            Payments.apply(new Pending(), "maybe");
            Expect.that(false, "reject unknown events");
        } catch (IllegalArgumentException expected) { }
    }
}
