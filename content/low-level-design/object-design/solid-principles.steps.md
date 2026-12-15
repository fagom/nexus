## 1
An `Order` class that computes tax, writes SQL, composes email and renders a PDF changes whenever any of four teams needs something. Tests need a database just to check arithmetic.

## 2
`PriceCalculator`, `OrderRepository` and `Notifier` each change for one reason. `CheckoutService` calls them in order. Now tax can be tested with plain numbers, with no database or mail server.

## 3
`class SmsNotifier(Notifier)` implements `send`. Only the wiring at start-up mentions it. Code that is closed to modification but open to extension reduces the chance of breaking email while adding text messages.

## 4
If `SmsNotifier.send` raises on messages over 160 characters while email accepts any length, checkout breaks only for SMS users. Subtypes must accept at least what the parent accepts and promise at least as much.

## 5
A `Notifier` with one method needs a three line fake. A `MailServer` interface with twenty forces every test double to implement or stub them all, and couples checkout to things it never calls.

## 6
`CheckoutService` is given an `OrderRepository`; `PostgresOrderRepository` implements it. The business code has no database import, so it runs in tests with an in-memory version.

## 7
One interface with one implementation and no test double adds a jump for every reader. Extract it when a second case appears; with good tests that refactoring is cheap.
