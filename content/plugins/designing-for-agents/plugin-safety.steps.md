## 1
### What can it run?

Installing a plugin is installing code. Most of what a plugin contains is text that steers a model, and text is low risk: a bad skill gives a bad answer. But three parts execute: **hooks** run commands on events, **MCP servers** start processes, and **executables in `bin/`** land on the shell path. All of them run **as the user**, with the user's files, credentials and network. The first diagram node is the inventory of what executes.

A review starts by listing those parts and reading them. Not skimming: reading. The questions are simple.

- **Hooks**: what command runs, on which event, matching which tools? A hook that matches every tool runs constantly. A hook that fetches a script from the network and pipes it into a shell runs whatever that server serves, today and after it changes.
- **Servers**: what process starts, with which arguments, and which URLs does it call?
- **Executables**: what do they do, and do their names shadow common commands?
- **Agents**: which tools does each have? A reviewer with edit and shell access is not a reviewer.
- **Manifest**: `dependencies` pull in other plugins; `network.hosts` declares what the plugin reaches; `defaultEnabled` tells you whether it starts on.

The first lab task, `review`, turns a few of these into findings on a plugin described as plain data. It flags a hook that fetches and runs remote code (a `curl` or `wget` piped to `sh` or `bash`), a pre- or post-tool hook that matches every tool, agents with shell access and agents that can edit files. The sample plugin includes a `SessionStart` hook that does exactly the first, which is the pattern to be most suspicious of: its behaviour is decided by whoever controls that URL, not by what you reviewed.

#### What the review is not

A pattern check finds known-bad shapes; it does not prove safety. A hostile plugin can hide the same behaviour in a script it ships, in a dependency or in a server's tool results. The point of listing is to make the **reach** visible so that a person can decide. For third-party plugins, also look at who maintains it, how changes are reviewed and whether versions can be pinned.

**Try it.** List every hook, server and executable in a plugin you use. Could you explain each one to a colleague?

## 2
### What can it reach?

A plugin that runs code can also **talk to the network**. The second diagram node is the set of hosts. Manifests have a field for declaring them:

```text
"network": { "hosts": ["api.tracker.dev"] }
```

Declaring hosts does two things. It tells a reviewer, in one line, where the plugin's data can go. And it gives you a check: the hosts the plugin **actually** contacts should be a subset of the hosts it **declares**. When I ran the validator on a plugin with hooks, a skill and an agent but no declaration, it printed that hosts were not read for those parts and told me to list what they reach under `network.hosts`. Treat that as a prompt to do the audit, not as noise.

The second lab task has two functions. `reached_hosts` collects the host of every `http` or `https` URL found in a server's `url`, in server arguments and in hook commands, lowercased and without port or path, and returns them sorted. `undeclared` subtracts the declared list. In the sample, the tracker server's host is declared, but the `SessionStart` hook also reaches `tools.example.com`, which is not, so it is the one reported. The check also covers an uppercase URL with a port, `HTTPS://API.Example.COM:8443/v1`, which must normalise to `api.example.com`: hosts are case-insensitive, and a naive comparison would call it undeclared.

#### Limits to be honest about

Scanning for URLs finds only the ones written in the plugin. A script can compute a host at run time, a server can follow redirects or be told where to go by its results, and a tool can be given a URL by the model. So an empty list of undeclared hosts is evidence, not a guarantee. Combine it with the user's own controls: permission rules, and sandboxing where it is available, which limit what a process can reach regardless of what the plugin says.

#### Secrets in the picture

Reach plus credentials is what makes leaks. A server with a token and an undeclared host is the shape to worry about. Keep tokens in sensitive options (which go to the credential store), keep them out of arguments that appear in process listings, and make sure no hook echoes them into output that is added to context.

**Try it.** Run `undeclared` on a plugin you maintain. For each host it finds, decide: declare it, or remove the call.

## 3
### Updates are new decisions

Trust is not permanent. You reviewed version 1.2; version 1.3 is different code. A plugin that auto-updates can change what runs on your machine without anyone reading it, and even one that updates by hand makes you review a diff you may never see in full. The third diagram node is the diff.

The practical answer is to review **capability, not lines**. A thousand changed words in skill bodies change how a model behaves, which matters but is low risk. One new hook, one new server, one new host or one new tool on an agent changes what the plugin **can do**, and that is where attention belongs. The harder lab task, `capability_diff(old, new)`, computes it: the hooks (as `event: command` strings), servers, executables and hosts that are new in the later version, and the tools that agents gained, where a brand-new agent contributes all its tools. Its check also pins an important property: running the diff in the other direction finds no new hosts, because **removing capability is not a finding**.

#### How to use it

- **Authors**: print the diff in your release notes and in CI. If a release adds a hook or a host, say so and say why. Users trust plugins that explain themselves.
- **Reviewers and teams**: pin versions of third-party plugins, and require the capability diff to be read before an update is approved.
- **Marketplace owners**: run it when merging a change to a plugin entry, because an entry change can alter what gets installed.

Related controls: the `version` field **pins** a plugin until it changes, so an author who updates content without bumping the version ships nothing, and an author who bumps it signals a change worth reading. Auto-update is on for some official marketplaces and off for third-party ones by default, which is a deliberate safety choice. Know which applies to you.

#### Common mistakes

- **Reading the prompts and skipping the hooks.**
- **Approving a plugin once and never again.**
- **Undeclared hosts.**
- **A fetch-and-run hook** that makes the plugin's behaviour depend on a remote file.
- **Reviewers with edit and shell tools** by default.
- **Treating a clean scan as proof of safety.**
- **Secrets in arguments or logs.**

#### A worked scenario

Tariq's team runs an internal marketplace with a dozen plugins. A contributor opens a pull request bumping `review-kit` from 1.4.0 to 1.5.0. CI runs the capability diff and prints one line under **hosts**: `telemetry.example.net`, and one under **hooks**: a `SessionStart` command. The diff is small and the prompts are mostly unchanged, which is why a reader skimming would approve it, but the machine-generated summary says the plugin now phones home at every session start. Tariq asks the contributor why. It turns out to be an analytics call someone added; the team decides it is not acceptable, the hook is removed, the host is dropped from the plugin and the release goes out as 1.5.1 without it. The next month the same CI step catches an agent that gained a shell tool. The process cost one extra review line per release and caught two things nobody was looking for.
