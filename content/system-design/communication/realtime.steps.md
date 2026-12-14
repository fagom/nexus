## 1
A thousand users polling each second is a thousand requests a second, nearly all answering “nothing”. Long polling, holding the request open until there is news, is a middle step.

## 2
After an HTTP upgrade both sides can send at any time with a few bytes of overhead. Server-Sent Events use ordinary HTTP, reconnect by themselves and suit notifications and progress bars.

## 3
With fifty gateways, the chat service cannot broadcast to all of them. The registry answers in about a millisecond: user A is on gateway 7. Entries expire unless heartbeats refresh them.

## 4
A mobile operating system closes background connections, so this case is common. Push services are best effort, so the stored message and the device's last seen ID are what guarantee delivery.

## 5
If 100,000 clients retry immediately, authentication and the registry are overwhelmed. Spread reconnects randomly over a minute, and during a deploy ask clients to move in small batches.
