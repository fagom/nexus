# Upgrading Nexus

## Every upgrade

Read the [changelog](CHANGELOG.md) and the notes for each version between yours and the new one. Run
these from your clone. The app is stopped while it migrates and rebuilds.

```bash
# 1. Back up your data. The file holds your account and history: keep it private.
docker exec supabase_db_nexus pg_dump -U postgres -d postgres -n public -Fc > ~/nexus-$(date +%F).dump

# 2. Get the release you want (replace X.Y.Z)
git fetch --tags
git checkout vX.Y.Z

# 3. Web dependencies and code sandboxes
(cd apps/web && pnpm install --frozen-lockfile)
./nexus runtimes

# 4. Migrate the database, reload content, rebuild and restart
./nexus restart

# 5. Check
supabase migration list --local   # every local migration has a matching applied one
./nexus status
```

Progress, notes, submissions and your study plan are kept.

## Going back

Database migrations only go forward, so going back means restoring the backup from step 1. This replaces
the current data with the backup's.

```bash
./nexus stop
git checkout vOLD.VERSION
docker exec -i supabase_db_nexus pg_restore -U postgres -d postgres --clean --if-exists < ~/nexus-DATE.dump
(cd apps/web && pnpm install --frozen-lockfile)
./nexus start
```

## Version notes

### Unreleased

- Two database migrations. `./nexus start` or `./nexus restart` applies them before it loads the new lessons.
- The AI system design track is now a reading course. Its lessons on classic machine learning moved to a track of
  their own, and your progress and lab work on them move along. 41 lessons were replaced: notes, bookmarks and
  study plans point at the new ones, but progress on the old ones and the code in their labs are not kept. If you
  want that code, copy it before you upgrade.
- The other tracks were rewritten as reading courses. Lesson addresses did not change, so progress, notes and
  bookmarks stay. The earlier text is under *Go deeper* in each lesson, and the labs are at `/labs`.
- Some modules changed places (data structures and algorithms, system design, machine learning). An existing study
  plan keeps its dates; press *Rebalance* or make a new plan to follow the new order.

### 0.4.0

- One database migration (the whiteboard) and a new web dependency. Do not skip steps 3 and 4.

### 0.3.0

- No database changes. Step 3 installs a new web dependency for the animations, so do not skip it.
- The first restart takes a little longer: it builds the animations along with the web app.
- Your study plan is kept, and the progress chart now counts what you have already finished.

### 0.2.0

- Run `./nexus runtimes`: it builds a new Java sandbox image, which needs a network connection and a few
  minutes.
- The first start restarts the database so that it listens on this computer only. Your data is kept.
  Supabase Studio is no longer started.
- One database migration makes a study plan's end date and template optional.
- To use the open-ended plan, create a new study plan and choose *Custom, at my own pace*. It replaces
  your current plan; finished lessons and solved problems are not scheduled again.
- Version 0.1.0 has no tag. To go back to it, check out commit `89c17a5` in place of `vOLD.VERSION`.
