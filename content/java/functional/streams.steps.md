## 1
`orders.stream().filter(Order::isPaid).mapToLong(Order::cents).sum()` reads as the question you are asking: the total of paid orders. A stream does not store data or change the source. Each pipeline has a source, any number of intermediate stages and exactly one terminal operation.

## 2
`filter` and `map` do nothing by themselves. When a terminal operation such as `findFirst` runs, elements flow one at a time through all the stages, and it stops as soon as it has an answer. So mapping a million items and taking the first match may touch only a few. A stream can be used once.

## 3
Two arrays walked together, a running state, or breaking out on a condition are usually clearer as a `for` loop. Side effects inside `map` make order and laziness visible in surprising ways. A good test: can you read the pipeline aloud as a sentence? If not, write the loop.
