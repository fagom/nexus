---
title: Other people's code
level: advanced
minutes: 13
summary: Most of what you deliver was written by strangers. You can't read all of it, but you can fix what you take, check where it comes from, and keep the damage small.
outcomes:
  - Name the places at which something can be slipped in on the way to production
  - Protect a pipeline against stolen or changed components
  - Explain SBOM, signatures and provenance without buzzwords
key_points:
  - An attacker needn't break into you. One of your dependencies is enough.
  - Pin Actions to a commit SHA, and packages through the lock file.
  - Give each step only the permissions and secrets it needs.
  - Wait a few days before taking new versions, except for security fixes.
references:
  - {kind: article, title: Supply chain compromise of tj-actions/changed-files, url: "https://www.cisa.gov/news-events/alerts/2025/03/18/supply-chain-compromise-third-party-tj-actionschanged-files-cve-2025-30066-and-reviewdogaction", source: CISA, why: "The official warning about the case in this lesson."}
  - {kind: article, title: Shai-Hulud worm compromises npm ecosystem, url: "https://unit42.paloaltonetworks.com/npm-supply-chain-attack/", source: Palo Alto Networks Unit 42, minutes: 27, why: "How a self-spreading worm went through npm packages in 2025."}
  - {kind: docs, title: Secure use reference for GitHub Actions, url: "https://docs.github.com/en/actions/reference/security/secure-use", source: GitHub Docs, why: "Every measure for workflows, with reasons."}
  - {kind: docs, title: SLSA, url: "https://slsa.dev/", source: OpenSSF, minutes: 3, why: "Levels of trust for the way from source to artefact."}
  - {kind: video, title: "SLSA, SigStore, SBOM & Software Supply Chain Security. What does it all mean?", url: "https://www.youtube.com/watch?v=hF95PiItWtM", source: NDC Conferences, minutes: 43, why: "Sorts out the abbreviations, one after another."}
interview:
  - q: Why pin a GitHub Action to a commit SHA and not to a tag?
    level: advanced
    a: A tag can be moved. In March 2025, attackers moved the tags of a popular Action to their own code, and thousands of workflows ran it with their secrets, without any change in their own repository. A full commit SHA always names the same content. Dependabot or Renovate then suggest updates, so that pinning doesn't mean growing old.
  - q: What's an SBOM good for?
    level: intermediate
    a: It's the list of ingredients of a build. When the next hole like Log4Shell becomes known, it answers in minutes which of our 200 services contain the affected version. It prevents nothing by itself. It's only useful if it's created automatically with each build, stored with the image, and can be searched.
---
You check every visitor at the front door. Meanwhile, at the back, the baker comes in as he does every morning. Nobody looks into his basket. It's the baker, after all.

In March 2025 the baker was called `tj-actions/changed-files`.

## What happened

It was a small GitHub Action that lists which files a pull request has changed. Over 23,000 repositories used it. Attackers got hold of a token of the project, and moved its **version tags** to a commit of their own.

:::slides
title: Nobody had changed a thing
nodes:
  w: doc 0,1.6 Your workflow | uses @v35
  t: note 4.2,1.6 Tag v35
  g: blob 8.6,0 Good commit
  b: blob 8.6,3.2 Bad commit
  l: doc 12.6,3.2 Public log
frames:
  - title: On Thursday
    text: "Your workflow asks for @v35. The tag points to a commit that thousands have used."
    links: ["w -> t", "t -> g"]
    hot: [g]
  - title: On Friday
    text: "The attackers move the tag. Your file is unchanged, and there's no pull request and no diff. The next run fetches different code."
    links: ["w -> t", "t ~> b: moved"]
    hot: [t]
  - title: The loot
    text: "The code read secrets out of the runner's memory and wrote them into the log. In public repositories, anyone could read it."
    links: ["w -> t", "t -> b", "b ~> l: secrets"]
    hot: [l]
  - title: With a SHA
    text: "Whoever had written the full commit SHA instead of @v35 was safe. It always names the same content, whatever happens to the tags."
    links: ["w ~> g: commit SHA"]
    hot: [g]
:::

A few months later, a worm went round npm: it stole developers' access tokens, and used them to publish infected versions of **their** packages, which infected the next ones.

## The way, and its weak points

:::cards
title: Where can something be slipped in?
items:
  - {front: "Source code", back: "A developer's stolen account. Protection: a second factor, review for main, signed commits if you like."}
  - {front: "Dependencies", back: "A package that's been taken over, or one with nearly the same name (`reqeusts`). Protection: a lock file, few dependencies, a waiting period."}
  - {front: "The pipeline", back: "Third-party Actions, runners that are kept between runs, too many permissions. Protection: pinning, narrow permissions, fresh runners."}
  - {front: "The artefact", back: "Someone swaps the image in the registry. Protection: deploy by digest, check signatures."}
:::

## What you can do this week

:::order
prompt: In order of benefit for the effort.
items:
  - "Install from the lock file in the pipeline: npm ci, not npm install"
  - "Set the workflow's permissions to contents: read, and add only what's needed for each job"
  - "Pin Actions to full SHAs, and have Dependabot or Renovate update them"
  - "Take new package versions only after a few days"
  - "Replace permanent keys in the pipeline with OIDC"
  - "Scan images, and rebuild them regularly"
why: The first two take minutes. The waiting period works surprisingly well, since most infected versions are discovered and taken down within hours or days.
:::

```yaml
permissions:
  contents: read
steps:
  - uses: actions/checkout@d23441a48e516b6c34aea4fa41551a30e30af803 # v6.1.0
```

The comment behind it tells people and tools which version it is. GitHub lets organisations **enforce** pinning.

:::note
kind: warning
title: pull_request_target
text: |
  This trigger runs with **your** secrets, even for pull requests from strangers. If such a workflow checks out and runs the stranger's code, they have the secrets. Use plain `pull_request`, which has none, unless you know exactly what you're doing.
:::

## List of ingredients, signature, certificate of origin

:::compare
tabs:
  - label: SBOM
    text: |
      **What's in it?** A machine-readable list of all the components of a build, with versions. Tools such as Syft or Trivy create it in seconds.

      Useful on the day somebody asks: "Are we affected?"
  - label: Signature
    text: |
      **Is it genuine?** With Sigstore's `cosign`, the pipeline signs the image with its identity, without a key you'd have to look after. The cluster can refuse everything that isn't signed (for example with Kyverno).
  - label: Provenance
    text: |
      **How did it come about?** A signed note: "Built from this commit, by this workflow, on this runner." SLSA describes levels for how far you can trust it. npm and PyPI show it for packages that are published that way.
:::

None of these says that the code is **good**. A signed trojan is still a trojan. They only make sure that what you've checked is what's running.

## Scanners and the flood

An image scan reports 214 vulnerabilities. Panic isn't useful, and neither is ignoring them:

:::sort
prompt: What first?
buckets: [Now, At leisure]
items:
  - {text: "Critical, reachable from the internet, and already being exploited", into: Now, why: "CISA keeps a list of exploited vulnerabilities. That's a better signal than the score."}
  - {text: "High, in a command-line tool in the image that nobody calls", into: At leisure, why: "Best of all, remove the tool. A leaner base image solves many of these at a stroke."}
  - {text: "Critical in the library that parses uploaded files", into: Now, why: "Strangers' data goes straight in."}
  - {text: "Medium, in a package for tests only", into: At leisure, why: "It isn't in the delivered image. If it is, that's the actual finding."}
:::

Rebuild your images **regularly**, even if the code hasn't changed. Otherwise you'll never get the base image's fixes.

:::quiz
questions:
  - q: "Why did pinning to a SHA protect against the tj-actions attack?"
    options: ["SHAs are encrypted", "GitHub checks SHAs for viruses", "The SHA names one fixed content, and the tag was moved to another", "Workflows with a SHA have no secrets"]
    answer: 3
    why: The SHA is a checksum of the content. It can't be redirected.
  - q: "What does a valid signature on an image tell you?"
    options: ["Who's created it, and that it's been unchanged since", "That it has no vulnerabilities", "That the code is good", "That it's small"]
    answer: 1
    why: Origin and integrity. The rest is up to reviews, tests and scanners.
  - q: "What speaks for waiting three days before taking new versions?"
    options: ["New versions are always slower", "The licence demands it", "The lock file needs time", "Infected versions are usually discovered soon, and then it hit others"]
    answer: 4
    why: The exception is fixes for holes that concern you. Those you want at once.
:::

:::video
youtube_id: hF95PiItWtM
title: "SLSA, SigStore, SBOM & Software Supply Chain Security. What does it all mean? - Abdel Sghiouar"
channel: NDC Conferences
minutes: 43
why: "For anyone who's had enough of the abbreviations, and wants to know what's behind them."
:::

:::think
prompt: |
  You read that a package in your project was infected between 10:00 and 14:00 yesterday. How do you find out whether you're affected, and what do you do if so?
answer: |
  **Affected?** Look in the lock file and in the SBOMs: is the bad version in there? Then in the pipeline's log: was there an install between 10 and 14? And don't forget developers' laptops.

  **If so:** treat every secret that these machines could see as known, and replace it: registry, cloud, Git, npm. That's more important than removing the package. Then remove the version, rebuild, and look for traces: new workflows, new tokens, unknown packages under your name. Rebuild laptops rather than clean them. How long that takes shows you how good your list of secrets is, and that's worth practising once without an emergency.
:::
