## 1
A model taking 1 ms per item needs over 16 minutes for a million items. So cheap stages narrow the field before the expensive one looks. The budget also has to cover fetching features and applying rules.

## 2
Sources include nearest neighbours of the user's vector, items similar to recent ones and what is popular. Missing a good item here cannot be repaired later. Several independent sources also mean one failing does not leave the page empty.

## 3
A small model with few features scores a thousand in a few milliseconds. Its job is only to avoid dropping the eventual winners. It is often trained to imitate the heavy model's ordering. Check how often the heavy model's favourites survive this cut.

## 4
It predicts click, watch time, purchase and hide, and combines them. Log the features it saw, so training matches serving. The weights between outcomes are a product choice, since clicks and satisfaction can pull apart.

## 5
Ten near identical items make a poor page even if each scores well. Reserve some slots for new items so they can gather data. Rules are also where blocked, seen and unavailable items are removed.
