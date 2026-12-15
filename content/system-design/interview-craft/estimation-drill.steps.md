## 1
Writing them down lets the interviewer correct a wrong one early, before the whole estimate rests on it. Round 86,400 seconds to 100,000 and 1,024 to 1,000; a factor of two rarely changes the design.

## 2
Do one step at a time and keep units visible: reads per day, divided by seconds, times peak factor. For storage, multiply items by size, then by days, then by three replicas if you are asked for total capacity.

## 3
A number without a conclusion earns nothing. 6,000 reads a second exceeds what one database should carry comfortably, so add a cache; 7 TB a year fits on one machine for now, so do not shard yet.
