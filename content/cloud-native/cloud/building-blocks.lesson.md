---
title: The cloud in building blocks
level: intermediate
minutes: 12
summary: Two hundred services, and yet it's always the same eight building blocks. Know those, and you can find your way around with any provider.
outcomes:
  - Match a requirement to a building block, whatever the provider calls it
  - Explain regions and zones, and what each one protects against
  - Choose between virtual machines, containers and functions
key_points:
  - Compute, storage, database, network, identity, queues, monitoring, delivery. Nearly everything belongs to one of these.
  - A zone protects against a failed data centre, a region against a regional outage.
  - The more managed a service is, the less you decide and the less you repair.
  - Security is shared. The provider protects the cloud, and you protect what you put into it.
references:
  - {kind: docs, title: AWS global infrastructure, url: "https://docs.aws.amazon.com/whitepapers/latest/aws-overview/global-infrastructure.html", source: AWS, why: "Regions and availability zones on one page."}
  - {kind: docs, title: Shared responsibility model, url: "https://aws.amazon.com/compliance/shared-responsibility-model/", source: AWS, why: "The picture that everyone should know before opening an account."}
  - {kind: article, title: Summary of the Amazon DynamoDB service disruption in us-east-1, url: "https://aws.amazon.com/message/101925/", source: AWS, why: "The provider's own report on 20 October 2025, when an empty DNS record brought down half a region."}
  - {kind: video, title: Cloud Computing Explained | IaaS SaaS PaaS, url: "https://www.youtube.com/watch?v=lex-DYi1UpU", source: CertBros, minutes: 12, why: "The levels, explained calmly."}
interview:
  - q: What's the difference between a region and an availability zone?
    level: beginner
    a: A region is a geographical area such as Mumbai or Frankfurt. It consists of several zones, each with its own data centres, power and cooling, connected by fast lines. Several zones protect against a building failing, and are the standard. Several regions protect against larger outages, or serve distant users, but cost far more effort because of the delay in copying data.
  - q: When do you choose functions over containers?
    level: intermediate
    a: With irregular or rare work that's short, such as reacting to an uploaded file. You pay per call and nothing when idle. With steady load, containers are usually cheaper, and they suit long connections, large programs and low, even latency better. I also consider how closely the functions tie us to the provider.
---
Open a cloud provider's console for the first time, and you feel like someone in a DIY store looking for one screw. Hundreds of names, and none of them says what it does.

Behind it all is a small set that repeats itself. If you know the kinds, you only need to look up the names.

## Eight building blocks

| Building block | What for | AWS | Google Cloud | Azure |
|---|---|---|---|---|
| Computing | Running programs | EC2, ECS, EKS, Lambda | Compute Engine, Cloud Run, GKE | VMs, Container Apps, AKS |
| Object storage | Files of any size | S3 | Cloud Storage | Blob Storage |
| Database | Ordered data | RDS, DynamoDB | Cloud SQL, Firestore | Azure SQL, Cosmos DB |
| Network | Who reaches whom | VPC, ELB | VPC, Cloud Load Balancing | VNet, Load Balancer |
| Identity | Who may do what | IAM | IAM | Entra ID, RBAC |
| Messages | Passing on work | SQS, SNS, EventBridge | Pub/Sub | Service Bus |
| Delivery | Fast near the user | CloudFront | Cloud CDN | Front Door |
| Observation | What's going on? | CloudWatch | Cloud Monitoring | Azure Monitor |

:::sort
prompt: Which building block solves it?
buckets: [Object storage, Database, Messages, Functions]
items:
  - {text: "Keep 40 million photos, and hand them out now and then", into: Object storage, why: "Practically without limit, cheap, very durable."}
  - {text: "Orders with customers and items", into: Database, why: "Relationships, transactions, searches."}
  - {text: "After an order, send an email, but not while the customer waits", into: Messages, why: "Put it down, answer, process it later."}
  - {text: "Create a small version whenever a picture's been uploaded", into: Functions, why: "Short, irregular, triggered by an event."}
:::

## How much do you want to do yourself?

:::compare
tabs:
  - label: Virtual machine
    text: |
      You get a computer. The operating system, updates, programs and scaling are up to you.

      **For:** special software, full control. **Price:** someone has to install security updates.
  - label: Container platform
    text: |
      You hand over an image. The platform starts it, repairs it, scales it.

      **For:** most web services. Simple ones, such as Cloud Run or ECS with Fargate, or Kubernetes for more adjustment.
  - label: Functions
    text: |
      You hand over a function. It's run when something happens, and you pay for the milliseconds.

      **For:** events, small helpers. **Price:** limits on duration, sometimes a delay on the first call, and a stronger tie to the provider.
  - label: Finished service
    text: |
      Database, search, queue, all managed. You only use it.

      **For:** nearly always the best start. Two hours of your time are worth more than the surcharge for a small instance.
:::

The further you go to the right, the fewer decisions and the fewer nights on call. And the fewer possibilities when something doesn't suit you.

## Regions and zones

:::slides
title: What fails together?
nodes:
  u: client 0,1.7 Users
  l: lb 3.6,1.7 Load balancer
  a: server 7.4,0 App | zone A
  b: server 7.4,3.4 App | zone B
  d1: db 11.4,0 DB | leader
  d2: db 11.4,3.4 DB | standby
frames:
  - title: Two zones
    text: "Each zone has its own buildings, power and cooling. Between them there's about a millisecond."
    links: ["u -> l", "l -> a", "l -> b", "a -> d1", "b -> d1", "d1 ..> d2"]
  - title: Zone A goes dark
    text: "The load balancer only sends to B now, and the standby database takes over. A minute of trouble, then it goes on."
    links: ["u -> l", "l -> b", "b -> d2"]
    hot: [b, d2]
  - title: The whole region stumbles
    text: "On 20 October 2025, an error in the automatic management of DNS records in us-east-1 took DynamoDB out of reach, and with it many services that depend on it. Zones don't help against that. All of them were affected."
    links: ["u ..> l"]
    hot: [l]
:::

**Several zones** is the normal case for anything with customers. It costs little and is often one tick. **Several regions** is a big decision. Copying data over long distances takes time, and you have to answer what happens if both sides change something. For most companies, a tested backup in a second region is the sensible middle way.

:::note
kind: warning
title: Not every service is regional
text: |
  Object storage and most managed databases can cope with a failed zone, if you choose it. A disk of a virtual machine usually lives in **one** zone. If you don't know which category a service is in, you don't yet know what your outage will look like.
:::

## Whose job is it?

The provider looks after buildings, hardware, network and the operation of its services. **You** look after who has access, what's publicly reachable, whether it's encrypted, and whether your program is up to date.

Nearly all the large data leaks "in the cloud" are on your side of this line: a storage bucket open to the world, a key in public code, a database without a password on the internet. Nobody had to break into the data centre for that.

:::order
prompt: You've got a new cloud account. What comes first?
items:
  - "Protect the main account with a second factor, and then don't use it any more"
  - "Create separate accounts or projects for test and production"
  - "Set a budget with an alarm"
  - "Switch on logging of all the accesses"
  - "Build the first thing, as code"
why: The budget alarm comes before the first service, since a forgotten experiment costs money at the weekend as well. More on that in the last module.
:::

:::quiz
questions:
  - q: "Your app runs in three zones of one region. What are you NOT protected against?"
    options: ["A fire in one data centre", "A failure of a service in the whole region", "A power cut in one zone", "A broken server"]
    answer: 2
    why: Zones are separate buildings, but share the region's services. Against that, only a second region helps.
  - q: "A public storage bucket leaks customer data. Whose responsibility is it, in the shared model?"
    options: ["The provider's", "Nobody's", "Both, half each", "Yours, because you decide who has access"]
    answer: 4
    why: The provider keeps the service running safely. What you make public is your decision.
:::

:::video
youtube_id: lex-DYi1UpU
title: Cloud Computing Explained | IaaS SaaS PaaS
channel: CertBros
minutes: 12
why: "For the terms that come up in every tender and every interview."
:::

:::think
prompt: |
  Someone in a meeting says: "We shouldn't depend on one provider. Let's build it so that it runs on all three." What do you say?
answer: |
  Ask what it's for. If you want to be **able to change**, containers, Postgres, open standards and infrastructure as code are enough, and they cost next to nothing extra. If you want to run on all of them **at the same time**, you can only use what all three have in common, and need three times the knowledge. You then pay for the possibility every day, and use it perhaps never. There are good reasons for it: legal requirements, customers who demand it, or services that only one has. "It might be useful one day" isn't one.
:::
