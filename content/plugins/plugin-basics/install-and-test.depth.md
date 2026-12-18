## Distribution as a supply chain

A marketplace is a package index, and installing from it executes someone's hooks and servers on your machine. Treat adding a marketplace as a trust decision: who maintains it, how changes are reviewed, whether versions are pinned. Teams that care run their own marketplace, review changes to it like dependency updates, and pin by version or commit. A plugin can also declare the network hosts it reaches, which gives reviewers something concrete to inspect.

## Scopes as policy layers

The three scopes are a small policy system: personal defaults, project declarations and local overrides, resolved most-specific-first. That mirrors other layered configuration and has the same failure modes: a surprising override that nobody remembers (a local setting hiding a project plugin), and a declaration that is not installation. Good practice is to document in the repository README which plugins the project expects and the single command to install them, and to keep local overrides for temporary experiments.

## The development loop

Fast iteration comes from loading the directory directly and reloading in place. Reserve the full install path (a local marketplace) for testing what users will do, including the marketplace entry, and use hosted installs for the final rehearsal. The common error is validating one thing and shipping another: the marketplace entry, not the plugin directory, is what users install from, so validate both.

## Pinning and reproducibility

Installing by name takes whatever the marketplace currently offers. For reproducible environments, pin: a marketplace added with a `#ref` follows a branch or tag you choose, and plugin entries can point at a specific git ref or commit. Teams that need the same behaviour on every laptop and in CI pin both the marketplace and the plugin, update deliberately, and read the diff. Teams that want fast improvement follow a branch and accept that a change can arrive without notice. Neither is wrong; the choice should be explicit and written down.

## Auto-update behaviour

Auto-update is on by default for some official marketplaces and off for third-party and local ones. With it off, a marketplace refresh updates only the listing; installed plugins stay at their current versions until you update them. This is a safety feature, since a plugin update can change hooks that run on your machine, and it is also why people run old versions without realising. Make updating part of the team's routine, and know which of your marketplaces update themselves.

## Debugging an install

When a plugin does not appear, work down a short list: is the marketplace added (`claude plugin marketplace list`), is the plugin installed and enabled at the scope you expect (`claude plugin list`), did you reload after changing it, does the Errors tab in the plugin panel show a load failure, and does `claude plugin validate` pass on the source. Most mysteries end at one of those five.

## Decisions and trade-offs

User versus project scope: personal convenience versus team consistency. Local marketplace versus `--plugin-dir`: realism versus speed. A monorepo marketplace (plugins as sub-directories) versus one repository per plugin: simpler coordination and one place to review versus independent versioning and access control.

## How it fails

Failures include a marketplace entry name different from the manifest name, a relative source path that does not exist (it validates but fails at install), a path that climbs out with `..`, installing at the wrong scope, testing a stale copy because the session was not reloaded, and assuming a committed project setting installs the plugin for teammates.

## In production

Teams publish a marketplace in a repository, validate it in CI, document the install command, install project plugins at project scope, and use local scope for personal overrides. They keep a changelog and bump versions deliberately.

## Interview angles

- "What does name@marketplace identify?" A plugin from a specific catalogue; the marketplace entry name is the install id.
- "How do scopes resolve?" Local over project over user, with each layer overriding only what it mentions.
- "How do you test a plugin quickly?" Load the directory with the plugin-dir flag and reload in session; use a local marketplace for the real install path.
- "Does committing project settings install the plugin for the team?" No; it declares what is expected and each clone installs.
