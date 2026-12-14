## 1
This is the baseline, expected without prompting. A candidate who reaches a working design with reasonable numbers has passed the senior bar; staff interviews look for what you do beyond it, not for more boxes.

## 2
Ask why the feature is needed and what breaks if it is late. You might find that a nightly batch meets the need, or that one hard requirement applies to 1% of traffic. Removing work is a design skill.

## 3
Propose the plan, “requirements, then write path, then the hot-key problem”, and check it. Notice when a topic has had enough and say so. The interviewer should not have to drag you to the important part.

## 4
Say what you will measure, the target for it, how a release is rolled out and reverted, and what wakes someone at night. A design that only works when nothing fails is half a design.

## 5
Estimate the largest cost, often egress, storage or compute, per thousand requests. Then name the change that reduces it and what that change trades away. This connects the design to the business.

## 6
Real systems are changed while running. Describe dual writing, backfill and cutover, and what you would not build yet with the signal that would trigger it. That shows you plan for growth without overbuilding.
