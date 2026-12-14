## 1
A failure at any layer looks like “the site is down”, so check them in order.

## 2
For most application traffic, TCP's guarantees are what you want.

## 3
Reusing connections avoids paying this again, and resumption shortens it.

## 4
Old tricks such as splitting assets across domains came from this limit.

## 5
The gain is largest on lossy mobile networks and small on a fast data centre link.

## 6
Choose the simplest that meets the need: polling is fine for slow updates.
