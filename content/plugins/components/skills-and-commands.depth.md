## Descriptions are routing rules

A skill's description does the job a router's rule does: it decides, from the user's request, whether this capability should be brought into context. Write it like a routing rule. State the capability in the first clause and the trigger in the second. Make it specific enough that near-miss requests do not match, and general enough that real phrasings do. The failure modes mirror a classifier's: too broad and the skill loads when it should not, wasting context and sometimes misleading the model; too narrow and it never fires, so the capability might as well not exist. You can test a description by writing a list of requests that should and should not trigger it and checking each against a real session, and the evals module later in this track automates exactly that.

## Progressive disclosure

The skill format rewards layering. The description is always in context. The body loads when the skill is chosen. Bundled files load only if the body sends the model to them. Put the decision-making material in the body and the bulky reference material in files, and a skill can carry a large amount of knowledge at a small standing cost. The common failure is the opposite: a body so long that it dominates context every time the skill fires.

## Commands versus skills

Commands are single prompts with a few options; skills are packages. Commands run when invoked, skills can also be selected by the model. Keeping a small stock of commands for fixed workflows (a release checklist you always want run the same way) and skills for judgement-based work (review, debugging) is a sound division. Manifest-defined commands are convenient for tiny prompts, but a file is easier to review in a pull request, since reviewers see the prompt change in the diff.

## Add-versus-replace semantics

The loader treats component types differently, and that is a design decision you inherit. Accumulating types let a plugin compose its contents from several folders. Replacing types give an author a way to point at one place and turn the default off. The risk is the silent loss when a replacing field is set without the author realising it overrides a default. Make the rule part of your review checklist, and prefer validation in CI that lists what the plugin provides, so a missing component shows up as a diff in that list.

## Testing that a skill triggers

A description is a hypothesis about routing, and hypotheses should be tested. Write two short lists for each skill: requests that should load it and near-miss requests that should not. Run each in a fresh session with the plugin enabled and note whether the skill loaded. Fix the description until both lists behave, then keep the lists as the seed of an eval. Change one description at a time, because skills in the same plugin compete: widening one can steal requests from its neighbour. Record the result with the plugin version, since a description edit is a behaviour change and belongs in the changelog.

## Keeping the body honest

The body is read only after the skill is chosen, so it can afford to be specific: numbered steps, the exact commands, the output format, and what to do when a step fails. Avoid restating general advice the model already follows. Put anything long or rarely needed in a bundled file the body names, and tell the model when to open it.

## Decisions and trade-offs

Many small skills versus few large ones: small ones route precisely and cost more descriptions; large ones cost less in context and route worse. Descriptions that include example phrasings help matching and cost tokens. Putting instructions in a skill versus a standing memory file: skills load on demand, memory loads always, so reserve memory for rules that must always hold.

## How it fails

Skills fail by never triggering (a vague description), triggering on everything (an over-broad one), shadowing each other (two skills with overlapping descriptions in the same plugin), or loading stale bundled files because a path was written without the root variable. Command entries fail on the both-or-neither rule and on missing sources. Folder scanning fails silently when a replacing field overrides a default.

## In production

Teams review descriptions as carefully as code, keep each skill focused on one job, version the plugin when a description changes because that changes routing behaviour, list the plugin's provided components in CI output, and measure trigger accuracy with evals rather than by feel.

## Interview angles

- "How does Claude decide to use a skill?" By matching the user's task against the skill's description, which is in context every turn; the body loads only after that.
- "What makes a good skill description?" What it does, when to use it, short and specific.
- "Commands or skills?" Skills for new work; commands for flat fixed prompts.
- "What does naming a path in the manifest do?" Adds to the default scan for skills, hooks and servers, and replaces it for commands, agents and output styles.
- "What does a skill cost when unused?" Its description's tokens, every turn.
