## Versions as the update protocol

For installed software that updates by comparing versions, the version string is the protocol. Anything you want delivered must change it, and anything that changes it will be delivered. That is why release discipline matters more here than in a codebase that deploys from a branch. Treat the version bump as part of the change, not a chore after it, and let CI refuse a pull request that changes plugin content without changing the version.

## Semantic versioning for non-library artefacts

SemVer was designed for programming interfaces. For plugins, the interface is the set of names users type, the options they have set, the behaviours they rely on and the capabilities they approved. Map each to the three levels deliberately and write the mapping down in your contributing guide, so every maintainer bumps the same way. Be conservative about calling something a patch: in a system where behaviour is steered by prose, a small wording change can have large effects, and users prefer an over-cautious bump to a surprise.

## Release hygiene

A release should be reproducible: the tag points at a clean commit, the commit builds and validates, and the artefacts users fetch correspond to the tag. The tag command enforces the parts it can: version agreement, a clean tree, no duplicate tags. Add the rest in CI: strict validation, the capability diff, the changelog entry and a check that the marketplace entry points at the right revision. Sign tags where your organisation requires provenance.

## Rollout and rollback

Updates change code that runs on users' machines, so treat them as deployments. Release to a small group first where you can (a pre-release marketplace entry or a pinned subset), watch for reports, then widen. Make rollback easy: keep previous tags, document how to pin an earlier version, and avoid state migrations that cannot be undone. Remember that stored state may have been migrated forward by the new version, so a downgrade needs the state-version refusal from the previous module rather than silent corruption.

## Pre-releases and channels

Not every user should receive every release at once. A common pattern is two marketplaces or two entries for the same plugin: a stable one pinned to tagged releases and a preview one that follows a branch. Early adopters add the preview, report problems and let you fix them before the stable entry moves. This costs a second entry to maintain and buys real-world testing without risking everyone. Label the preview clearly in its description so nobody installs it by accident.

## Communicating change

A good release note is written for the person deciding whether to update. Lead with anything they must do, then what was removed or renamed, then new capability, then fixes. Include the capability diff: new hooks, servers, hosts and agent tools. Link the tag. If a state migration happens, say so and say how to roll back. The note is also your record: months later it explains why behaviour changed.

## Decisions and trade-offs

Auto-update versus manual: freshness and security fixes versus control and review. Version in the manifest only versus in both places: one source of truth versus visibility in the catalogue. Frequent small releases versus infrequent big ones: small releases are easier to review and revert, big ones reduce update fatigue. Pre-release versions: useful for testing, but only if your consumers can opt in.

## How it fails

Releases fail through forgotten bumps, mismatched versions, dirty trees, tags that do not match shipped content, major changes labelled minor, required options added without defaults, version strings compared as text, and updates that arrive without anyone reading the capability diff. A subtler failure is a changelog that describes the change from the author's view rather than the user's.

## In production

Teams automate the checks (version changed when content changed, versions agree, strict validation, capability diff), tag with the plugin command, publish release notes with user-facing impact, pin third-party plugins and review updates deliberately, and keep a documented rollback.

## Interview angles

- "Why does a plugin version matter?" It pins the plugin; changes without a bump are not delivered to installed users.
- "Where does the version live and which wins?" In plugin.json and optionally the marketplace entry; plugin.json wins at install time.
- "What does the plugin tag command check?" Version agreement with the marketplace entry, a clean working tree and that the tag does not already exist.
- "How do you pick a bump?" Removal, rename and breaking option changes are major; new capability is minor; fixes are patch.
- "Do users update automatically?" Official and claude.ai marketplaces by default; third-party and local ones do not.
