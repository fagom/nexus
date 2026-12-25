---
title: Jobs, schedules and things with a memory
level: intermediate
minutes: 12
summary: Not everything runs for ever and forgets everything. Some things are supposed to finish, and others need their name and their disk back.
outcomes:
  - Choose between Deployment, Job, CronJob, StatefulSet and DaemonSet
  - Write a job that may safely run twice
  - Explain what a StatefulSet promises, and what it leaves to you
key_points:
  - A Job runs until it's finished. A Deployment runs until you stop it.
  - A CronJob may start twice or not at all. Your job has to cope with that.
  - A StatefulSet gives each pod a fixed name and its own disk.
  - It doesn't make a database out of it. Copying, failing over and backing up are up to an operator or a managed service.
references:
  - {kind: docs, title: Jobs, url: "https://kubernetes.io/docs/concepts/workloads/controllers/job/", source: Kubernetes docs, minutes: 60, why: "Repeats, running in parallel and cleaning up."}
  - {kind: docs, title: StatefulSets, url: "https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/", source: Kubernetes docs, minutes: 31, why: "The promises word for word, and the limitations."}
  - {kind: video, title: Kubernetes StatefulSet simply explained | Deployment vs StatefulSet, url: "https://www.youtube.com/watch?v=pPQKAR1pA9U", source: TechWorld with Nana, minutes: 16, why: "Uses a database with a leader and followers to show why order matters."}
interview:
  - q: Would you run a database in Kubernetes?
    level: advanced
    a: It works, if a mature operator such as CloudNativePG takes on replication, failover and backups, and the team knows it well. A StatefulSet alone isn't enough, since it knows nothing about leaders and followers. If there's a managed database from the cloud provider and no special reason against it, I take that.
  - q: Your nightly CronJob ran twice. What went wrong?
    level: intermediate
    a: Perhaps nothing. Kubernetes only promises about once. A second run can also come from a restart after an error, or because the first was still running. I set concurrencyPolicy to Forbid and, more importantly, make the job idempotent, for example by recording which day's already been done with a unique key.
---
So far all our pods have been like taxi drivers: they're interchangeable and always on duty. But there are other professions. The removal firm comes, does its job and leaves. And the family doctor has your file, and nobody else has it.

Kubernetes has a kind of its own for each.

## Who for what?

:::cards
title: The five most important kinds
items:
  - {front: "Deployment", back: "Runs constantly, all copies are the same. Web services, APIs, workers."}
  - {front: "Job", back: "Runs until it's finished. An import, a migration, a one-off calculation."}
  - {front: "CronJob", back: "Creates a Job according to a timetable. The nightly report."}
  - {front: "StatefulSet", back: "Copies with a fixed name and their own disk. Databases, message brokers."}
  - {front: "DaemonSet", back: "Exactly one on each node. Log collectors, measuring programs, network plugins."}
:::

:::sort
prompt: Which kind fits?
buckets: [Deployment, Job or CronJob, StatefulSet, DaemonSet]
items:
  - {text: "Resize 100,000 old pictures once", into: Job or CronJob, why: "There's an end to it. A Job can also work with several pods at once."}
  - {text: "Collect the logs of every node", into: DaemonSet, why: "If a node's added, it gets its own by itself."}
  - {text: "A Kafka cluster with three brokers", into: StatefulSet, why: "Broker 1 has different data from broker 2, and has to stay broker 1."}
  - {text: "Send invoices on the first of the month", into: Job or CronJob, why: "By the calendar, then finished."}
  - {text: "Workers that fetch from a queue", into: Deployment, why: "Always on duty, and interchangeable."}
:::

## Something that's supposed to finish

```yaml
apiVersion: batch/v1
kind: CronJob
metadata: { name: daily-report }
spec:
  schedule: "15 3 * * *"
  timeZone: "Asia/Kolkata"
  concurrencyPolicy: Forbid           # no second one while the first is running
  startingDeadlineSeconds: 1800       # up to half an hour late is all right
  jobTemplate:
    spec:
      backoffLimit: 3                 # repeat three times after errors
      activeDeadlineSeconds: 3600     # stop after an hour
      ttlSecondsAfterFinished: 86400  # tidy up after a day
      template:
        spec:
          restartPolicy: Never
          containers:
            - name: report
              image: registry.example.com/reports:7c1e9d2
```

Nearly every line here comes from someone's bad night. Without a time zone, the clock is that of the control plane, mostly UTC. Without `Forbid`, a slow job piles up on top of itself. Without a deadline, a stuck one blocks the timetable for ever.

:::note
kind: warning
title: About once
text: |
  Kubernetes itself says that a CronJob runs "about once": in rare cases twice or not at all. A job that charges money has to know by itself what's already been done.
:::

:::slides
title: A job that may run twice
nodes:
  c: clock 0,1.6 3:15
  j: worker 4.2,1.6 Report job
  d: db 9,0 Table of runs
  m: note 9,3.2 Emails
frames:
  - title: First it registers
    text: "\"INSERT run for 2 March\". The day is a unique key, so it only works once."
    links: ["c ~> j", "j ~> d: 2 March"]
  - title: Then it works
    text: "It creates the report, sends the emails and records \"done\"."
    links: ["j ~> m", "j -> d: done"]
  - title: The second one comes
    text: "Its INSERT fails because of the unique key. It sees \"done\", and leaves happily with exit code 0."
    links: ["j ..> d: already there"]
    hot: [d]
:::

And if the first one breaks off halfway? Then it says "started" but not "done". The second one has to decide: begin again, or go on from the last step. That's why it's worth cutting jobs into small steps, each of which can be repeated.

## Something with a memory

A Deployment's pods are called `api-7d9f-x2kq`, and nobody knows them. A **StatefulSet's** pods are called `db-0`, `db-1`, `db-2`. It promises three things:

1. **A fixed name.** If `db-1` fails, the next one is called `db-1` again, with its own address in the DNS.
2. **Its own disk.** It gets the same volume again, wherever it starts.
3. **An order.** Starting from 0 upwards, and updating from the top downwards, one after the other.

:::compare
tabs:
  - label: What it does
    text: |
      `db-1`'s node fails. A new `db-1` starts elsewhere and gets its disk attached. All the data is there.

      Even that has limits: disks often belong to one zone. If the whole zone's gone, the pod waits.
  - label: What it doesn't do
    text: |
      It doesn't know what a **leader** is. If `db-0` was the one that writes, nobody makes `db-1` the new leader. It copies no data from one to the other, makes no backups and upgrades no version.
  - label: Who does that?
    text: |
      An **operator**: a controller that knows this one database. It contains the knowledge of an experienced administrator as a program. For Postgres, for example, CloudNativePG. Or the cloud provider does it, as a managed service.
:::

## Disks in brief

A pod asks with a **PersistentVolumeClaim**: "I'd like 50 GB of the fast kind." Kubernetes has the cloud provider create it, and attaches it. Two things to know:

- `ReadWriteOnce` means that only **one node** can use it at a time. A Deployment with such a disk and a rolling update gets stuck, because the new pod is waiting for the disk that the old one still has.
- Whether the disk is deleted together with the claim depends on the `reclaimPolicy`. For many cloud storage classes it's `Delete`. Look **before** it matters.

:::order
prompt: "Where does the shop's database belong? Ask yourself these questions, one after the other."
items:
  - "Is there a managed service that fits? Then take that"
  - "If not: does the team know a mature operator well?"
  - "Has restoring been practised, not just backing up?"
  - "Are there several zones, and what happens when one fails?"
  - "Only then: into the cluster with it"
why: The first question saves most teams the other four.
:::

:::quiz
questions:
  - q: "What does a StatefulSet NOT do?"
    options: ["Give each pod a fixed name", "Give each pod its own disk back", "Choose a new leader when the database's leader fails", "Start pods in order"]
    answer: 3
    why: It doesn't know what's running inside. That takes an operator or the database's own mechanism.
  - q: "Why must a CronJob's task be able to cope with running twice?"
    options: ["Because Kubernetes doesn't promise exactly once", "Because cron syntax is imprecise", "Because pods always start in pairs", "So that the report is more accurate"]
    answer: 1
    why: Restarts after errors and rare double starts are part of it. A unique key for the run solves it.
:::

:::video
youtube_id: pPQKAR1pA9U
title: Kubernetes StatefulSet simply explained | Deployment vs StatefulSet
channel: TechWorld with Nana
minutes: 16
why: "The example with leader and followers makes it clear why \"all the same\" isn't enough for databases."
:::

:::think
prompt: |
  Before each deployment, the database schema has to be changed. Where do you run the migration: in the app's start, as an init container, or as a Job of its own?
answer: |
  **In the app's start** or in an **init container**, it runs once in each pod, so three times at the same moment with three copies. Many tools protect themselves with a lock, but a slow migration then holds up every start, and the startup probe kills it halfway. A **Job of its own before** the rollout runs once, has its own log and its own time limit, and if it fails, the old version simply goes on running. With Helm or Argo CD there are hooks for this. On condition that the old version gets along with the new schema, and you know that rule already.
:::
