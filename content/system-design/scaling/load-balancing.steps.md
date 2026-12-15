## 1
A bigger machine would help for a while, but one server remains one failure.

## 2
The servers must not keep anything that only they know.

## 3
It also lets you deploy by replacing one server at a time.

## 4
For most services, least outstanding requests is a sound default.

## 5
Keep the health check cheap and avoid failing it because a shared dependency is slow.

## 6
Test the failover of the balancer itself, not just of the servers.

## 7
Choose L7 when you need to route or observe by request.
