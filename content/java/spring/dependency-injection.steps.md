## 1
At start-up Spring scans the packages under your application class and registers annotated types. `@Bean` methods cover classes you cannot annotate, such as a client from a library. Each bean is a single shared instance by default, so it must not keep per-request state in its fields.

## 2
`OrderService(OrderRepository repo, PaymentGateway gateway)` states what the class needs, lets the fields be `final`, and allows a test to call `new OrderService(fakeRepo, fakeGateway)` with no Spring at all. A constructor with nine parameters is a useful warning that the class does too much.

## 3
No bean of a required type gives `NoSuchBeanDefinitionException`; two candidates give `NoUniqueBeanDefinitionException`, solved with `@Primary` or `@Qualifier`. A circular dependency between constructors is also refused. All of this surfaces at deploy time, where a rolling release simply stops instead of failing users.
