### What this is about
An answer engine searches the web, reads pages and writes a cited answer. Two things can go badly wrong: claiming what the page does not say, and fetching a URL that points inside your own network.

### What you need to know
- A citation is only useful if the cited page supports the sentence. Numbers are the easy part to check.
- **SSRF** (server-side request forgery): tricking a server into calling internal addresses.
- A harmless-looking host name can **resolve** to a private IP.
- `ipaddress.ip_address(a).is_global` is True only for public addresses.

### What you'll do
Run the first cell for three pages, one of them hostile. Then do both tasks.

## Task 1
Write `verify(answer, pages)`. Each sentence in `answer` is followed by a citation, such as `It opened in 1998 [b.example].`

Keep a sentence only if the cited page is in `pages` and contains every number in the sentence.

**Return** the kept ones as `"sentence [source]"` (no full stop) joined by spaces, or `"I could not verify an answer."`.

## Task 2
Write `safe(url, resolve)`, where `resolve(host)` returns a list of IP strings.

True only for `http` or `https` URLs with a host whose addresses (the host itself if it is an IP) are **all** public. No addresses means False.
