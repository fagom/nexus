// %% [lab] 35 | Test the failure paths
// %%
import static org.mockito.Mockito.*;

class Main {
    interface Mailer { void send(String to); }

    public static void main(String[] args) {
        var mailer = mock(Mailer.class);
        mailer.send("ada@example.com");
        verify(mailer, times(1)).send("ada@example.com");
        System.out.println("verified one send");
    }
}
// %% [task] Charge exactly once
// Write `Checkout(Gateway gateway, Orders orders)` with `String pay(String orderId, long cents)`.
// If the order is already paid return `"already-paid"` without calling the gateway. Otherwise charge,
// then mark it paid and return `"paid"`. If the gateway throws `Timeout`, do not mark it paid and return
// `"unknown"`. If it throws `Declined`, return `"declined"`.
// %% [starter]
interface Gateway { void charge(String orderId, long cents); }
interface Orders { boolean isPaid(String id); void markPaid(String id); }
class Timeout extends RuntimeException {}
class Declined extends RuntimeException {}

class Checkout {
    private final Gateway gateway;
    private final Orders orders;

    Checkout(Gateway gateway, Orders orders) { this.gateway = gateway; this.orders = orders; }

    String pay(String orderId, long cents) {
        orders.markPaid(orderId);
        gateway.charge(orderId, cents);
        return "paid";
    }
}
// %% [solution]
interface Gateway { void charge(String orderId, long cents); }
interface Orders { boolean isPaid(String id); void markPaid(String id); }
class Timeout extends RuntimeException {}
class Declined extends RuntimeException {}

class Checkout {
    private final Gateway gateway;
    private final Orders orders;

    Checkout(Gateway gateway, Orders orders) { this.gateway = gateway; this.orders = orders; }

    String pay(String orderId, long cents) {
        if (orders.isPaid(orderId)) return "already-paid";
        try {
            gateway.charge(orderId, cents);
        } catch (Timeout e) {
            return "unknown";
        } catch (Declined e) {
            return "declined";
        }
        orders.markPaid(orderId);
        return "paid";
    }
}
// %% [check]
import static org.mockito.Mockito.*;

class Check {
    public static void main(String[] args) {
        var gateway = mock(Gateway.class);
        var orders = mock(Orders.class);
        var checkout = new Checkout(gateway, orders);
        Expect.equal("paid", checkout.pay("o1", 500), "happy path");
        var order = inOrder(gateway, orders);
        order.verify(gateway).charge("o1", 500);
        order.verify(orders).markPaid("o1");
        when(orders.isPaid("o2")).thenReturn(true);
        Expect.equal("already-paid", checkout.pay("o2", 500), "do not charge twice");
        verify(gateway, never()).charge(eq("o2"), anyLong());
        doThrow(new Timeout()).when(gateway).charge(eq("o3"), anyLong());
        Expect.equal("unknown", checkout.pay("o3", 1), "a timeout is not a failure or a success");
        doThrow(new Declined()).when(gateway).charge(eq("o4"), anyLong());
        Expect.equal("declined", checkout.pay("o4", 1), "declined");
        verify(orders, never()).markPaid("o3");
        verify(orders, never()).markPaid("o4");
    }
}
