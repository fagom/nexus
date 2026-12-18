## Why evals live in the plugin

Putting cases in the plugin's own repository, beside the skills they test, means they are versioned together, reviewed together and available to every contributor. A description change and the case that justifies it travel in one pull request. The runner follows the convention: it looks in `evals/` by default, or in a directory named by the manifest's `experimental.evals` field or the `--eval-dir` flag. Results go in a `results/` folder there, which belongs in `.gitignore`.

## Fail fast, then fail cheap

The suite loader validates before it spends. Use that: run it on every commit as a lint, since a case that does not load costs nothing and catches typos and missing graders. Keep a separate, deliberately small smoke subset (select with `--case` or `--tag`) for pull requests and run the full suite less often. Layering by cost is the main design decision of an eval pipeline for a paid, slow, noisy system.

## Noise and sample size

With three runs, a case score can only take four values for a single binary grader. That is coarse, and a case that is truly 70% reliable will often look perfect or terrible. Increase runs for the cases whose reliability matters, keep tolerance for the rest, and use a threshold that matches how much unreliability you accept. When comparing two versions, compare per case and be sceptical of single-case differences: the earlier module's discussion of paired comparison applies unchanged.

## Trigger evals test descriptions, not skills

A trigger eval answers whether the right capability is chosen, not whether it then does a good job. Both matter, and they need different cases. The first sits at the routing boundary and checks tool calls; the second runs the skill's real task and checks outcomes with regex, file and judge graders. Do not conflate them, or a routing failure will look like a quality failure and send you to edit the wrong text.

## Floating point in gates

Thresholds sit on exact-looking numbers like 0.8 and 0.2, and the arithmetic around them is not exact: one minus 0.8 is not 0.2 in binary floating point, so a row that should sit exactly on the boundary can fall either side of it. Any gate that compares rates to thresholds needs a small tolerance, or an integer formulation (four of five runs). Write the boundary cases into your tests, because this class of bug passes every case that is not on the boundary and fails the first real one.

## Prompts that look like users

The value of a trigger eval depends on prompts that resemble real requests. Collect them from your own usage and from issue reports, keep their typos and shorthand, and avoid names of skills or tools. A prompt that says "use the review skill" tests the model's ability to follow an instruction, not your description's ability to attract the right request.

## Decisions and trade-offs

More runs give stabler scores and cost proportionally. Strict thresholds catch regressions and cause flaky builds when the behaviour is inherently variable. Narrow tool grants keep runs safe and may prevent the behaviour you want to observe. Naming skills in the prompt makes a case pass trivially and tests nothing; write prompts the way a user would.

## How it fails

Trigger evals fail through prompts that name the skill, tools not granted so the skill cannot run, patterns that match too much or too little, a threshold chosen to make the build green, cases that never include a should-not-fire row, and suites run once so noise looks like signal. A silent failure is a suite that no longer loads and is ignored because nobody reads the loader's output.

## In production

Teams keep a routing table per plugin as eval cases, run the loader as a lint on every change, run a smoke subset on pull requests and the full suite nightly or on release, store results as build artefacts, and add a case for every reported misroute before fixing it.

## Interview angles

- "How do you test that a skill triggers?" A case whose prompt is a realistic request, with a `tool_used` grader on the Skill tool matching the skill name, run several times with a threshold.
- "How do you test it does not trigger?" The same grader with a maximum of zero calls.
- "Why not run each case once?" Routing varies between runs; a rate over several runs is the signal.
- "What does the loader reject?" Unknown front matter keys, cases without graders and unknown grader types, before any model call.
- "What does a trigger eval not tell you?" Whether the skill's work was good once chosen.
