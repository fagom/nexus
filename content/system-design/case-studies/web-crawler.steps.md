## 1
A billion pages a month is about 400 a second. At 100 KB each that is 100 TB, so ask what is stored and how fresh it must be. Politeness to each site, not your bandwidth, usually limits how fast you can go.

## 2
Priority decides which pages matter most; the per-host queue decides when each may be fetched. Keeping both prevents an important site being hammered. Respect each site's robots rules and wait between requests, often a second or more.

## 3
Allow perhaps one request per second per host, or what the site asks. Ignoring this gets the crawler blocked and can harm small sites.

## 4
Fetching and parsing are separate stages joined by a queue, so slow parsing does not stall downloads. Store the raw page so it can be re-parsed. Extracted links are normalised and checked against those already seen, commonly with a Bloom filter.

## 5
`HTTP://Site.com/a?utm=1` and `http://site.com/a` may be one page. The Bloom filter says “definitely new” cheaply; a fingerprint such as SimHash catches copies under different addresses.

## 6
A calendar can link to the next month for ever. Cap depth and pages per host, and schedule a news home page hourly but an old article monthly.

## 7
Cache the rules for about a day. A server error on robots.txt should be treated as a reason to pause, not as permission to crawl everything.

## 8
All URLs of a host go to the same machine, so politeness needs only a local timer. When machines change, consistent hashing moves few hosts.
