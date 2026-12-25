---
title: GitOps
level: advanced
minutes: 11
summary: What's in Git is what's running. A program in the cluster makes sure of it, all the time, and your pipeline no longer needs a key to production.
outcomes:
  - Explain the difference between pushing and pulling when deploying
  - Set up a repository for several environments
  - Handle emergencies and secrets in a GitOps setup
key_points:
  - The desired state is in Git, and an agent in the cluster keeps comparing and correcting.
  - Going back means git revert.
  - The pipeline builds and commits. It has no access to the cluster.
  - What's changed by hand gets corrected. That's a feature, and in an emergency you have to know how to pause it.
references:
  - {kind: article, title: OpenGitOps, url: "https://opengitops.dev/", source: OpenGitOps (CNCF), minutes: 7, why: "The four principles, short and independent of any product."}
  - {kind: docs, title: Argo CD, url: "https://argo-cd.readthedocs.io/en/stable/", source: Argo project, minutes: 5, why: "The most widely used tool, with an overview of its architecture."}
  - {kind: video, title: "What is GitOps, How GitOps works and Why it's so useful", url: "https://www.youtube.com/watch?v=f5EpcWp0THw", source: TechWorld with Nana, minutes: 12, why: "Push and pull drawn side by side."}
interview:
  - q: What does GitOps have over a pipeline that runs kubectl apply?
    level: advanced
    a: Three things. The pipeline no longer needs credentials for production, since the agent in the cluster fetches. Drift is noticed and corrected, not only at the next deployment. And Git shows completely who changed what and when, with revert as the way back. In return there's another component to look after, and the way from commit to live is less direct.
  - q: How do you roll back in GitOps?
    level: intermediate
    a: With a git revert in the configuration repository, which the agent then applies. If I only roll back in the cluster, it brings the faulty version back at once. If it has to be faster, I pause the synchronisation, roll back in the cluster, and enter it into Git straight afterwards.
---
In an orchestra, everyone plays from the same score. If somebody plays something else, you hear it at once. And if you want to know what was played last Tuesday, you look at the score, and don't ask the second violin.

In GitOps, Git is the score.

## Push or pull?

:::slides
title: Who touches the cluster?
nodes:
  d: user 0,1.7 You
  g: doc 3.4,1.7 Git
  c: worker 6.8,0 Pipeline
  r: blob 10.2,0 Registry
  a: agent 10.2,3.4 Agent
  k: server 13.6,3.4 Cluster
frames:
  - title: Pushing
    text: "The pipeline builds and then runs kubectl apply itself. For that it needs a key to production. Whoever takes over the pipeline has the cluster."
    links: ["d -> g", "g -> c", "c ~> k: kubectl"]
    hot: [c]
  - title: The pipeline only builds
    text: "It puts the image in the registry, and writes the new version into Git. That's the end of its job."
    links: ["d -> g", "g ~> c", "c ~> r: image", "c ~> g: version"]
  - title: The agent fetches
    text: "In the cluster there's a program such as Argo CD or Flux. It looks at Git, compares, and corrects. Nobody from outside needs a key."
    links: ["g ~> a: should be", "a ~> k: applies"]
    hot: [a]
  - title: Again and again
    text: "Somebody changes something by hand. The agent sees the difference, and reports it or puts it right."
    links: ["k ~> a: is", "a ~> k: corrected"]
    hot: [a]
:::

It's the control loop from the beginning of the course, only one level higher up. A Deployment looks after pods. The agent looks after Deployments.

## The four principles

:::cards
title: What makes it GitOps
items:
  - {front: "Declarative", back: "You describe the goal, and not the steps."}
  - {front: "Versioned and unchangeable", back: "Every state is a commit. You can go back to any of them."}
  - {front: "Pulled automatically", back: "The agent fetches it itself."}
  - {front: "Continuously reconciled", back: "Not only when deploying, but always."}
:::

If your pipeline runs `kubectl apply` from Git, you've got the first two. That's already a lot, and for some teams it's enough.

## How do you lay out the repository?

Usually code and configuration live **separately**. Otherwise each change to the number of copies starts all the tests, and each automatic entry of a version starts the pipeline again.

```text
shop-deploy/
├── base/                     # the shared part
│   ├── deployment.yaml
│   └── service.yaml
└── overlays/
    ├── test/                 # newest version, 1 copy
    ├── staging/
    └── production/           # 10 copies, larger limits
```

Bringing a version from staging to production is then a pull request that changes **one line**:

```diff
- newTag: 4be1f02
+ newTag: 7c1e9d2
```

:::note
kind: tip
title: Folders, not branches
text: |
  One branch per environment sounds natural, and leads to merges that take along more than you wanted. With folders in one branch, you see all the environments side by side, and compare them with a simple `diff`.
:::

## Automatic, or with a hand on it?

:::compare
tabs:
  - label: Test
    text: |
      Everything automatic: apply, correct, delete what's no longer in Git (`prune`). Here it may go wrong.
  - label: Production
    text: |
      Many teams also do it automatically, with the pull request as the approval. Others only have the difference shown, and press a button. What's important is that **deletion** is protected: a folder that's been removed by mistake shouldn't take a database with it.
  - label: Rolling out gradually
    text: |
      Argo Rollouts and Flagger add canaries: 5 percent, look at the metrics, go on, or go back by themselves.
:::

## Where it gets awkward

:::sort
prompt: In Git, or not?
buckets: [In Git, Not in Git]
items:
  - {text: "The version of the image", into: In Git, why: "The heart of the matter."}
  - {text: "The database password in plain text", into: Not in Git, why: "Only a reference to the secret manager, or really encrypted with SOPS."}
  - {text: "The number of copies, if an HPA is in charge", into: Not in Git, why: "Otherwise the two fight each other. Leave the field out."}
  - {text: "Alarm rules and dashboards", into: In Git, why: "Are reviewed and rolled back just the same."}
  - {text: "The state of a job that's just running", into: Not in Git, why: "That's operation, and not a goal."}
:::

**Migrations** are the second sticking point. The order "database first, then program" has to be stated explicitly. In Argo CD there are sync waves and hooks for that.

And the third is **waiting**. After the merge you look at the screen, and nothing happens for up to three minutes, since the agent only looks every so often. A webhook from Git tells it at once.

## The emergency

:::order
prompt: "It's burning, and the new version is to blame. The agent is running."
items:
  - "git revert of the last change in the deploy repository"
  - "Merge through the quick lane for emergencies"
  - "Trigger the synchronisation by hand"
  - "Watch the errors go down"
  - "Write up what happened"
why: "If Git itself is down, or the lane is too slow: pause the synchronisation, `kubectl rollout undo`, and enter it into Git as soon as possible. Forget the pausing, and the agent brings the fire back."
:::

:::quiz
questions:
  - q: "Someone raises the replicas from 3 to 6 by hand. Automatic correction is on. What happens?"
    options: ["It stays at 6", "Git is updated to 6", "The agent sets it back to 3", "The agent stops with an error"]
    answer: 3
    why: Git is the truth. Whoever wants 6 has to write it there.
  - q: "What's the main security advantage of pulling?"
    options: ["The pipeline doesn't need any access to the cluster", "Images are encrypted", "Git is always private", "The agent has no permissions"]
    answer: 1
    why: Pipelines run a lot of other people's code. If there's no key to production in there, there's none to steal. The agent itself has a great many permissions, and has to be protected accordingly.
:::

:::video
youtube_id: f5EpcWp0THw
title: "What is GitOps, How GitOps works and Why it's so useful"
channel: TechWorld with Nana
minutes: 12
why: "If you'd like the pictures again in motion."
:::

:::think
prompt: |
  A team has two services, one cluster and deploys twice a week with a pipeline that runs `kubectl apply`. Should they introduce GitOps?
answer: |
  It doesn't have to be now. Everything's already in Git, and that's the largest part of the benefit. An agent would be one more thing that has to be updated and understood. I'd do two small things instead: replace the pipeline's permanent key with short-lived access via OIDC, and run `kubectl diff` every night, to see changes made by hand. When there are ten services, several clusters or several teams, it pays off. Then the agent also has another advantage: a new cluster fills itself from Git.
:::
