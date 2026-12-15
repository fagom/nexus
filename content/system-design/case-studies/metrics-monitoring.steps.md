## 1
Ten million samples a second at 16 bytes raw is over 13 TB a day, which is why compression and downsampling are central. Alerting must keep working during the very incidents it reports.

## 2
The gateway rejects a source that suddenly creates millions of series, protecting everyone else. The log lets ingesters restart or fall behind without losing data. A series is one metric with one set of labels, so putting user IDs in labels explodes their number.

## 3
Recent data answers most dashboards and all alerts, so keeping two hours in memory serves them fast. The write-ahead log restores it after a crash, and copies cover a lost node.

## 4
Timestamps arrive at regular intervals and values change slowly, so storing differences shrinks samples enormously. For a year-long graph, five minute averages are enough.

## 5
A query for six hours reads recent data from ingesters and older blocks from storage, merging and removing duplicates from replicas. Caching and limits on query size stop one dashboard taking all resources.

## 6
A rule such as “error rate above 2% for five minutes” is evaluated every few seconds. The alert manager groups a hundred instances' alerts into one page and silences planned maintenance.

## 7
A label with a million values turns one metric into a million series, each using memory. Keep IDs in logs and traces, and drop or reject offending labels at ingestion.

## 8
If it shares the cluster or network with production, both can fail together and nothing pages. A heartbeat alert that fires when expected signals stop is checked by an independent service.
