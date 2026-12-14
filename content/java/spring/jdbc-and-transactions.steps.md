## 1
With `@Transactional`, inserting the order and its lines either both happen or neither does. By default Spring rolls back on unchecked exceptions and errors, but commits on checked ones unless you set `rollbackFor`. Keep transactions short, since they hold a pooled connection and row locks.

## 2
The annotation works through a proxy that wraps the bean. A call from another bean goes through the proxy; `this.save()` inside the class does not, so nothing is opened. It also has no effect on private methods. Move the method to another bean, or use `TransactionTemplate` explicitly.

## 3
`UPDATE stock SET qty = qty - 1 WHERE sku = ? AND qty > 0` returns 0 rows when sold out. Reading the quantity, checking it in Java and then writing lets two requests both see 1 and both sell it, even inside transactions at the usual read committed level.
