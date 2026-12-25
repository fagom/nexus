---
title: Networks in the cloud
level: intermediate
minutes: 13
summary: Public or private isn't a matter of the server but of the route. Once you can read a route table, a cloud network has no more secrets.
outcomes:
  - Draw a VPC with public and private subnets
  - Explain why a subnet is public or private
  - Find out why two machines can't reach each other
key_points:
  - A subnet is public if its route table leads to an internet gateway. Nothing else makes it so.
  - Private machines get out through a NAT gateway, and nobody gets in that way.
  - Security groups work on the machine and remember connections. They only ever allow.
  - Traffic costs money, especially through NAT and between zones.
references:
  - {kind: docs, title: How Amazon VPC works, url: "https://docs.aws.amazon.com/vpc/latest/userguide/how-it-works.html", source: AWS, minutes: 7, why: "The parts and how they fit together."}
  - {kind: video, title: AWS VPC & Subnets For Beginners, url: "https://www.youtube.com/watch?v=TUTqYEZZUdc", source: Sam Meech-Ward, minutes: 17, why: "Builds the classic network step by step, with drawings."}
  - {kind: docs, title: Amazon VPC pricing, url: "https://aws.amazon.com/vpc/pricing/", source: AWS, why: "Look at the examples for NAT gateways. They explain many a bill."}
interview:
  - q: What makes a subnet public?
    level: intermediate
    a: Its route table has a route for 0.0.0.0/0 to an internet gateway. A machine in it also needs a public address, and a security group that allows the traffic. In a private subnet, the same route leads to a NAT gateway or nowhere at all, so connections can't be opened from outside.
  - q: A server in a private subnet can't reach an external API. What do you check?
    level: intermediate
    a: Whether the private subnet's route table has a default route to a NAT gateway, whether that sits in a public subnet with a route to the internet gateway, whether the security group and network ACL allow outgoing traffic, and whether names are resolved. I use flow logs or a reachability analyser to see where the packet stops.
---
An office building. The reception is open to everybody. Behind it there's a door with a card reader, and behind that are the offices. The archive in the basement doesn't even have a window.

A good cloud network looks just like that. And as in a building, it isn't a sign on the door that decides who gets in, but where the corridors lead.

## The usual floor plan

A **VPC** is your own fenced-off network with a range of addresses, for example `10.0.0.0/16`, so about 65,000 addresses. You divide it into **subnets**, each in one zone.

:::slides
title: Three floors
nodes:
  i: client 0,1.7 Internet
  g: gateway 3,1.7 Internet gateway
  l: lb 6.2,0 Load balancer | public
  n: gateway 6.2,3.4 NAT gateway | public
  a: server 9.8,1.7 App | private
  d: db 13.2,1.7 Database | private
frames:
  - title: From the outside in
    text: "A visitor only gets to the load balancer. It has a public address. It passes the request on to the app, which has none."
    links: ["i ~> g", "g ~> l", "l ~> a"]
  - title: Inside
    text: "The app talks to the database. Both are private. From the internet, neither of them exists."
    links: ["a <-> d"]
    hot: [d]
  - title: From the inside out
    text: "The app has to call a payment provider. It goes out through the NAT gateway, which lends it its own address. Answers come back in, but nobody can start a conversation from outside."
    links: ["a ~> n", "n ~> g", "g ~> i"]
    hot: [n]
:::

## The route decides

What makes a subnet "public"? Not its name. Only its **route table**:

:::compare
tabs:
  - label: Public
    text: |
      | Target | Goes to |
      |---|---|
      | `10.0.0.0/16` | local |
      | `0.0.0.0/0` | **internet gateway** |

      For load balancers and NAT gateways. Hardly anything else belongs here.
  - label: Private
    text: |
      | Target | Goes to |
      |---|---|
      | `10.0.0.0/16` | local |
      | `0.0.0.0/0` | **NAT gateway** |

      Can get out, and nobody gets in. For apps and workers.
  - label: Isolated
    text: |
      | Target | Goes to |
      |---|---|
      | `10.0.0.0/16` | local |

      No way out at all. For databases.
:::

The most specific route wins. `10.0.3.7` fits both lines, but `/16` is more precise than `/0`, so it stays local. `0.0.0.0/0` simply means "everything else".

## Doormen

:::cards
title: Who checks at which door?
items:
  - {front: "Security group", back: "Works on the individual machine. Only **allows**, never forbids. Remembers connections: if the question was allowed, the answer comes through by itself. The most important tool."}
  - {front: "Network ACL", back: "Works on the whole subnet. Can also forbid. Remembers nothing, so you have to allow the answers too. Rarely needed, but a frequent cause of puzzles."}
  - {front: "Reference instead of address", back: "A security group can name another one as the source: \"the database accepts port 5432 from everything in the group `app`\". No addresses that change."}
:::

That last one is the best trick in the box. Instead of maintaining addresses, you describe roles.

:::note
kind: warning
title: 0.0.0.0/0 on port 22
text: |
  An open SSH port is found by the first bots within minutes. A database port as well. Use the provider's session service (such as SSM Session Manager) instead of an open port. Then there's no door at all, and every access is logged.
:::

## Why doesn't it get through?

:::order
prompt: "\"Connection timed out\" between app and database. In which order do you look?"
items:
  - "Is the name being resolved, and to the right address?"
  - "Is there a route to it?"
  - "Does the database's security group allow the app's group on this port?"
  - "Does the app's security group allow outgoing traffic?"
  - "Network ACLs of both subnets"
  - "Is the database listening at all?"
why: "A tip: **timeout** usually means that a doorman is silently throwing the packet away. **Connection refused** means that you've arrived, but nobody's listening at this port. That distinction saves half the search."
:::

## What the traffic costs

In the cloud you also pay for journeys. These are AWS list prices in the US, as of the end of 2026:

:::bars
title: "1,000 GB, by route"
unit: " $"
caption: "NAT gateway: 0.045 $/GB for processing, plus 0.045 $ per hour. Between zones: 0.01 $/GB in each direction. To the internet: from 0.09 $/GB. Whoever fetches from S3 through the NAT pays for something that's free with a gateway endpoint."
items:
  - {label: S3 through a gateway endpoint, value: 0}
  - {label: Between two zones, value: 20}
  - {label: S3 through the NAT gateway, value: 45}
  - {label: Out to the internet, value: 90}
:::

The classic: every new container pulls a 1 GB image through the NAT gateway, hundreds of times a day. Endpoints for the registry and the storage often pay for themselves in the first week.

## Plan the addresses

An address range is hard to change later. And if two networks are ever to be connected, their ranges mustn't overlap. So don't give every VPC `10.0.0.0/16` because it was in the tutorial. Keep a small list: production `10.0`, test `10.1`, the office `10.2`.

With Kubernetes, look even more closely. Depending on the network plugin, every **pod** gets an address from the subnet. With a `/24` there are about 250, and the cluster stops growing for a reason nobody suspects.

:::quiz
questions:
  - q: "What makes a subnet private?"
    options: ["Its name", "That there's a database in it", "That its route table has no route to an internet gateway", "A network ACL"]
    answer: 3
    why: The way there decides. Security groups are an additional door, not the corridor.
  - q: "You get \"connection refused\" from the database server. What does that tell you?"
    options: ["The network is all right, but nothing's listening on that port", "A security group is blocking", "The route is missing", "The DNS is wrong"]
    answer: 1
    why: You've got an answer, so you've arrived. A security group would stay silent, and you'd get a timeout.
  - q: "How do you best allow the app access to the database?"
    options: ["Port 5432 for 0.0.0.0/0, with a strong password", "The current IP addresses of all the app servers", "Put both in the public subnet", "Port 5432 for the app's security group"]
    answer: 4
    why: Then it applies to every new app server by itself, and to nobody else.
:::

:::video
youtube_id: TUTqYEZZUdc
title: AWS VPC & Subnets For Beginners
channel: Sam Meech-Ward
minutes: 17
why: "Draw along. After that you can draw the plan from memory, which is exactly what's asked for in interviews."
:::

:::think
prompt: |
  You have three zones, and to save money, just one NAT gateway, in zone A. What does that mean for an outage, and does it really save money?
answer: |
  If zone A fails, the apps in B and C are still alive, but can no longer get **out**. No payment provider, no external API. You've built three zones and hung them all on one. And the saving: each gateway costs roughly 33 dollars a month, but traffic from B and C now also pays for changing zones. With little traffic one is cheaper, and that's fine for a test environment. For production, one per zone, or fewer journeys through the NAT to begin with.
:::
