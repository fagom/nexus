## 1
Each parameter at 16 bits is 2 bytes. An 80 GB GPU cannot hold it, so you split across two, pay for both and add communication between them.

## 2
Each group of weights gets a scale that maps its range onto the few available levels. Calibrating with prompts like your real traffic picks better scales, especially for activations.

## 3
Less data to read also makes decoding faster, since it is limited by memory bandwidth. A 70B model fits in about 70 GB at 8 bits or 35 GB at 4.

## 4
Run your own eval set on both versions and compare per category, including long inputs and tool calls. If a category drops, keep sensitive layers at higher precision or stay at 8 bits.
