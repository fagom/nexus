## 1
It need not be malicious: a retry loop without backoff is enough. Limits keep one customer's mistake from becoming everyone's outage.

## 2
Identify by API key or user, falling back to address. Rejecting at the edge costs microseconds, far less than doing the work.

## 3
With B = 20 and R = 5, a client may send 20 at once and then 5 a second. A fixed window counter is simpler but allows double bursts at the boundary.

## 4
Include remaining quota in response headers so clients can pace themselves. Log which rule rejected, to spot limits set too tight. Without that header, clients retry immediately and the rejected traffic itself becomes a second load problem.

## 5
Login and password reset limits are security controls and are usually kept closed. Put a short timeout on the store so the limiter never adds much latency.
