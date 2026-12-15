## 1
Training 7 billion weights needs gradients and optimiser state several times the model's size. Ten tasks would mean ten copies of 14 GB each to store and serve.

## 2
The pretrained weights are frozen, so there is far less to compute and the original behaviour is easy to restore by removing the addition. This also needs far less GPU memory during training. You can also remove a bad adapter without touching the base.

## 3
For a 4096 × 4096 layer, W has 16.8 million numbers. With rank 8, the two matrices have 65,536, about 0.4%. Their product is added to the layer's output.

## 4
Each adapter is a few tens of megabytes. A server can keep many and apply the right one per customer or task, sharing one GPU instead of one per model.

## 5
Start at rank 8 or 16 and increase only if evaluation says so. QLoRA holds the base in 4 bits, so a 13B model can be tuned on a single consumer GPU.
