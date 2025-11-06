# Examples

Working examples demonstrating the event-driven crawler architecture. Each example includes detailed docstrings and inline comments.

## Simple API (Recommended)

**scout_example.py** - Simple crawling with Scout orchestrator
- Scout automatically wires all components together
- Minimal configuration via ScoutConfig
- Recommended for most use cases

## Available Examples

### Getting Started
1. **scout_example.py** - Simple crawling with Scout orchestrator (START HERE)
2. **basic_crawl.py** - Basic crawling with event subscription and replay

### Advanced - Manual Component Wiring
3. **blob_storage_example.py** - Content-addressable storage for large HTML/JSON
4. **html_link_example.py** - Link discovery from HTML tags (HTMLLinkInspector)
5. **javascript_link_example.py** - Link discovery from JavaScript code (JavaScriptInspector)
6. **next_data_example.py** - Extract __NEXT_DATA__ from Next.js pages
7. **url_classifier_example.py** - URL classification with configuration-based rules (URLClassifier)

## Key Concepts

### Blob Storage

All examples use `BlobStore` for efficient storage of large content:
- **Content-addressable**: SHA256 hashing for automatic deduplication
- **Smart threshold**: Content >4KB stored externally, small content inline
- **Event references**: Events contain `html_ref` (pointer) instead of full content
- **Transparent retrieval**: Inspectors automatically handle blob vs inline

```python
from nba_data_scout.storage.blob_store import BlobStore

blob_store = BlobStore("examples/output/blobs")
engine = PlaywrightEngine(event_log, blob_store)  # Pass to engine
inspector = HTMLLinkInspector(event_log, blob_store)  # Pass to inspectors
```

### Alternative Approaches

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
