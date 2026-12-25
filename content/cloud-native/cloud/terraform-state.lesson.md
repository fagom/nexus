---
title: Terraform's memory
level: advanced
minutes: 12
summary: The state file connects your code with the real world. Lose it, and Terraform has amnesia. Share it carelessly, and passwords are on the move.
outcomes:
  - Explain why there's a state and what's in it
  - Store it so that a team can work with it safely
  - Rename, move and split things up without destroying anything
key_points:
  - The state maps names in the code to real resources.
  - It belongs in shared, encrypted, versioned storage with a lock, never in Git.
  - It can contain passwords in plain text. Whoever may read it may read those.
  - Renaming in the code looks like deleting. A moved block prevents that.
references:
  - {kind: docs, title: State, url: "https://developer.hashicorp.com/terraform/language/state", source: HashiCorp, minutes: 8, why: "Why it exists, in the makers' own words."}
  - {kind: docs, title: "Backend type: s3", url: "https://developer.hashicorp.com/terraform/language/backend/s3", source: HashiCorp, minutes: 37, why: "The settings, including use_lockfile, which makes the DynamoDB table unnecessary."}
  - {kind: docs, title: Import resources, url: "https://developer.hashicorp.com/terraform/language/import", source: HashiCorp, minutes: 6, why: "How to take over what already exists."}
  - {kind: video, title: Terraform State file management with AWS S3 | Remote Backend, url: "https://www.youtube.com/watch?v=YsEdrl9O5os", source: Tech Tutorials with Piyush, minutes: 17, why: "Sets up shared storage step by step."}
interview:
  - q: Why does Terraform need a state at all? It could ask the cloud.
    level: intermediate
    a: Because the cloud doesn't know which of its 500 buckets is called "invoices" in my code. The state holds this mapping, plus dependencies, which are needed for the right order when deleting. Without it Terraform would have to guess, or create everything again.
  - q: How do you divide up the state of a large company?
    level: advanced
    a: By environment and by how often things change and who's responsible. So the network, the database and the applications separately, and production never together with test. Then a mistake only concerns one part, plans are quick, and permissions can be given separately. I keep the parts loosely connected, through data sources or a few published values.
---
You wake up in a strange flat, with a note in your hand: "The blue coat is yours." Without the note you'd stand in front of the wardrobe and not know which of the five coats belongs to you.

This note is the **state**. The five coats are your cloud account.

## What's in it

In the code it says `aws_s3_bucket.invoices`. In the cloud there's a bucket called `shop-invoices-prod`. The state is what says that these two are the same.

:::slides
title: Without the note
nodes:
  c: doc 0,1.6 Code | bucket invoices
  s: note 4.6,1.6 State
  a: blob 9.4,0 shop-invoices-prod
  b: blob 9.4,1.6 shop-images
  d: blob 9.4,3.2 old-test-2021
frames:
  - title: With the state
    text: "Terraform knows exactly which one is meant. The others don't concern it, and it leaves them alone."
    links: ["c -> s", "s -> a"]
    hot: [a]
  - title: The state is gone
    text: "It sees the code and has no note. So in its opinion the bucket doesn't exist yet, and it wants to create it. With databases, networks and roles that's what happens to you 200 times over."
    links: ["c ..> s: empty"]
    hot: [s]
  - title: The state is old
    text: "Two people work with their own copies. Anna creates a server. Ben's copy knows nothing about it. Ben's plan shows nonsense, or destroys what Anna has built."
    links: ["c -> s", "s ..> b: wrong"]
    hot: [s]
:::

## Storing it for a team

```hcl
terraform {
  backend "s3" {
    bucket       = "shop-terraform-state"
    key          = "prod/network/terraform.tfstate"
    region       = "ap-south-1"
    encrypt      = true
    use_lockfile = true
  }
}
```

:::cards
title: Four things that belong to it
items:
  - {front: "Shared", back: "One place, one truth. A state on a laptop is lost with the laptop."}
  - {front: "Locked", back: "Two `apply` runs at the same time would destroy it. The lock lets only one in. On S3, `use_lockfile` is enough. In older guides you'll still find a DynamoDB table for it."}
  - {front: "Versioned", back: "Switch on versioning for the bucket. If something goes wrong, you get yesterday's state back. This has saved many a day."}
  - {front: "Protected", back: "Encrypted, and only readable for the pipeline and a few people. See the next box."}
:::

:::note
kind: warning
title: Passwords in plain text
text: |
  If Terraform creates a database with a password, that password is in the state, readable by anyone who can read the file. `sensitive = true` only hides it in the output. Better: let the provider generate and store it itself (`manage_master_user_password` for AWS RDS), or use write-only arguments, which newer versions don't save. **And never put the state into Git.**
:::

## Renaming without destroying

You rename a block in the code from `aws_s3_bucket.invoices` to `aws_s3_bucket.billing`. The plan:

```text
Plan: 1 to add, 0 to change, 1 to destroy.
```

From Terraform's point of view one thing has disappeared, and another is new. Tell it that they're the same:

```hcl
moved {
  from = aws_s3_bucket.invoices
  to   = aws_s3_bucket.billing
}
```

Now the plan says `0 to destroy`. The block stays in the code for a while, so that it works in all the environments.

:::compare
tabs:
  - label: moved
    text: |
      "The same thing has a new name." For renaming, and for moving into a module. It's in the code, goes through the review, and applies everywhere.
  - label: import
    text: |
      "This already exists, please take it over."

      ```hcl
      import {
        to = aws_s3_bucket.images
        id = "shop-images"
      }
      ```
  - label: removed
    text: |
      "Forget it, but don't delete it." If another team or another state is to take it over.

      ```hcl
      removed {
        from = aws_s3_bucket.images
        lifecycle { destroy = false }
      }
      ```
  - label: state commands
    text: |
      `terraform state mv` and `state rm` do the same by hand and at once, without a plan and without a review. For emergencies. Before that, make a copy with `terraform state pull > backup.tfstate`.
:::

## Divide it up

One state for everything is convenient, until a plan takes twelve minutes and someone endangers the company network with a change to a tag.

:::sort
prompt: Together in one state, or separate?
buckets: [Together, Separate]
items:
  - {text: "Test and production", into: Separate, why: "A mistake in the test must never be able to reach production."}
  - {text: "A service and its load balancer", into: Together, why: "Are created and changed together."}
  - {text: "The company network and an application", into: Separate, why: "One changes once a year, the other daily. And different teams are responsible."}
  - {text: "A database and its access rule", into: Together, why: "One makes no sense without the other."}
:::

The question behind it: **what may break at the same time?** That's called the blast radius. Smaller parts mean faster plans and narrower permissions. Too many small ones, on the other hand, give you a jigsaw of dependencies. Three to five per environment is a common middle way.

:::order
prompt: "\"Error acquiring the state lock\". What do you do?"
items:
  - "Read who's holding the lock and since when. It's in the message"
  - "Ask that person, or look at the pipeline"
  - "Is a run still going? Then wait"
  - "Was it definitely broken off? Then force-unlock with the ID given"
  - "Run plan, and check whether everything's as expected"
why: Removing a lock while somebody's still working is exactly the accident it's meant to prevent. A run that was broken off may have half finished, which is why the plan comes afterwards.
:::

:::quiz
questions:
  - q: "You rename a resource in the code, and nothing else. What does the plan show without a moved block?"
    options: ["No changes", "An error", "One to destroy and one to add", "One to change"]
    answer: 3
    why: The state knows the old name, and the new one has no real counterpart yet.
  - q: "Why must the state not be in Git?"
    options: ["It can contain passwords, and there's no lock when two people work at once", "It's too large", "Git can't store JSON", "Terraform forbids it"]
    answer: 1
    why: Besides, a pull that's been forgotten would mean working with an old state.
:::

:::video
youtube_id: YsEdrl9O5os
title: 4/30 - Terraform State file management with AWS S3 | Remote Backend
channel: Tech Tutorials with Piyush
minutes: 17
why: "For following along with an account of your own. Remember to switch on versioning before the first apply."
:::

:::think
prompt: |
  The state has been deleted, there's no backup, and 120 resources are running in production. How bad is it, and how do you proceed?
answer: |
  Production notices **nothing**. The resources are still there. What's lost is the ability to change them safely. Don't run `apply` now, or you'll get everything twice, or a hundred errors. Proceed calmly: with `import` blocks, take them over group by group, beginning with the network, the database and permissions, until the plan says "no changes" for each group. Tools can generate a list from the account. That takes a day or two. And then switch on versioning, a deletion lock for the bucket, and a copy in another account.
:::
