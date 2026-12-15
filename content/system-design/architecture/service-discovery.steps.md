## 1
With autoscaling, a service might have 4 instances at night and 40 at noon, each with a new address after every deploy. A configuration file of IPs is wrong within minutes.

## 2
An instance registers on start and sends a heartbeat every few seconds; miss three and it is removed. Callers cache the list, so a registry outage does not stop existing traffic.

## 3
The gateway validates the token once, applies 100 requests a minute per client and routes `/orders` to the order service. Keep business rules out of it, or it becomes a shared bottleneck.

## 4
The application calls `http://payments` and the local proxy chooses an instance, encrypts the connection, retries safely and records latency. The behaviour is the same for Java, Go and Python services.

## 5
A sidecar can add a millisecond or two per hop and tens of megabytes per instance. With 200 services in four languages that is a good trade; with five it is mostly new things to debug.
