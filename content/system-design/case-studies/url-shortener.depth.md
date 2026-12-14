## Decisions and trade-offs

- **301 or 302:** a permanent redirect is cached by browsers and saves load; a temporary one lets you count clicks and change or disable a link.
- **Random or counter-based codes:** random codes are hard to guess and need a collision check; a counter never collides and is enumerable unless scrambled.
- **Cache size:** link popularity is very skewed, so a small cache serves most reads.

## In production

The main risk is abuse: shorteners are used to hide phishing and malware. Check destinations against threat lists, rate-limit creation, and make disabling a link take effect quickly, which argues against long browser caching. Count clicks asynchronously so analytics cannot slow redirects. Alert on redirect latency and error rate, and on a single link's sudden traffic.
