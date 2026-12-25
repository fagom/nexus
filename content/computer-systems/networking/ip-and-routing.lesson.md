---
title: Addresses and the way there
level: beginner
minutes: 12
summary: No router knows the whole way. Each knows only the next step, and that's enough. With a little binary, you can also read what a /24 means.
outcomes:
  - Work out how large a network such as 10.0.4.0/22 is
  - Explain how a packet finds its way without a map
  - Say what NAT does and what it breaks
key_points:
  - The number after the slash says how many bits are fixed. The rest belongs to the computers.
  - Your computer only decides whether it's in my network. If not, it goes to the gateway.
  - The most specific route wins.
  - NAT hides many private addresses behind a public one.
references:
  - {kind: code, title: cidr.xyz, url: "https://cidr.xyz/", source: Yuval Adam, minutes: 2, why: "Type in a network and see the bits. After five minutes you no longer need it."}
  - {kind: video, title: IP addressing and Subnetting | CIDR | Subnet, url: "https://www.youtube.com/watch?v=OqsXzkXfwRw", source: TechTerms, minutes: 4, why: "The short version, animated."}
  - {kind: video, title: Subnetting Explained for Beginners, url: "https://www.youtube.com/watch?v=qulRjRFavJI", source: IT k Funde, minutes: 38, why: "The long version, with plenty of practice."}
interview:
  - q: How many usable addresses does a /26 have?
    level: beginner
    a: 32 minus 26 leaves 6 bits, so 64 addresses. In a classic network two of them are taken, the network's own and the broadcast address, which leaves 62. Cloud providers keep a few more back, AWS five for instance, so 59 there.
  - q: How does your computer know whether to send a packet directly or to the router?
    level: intermediate
    a: It compares the destination with its own network, using the mask. If the fixed bits match, the destination is on the same network, and it asks for its MAC address by ARP. Otherwise it sends the packet to the default gateway, so with the gateway's MAC address but the final destination's IP.
---
You ask a passer-by the way to a village 300 kilometres off. They don't know it. But they say: "Go to the motorway, over there." At the motorway a sign says "North". And so on. Nobody knew the whole way. You arrive anyway.

That's **routing**.

## Reading an address

An IPv4 address is a number with 32 bits, written in four parts: `10.0.4.23`. The front part names the **network**, the back part the **computer** in it. Where the border lies is shown by the number after the slash:

:::slides
title: 10.0.4.23/24
frames:
  - title: Four times eight bits
    text: "Each part is a number from 0 to 255, so eight bits. Together 32."
    viz:
      - type: table
        cols: ["8 bits", "8 bits", "8 bits", "8 bits"]
        cells: [[10, 0, 4, 23]]
  - title: /24 means the first 24 are fixed
    text: "Three parts name the network. The last one is free for computers: 256 possibilities, from 10.0.4.0 to 10.0.4.255."
    viz:
      - type: table
        cols: [network, network, network, computer]
        cells: [[10, 0, 4, 23]]
        tones: {"0,0": blue, "0,1": blue, "0,2": blue, "0,3": active}
  - title: /16 is larger
    text: "Only 16 bits are fixed, and so 16 are free: 65,536 addresses. The smaller the number, the larger the network. That confuses everyone at the beginning."
    viz:
      - type: table
        cols: [network, network, computer, computer]
        cells: [[10, 0, 4, 23]]
        tones: {"0,0": blue, "0,1": blue, "0,2": active, "0,3": active}
  - title: /22 lies in between
    text: "10 bits are free, so 1,024 addresses: 10.0.4.0 to 10.0.7.255. The border runs through the third part, and it covers 4, 5, 6 and 7."
    viz:
      - type: table
        cols: [network, network, "4 to 7", computer]
        cells: [[10, 0, 4, 23]]
        tones: {"0,0": blue, "0,1": blue, "0,2": violet, "0,3": active}
:::

The rule of thumb: **each number less doubles the network.** /24 is 256, /23 is 512, /22 is 1,024. The other way round, /25 is 128 and /26 is 64. /32 is exactly one address.

Three ranges are **private**, and are never passed on in the public Internet: `10.0.0.0/8`, `172.16.0.0/12` and `192.168.0.0/16`. At home you'll have something with 192.168 in it.

## The first decision

Your computer has `192.168.1.20/24` and wants to send something. It asks itself only one question: **"Is the destination in my own network?"**

- `192.168.1.35`: the first 24 bits match. So directly there. For that it calls into the network: "Who has 192.168.1.35?" (ARP) and gets a MAC address in reply.
- `203.0.113.7`: they don't. So off to the **default gateway**, your router. It'll know.

## The other steps

Every router has a table. Not with all the computers in the world, but with directions:

| Destination | Next step |
|---|---|
| `10.0.0.0/8` | Router A |
| `10.0.4.0/22` | Router B |
| `0.0.0.0/0` | Router C |

A packet for `10.0.5.9`. All three lines match. **The most precise wins**, so /22, Router B. A packet for `10.9.9.9` goes to A. Everything else goes to C, as `0.0.0.0/0` matches everything.

The large networks of the providers tell each other which addresses they can reach. This happens with **BGP**, and is based largely on trust. When a network claims something wrong, by mistake or on purpose, traffic goes astray. That's how entire companies have disappeared from the Internet for a few hours.

:::note
kind: tip
title: See the way
text: |
  `traceroute example.com` (`tracert` on Windows) shows the routers on the way. It uses a trick: it sends packets that may take only one step, then two, then three. Each router at which one expires reports back. Lines with `* * *` are usually only silent routers, and not a fault.
:::

## NAT: one door for everyone

There are about 4.3 billion IPv4 addresses. That was enough in 1981. Today a whole family with twenty devices shares **one** public one.

:::slides
title: The router writes it down
nodes:
  a: client 0,0 Laptop | 192.168.1.20
  b: client 0,3.2 Phone | 192.168.1.21
  r: gateway 5,1.6 Router | 203.0.113.50
  s: server 10,1.6 Server
frames:
  - title: On the way out
    text: "The laptop sends from its private address and port 51000. The router replaces the sender with its own address and a free port, 40001, and writes that down."
    links: ["a ~> r: port 51000", "r ~> s: port 40001"]
  - title: The answer
    text: "The server answers to port 40001. The router looks in its list: that belongs to the laptop. It changes the address back."
    links: ["s ~> r: port 40001", "r ~> a: port 51000"]
  - title: Somebody unknown knocks
    text: "A packet arrives from outside that nobody had asked for. It isn't on the list. It's thrown away. That's why you can't simply run a server at home."
    links: ["s ..> r: port 8080"]
    hot: [r]
:::

NAT keeps the unwanted out along the way, but isn't a firewall by design. And it makes direct connections between two people at home difficult. Video calls and games need tricks to get through (STUN, hole punching), or a server in the middle.

## IPv6

128 bits, written as `2001:db8::17`. That's enough for every device to have a real address again, without NAT. By now nearly half of the users who come to Google do so over IPv6, and mobile networks use it almost everywhere. For you as a developer: don't store addresses in fields of 15 characters, listen on both, and remember the firewall for v6 too. A server that's locked on IPv4 and open on IPv6 is a popular find.

:::quiz
questions:
  - q: "How many addresses are in 10.0.0.0/23?"
    options: ["256", "23", "1,024", "512"]
    answer: 4
    why: 32 minus 23 is 9 free bits. 2 to the power of 9 is 512.
  - q: "Routes: 10.0.0.0/8 to A, 10.1.0.0/16 to B, 0.0.0.0/0 to C. Where does 10.1.2.3 go?"
    options: ["To A", "To B", "To C", "To A and B in turn"]
    answer: 2
    why: All three match, and /16 is the most precise.
  - q: "Two companies want to connect their networks. Both use 192.168.1.0/24. What's the problem?"
    options: ["The same address exists twice, and nobody knows which one is meant", "Private addresses can't be connected", "There aren't enough addresses", "IPv6 is needed"]
    answer: 1
    why: Every computer would look for the other's 192.168.1.10 in its own network. That's why it's worth planning address ranges early.
:::

:::video
youtube_id: OqsXzkXfwRw
title: IP addressing and Subnetting | CIDR | Subnet | TechTerms
channel: TechTerms
minutes: 4
why: "For anybody who'd like to see the bits in motion."
:::

:::think
prompt: |
  From your server you can reach `10.0.4.8`, but `10.0.8.8` doesn't answer. Your server has the address `10.0.5.2/22`, and both others are running. What do you suspect?
answer: |
  Work out the network: `10.0.4.0/22` covers 10.0.4.0 to 10.0.7.255. So `10.0.4.8` is on your own network and is reached directly. `10.0.8.8` lies outside, and has to go over the gateway. So something's wrong with the **gateway**: none entered, the wrong one, it has no route to 10.0.8.0, or a firewall in between. And the classic: the **way back** is missing. The packet arrives, but the other one doesn't know the way to you. Routes always have to be right in both directions.
:::
