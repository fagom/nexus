## 1
A client sends `POST /payments` and the connection drops. The charge may have happened or not. Retrying blindly risks charging twice; not retrying risks losing the sale. Since no network can remove this doubt, the server has to make repeating the request harmless.

## 2
The client generates one ID per intent and sends it on every attempt. The server inserts it under a unique constraint in the same transaction as the charge record, and stores the response. A duplicate hits the constraint and gets the stored response; a concurrent one waits or receives 409.

## 3
Saving an order and then publishing to Kafka can fail in between, leaving an order nobody hears about. Insert the event into an `outbox` table in the same transaction. A relay publishes unsent rows and marks them. It may publish twice, so consumers must be idempotent as well.
