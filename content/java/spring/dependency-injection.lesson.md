---
title: The production manager on a film set
level: intermediate
minutes: 10
summary: "The director says: \"I need a camera operator.\" Who that is and where they come from is somebody else's business. Spring is this production manager. How it finds your objects, plugs them together, and what happens when it can't."
outcomes:
  - Explain what a bean is
  - Use constructor injection
  - Handle several candidates
  - Interpret errors at start-up
key_points:
  - Classes say what they need. They don't fetch it.
  - Always through the constructor, always final.
  - A bean exists once, for all requests. So without state.
  - Errors in the wiring show themselves at the start. That's good.
  - For your own logic you don't need Spring in the test.
references:
  - {kind: docs, title: "The IoC Container", url: "https://docs.spring.io/spring-framework/reference/core/beans.html", source: Spring, minutes: 40, why: "The reference. Read the introduction and \"Java-based Container Configuration\"."}
  - {kind: docs, title: "Dependency Injection", url: "https://docs.spring.io/spring-framework/reference/core/beans/dependencies/factory-collaborators.html", source: Spring, minutes: 12, why: "Constructor or setter, with the team's own recommendation."}
  - {kind: docs, title: "Auto-configuration", url: "https://docs.spring.io/spring-boot/reference/using/auto-configuration.html", source: Spring Boot, minutes: 8, why: "Where the many beans come from that you never wrote."}
interview:
  - q: Why constructor injection instead of @Autowired on the field?
    level: beginner
    a: "The dependencies are visible in the signature, the fields can be final, and an object can't exist without them. In the test I simply call new with stand-ins, without Spring. And if the constructor gets eight parameters, you notice that the class does too much. With fields all that's hidden."
  - q: What scope do beans have by default, and what follows from it?
    level: intermediate
    a: "Singleton, so one instance per application context. All requests share it, therefore it mustn't have changeable state that belongs to a request. A user in a field would be a data leak between users. There are also prototype and request, but I rarely need them, I pass request data as parameters."
---
On a film set the director says: "I need a camera operator and three lights." They don't phone around, they don't ask who's free. The **production manager** knows all the roles, finds the people, and makes sure everybody's there at 6 o'clock.

Tomorrow there's a different camera operator? The director doesn't have to change anything.

## With and without a production manager

In a program without a production manager it looks like this:

```text
class OrderService {
    private final PaymentClient payments = new HttpPaymentClient("https://pay.example", 3000);
}
```

`OrderService` hires its own people. In the test you can't replace the payment client, and the address is in the code.

With one:

```java
import org.springframework.context.annotation.*;
interface PaymentClient { String pay(long amount); }
class OrderService {
    private final PaymentClient payments;
    OrderService(PaymentClient payments) { this.payments = payments; }      // "I need one of those"
    String place(long amount) { return "order: " + payments.pay(amount); }
}
var ctx = new AnnotationConfigApplicationContext();
ctx.registerBean(PaymentClient.class, () -> amount -> "paid " + amount);
ctx.registerBean(OrderService.class);
ctx.refresh();
ctx.getBean(OrderService.class).place(500)      // "order: paid 500"
```

The class says **what** it needs. Somebody else decides **which**. That's all dependency injection is. In Spring Boot you never see the second half, it happens at start-up.

:::slides
title: What happens at the start
nodes:
  c: panel 0,1.4 Container
  r: db 4.8,0 OrderRepository
  p: service 4.8,2.8 PaymentClient
  s: service 9.4,1.4 OrderService
  w: gateway 13.6,1.4 OrderController
frames:
  - title: "Search"
    text: "Spring finds all classes with `@Component`, `@Service`, `@Repository`, `@Controller`, and methods with `@Bean`."
    links: ["c ~> r", "c ~> p"]
    hot: [c]
  - title: "Work out the order"
    text: "The service needs repository and client, so those first. The controller last."
    links: ["r ~> s", "p ~> s"]
    hot: [s]
  - title: "Ready"
    text: "Everything's plugged together **before** the first request comes. If something's missing, the program doesn't start."
    links: ["r -> s", "p -> s", "s ~> w"]
    hot: [w]
:::

A **bean** is nothing special: an object that Spring created and looks after.

:::compare
title: How do beans come about?
tabs:
  - label: "Your own classes: annotation"
    text: |
      ```text
      @Service
      class OrderService {
          OrderService(OrderRepository repo, PaymentClient payments) { … }
      }
      ```
      With exactly one constructor you don't even need `@Autowired`.
  - label: "Foreign classes: @Bean"
    text: |
      ```text
      @Configuration
      class PaymentConfig {
          @Bean PaymentClient paymentClient(PaymentSettings s) {
              return new HttpPaymentClient(s.url(), s.timeout());
          }
      }
      ```
      For everything whose source code you can't annotate.
  - label: "Automatically"
    text: |
      Spring Boot looks at what's on the classpath. PostgreSQL driver there, address set? Then it creates a connection pool. As soon as you define one yourself, it steps back.
:::

:::quiz
questions:
  - q: "In a `@Service`, somebody writes `private User currentUser;` and sets it in each request. What's wrong?"
    options: ["Nothing", "It must be final", "@Autowired is missing", "There's only one instance for all. Asha would see Ravi's data"]
    answer: 4
    why: "The mistake from the lesson on threads, in its most common form. Request data are parameters."
  - q: "The program doesn't start: `No qualifying bean of type 'PaymentClient'`. What does it mean?"
    options: ["A network error", "Two of them exist", "Somebody needs one, and nobody provides it: annotation forgotten, wrong package, or a profile isn't active", "A version conflict"]
    answer: 3
    why: "Look in this order. Spring only searches from the package of the main class downwards."
:::

## Two candidates

There's a `UpiClient` and a `CardClient`, and somebody wants "a `PaymentClient`". Spring doesn't guess, it refuses.

:::sort
prompt: What do you do?
buckets: ["@Primary", "@Qualifier", "Inject a list or map", "@Profile / condition"]
items:
  - {text: "Nearly everybody wants UPI, one place wants the other", into: "@Primary", why: "The default. The exception says so with a qualifier."}
  - {text: "Each place wants a particular one", into: "@Qualifier", why: "By name."}
  - {text: "Depending on the customer's choice, at runtime", into: "Inject a list or map", why: "`Map<String, PaymentClient>`: Spring fills it with all, with the bean name as the key."}
  - {text: "In the test environment a fake one", into: "@Profile / condition", why: "Then there's only ever one."}
:::

## Methods that somebody wraps

`@Transactional`, `@Cacheable`, `@Async` work because Spring doesn't hand out your object but a **wrapping** around it, as in the lesson on interfaces. The wrapping opens the transaction, calls you, closes it.

:::note
kind: warning
title: Self-calls bypass the wrapping
text: "If a method in the same class calls `this.save()`, the call doesn't go through the wrapping, and `@Transactional` on `save` **does nothing**. No error message, nothing. Put the method into another bean. That's the most common Spring trap of all."
:::

:::order
prompt: "Test an OrderService. The fastest way"
items:
  - "`new OrderService(fakeRepo, fakePayments)`"
  - "Call the method, check the result"
  - "Only for the wiring: one test with `@SpringBootTest`"
why: "Without Spring: milliseconds. With: seconds. 500 tests with a full start are a coffee break, and nobody runs them any more."
:::

:::video
youtube_id: 5cRaQqQb14Q
title: "#4 IoC and DI in Spring"
channel: Telusko
minutes: 8
why: "Explains why you hand over control, before any annotation appears."
:::

:::think
prompt: |
  At start-up: `The dependencies of some of the beans in the application context form a cycle: orderService → invoiceService → orderService`. Somebody suggests `@Lazy` on one of the two parameters. It then starts. Why aren't you satisfied?
answer: |
  `@Lazy` puts in a placeholder that only fetches the real object when it's needed. The error message is gone. The **circle** isn't: orders know invoices, and invoices know orders. Neither can be understood, tested or changed alone.

  Spring did you a favour with the message. It noticed something in your design.

  Look at **what** they need from each other. Usually it's one single method:

  - `InvoiceService` calls `orderService.totalOf(id)`. Then pass in the **total** instead of having it fetched: `createInvoice(orderId, total)`. Circle gone.
  - Or both need the same thing (price calculation). Pull it out into a third class `Prices` that knows neither of them.
  - Or `OrderService` calls invoices only to say "I'm finished". Then it's an **event**: it publishes `OrderPlaced`, and whoever's interested listens. Order no longer knows about invoices.

  Which one's right is decided by the question: who may exist without whom? An order without an invoice: yes. An invoice without an order: no. So the arrow goes from invoice to order, and never back.
:::
