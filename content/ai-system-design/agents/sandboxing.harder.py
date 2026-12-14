# %% [task] Harder: an allow-list that cannot be tricked
# Write `allowed(url, hosts)`: True only for `https` URLs whose host is exactly in `hosts`, on the default
# port or 443, with no user name in the URL.
# %% [starter]
def allowed(url, hosts):
    return any(h in url for h in hosts)
# %% [solution]
from urllib.parse import urlsplit

def allowed(url, hosts):
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        return False
    return (parts.scheme == "https" and parts.hostname in hosts and port in (None, 443)
            and parts.username is None and parts.password is None)
# %% [check]
H = {"api.example.com"}
assert allowed("https://api.example.com/v1?x=1", H)
assert allowed("https://API.example.com:443/", H)
for bad in ["http://api.example.com/", "https://api.example.com.evil.io/", "https://evil.io/?u=api.example.com",
            "https://api.example.com@evil.io/", "https://api.example.com:8080/", "https://x:y@api.example.com/",
            "file:///etc/passwd", "https://api.example.com:99999/"]:
    assert not allowed(bad, H), bad
