## 1
A generated script might delete the wrong folder, or a README it read might tell it to upload environment variables. Assume any command can be hostile and design so that the damage is bounded.

## 2
A microVM starts in under a second and does not share the host's kernel, a stronger boundary than a container. Cap CPU, memory, disk and run time, so a fork bomb only hurts itself.

## 3
The package registry and your repository host are allowed; everything else is refused and logged. Without this, a single injected `curl` sends your source code anywhere. Review the list as needs change, keeping it as short as possible.

## 4
Do not put your own credentials in the sandbox. Issue a token for one repository that expires in an hour. A proxy can add it outside the sandbox, so the code never sees it.

## 5
The agent's pull request is reviewed like a stranger's, including changes to tests and CI files. Nothing merges or deploys by itself. The review is the last defence, so keep changes small enough to read.
