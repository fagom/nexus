---
title: Who may do what?
level: intermediate
minutes: 13
summary: In the cloud, permissions are the real wall. The best key is the one that doesn't exist, because a role gives out access for an hour at a time.
outcomes:
  - Read a policy and say what it allows
  - Work out the result when several rules apply
  - Replace permanent keys with roles, for servers and pipelines too
key_points:
  - Without permission everything's forbidden. An explicit Deny beats every Allow.
  - People and programs should take on roles, and not own permanent keys.
  - A pipeline proves who it is with OIDC, and gets short-lived access.
  - Start narrow, and widen with the help of the log, rather than the other way round.
references:
  - {kind: docs, title: Security best practices in IAM, url: "https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html", source: AWS, minutes: 13, why: "The provider's own list. Short, and still valid when you use another one."}
  - {kind: docs, title: Policy evaluation logic, url: "https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic.html", source: AWS, why: "The exact order in which rules are checked."}
  - {kind: docs, title: OpenID Connect, url: "https://docs.github.com/en/actions/concepts/security/openid-connect", source: GitHub Docs, minutes: 28, why: "How a pipeline gets into the cloud without a stored key."}
  - {kind: video, title: AWS IAM Core Concepts You NEED to Know, url: "https://www.youtube.com/watch?v=_ZCTvmaPgao", source: Be A Better Dev, minutes: 22, why: "Users, groups, roles and policies, with a console to look at."}
interview:
  - q: What's the difference between a user and a role?
    level: beginner
    a: A user has permanent credentials. A role has none. Whoever's allowed takes it on, and gets credentials that expire after an hour, for example. So nothing that's been lost stays valid for long. Programs on servers, pipelines and, with single sign-on, people too should work with roles.
  - q: A policy allows s3:GetObject, and access is still denied. Why might that be?
    level: advanced
    a: Another rule contains an explicit Deny, for example an organisation policy or the bucket's own. Or the ARN is wrong, since objects need bucket/*. For access from another account both sides have to allow it. If the object is encrypted with KMS, permission for the key is needed too. And I check which identity is really being used.
---
In a hotel you get a card at reception. It opens your room and the gym, not the kitchen, and it stops working at eleven on the day you leave. If you lose it, that's annoying, but not a disaster.

Compare that with a front door key cut in 1998, of which nobody knows how many copies exist. In many clouds, most of the keys are of the second kind.

## The sentence in every rule

Every permission answers four questions: **Who** may do **what** to **which thing**, and under which **condition**?

```json
{
  "Effect": "Allow",
  "Action": ["s3:GetObject"],
  "Resource": "arn:aws:s3:::shop-invoices/2026/*",
  "Condition": { "Bool": { "aws:SecureTransport": "true" } }
}
```

"May read files from the folder 2026 in shop-invoices, as long as the connection's encrypted." The *who* results from what the rule is attached to.

:::note
kind: warning
title: Small star, large effect
text: |
  `"Action": "*", "Resource": "*"` means: everything, everywhere. It gets written because it's late and something doesn't work. It's never cleaned up. If a program with this rule has a hole, the attacker owns the account.
:::

## Yes, no, and no answer

:::slides
title: How a decision is made
nodes:
  r: doc 0,1.5 Request
  d: guardrail 3.6,1.5 Explicit Deny?
  a: gateway 7.4,1.5 An Allow?
  n: lock 5.4,3.9 Denied
  y: server 11,1.5 Allowed
frames:
  - title: First, look for a no
    text: "Is there a Deny for this anywhere? Then that's the end of it. However many Allows there are doesn't matter."
    links: ["r ~> d", "d ~> n: yes"]
    hot: [d]
  - title: Then, look for a yes
    text: "No Deny. Is there at least one Allow that fits?"
    links: ["r -> d", "d ~> a: none", "a ~> y: yes"]
    hot: [a]
  - title: Otherwise no
    text: "Nobody's said yes. That's a no as well. You don't have to forbid what you've never allowed."
    links: ["r -> d", "d -> a", "a ~> n: none"]
    hot: [n]
:::

A Deny is suited to guard rails for the whole company: "Nobody switches off the access log", "nothing outside these two regions". Even an administrator can't get past it.

## Roles instead of keys

:::compare
tabs:
  - label: Permanent key
    text: |
      ```text
      AWS_ACCESS_KEY_ID=AKIA…
      AWS_SECRET_ACCESS_KEY=…
      ```

      Valid until somebody deletes it. Lies in `.env` files, in pipelines, on old laptops, in chat histories. The most frequent way into a cloud account.
  - label: Role on a server
    text: |
      The server or pod **is** somebody. It asks the platform who it is, and gets credentials that expire after a few hours and are renewed by themselves. The program notices nothing, since every SDK does that automatically.

      In Kubernetes this is called workload identity (on AWS, EKS Pod Identity or IRSA).
  - label: Role for people
    text: |
      Single sign-on with the company account and a second factor. Then choose a role: "read production". For eight hours. Whoever leaves the company loses it all at once.
:::

The point: **what doesn't exist can't be stolen.**

## A pipeline without a password

Your pipeline has to deploy. In the past you gave it a key as a secret. Today it proves itself with **OIDC**:

:::order
prompt: How does a GitHub workflow get access to the cloud?
items:
  - "GitHub issues the run with a signed ID: repository shop/api, branch main"
  - "The workflow shows it to the cloud"
  - "The cloud checks the signature"
  - "It compares the content with the role's condition: only this repository, only main"
  - "It gives out credentials for one hour"
why: Nowhere is there a stored key. If somebody copies the repository, their ID has the wrong name in it.
:::

The condition is the important part. If it only says "somebody from GitHub", then everybody on GitHub can take on your role. That's happened to well-known companies. Check it, down to the branch.

## The path to little

"Least privilege" sounds simple. In practice, nobody knows beforehand exactly what a program needs. This works:

:::sort
prompt: A good habit, or a dangerous one?
buckets: [Good, Dangerous]
items:
  - {text: "Start with a narrow permission, and widen it when the log says \"denied\"", into: Good, why: "Each extension has a reason that you can see."}
  - {text: "Give admin for a start, and tidy up later", into: Dangerous, why: "Later never comes, because nobody dares."}
  - {text: "One role for each service", into: Good, why: "If one is broken into, the others are safe. And the log says who it was."}
  - {text: "One technical account for all the programs", into: Dangerous, why: "It needs the sum of all the permissions, and nobody can be told apart."}
  - {text: "Look once a quarter at what hasn't been used for 90 days", into: Good, why: "Providers have tools for that, such as the IAM Access Analyzer."}
:::

For emergencies there's **break glass**: an account with full rights, whose credentials are locked away, and that sets off an alarm for everyone as soon as it's used. So nobody has to have such rights every day just because of the one bad night.

:::quiz
questions:
  - q: "One policy allows deleting, and another explicitly denies it. What applies?"
    options: ["The one created later", "The one that allows", "Allowed, if you're an administrator", "Denied"]
    answer: 4
    why: An explicit Deny always wins. That makes it a dependable guard rail.
  - q: "Why is a role better than a permanent key for a pod?"
    options: ["It's faster", "The credentials expire by themselves and aren't stored anywhere", "Roles have fewer permissions", "It costs less"]
    answer: 2
    why: A role can have just as many permissions. The difference is how long something that's been stolen can be used, and that there's no file to steal.
  - q: "Your OIDC role trusts \"token.actions.githubusercontent.com\", without a further condition. What's the problem?"
    options: ["Workflows from anybody's repositories can take on the role", "It expires after an hour", "Only main can deploy", "GitHub can read your data"]
    answer: 1
    why: Everybody's IDs come from the same issuer. Only the condition on the repository and branch makes it yours.
:::

:::video
youtube_id: _ZCTvmaPgao
title: AWS IAM Core Concepts You NEED to Know
channel: Be A Better Dev
minutes: 22
why: "If you've only ever clicked in the console until it worked, these 22 minutes are well spent."
:::

:::think
prompt: |
  At eleven at night, the provider emails you: "One of your access keys has been found in a public repository." What do you do in the first ten minutes, and what tomorrow?
answer: |
  **Now:** deactivate the key, don't look for the culprit. Then look in the access log at what it's done in the last few hours, in **all** regions, since attackers like to start computers where you never look. Search for new users, new keys and new roles, because that's how they make sure they can come back. Delete what you don't recognise, and tell the team and, where necessary, the provider.

  **Tomorrow:** why did a permanent key exist? Replace it with a role. Switch on a scanner that stops keys before the push. And talk about it openly, without looking for someone to blame, so that the next person reports it as quickly.
:::
