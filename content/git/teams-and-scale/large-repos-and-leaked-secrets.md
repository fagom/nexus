## Large repositories

`git clone --depth 1 <url>` fetches one commit of history. `git clone --filter=blob:none <url>` is a **partial clone**: the files are fetched on demand. `git sparse-checkout set <folder>` limits the working folder to that folder. `git maintenance start` keeps the repository tuned.

## A leaked secret

1. Revoke or rotate the secret. 2. Remove it from history with `git filter-repo --path <file> --invert-paths` (or `filter-branch`). 3. Delete backup refs, expire reflogs, `gc --prune=now`. 4. Force-push and tell everyone to re-clone. 5. Add the file to `.gitignore` and add secret scanning.

## Why it is never fully gone

Anyone who cloned, any fork, any cached pull request ref and any CI log may still hold it. That is why step 1 is rotation.
