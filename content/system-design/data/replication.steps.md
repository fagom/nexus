## 1
Replicas do not add write capacity, since each must apply every write.

## 2
Lag is worth a metric and an alert.

## 3
A cookie with the last write's time is a simple way to do the routing.

## 4
Automatic promotion needs care: a slow network can look like a dead leader.

## 5
State how much data you can lose, then choose.
