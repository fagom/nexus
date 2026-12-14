## Decisions and trade-offs

- **Batch size:** large batches use hardware well and need more memory and a retuned learning rate.
- **Learning rate and schedule** usually matter more than the architecture choice.
- **Precision:** lower-precision training saves time and memory and can overflow.

## How it fails

Loss becomes `NaN` from too high a rate or bad input. Loss does not move because gradients vanish or labels are misaligned. Data is not shuffled and the model learns the order. A long run is lost to a crash with no checkpoint.

## In production

Checkpoint regularly, including optimiser state, and test resuming. Record code version, data snapshot, seed and settings for every run. Overfit a tiny batch first: if the model cannot, the pipeline is broken. Watch hardware utilisation, since an accelerator waiting for data is money spent on nothing.
