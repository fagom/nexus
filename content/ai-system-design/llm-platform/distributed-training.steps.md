## 1
Parameters alone are about 280 GB at 32 bits, and gradients and optimiser state multiply that, far beyond one 80 GB device. So even holding the training state requires spreading it over many machines.

## 2
Sharded approaches such as ZeRO or FSDP gather full weights for a layer just before use and drop them after, trading communication for memory.

## 3
Splitting within a layer needs constant exchange, so keep it on the fast links inside a machine. Splitting by batch exchanges only gradients. The network is often the bottleneck, so the layout follows the hardware.

## 4
Data loading must run ahead of the GPUs. Saving the position lets a restart continue without repeating or skipping data. A GPU waiting on disk costs the same as one computing. Keep a local copy of upcoming shards to ride out storage hiccups.

## 5
Writing a terabyte while everything waits would waste thousands of GPU hours, so copy to local memory first and upload behind. Verify checkpoints can actually be loaded, ideally by resuming from one regularly.

## 6
With thousands of parts, failures are routine. The checkpoint interval balances the cost of saving against the work lost. Automating the restart matters, since failures arrive at night as well.

## 7
One slow GPU slows all, and a faulty one can corrupt numbers without crashing. Watch per node timings and check for invalid values. A side job evaluating each checkpoint catches quality problems early.
