---
title: '"It isn''t working"'
level: intermediate
minutes: 12
summary: Go through the layers from the bottom up, with one command each. After five minutes you'll know where it's stuck, and usually why too.
outcomes:
  - Find out in five steps how far a connection gets
  - Read where the time goes with curl
  - Use tcpdump when nobody believes you
key_points:
  - Name, way, port, encryption, answer. In that order.
  - Refused means somebody's there. A timeout means nobody's answering.
  - Always test from where the problem is, and not from your laptop.
  - A packet capture ends any argument.
references:
  - {kind: article, title: tcpdump is amazing, url: "https://jvns.ca/blog/2016/03/16/tcpdump-is-amazing/", source: Julia Evans, minutes: 7, why: "Takes away your fear of the tool."}
  - {kind: docs, title: Everything curl, url: "https://everything.curl.dev/", source: Daniel Stenberg, why: "The free book. The chapter on --write-out is gold."}
  - {kind: video, title: TCP Fundamentals Part 1 // TCP/IP Explained with Wireshark, url: "https://www.youtube.com/watch?v=xdQ9sgpkrX8", source: Chris Greer, minutes: 77, why: "A course for real use. Afterwards you'll read captures like a text."}
interview:
  - q: Service A can't reach service B. How do you proceed?
    level: intermediate
    a: From A's own host or container, not my laptop. First, does the name resolve and to the right address? Then, can I open the port, and is it refused or does it time out? Then TLS, then the HTTP answer. Each step rules out a layer. In parallel I ask what's changed. If the picture's still unclear, I capture packets on both sides and compare.
  - q: Requests are normally quick, but one in a hundred takes exactly one second longer. What do you suspect?
    level: advanced
    a: A lost SYN. Linux repeats it after a second, so the round number is the clue. The reasons may be a full accept queue on the server, an exhausted connection table in a firewall or NAT, or loss on the line. I'd look at the counters with nstat on the server and capture a few cases.
---
Your lamp doesn't work. You don't start by taking apart the power station. The bulb? The plug? The fuse? Whether next door has light?

With networks, many people start in the middle, with a guess: "It must be the firewall." The way from bottom to top is slower for thirty seconds, and then much faster.

## Five questions

:::slides
title: How far do you get?
nodes:
  n: dns 0,1 Name | dig
  w: gateway 3.2,1 Port | nc -vz
  t: lock 6.4,1 TLS | openssl
  h: server 9.6,1 Answer | curl -v
  c: service 12.8,1 Content
frames:
  - title: Does the name resolve?
    text: "`dig +short api.example.com`. Nothing, or an old address? Then it's DNS, and you needn't look any further."
    hot: [n]
  - title: Is the port open?
    text: "`nc -vz api.example.com 443`. \"Succeeded\", \"refused\" or silence. Each means something different."
    links: ["n ~> w"]
    hot: [w]
  - title: Does the encryption work?
    text: "`openssl s_client -connect api.example.com:443 -servername api.example.com`. Look at the name, the date and \"Verify return code\"."
    links: ["n -> w", "w ~> t"]
    hot: [t]
  - title: Is there an answer?
    text: "`curl -v https://api.example.com/health`. A 502 comes from a proxy that isn't getting through to its program. A 500 comes from the program."
    links: ["n -> w", "w -> t", "t ~> h"]
    hot: [h]
  - title: Is it the right one?
    text: "Look at the headers and content. Maybe a completely different server is answering, or a cache with yesterday's answer."
    links: ["n -> w", "w -> t", "t -> h", "h ~> c"]
    hot: [c]
:::

`ping` isn't in the list on purpose. Many networks throw pings away, though everything's working. And a successful ping only says that the computer's alive, and not that your program is.

## Refused or silent?

:::cards
title: What the answer tells you
items:
  - {front: "Connection refused, at once", back: "The computer's reached. No program's listening at this port, or only on 127.0.0.1. Look on the server: `ss -tlnp`."}
  - {front: "Timeout, after a long time", back: "Nobody answers. A firewall, a security group, the wrong address, or a missing way back."}
  - {front: "Connection reset", back: "Somebody hung up in the middle. A crash, an idle timeout, or a firewall that doesn't like the content."}
  - {front: "502 Bad Gateway", back: "The proxy's there, and the program behind it isn't, or it broke off."}
  - {front: "504 Gateway Timeout", back: "The proxy waited, and the program was too slow."}
:::

A very common case with containers: the program listens on `127.0.0.1`. From inside, everything works, and from outside: refused. It has to listen on `0.0.0.0`.

## Where does the time go?

`curl` measures every step. Save this as a file, and you'll use it for years:

```bash
curl -s -o /dev/null https://example.com -w \
'dns  %{time_namelookup}
tcp  %{time_connect}
tls  %{time_appconnect}
ttfb %{time_starttransfer}
all  %{time_total}\n'
```

The values are **cumulative**, each from the beginning. My measurement:

| Step | Reading | So this step alone |
|---|---|---|
| dns | 0.053 | 53 ms |
| tcp | 0.120 | 67 ms |
| tls | 0.229 | 110 ms |
| ttfb | 0.304 | 74 ms |
| all | 0.304 | under 1 ms |

Now you know who to talk to. A long time for `tcp` is distance or loss. A long time between `tls` and `ttfb` is the **server thinking**. A long time after `ttfb` is a large answer, or a thin line.

:::sort
prompt: Where's the problem?
buckets: [Network, Server, Size]
items:
  - {text: "tcp 0.21, tls 0.42, ttfb 0.64, all 0.64", into: Network, why: "Each step takes about 200 ms. That's the distance."}
  - {text: "tcp 0.01, tls 0.03, ttfb 2.90, all 2.91", into: Server, why: "Everything's quick, and then it thinks for nearly three seconds."}
  - {text: "tcp 0.02, tls 0.05, ttfb 0.09, all 8.40", into: Size, why: "The first byte comes quickly. Then it's delivering for eight seconds."}
:::

## When nobody believes you

"We aren't receiving anything from you." "But we're sending!" The end of this conversation is called `tcpdump`:

```bash
sudo tcpdump -ni any host 203.0.113.7 and port 443
```

```text
10:00:01.000 IP 10.0.1.5.51000 > 203.0.113.7.443: Flags [S]
10:00:02.001 IP 10.0.1.5.51000 > 203.0.113.7.443: Flags [S]
10:00:04.005 IP 10.0.1.5.51000 > 203.0.113.7.443: Flags [S]
```

`[S]` is a SYN. Three times, after one and then two seconds more, and never a reply. So our packets are leaving, and nothing's coming back. The other side now does the same. If the SYN turns up there, the way back is broken. If it doesn't, it's lost in between.

:::note
kind: tip
title: Look at it in peace
text: |
  With `-w trace.pcap` you write everything into a file, and open it on your own computer in Wireshark. "Follow TCP stream" there shows the conversation as text. Careful with production: such a file can contain passwords and personal data. Record for as short a time as possible, filter closely, and delete it afterwards.
:::

## Test from the right place

"It works for me" is no help if the problem's in the container. DNS, routes, firewalls and proxies are different there. So go in:

- **Container:** `docker exec -it app sh`, or with Kubernetes `kubectl debug` with a toolbox image.
- **No tools in it?** Bash can do it on its own: `(echo > /dev/tcp/db/5432) && echo open`. Python has `socket.create_connection(("db", 5432), 3)`.
- **Proxy variables.** `env | grep -i proxy`. `curl` obeys them, and your program perhaps doesn't, or the other way round. A wonderful source of confusion.

:::quiz
questions:
  - q: "`nc -vz db 5432` answers \"Connection refused\" immediately. What do you now know?"
    options: ["A firewall is throwing packets away", "DNS doesn't work", "The computer's reachable, but nobody's listening on this port", "The password's wrong"]
    answer: 3
    why: Someone sent a refusal. Usually the program isn't running, or only listens on 127.0.0.1.
  - q: "tls is at 0.05 s, ttfb at 3.2 s. Who's slow?"
    options: ["The server's program", "The network", "DNS", "The certificate authority"]
    answer: 1
    why: Between the finished handshake and the first byte, only the server's working.
  - q: "What does a 502 from nginx mean?"
    options: ["The page doesn't exist", "The user isn't logged in", "nginx isn't running", "nginx is running, but isn't getting a proper answer from the program behind it"]
    answer: 4
    why: So look at the program behind it, and at the address that nginx is using for it.
:::

:::video
youtube_id: xdQ9sgpkrX8
title: TCP Fundamentals Part 1 // TCP/IP Explained with Wireshark
channel: Chris Greer
minutes: 77
why: "Long, and worth it. The first twenty minutes already bring you a good way forward."
:::

:::think
prompt: |
  Small requests to a partner's API over a VPN work. As soon as the answer's larger than about 1,400 bytes, everything hangs until the timeout. The partner says that they're sending. What is it?
answer: |
  The classic of the **MTU**. In the tunnel, less fits into a packet, as the VPN needs its own envelope. A full packet of 1,500 bytes is too large for it. The router would like to say so ("too large, please send smaller ones", an ICMP message), but a firewall throws ICMP away, because somebody once thought that ping was dangerous. So the partner sends again and again, and nothing gets through. You can see it with `ping -M do -s 1400`, which forbids cutting it up, and then smaller and smaller sizes. Solutions: allow this ICMP message, lower the MTU on the interface, or have the router reduce the size when the connection's opened (MSS clamping).
:::
