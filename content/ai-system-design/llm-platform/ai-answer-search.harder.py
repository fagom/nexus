# %% [task] Harder: never fetch the internal network
# Write `safe(url, resolve)`: True only for http or https URLs whose host resolves (via `resolve(host)`,
# a list of IP strings, empty if unknown) exclusively to public addresses. Use `ipaddress`.
# %% [starter]
def safe(url, resolve):
    return "localhost" not in url and "127.0.0.1" not in url
# %% [solution]
import ipaddress
from urllib.parse import urlsplit

def safe(url, resolve):
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return False
    try:
        addresses = [str(ipaddress.ip_address(parts.hostname))]
    except ValueError:
        addresses = resolve(parts.hostname)
    return bool(addresses) and all(ipaddress.ip_address(a).is_global for a in addresses)
# %% [check]
dns = {"ok.com": ["93.184.216.34"], "sneaky.com": ["93.184.216.34", "10.0.0.5"], "meta.io": ["169.254.169.254"]}
r = lambda h: dns.get(h, [])
assert safe("https://ok.com/a", r) and safe("http://8.8.8.8/", r)
for bad in ["https://sneaky.com", "http://meta.io", "http://10.1.2.3/", "http://[::1]/", "http://unknown.host/",
            "file:///etc/passwd", "ftp://ok.com", "http://192.168.1.1", "https://"]:
    assert not safe(bad, r), bad
