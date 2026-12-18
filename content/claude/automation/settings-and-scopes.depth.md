## Configuration as a layered system

Layered configuration appears everywhere in developer tooling (git config, npm, editors, Kubernetes) because it solves a real tension: defaults for the user, agreements for the team, overrides for the moment and policy for the organisation. The design questions are always the same: what is the precedence, which values merge and which replace, how do you see the result, and who is allowed to loosen what. Understanding those four questions for Claude Code transfers directly to any layered system, and it is a good interview topic precisely because it exposes whether you reason about ownership and trust, not just syntax.

## Merge semantics

Three behaviours exist: the highest layer wins for scalars; collections combine for list-like policy; and a few structured values are atomic so partial merges cannot produce nonsense. List combination has a security-friendly property for deny rules and an annoying property for removal: you cannot subtract. The alternatives (replace semantics, explicit remove operations, per-key strategy) each cost something: replace semantics let a project accidentally drop a user's protections, explicit removals complicate the format. Whenever you design a configuration layer, write the merge rule per key in a table and test it.

## Trust boundaries and asymmetry

Configuration that arrives with a repository is untrusted input. The workable principle is asymmetric: accept anything that makes the system stricter, require trust for anything that makes it looser. That is why deny and ask rules apply immediately while allow rules, extra directories, marketplaces and risky modes wait for a trust decision, and why managed sources sit above all of them. The same asymmetry underlies the hook decision order and the permission evaluation order, and it is the right default for any system where an untrusted party can write the configuration.

## Policy distribution for organisations

Large organisations need policy that individuals cannot weaken: deny lists, disabled bypass modes, fixed model sets, approved plugin marketplaces and a managed instruction file. Delivery options include files in system directories pushed by device management, or server-delivered settings. Treat the policy as code: version it, review it, roll it out gradually, and measure its impact (prompt volume, blocked actions) because too strict a policy drives people to workarounds. Pair prevention with detection by logging tool calls through hooks.

## Observability of configuration

Most configuration bugs are visibility bugs: nobody can say where a value came from. Good practice is to ask the tool (`/status`, `/permissions`, `claude doctor`), keep the shared file small and reviewed, avoid defining the same key in several layers, and add a smoke test for critical settings, for example a script that starts a non-interactive run with a known prompt and asserts that a denied command is denied. Configuration drift between developer machines is the usual cause of "works for me" differences in agent behaviour.

## Decisions and trade-offs

Putting settings in the shared project file gives consistency and review at the price of a place where mistakes affect everyone. Local settings are flexible and invisible to the team. Command-line settings are explicit and per-run but easy to forget. Managed settings are strong and slow to change. The right split follows who should own each decision, and a smaller number of well-chosen shared rules beats a long accreted list.

## How it fails

Settings fail through invalid JSON, a higher layer silently overriding a lower one, an environment variable beating a file, list combination that keeps a stale allow rule alive, trust prompts accepted without reading, personal values committed to the shared file, and managed policy that surprises developers who cannot see it. They also fail through sprawl: dozens of rules nobody understands.

## In production

Teams keep a short shared settings file reviewed like code, with deny rules for secrets and destructive commands, a few allowed commands for the build, and hooks for formatting and checks. They keep personal preferences out of it, document required environment variables, use managed settings for the non-negotiables, and give CI jobs their own explicit settings via the command line. They audit allow rules periodically and remove ones that nobody can justify.

## Interview angles

- "How does layered configuration resolve conflicts?" Precedence for scalars (highest layer wins), union for lists, atomic values for coherent structures; managed policy on top.
- "Why can't a repository enable bypass mode?" Project settings arrive from a source you may not control, so risky defaults are ignored there and allow rules wait for a trust decision.
- "How do you remove a rule inherited from another layer?" You cannot subtract from a combined list; add a deny rule or edit the source layer.
- "Where do you put a team's guardrails versus personal preferences?" Shared project file for guardrails, user or local files for preferences.
- "How would you debug unexpected behaviour?" Check the loaded sources, effective permissions, environment variables that override files, JSON validity and managed policy.
