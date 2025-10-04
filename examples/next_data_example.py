"""Example: Extract __NEXT_DATA__ from NBA.com game page.

This example demonstrates:
1. Fetching HTML from an NBA game page
2. Parsing the HTML to extract __NEXT_DATA__
3. Displaying the discovered data structure

Example URL: https://www.nba.com/game/mel-vs-nop-0012500009
"""

import json
from pathlib import Path
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from nba_data_scout.event_log.file_event_log import FileEventLog
from nba_data_scout.inspection.next_data_inspector import NextDataInspector


def main():
    """Extract and display __NEXT_DATA__ from an NBA game page."""
    # URL provided by user - NBA game between Melbourne and New Orleans
    url = "https://www.nba.com/game/mel-vs-nop-0012500009"

    print(f"Fetching: {url}\n")

    # Fetch HTML (using urllib to avoid adding requests dependency)
    req = Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urlopen(req) as response:
        html = response.read().decode("utf-8")

    # Set up event log and inspector
    log_file = Path(__file__).parent / "output" / "next_data_example.jsonl"
    log = FileEventLog(str(log_file))
    inspector = NextDataInspector(log)

    # Trigger inspection by publishing dom.loaded event
    log.append("dom.loaded", {"url": url, "html": html})

    # Display results (replay events from file)
    next_data_events = [e for e in log.replay(["next_data.discovered"])]
    parse_failed_events = [e for e in log.replay(["next_data.parse_failed"])]

    if next_data_events:
        event = next_data_events[0]
        data = event.data["data"]

        print("✅ Successfully extracted __NEXT_DATA__\n")
        print(f"Data structure keys: {list(data.keys())}\n")

        # Display some interesting parts of the data
        if "props" in data:
            props = data["props"]
            print(f"Props keys: {list(props.keys())}\n")

            if "pageProps" in props:
                page_props = props["pageProps"]
                print(f"Page props keys: {list(page_props.keys())}\n")

        print(f"Full data preview (first 500 chars):")
        print(json.dumps(data, indent=2)[:500])
        print("...\n")

    elif parse_failed_events:
        event = parse_failed_events[0]
        print(f"❌ Failed to parse __NEXT_DATA__: {event.data['error']}")

    else:
        print("⚠️  No __NEXT_DATA__ found on page")


if __name__ == "__main__":
    main()
