## 1
`void notifyUser(Sender sender)` depends on one method, `send`, and nothing else. It cannot reach into email settings it should not know about. You can change the implementation, or add a new one, without editing this code. That is the practical meaning of depending on an abstraction rather than a class.

## 2
`EmailSender`, `SmsSender` and `FakeSender` each implement `Sender`. In a test, the fake records messages in a list, so no network is needed and assertions are exact. A class may implement many interfaces but extend only one class, one reason interfaces are the more flexible choice for describing capabilities.

## 3
`new RetryingSender(new EmailSender())` adds retries, and wrapping it again in `LoggingSender` adds logs. Three behaviours need three small classes, not a subclass for every combination. Inheritance also exposes you to the parent's internals: overriding `add` in a collection can double count when `addAll` calls it.
