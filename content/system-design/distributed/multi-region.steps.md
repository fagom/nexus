## 1
A round trip from India to the US is about 250 ms, and a page needing several pays it several times. Decide which problem you are solving: latency, survival or law.

## 2
DNS or anycast directs users. Health checks must remove a failed region within a minute or two, remembering that DNS answers are cached. Keep spare capacity in the others, or the failover of one region simply overloads the next.

## 3
A European company's data lives in Europe. A travelling user's writes cross the world to home, which is acceptable if rare.

## 4
State both numbers: how much data may be lost and how long recovery takes. An untested failover is a hope, so rehearse it.

## 5
Two regions selling the last item both succeed unless they coordinate, and coordination costs a cross-region round trip. Keep such data single-homed.
