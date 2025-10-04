# Examples

Working examples demonstrating the event-driven crawler architecture. Each example includes detailed docstrings and inline comments.

## Alternative Approaches

All examples use `PlaywrightEngine` for browser-based crawling. For simpler use cases, you can fetch HTML directly with `urllib` or `requests` and manually publish `dom.loaded` events:

```python
from urllib.request import Request, urlopen

# Fetch HTML without a browser
req = Request(url, headers={"User-Agent": "Mozilla/5.0"})
with urlopen(req) as response:
    html = response.read().decode("utf-8")

# Manually publish dom.loaded event for inspectors to process
event_log.append("dom.loaded", {"url": url, "html": html})
```

This approach is faster and lighter but doesn't support JavaScript rendering or network interception.
