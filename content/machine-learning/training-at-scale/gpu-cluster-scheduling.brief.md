### What this is about
A shared GPU cluster runs training, evaluation and serving. A distributed job needs all its GPUs at once or it can't start, important jobs may push out others, and machines die.

### What you need to know
- **Gang scheduling**: all or nothing.
- **Preemption**: stopping a lower-priority job to make room. Here a **higher** number is more important.
- Never preempt anything if the new job still would not fit.
- **Tightest fit** placement leaves large holes free for large jobs.

### What you'll do
Run the first cell for three jobs, then do both tasks.

## Task 1
Write `schedule(total, running, job)`, jobs being `{"name", "gpus", "priority"}`.

**Return** `(started, preempted_names)`. If free GPUs are too few, preempt jobs of **lower** priority than the new one, lowest first, only until it fits. If it still cannot, return `(False, [])`.

## Task 2
Write `reschedule(nodes, jobs, failed)`: `nodes` is `{name: total GPUs}` and jobs are `(id, priority, gpus, node)`.

Move the failed node's jobs, highest priority first, each to the surviving node with the **fewest** spare GPUs that still fits.

**Return** `({job id: new node}, [ids that do not fit])`.
