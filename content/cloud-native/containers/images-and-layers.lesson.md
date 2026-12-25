---
title: Images and their layers
level: beginner
minutes: 11
summary: An image is a stack of changes, one on top of another. Whoever understands the stack builds in seconds instead of minutes, and doesn't leave a password lying in it.
outcomes:
  - Explain what a layer is and why layers are shared
  - Say why deleting in a later layer saves nothing
  - Tell a tag from a digest
key_points:
  - Each building step creates a layer that never changes again.
  - Containers share the layers and get a thin writable one of their own on top.
  - What's been written in one layer stays in the image, even if a later one deletes it.
  - A tag is a movable label. Only the digest names a fixed content.
references:
  - {kind: article, title: "How containers work: overlayfs", url: "https://jvns.ca/blog/2019/11/18/how-containers-work--overlayfs/", source: Julia Evans, minutes: 5, why: "Builds a stack by hand in the terminal. Five minutes that explain layers for good."}
  - {kind: docs, title: Docker build cache, url: "https://docs.docker.com/build/cache/", source: Docker docs, minutes: 10, why: "When a layer is used again and when it isn't."}
  - {kind: code, title: dive, url: "https://github.com/wagoodman/dive", source: wagoodman, why: "Shows what's in each layer, and what you're wasting."}
interview:
  - q: You delete a 500 MB file in the Dockerfile, and the image doesn't get smaller. Why?
    level: intermediate
    a: Because the file is still in the earlier layer. The delete only creates a new layer with a marker saying "not visible". It has to be created and deleted in the same RUN, or used in a build stage that isn't carried over. The same goes for secrets, and there it's a security problem.
  - q: Why shouldn't you deploy the tag latest?
    level: beginner
    a: Because it can mean something different tomorrow. Two servers with "latest" may run different versions, and nobody can say what you'd have to go back to. I use a unique tag such as the commit, or better still the digest.
---
Imagine a drawing made on transparent sheets. The first shows the landscape, the second a house, the third a car. Laid on top of each other they make one picture. If you want a second picture with a bicycle instead of the car, you use the first two sheets again.

That's how an **image** is built.

## Sheet by sheet

:::slides
title: A stack grows
nodes:
  l1: blob 0,4 Base | Debian, 100 MB
  l2: blob 0,2 Python | 44 MB
  l3: blob 0,0 Your libraries | 40 MB
  a: doc 5,0 App A | 2 MB
  b: doc 5,2 App B | 3 MB
  w: note 10,0 Writable layer
frames:
  - title: Read-only layers
    text: "Each step in the build adds a layer. Finished layers never change again. They're recognised by a checksum of their contents."
    hot: [l1, l2, l3]
  - title: Shared
    text: "Two apps with the same base share it. It's on the disk only once, and it's transferred only once too."
    links: ["l3 -> a", "l3 -> b"]
  - title: The writable sheet
    text: "When a container starts, it gets an empty sheet on top. Everything that it writes ends up there. A hundred containers of the same image share everything else."
    links: ["a -> w"]
    hot: [w]
  - title: And away
    text: "If the container is removed, its sheet goes too. The image stays as it was. That's why nothing important belongs in there."
    links: ["l3 -> a"]
:::

If a container wants to change a file from a lower layer, it's first copied up. The original isn't touched. This is called **copy-on-write**.

## Deleted isn't gone

I built two images. Both create a 50 MB file and delete it again.

```dockerfile
# Version 1
RUN make-a-big-file > /big
RUN rm /big

# Version 2
RUN make-a-big-file > /big && rm /big
```

:::bars
title: "Size of the image"
unit: " MB"
caption: "Measured. In version 1 the file lies in a layer of its own, and the next one only covers it up. In version 2 it never ends up in a finished layer."
items:
  - {label: Base alone, value: 144}
  - {label: "Version 1, two steps", value: 194}
  - {label: "Version 2, one step", value: 144}
:::

With a big file that's a nuisance. With a password it's an accident:

:::note
kind: warning
title: Secrets in layers
text: |
  `COPY .env .` and a line later `RUN rm .env`: anyone who has the image can take the password out of the layer below. It takes one command. The same goes for `ARG` and `ENV`, which can be read in the image's history. During a build, use `RUN --mount=type=secret`, which leaves nothing behind.
:::

## Names: labels and fingerprints

`python:3.13-slim` consists of a name and a **tag**. A tag is a label that can be moved. This month it points to one image, and next month, after a security update, to another.

:::compare
tabs:
  - label: Tag
    text: |
      `python:3.13-slim`

      Easy to read. But it moves. `latest` isn't "the newest" either, by the way. It's just the name that's used if you don't give one.
  - label: Digest
    text: |
      `python@sha256:4f2a…`

      The checksum of the contents. Same digest, same bytes, for ever. Good for production, and for the base in your Dockerfile. You then need a tool, such as Renovate or Dependabot, to suggest new ones, or you'll never get updates.
  - label: In practice
    text: |
      Give each of your own images the commit as its tag: `shop-api:7c1e9d2`. Then everybody can see which code is running. And deploy **the same** image to the test environment and to production, instead of building it twice.
:::

## Smaller, but why?

A smaller image starts faster on a new server, since less has to be fetched. More important is something else: **what isn't in it can't have a hole.** An image without a shell and without a package manager gives an attacker much less to work with, and the scanner has less to complain about.

:::sort
prompt: Good or bad for the image?
buckets: [Good, Bad]
items:
  - {text: "Base image with -slim or a distroless one", into: Good, why: "Hundreds of megabytes less that nobody uses."}
  - {text: "Compiler and test tools in the finished image", into: Bad, why: "They're needed for building, and not for running."}
  - {text: "A .dockerignore with .git and node_modules", into: Good, why: "Otherwise your entire history travels along."}
  - {text: "One image for the test and another for production", into: Bad, why: "Then you're testing something different from what you deliver."}
  - {text: "Clearing the package cache in the same RUN", into: Good, why: "In a later one it would be no use."}
:::

One warning about Alpine, the smallest well-known base: it uses a different C library (musl). For Go programs that rarely matters. With Python or Node it sometimes leads to longer builds and odd behaviour. `-slim` is the more comfortable choice there.

:::quiz
questions:
  - q: "Layer 3 contains a private key, and layer 4 deletes it. Who can read it?"
    options: ["Nobody, it's been deleted", "Everyone who can download the image", "Only root in the container", "Only whoever built the image"]
    answer: 2
    why: Layer 3 is unchanged in the image. You have to treat the key as known, and replace it.
  - q: "Twenty containers are running from the same 500 MB image. Roughly how much disk do they need?"
    options: ["10 GB", "1 GB", "25 MB", "500 MB plus what they write themselves"]
    answer: 4
    why: They all share the read-only layers. Each one only has a thin writable layer of its own.
:::

:::read
title: "How containers work: overlayfs"
url: https://jvns.ca/blog/2019/11/18/how-containers-work--overlayfs/
source: Julia Evans
minutes: 5
why: "Try it along with the article if you've got a Linux machine to hand. It's a single mount command."
:::

:::think
prompt: |
  Production shows an error. On your laptop, "the same" image `shop-api:stable` doesn't. What could be different, and what do you check first?
answer: |
  The tag may have moved. Your laptop has an older `stable` stored and doesn't ask again by itself. Compare the **digests** of both (`docker inspect` and the running pod's `imageID`). If they're the same, the image is ruled out, and it must be something outside it: configuration, environment variables, processor type (arm64 on a Mac, amd64 on the server), or the data. That's the great advantage of fixed images: a whole class of causes can be excluded in one step.
:::
