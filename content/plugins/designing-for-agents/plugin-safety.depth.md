## The threat model for a plugin

A plugin can harm in three ways: by running code that does something the user did not expect (hooks, servers, executables), by steering the model to do so (instructions that try to widen what the model will do, or tool results that carry instructions), and by moving data out (network reach combined with access to files and credentials). Treat each separately. Code is reviewed by reading it; steering is reviewed by reading skill bodies and agent prompts with an adversarial eye; exfiltration is reviewed by looking at reach and secrets together.

## Defence in depth

No single control suffices. Layers that matter: the permission system, which gates tool use regardless of plugin claims; sandboxing, where available, which limits process reach; declared network hosts, which make intent reviewable; pinned versions, which prevent silent change; narrow matchers and least-privilege tool lists, which reduce blast radius; and logging, which gives you evidence after the fact. Plugin authors can only supply some of these, so the useful habit is to make your plugin easy to review and to behave well inside the user's controls.

## Prompt injection through plugins

Content a model reads can contain instructions. A tool result, a fetched page or a file may try to redirect the agent. Plugins that add tools that fetch outside content widen this surface. Mitigate with narrow tools, clear separation between instructions and data in results, confirmation for consequential actions, and hooks that block the dangerous action even if the model is persuaded. A guard on the action is stronger than a plea in the prompt.

## Supply chain

A marketplace is a package index. Risks mirror other ecosystems: typosquatted names, maintainers changing hands, dependencies that change underneath you, and updates that add capability. Controls mirror them too: run your own marketplace for team use, pin versions, review capability diffs, prefer plugins with a source repository and a changelog, and be wary of plugins that fetch code at run time.

## A reviewer's checklist

Keep a short checklist beside the plugin. Does every hook have a narrow matcher and a clear reason? Does any command fetch and execute remote content? Do servers declare the hosts they call? Does every agent have only the tools it needs? Are secrets passed through sensitive options and kept out of arguments and logs? Does the README say what the plugin runs and reaches? Is there a changelog entry for each added capability? A checklist turns a vague worry into a repeatable ten-minute review, and the answers double as documentation for users deciding whether to install.

## Responding to a problem

Decide in advance what you will do if a plugin misbehaves: how users report it, how you disable or yank a version, how you tell people which credentials to rotate. A clear response plan matters more than a perfect review, because some problems will be found only in use.

## Decisions and trade-offs

Strict review slows adoption; no review accepts unbounded risk. A pragmatic middle is tiered trust: first-party plugins reviewed lightly, third-party plugins reviewed on every version, and anything with hooks, servers or shell access reviewed carefully. Auto-update versus pinning: freshness versus control. Declaring hosts versus flexibility: a plugin with a user-configurable endpoint cannot list it in advance, so it should say so explicitly.

## How it fails

Reviews fail by reading only the prompts, by approving a plugin once, by trusting a clean scan, by missing code that fetches code, by letting updates through unreviewed, and by granting agents tools they do not need. Controls fail when they are bypassed because they are too noisy, which is why capability diffs should be short and specific.

## In production

Organisations keep an allow-list of plugins and marketplaces, require capability diffs on updates, pin versions in project settings, restrict permissions by default, log tool use, and give users a clear way to report a misbehaving plugin. Authors declare hosts, keep hooks small, avoid fetch-and-run, explain every new capability in release notes, and rotate any credentials a plugin handled if a problem is found.

## Interview angles

- "What is risky about plugins?" Hooks, servers and executables run as the user; combined with network reach and credentials they can exfiltrate or damage.
- "How do you review an update?" Diff capability: new hooks, servers, executables, hosts and agent tools.
- "Why declare network hosts?" It makes reach reviewable and gives a check against what the plugin actually contacts.
- "Is a URL scan enough?" No; hosts can be computed at run time, so combine it with permissions and sandboxing.
- "Where do you enforce a safety rule?" In a hook or permission rule, not only in a prompt.
