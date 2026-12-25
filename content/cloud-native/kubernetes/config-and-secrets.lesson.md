---
title: Configuration and secrets
level: beginner
minutes: 11
summary: One image for every environment, and what differs comes from outside. Kubernetes calls the confidential part a Secret, which is more of a promise than a safe.
outcomes:
  - Separate configuration from the image
  - Pass values in as variables or files, and know which one updates itself
  - Say what a Secret protects against and what it doesn't
key_points:
  - The same image runs everywhere. Only the configuration differs.
  - A Secret is base64, and that's a spelling, not encryption.
  - Environment variables are fixed at the start. Mounted files are updated.
  - Keep real secrets in a secret manager, and have them brought into the cluster.
references:
  - {kind: docs, title: Secrets, url: "https://kubernetes.io/docs/concepts/configuration/secret/", source: Kubernetes docs, minutes: 34, why: "The warning in the first box is the most important paragraph."}
  - {kind: docs, title: ConfigMaps, url: "https://kubernetes.io/docs/concepts/configuration/configmap/", source: Kubernetes docs, minutes: 23, why: "The ways of passing values in, each with an example."}
  - {kind: video, title: Kubernetes Secrets Management with ESO, url: "https://www.youtube.com/watch?v=EonWeoFPpvM", source: KodeKloud, minutes: 25, why: "Shows how a password gets from a secret manager into the cluster."}
interview:
  - q: Are Kubernetes Secrets secure?
    level: intermediate
    a: Not by themselves. They're only base64 encoded, and whoever may read Secrets in a namespace or create pods there gets at them. In etcd they're unencrypted unless encryption at rest is configured. I restrict access with RBAC, turn on encryption with a KMS, keep the source in a secret manager, and prefer short-lived credentials over permanent ones.
  - q: You've changed a ConfigMap, but the app is using the old value. Why?
    level: intermediate
    a: Environment variables are only read when the container starts. Mounted files are updated after a while, but the program has to read them again. I usually put a checksum of the configuration into the pod's annotations, or use generated names, so that every change causes a normal rollout, which I can also take back.
---
A play is on tour. The same piece, the same actors, in every town. Only the entrance, the lights and the door code are different. Nobody rewrites the play for that.

Your image is the play. What differs in each town comes from outside.

## One image, many towns

The test environment uses a different database from production. If the address is in the code, you need two images, and then you'd be delivering one that nobody has tested. So:

:::sort
prompt: Where does it belong?
buckets: [In the image, ConfigMap, Secret]
items:
  - {text: "The program and its libraries", into: In the image, why: "The same everywhere."}
  - {text: "The log level", into: ConfigMap, why: "Differs, but may be known to anyone."}
  - {text: "The payment provider's API key", into: Secret, why: "Whoever has it can spend money."}
  - {text: "The address of the database, without the password", into: ConfigMap, why: "An address isn't a secret. The password is."}
  - {text: "The colour of the start button", into: In the image, why: "Doesn't depend on the environment. It belongs in the code, and is tested there."}
:::

## Two ways in

```yaml
apiVersion: v1
kind: ConfigMap
metadata: { name: shop-config }
data:
  LOG_LEVEL: info
  DB_HOST: db.internal
---
# in the Deployment, under the container
envFrom:
  - configMapRef: { name: shop-config }
env:
  - name: DB_PASSWORD
    valueFrom:
      secretKeyRef: { name: shop-db, key: password }
```

:::compare
tabs:
  - label: Environment variables
    text: |
      Simple, and every language can do it. But they're **fixed when starting**. If you change the ConfigMap, the program doesn't notice until it's restarted. They also like to turn up where they shouldn't, in error reports and in child processes.
  - label: Files
    text: |
      The values appear as files in a folder. They're updated by themselves within about a minute, but not if they're mounted with `subPath`. The program has to read them again. Better for certificates that change regularly, and for longer settings.
:::

:::slides
title: A change that nobody notices
nodes:
  m: doc 0,1.6 ConfigMap | info to debug
  d: service 4.4,0 Deployment | unchanged
  p: server 9,1.6 Pod | still info
frames:
  - title: You change the value
    text: "kubectl apply says \"configured\". Everything looks good."
    links: ["m -> p"]
    hot: [m]
  - title: Nothing happens
    text: "From the Deployment's point of view nothing has changed. The name of the ConfigMap is the same. So no new pods."
    links: ["m -> d", "d -> p"]
    hot: [p]
  - title: Days later
    text: "A pod is moved to another node and reads the new value. Now some pods say info and others debug, and nobody remembers why."
    links: ["m ~> p: suddenly"]
  - title: Better
    text: "Give the ConfigMap a new name with every change (Kustomize does it by itself), or put a checksum into the pod template. Then each change is a proper rollout, and it can be undone."
    links: ["m ~> d: new name", "d ~> p: rollout"]
    hot: [d]
:::

## A Secret isn't a safe

```bash
$ echo c2hvcC1wYXNzd29ydA== | base64 -d
shop-password
```

That's all the "encryption" there is in a Secret. **Base64 is a way of writing things.** What the separate type does do: it can be protected separately with permissions, and tools don't show it by accident.

:::note
kind: warning
title: Never in Git
text: |
  A Secret as a YAML file in Git is a password in plain text, even if it looks like gibberish. If it's happened, deleting it isn't enough, since it stays in the history. **Replace the password.** That's always the first step.
:::

Three ways to do it properly:

:::cards
title: How secrets get into the cluster
items:
  - {front: "External Secrets", back: "The secret is in a manager, such as AWS Secrets Manager or Vault. An operator fetches it and makes a Secret of it. In Git there's only the reference: \"fetch shop/db\"."}
  - {front: "Encrypted in Git", back: "SOPS or Sealed Secrets. The file is truly encrypted, and only the cluster has the key. Simple for small teams."}
  - {front: "No secret at all", back: "The best one. The pod proves who it is and gets access for an hour (workload identity). What doesn't exist can't be stolen. More on that in the lesson on IAM."}
:::

## Who can read it?

More people than you'd think. Anyone with permission to **create pods** in a namespace can start one that mounts all the Secrets there, and have them printed out. So the namespace is the real boundary. If two teams aren't supposed to see each other's passwords, they need two namespaces.

:::order
prompt: "An API key has got into a public repository. What first?"
items:
  - "Declare the key invalid at the provider, and create a new one"
  - "Bring the new one into the secret manager, and roll it out"
  - "Look in the provider's log for whether anyone used it"
  - "Clean up the Git history, if it's worth it"
  - "Set up a scanner that catches it before the commit next time"
why: Bots find published keys within minutes. Cleaning up the history first costs exactly the time they need.
:::

:::quiz
questions:
  - q: "You change a value in a ConfigMap that's passed in with envFrom. When does the running program see it?"
    options: ["Immediately", "After about a minute", "Only when the container starts again", "Never"]
    answer: 3
    why: Environment variables are given to a process at the start. Only mounted files are updated.
  - q: "What does base64 in a Secret protect against?"
    options: ["Against everyone without the key", "Against nobody. It only makes sure that any bytes fit into YAML", "Against administrators", "Against people reading along on the network"]
    answer: 2
    why: Everyone can turn it back with a single command. Protection comes from permissions and from encryption in etcd.
  - q: "What's the best way to give a pod access to a storage bucket?"
    options: ["An access key in the image", "A key in a ConfigMap", "A key in a Secret, renewed every year", "An identity for the pod, which gets it short-lived access"]
    answer: 4
    why: There's nothing left to lose. The access expires by itself, and is only valid for this pod.
:::

:::think
prompt: |
  A new developer wants to run the shop on their laptop, and asks for "the .env file from production". What do you answer, and what does the question tell you?
answer: |
  "No, but in ten minutes it'll run anyway." Development needs its own values: a local database with invented data, and test keys from the payment provider. If that isn't possible today, the question shows you a gap: there's no example file (`.env.example` with harmless values) and no instructions. Fix that together with them, since they're seeing it with fresh eyes. And check **who** already has production's .env on their laptop. Usually it's more than you'd hope.
:::
