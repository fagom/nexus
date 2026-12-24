## Questions to ask first

How big is the model and data, how many accelerators, what deadline and how often does hardware fail?

## Requirements

"Train a model too large for one GPU, on thousands of them, without losing weeks to failures."

**Goals:** high accelerator utilisation; fit model, gradients and optimiser state; recover quickly from failures; reproducible enough to debug.

## Numbers

A 70B-parameter model with 16-bit weights is 140 GB. Training also needs gradients and optimiser state (Adam keeps two moments, often in 32-bit), roughly 12–16 bytes per parameter in total: **about 1 TB**. No single GPU holds it.

A rough time estimate: training FLOPs ≈ 6 × parameters × tokens. For 70B and 2T tokens that is about 8×10²³. At 400 TFLOPs effective per GPU (after inefficiency), it takes 2×10⁹ GPU-seconds, or 1,000 GPUs for about 23 days.

## Ways to split the work

| Strategy | What is split | Communication |
|---|---|---|
| Data parallel | batches | gradient all-reduce each step |
| ZeRO / FSDP | parameters, gradients, optimiser state | gather weights per layer |
| Tensor parallel | each matrix | every layer, very high |
| Pipeline parallel | layers into stages | activations between stages |
| Expert parallel | experts | all-to-all per layer |
| Context parallel | the sequence | within attention |

Plain data parallelism keeps a full copy everywhere, which wastes memory. The **ZeRO** paper removes that redundancy by partitioning optimiser state, gradients and parameters across the data-parallel workers, keeping communication modest and allowing far larger models.

Large runs combine them: tensor parallel **inside** a node (fast links), pipeline or data parallel **across** nodes (slower links). Match the chattiest split to the fastest wire.

## Data pipeline

Tokenised, shuffled shards in object storage, streamed with prefetch. The loader must be **resumable**: store its position in checkpoints so a restart does not repeat or skip data. A starved GPU is an expensive GPU.

## Memory and speed techniques

Mixed precision (bf16), gradient checkpointing (recompute activations instead of storing them), micro-batching with gradient accumulation, and fused attention kernels.

## Failure and checkpointing

With thousands of GPUs, something fails daily or more often. A synchronous job stops when one member does.

- Checkpoint every N minutes, **sharded**, written asynchronously so training continues.
- Choose N from failure rate and checkpoint cost: if failures come every 4 hours and saving costs 2 minutes, saving every 20–30 minutes is reasonable.
- Automatic restart on spare nodes; health checks to remove bad ones.
- Watch for **silent** problems: a slow GPU drags every step (stragglers), and rare compute errors corrupt weights. Check loss spikes and gradient norms; keep several checkpoints to roll back.

## Stability

Loss spikes are expected. Warm-up, gradient clipping, learning-rate schedules and the ability to rewind and skip a bad data region are part of the system, not just the science.

## Architecture

Job scheduler (gang allocation) → workers with a collective communication library → parallel filesystem or object store for data and checkpoints → metrics and evaluation running on the side against saved checkpoints.

## Failure modes

| Failure | Effect | Response |
|---|---|---|
| GPU or link fault | job halts | restart from checkpoint on spares |
| Straggler | all slow down | detect and replace |
| Corrupt checkpoint | cannot resume | verify, keep several |
| Data loader stall | idle GPUs | prefetch, local cache |
| Divergence | wasted compute | monitors, rollback |

## Rollout, operations and cost

The metric that matters is **useful tokens per GPU-hour over the whole run**, including restarts and re-done steps. Before a large launch, run a short full-scale smoke test, then ramp. Cost is GPU time; levers are better parallelism, faster recovery, and stopping bad runs early using small-scale predictions.

## Going deeper: why communication overlaps matter

Each step is compute plus communication. If all-reduce runs after all gradients are computed, GPUs idle while it completes. Frameworks therefore start reducing each layer's gradients as soon as they are ready, and prefetch the next layer's weights during the forward pass in sharded schemes. Profile a step and look for gaps; the gaps are the optimisation budget.

Collective operations are only as fast as the slowest link in the ring or tree, so placement matters: ranks on the same node or switch should be neighbours in the communicator. A single degraded cable can halve throughput without any error, which is why per-link bandwidth tests run before large jobs.

## Reproducibility

Exact bit-for-bit repeats across thousands of GPUs are impractical because reduction order varies. Aim for reproducible configuration, data order and seeds, and record hardware. When a run diverges, the ability to resume from an earlier checkpoint with the same data position is what makes the investigation possible.

## Debugging a slow or diverging run

Slow first. Break a step into data loading, forward and backward computation, communication and optimiser time, using the profiler. If accelerators wait for data, add loader workers, pre-tokenise, or read larger shards. If communication dominates, check that collectives run on the fast network and not the management one, and look for one slow host: in synchronous training the whole job runs at the speed of the slowest rank, so a single thermally throttled accelerator costs thousands of others.

Then divergence. A loss that spikes or becomes NaN may come from a bad batch, too high a learning rate, numerical overflow in reduced precision, or faulty hardware. Keep enough history to rewind: restore a checkpoint from before the spike, skip or inspect the data used, and continue. If the same step fails on the same data it is the data or the code; if it moves between runs or follows one machine, suspect the hardware. Silent data corruption, where an accelerator computes wrong results without raising an error, is real at large scale; periodic self-tests and comparing redundant computations on suspects are the defence.

## Elasticity and restarts

With thousands of devices, something fails many times a day. Measure the fraction of time spent making useful progress (goodput), not merely allocated. Raise it by detecting failures quickly with heartbeats on collective operations, keeping warm spare nodes, checkpointing asynchronously so training does not stall, and resuming the data loader at the exact position so no examples are repeated or skipped. The checkpoint interval is a calculation: writing too often wastes time, too rarely loses more work per failure, and the best interval grows with the square root of the time to write a checkpoint multiplied by the mean time between failures.

## Choosing how to parallelise

Start with the smallest method that fits. One device if it fits. Data parallel while the model fits in one device's memory. Shard optimiser state and parameters when it does not. Add tensor parallelism inside a host, where links are fast, and pipeline parallelism across hosts, where they are slower. Each dimension you add buys capacity and adds complexity in checkpointing, debugging and load balance. Asked to design for a particular model size, compute parameters times bytes times the optimiser multiplier first; that single number decides the discussion.

## What to say about cost

Time on large clusters dominates, so a small efficiency gain is worth a lot of engineering, and a failed week-long run is very expensive. Validate on a small model and a short run before launching the large one, check loss curves early against a previous baseline, and evaluate intermediate checkpoints so that a poor run can be stopped on day two instead of day ten.

## Harder follow-ups, answered

**Doubling the devices gave only 1.4 times the speed. Why?** Communication, input loading or stragglers. Profile one step, check how much collective time overlaps computation, and compare per-host step times. Increasing batch size restores efficiency but changes convergence, so validate the learning curve against the smaller run.

**How do you resume exactly after a failure?** Save weights, optimiser state, scheduler position, random seeds and the data loader's position, and verify by comparing the loss of a resumed short run with an uninterrupted one.

## The two-minute answer

"First I size the model: parameters times bytes, then roughly three times that for optimiser state, which tells me whether one device can hold it. If not, I shard parameters and optimiser state across data-parallel workers, add tensor parallelism inside a host where links are fast, and pipeline stages across hosts only when forced. I feed it from pre-tokenised shards with a resumable loader so accelerators never wait. Reduced precision and recomputing activations buy memory. At this scale failures are routine, so I checkpoint asynchronously, detect hung collectives quickly, keep spare nodes and measure useful progress rather than allocation. I watch loss, gradient norm and per-rank step time, and I can rewind to an earlier checkpoint after a spike. Before the big run I prove the pipeline on a small model, compare its curve with a baseline, and set the checkpoint at which we would stop a bad run. The main risks are communication limiting scaling, a single slow host, and silent numerical faults, and I would name a measurement for each."

## Follow-up questions

**How would you scale the batch size?** More data-parallel workers raise the global batch; adjust the learning rate and check convergence.

**Why not asynchronous updates?** Stale gradients hurt quality at this scale; synchronous training is the norm.

**Fine-tuning instead of pre-training?** A few GPUs with LoRA and hours, not thousands and weeks; say which one the question means.
