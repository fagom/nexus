---
title: Infrastructure as code
level: intermediate
minutes: 12
summary: Clicking is fast, the first time. The second time nobody remembers what was clicked. Terraform writes it down, shows you the difference, and only then does it.
outcomes:
  - Explain the cycle of write, plan and apply
  - Read a plan and recognise the dangerous lines
  - Build a sensible module, and leave out an unnecessary one
key_points:
  - You describe the goal, and the tool works out the steps.
  - Read the plan like a contract. "Must be replaced" on a database means that it's gone.
  - If code and clicking are mixed, the next apply undoes the clicking.
  - Terraform and OpenTofu share a history and most of their language.
references:
  - {kind: docs, title: What is Terraform, url: "https://developer.hashicorp.com/terraform/intro", source: HashiCorp, minutes: 8, why: "The idea and the cycle, from the makers."}
  - {kind: docs, title: OpenTofu documentation, url: "https://opentofu.org/docs/", source: OpenTofu, why: "The open-source fork under the Linux Foundation. Most of what you read about Terraform applies here as well."}
  - {kind: video, title: Terraform explained in 15 mins, url: "https://www.youtube.com/watch?v=l5k1ai_GBDE", source: TechWorld with Nana, minutes: 18, why: "What it's for, and how it differs from configuration tools."}
  - {kind: video, title: 8 Terraform Best Practices that will improve your TF workflow immediately, url: "https://www.youtube.com/watch?v=gxPykhPxRW0", source: TechWorld with Nana, minutes: 9, why: "For the time after your first project."}
interview:
  - q: What do you look for in a Terraform plan?
    level: intermediate
    a: First the last line with add, change and destroy. A destroy that I don't expect is a stop. Then "must be replaced" and the reason, which is marked with "forces replacement". For anything with data, I check it twice. And I look for changes that don't come from my commit, since they show drift.
  - q: Someone changed a security group by hand in the console. What happens now?
    level: intermediate
    a: The next plan shows it as drift and wants to undo it. I clear up whether the change was right. If it was, I put it into the code, and the plan is empty again. If not, I apply. Afterwards I ask why it was done by hand, and if it was an emergency, that's all right, but it needs a way to be entered into the code later.
---
The colleague who set everything up two years ago now works somewhere else. The test environment behaves differently from production. Nobody knows why. In the console there are 340 resources, and one is called `test-final-2-DO-NOT-DELETE`.

Every company has this landscape. **Infrastructure as code** is the agreement that it won't happen again.

## Write, plan, apply

```hcl
resource "aws_s3_bucket" "invoices" {
  bucket = "shop-invoices-prod"
}

resource "aws_s3_bucket_versioning" "invoices" {
  bucket = aws_s3_bucket.invoices.id
  versioning_configuration { status = "Enabled" }
}
```

That isn't a script that says "create". It says: "There is a bucket, and it has versioning." If it already exists, nothing happens. The second block refers to the first, and from that Terraform knows the order by itself.

:::slides
title: The cycle
nodes:
  c: doc 0,0 Code | how it should be
  s: db 0,3.6 State | what I know
  t: service 4.6,1.8 Terraform
  w: blob 9.4,0 Cloud
  p: user 9.4,3.4 You
frames:
  - title: Compare
    text: "plan looks at three things: your code, its own memory (the state) and what's really there."
    links: ["c ~> t", "s ~> t", "w ~> t"]
  - title: Show
    text: "It works out the difference and shows it to you: 1 to add, 0 to change, 0 to destroy. So far nothing's happened."
    links: ["t ~> p: plan"]
    hot: [p]
  - title: Do
    text: "You agree. apply carries out exactly this plan, and notes down the result."
    links: ["p ~> t: yes", "t ~> w", "t -> s"]
  - title: Again
    text: "The next plan says: no changes. That's the best sentence in this whole craft."
    links: ["c -> t", "w -> t", "s -> t"]
:::

You know the principle already: a goal, a comparison, a correction. Kubernetes does it all the time by itself. Terraform does it when you call it.

## Reading a plan

```text
  # aws_db_instance.shop must be replaced
-/+ resource "aws_db_instance" "shop" {
      ~ identifier = "shop" -> "shop-prod" # forces replacement
        ...
Plan: 1 to add, 0 to change, 1 to destroy.
```

Someone wanted to make a name tidier. What it says here is: **delete the production database, and create an empty one.**

:::cards
title: Four signs
items:
  - {front: "`+`", back: "Is created."}
  - {front: "`~`", back: "Is changed in place. Usually harmless, sometimes with a restart."}
  - {front: "`-`", back: "Is deleted."}
  - {front: "`-/+`", back: "Is deleted **and** created anew. The most dangerous one, because it looks like a change. The reason follows \"forces replacement\"."}
:::

Three safety belts for everything with data: `prevent_destroy` in the code, deletion protection at the provider, and a pipeline that demands a second person if the plan contains "destroy".

:::order
prompt: How does a change get into production safely?
items:
  - "Change the code on a branch"
  - "The pipeline creates the plan, and writes it into the pull request"
  - "A second person reads the code and the plan"
  - "Merge"
  - "The pipeline applies exactly this saved plan"
  - "A run at night checks whether plan still says \"no changes\""
why: The last step finds drift, before it surprises you in the middle of an urgent change.
:::

## Modules, in moderation

A **module** is a folder with variables: "our kind of bucket", with encryption and versioning built in. Good if it contains a **decision** that everyone's supposed to share.

:::sort
prompt: A good module, or an unnecessary one?
buckets: [Good, Unnecessary]
items:
  - {text: "\"Web service\": load balancer, container, permissions, alarms, together", into: Good, why: "Ten resources, of which each team only wants to know three values."}
  - {text: "A wrapper round one bucket that passes through all 30 options", into: Unnecessary, why: "It only adds a level at which you have to look things up."}
  - {text: "The company network with fixed address ranges", into: Good, why: "Knowledge that nobody should have to work out again."}
  - {text: "A module that's used in exactly one place", into: Unnecessary, why: "Wait for the second use. Then you know what's really shared."}
:::

## Which tool?

:::compare
tabs:
  - label: Terraform
    text: |
      The best known. Hundreds of providers. Since 2023 under a licence that restricts competing products. For using it within a company, that makes no difference.
  - label: OpenTofu
    text: |
      The open fork from the last freely licensed version, under the Linux Foundation. The same language, with a few extras such as encrypting the state. Largely interchangeable, but the two are slowly drifting apart.
  - label: Pulumi, AWS CDK
    text: |
      Infrastructure in Python or TypeScript. Loops, tests and types that you know. In return it's easier to write something clever that nobody understands.
  - label: Crossplane
    text: |
      Manages cloud resources from within Kubernetes, with its control loop. Interesting for platform teams that are at home there anyway.
:::

Any of them is better than clicking. Take the one that your team already half knows.

:::note
kind: tip
title: What's already there
text: |
  You needn't delete anything that was clicked together to get it into the code. `import` blocks take existing resources over, and Terraform can suggest the matching code. Begin with what hurts most when it's lost: network, database, permissions.
:::

:::quiz
questions:
  - q: "The plan shows -/+ on your production database. What does that mean?"
    options: ["It gets a small change", "It's backed up and restored", "It's deleted and created anew, empty", "It's restarted"]
    answer: 3
    why: Find out which property "forces replacement", and look for another way.
  - q: "plan suddenly shows changes that nobody has put in the code. What's the most likely reason?"
    options: ["Someone's changed something by hand", "Terraform has a bug", "The provider is down", "The state is encrypted"]
    answer: 1
    why: That's drift. Sometimes it's also a new version of the provider with different default values.
:::

:::video
youtube_id: l5k1ai_GBDE
title: Terraform explained in 15 mins | Terraform Tutorial for Beginners
channel: TechWorld with Nana
minutes: 18
why: "Shows the way from the code to the finished network."
:::

:::think
prompt: |
  At night the shop is down, because a firewall rule is missing. By hand it's fixed in 30 seconds. Through the code, review and pipeline it takes 20 minutes. What do you do?
answer: |
  Fix it by hand. A shop that's running again is more important than a principle. But say so aloud in the incident channel, write down exactly **what** you changed, and enter it into the code before you go to bed, or at the latest the next morning. Otherwise the next apply, perhaps on Friday, silently removes the rule again. And then the 20 minutes: why does an urgent change take that long? A quick lane for emergencies, with one reviewer, is worth building in peaceful times.
:::
