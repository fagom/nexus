## 1
If nodes apply writes in different orders, their data diverges permanently. Consensus gives them one agreed log, which each replays to reach the same state. It is used for metadata, locks and configuration.

## 2
A follower that hears nothing from the leader for a randomised timeout, a few hundred milliseconds, starts an election. Voters refuse a candidate whose log is behind theirs.

## 3
Each entry carries its position and term. A follower rejects an entry that does not follow its own log, and the leader then sends earlier entries until they match.

## 4
Five nodes need three copies and survive two failures. Even counts add no tolerance: four also survive only one. The client hears success only after commitment.

## 5
A minority side of a partition cannot elect a leader, so it cannot accept conflicting writes. Spread nodes across three zones, or one zone failure may take the majority.
