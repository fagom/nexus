## 1
If capacity is 20,000 a second, the extra 100,000 cannot be served whatever you do. The only choice is whether to reject them quickly or let them ruin everyone's requests.

## 2
A queue of 1,000 with 20,000 served a second adds at most 50 ms. An unbounded one adds minutes, and clients retry, doubling the load.

## 3
Users see a position and an estimated wait, which stops frantic refreshing. The admission rate follows what the booking path is completing, measured live. Without it, two million people refreshing would take down the site before a single ticket was sold.

## 4
Decide the order in advance and make each switch a flag. A page without recommendations still sells; a checkout that times out does not. Deciding this calmly beforehand avoids improvising during the busiest hour of the year.

## 5
Return 429 or 503 with `Retry-After`. Clients should back off with jitter and give up after a few tries, and a retry budget caps the extra traffic.
