// %% [lab] 45 | Build a small API
// %%
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.client.RestClient;

class Main {
    @SpringBootApplication
    static class App {}

    @RestController
    static class Ping {
        @GetMapping("/ping")
        String ping() { return "pong"; }
    }

    public static void main(String[] args) {
        try (var ctx = SpringApplication.run(App.class, "--server.port=0", "--spring.main.banner-mode=off", "--logging.level.root=warn")) {
            var url = "http://127.0.0.1:" + ctx.getEnvironment().getProperty("local.server.port");
            System.out.println(RestClient.create(url).get().uri("/ping").retrieve().body(String.class));
        }
    }
}
// %% [task] Orders with correct status codes
// `POST /orders` with `{"item":"book","quantity":2}` returns **201** with a `Location: /orders/{id}`
// header and the order. A blank item or quantity below 1 returns **400**. `GET /orders/{id}` returns
// the order or **404**.
// %% [starter]
import java.util.*;
import java.util.concurrent.*;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.web.bind.annotation.*;

@SpringBootApplication
class App {}

record NewOrder(String item, int quantity) {}
record Order(long id, String item, int quantity) {}

@RestController
class Orders {
    private final Map<Long, Order> store = new ConcurrentHashMap<>();

    @PostMapping("/orders")
    Order create(@RequestBody NewOrder body) {
        var order = new Order(store.size() + 1, body.item(), body.quantity());
        store.put(order.id(), order);
        return order;
    }

    @GetMapping("/orders/{id}")
    Order get(@PathVariable long id) { return store.get(id); }
}
// %% [hint]
// `ResponseEntity.created(URI.create("/orders/" + id)).body(order)`, `ResponseEntity.badRequest().build()`, and `ResponseEntity.of(Optional.ofNullable(...))`.
// %% [solution]
import java.net.URI;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicLong;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

@SpringBootApplication
class App {}

record NewOrder(String item, int quantity) {}
record Order(long id, String item, int quantity) {}

@RestController
class Orders {
    private final Map<Long, Order> store = new ConcurrentHashMap<>();
    private final AtomicLong ids = new AtomicLong();

    @PostMapping("/orders")
    ResponseEntity<Order> create(@RequestBody NewOrder body) {
        if (body.item() == null || body.item().isBlank() || body.quantity() < 1) return ResponseEntity.badRequest().build();
        var order = new Order(ids.incrementAndGet(), body.item(), body.quantity());
        store.put(order.id(), order);
        return ResponseEntity.created(URI.create("/orders/" + order.id())).body(order);
    }

    @GetMapping("/orders/{id}")
    ResponseEntity<Order> get(@PathVariable long id) { return ResponseEntity.of(Optional.ofNullable(store.get(id))); }
}
// %% [check]
import java.util.Map;
import org.springframework.boot.SpringApplication;
import org.springframework.http.MediaType;
import org.springframework.web.client.RestClient;

class Check {
    public static void main(String[] args) {
        try (var ctx = SpringApplication.run(App.class, "--server.port=0", "--spring.main.banner-mode=off", "--logging.level.root=error")) {
            var client = RestClient.create("http://127.0.0.1:" + ctx.getEnvironment().getProperty("local.server.port"));
            var created = client.post().uri("/orders").contentType(MediaType.APPLICATION_JSON).body(Map.of("item", "book", "quantity", 2))
                .exchange((req, res) -> Map.of("status", res.getStatusCode().value(), "location", String.valueOf(res.getHeaders().getLocation())));
            Expect.equal(201, created.get("status"), "a created order is 201");
            Expect.equal("/orders/1", created.get("location"), "Location header");
            var body = client.get().uri("/orders/1").retrieve().body(Order.class);
            Expect.equal("book", body.item(), "read it back");
            for (var bad : new Object[] {Map.of("item", " ", "quantity", 1), Map.of("item", "pen", "quantity", 0)}) {
                int status = client.post().uri("/orders").contentType(MediaType.APPLICATION_JSON).body(bad)
                    .exchange((req, res) -> res.getStatusCode().value());
                Expect.equal(400, status, "reject " + bad);
            }
            int missing = client.get().uri("/orders/99").exchange((req, res) -> res.getStatusCode().value());
            Expect.equal(404, missing, "unknown order");
        }
    }
}
