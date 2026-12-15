## 1
Callers write `log.info("order placed", order_id=812)`. They need levels to filter, named loggers per module, several outputs and a guarantee that logging never crashes or stalls the application. Start by listing these needs, because each drives a design choice later.

## 2
The level check comes first, so a disabled `debug` call costs one comparison. Pass values separately, not as a pre-built string, so an expensive representation is never computed for a discarded line.

## 3
A `Sink` interface has `write(record)`. A logger holds a list of sinks, each with its own minimum level: errors to a remote service, everything to a file. A failing sink must not stop the others.

## 4
The same record becomes `12:00:01 INFO order placed order_id=812` for a person and a JSON object for a log pipeline. Separating formatter from sink avoids a class for every combination.

## 5
A disk or network write can take milliseconds or hang. The caller puts the record on a queue in microseconds, and a background thread writes batches of, say, 100 records or every second.

## 6
With a bounded queue of 10,000, decide the policy. Blocking makes a slow log server slow your users. Dropping debug and info while keeping errors, and reporting the number dropped, is usually better.

## 7
On exit, stop accepting, drain the queue for up to a few seconds and close the sinks. A hard kill still loses buffered lines, so write fatal errors synchronously.
