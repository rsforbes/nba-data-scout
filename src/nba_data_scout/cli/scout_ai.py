"""Scout AI - AI-powered analysis of crawl results.

Usage:
    scout-ai check                     # Check Ollama connection
    scout-ai pull                      # Pull the LLM model
    scout-ai analyze <events.jsonl>    # Analyze event log
"""

import json
import sys
from pathlib import Path
from typing import Any, Dict, List

from nba_data_scout.ai.analyzer import EventAnalyzer


def load_events(event_log_path: str) -> List[Dict]:
    """Load events from JSONL file.

    Args:
        event_log_path: Path to events.jsonl file

    Returns:
        List of event dictionaries
    """
    events = []
    with open(event_log_path, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                events.append(json.loads(line))
    return events


def check_connection():
    """Check Ollama connection."""
    print("Checking Ollama connection...")

    analyzer = EventAnalyzer()

    if analyzer.check_connection():
        print("✓ Ollama is accessible")
        print(f"  Host: {analyzer.host}")
        print(f"  Model: {analyzer.model}")
        return 0

    print("✗ Cannot connect to Ollama")
    print(f"  Host: {analyzer.host}")
    print("  Make sure Ollama container is running")
    return 1


def pull_model():
    """Pull the LLM model."""
    analyzer = EventAnalyzer()

    if not analyzer.check_connection():
        print("✗ Cannot connect to Ollama")
        print(f"  Host: {analyzer.host}")
        return 1

    print(f"Pulling model: {analyzer.model}")
    print("This may take a few minutes on first run...")

    try:
        analyzer.pull_model()
        print(f"✓ Model {analyzer.model} is ready")
        return 0
    except Exception as e:  # pylint: disable=broad-except
        print(f"✗ Failed to pull model: {e}")
        return 1


# pylint: disable=too-many-branches,too-many-statements
def analyze_events(event_log_path: str):
    """Analyze event log with AI.

    Args:
        event_log_path: Path to events.jsonl file
    """
    print(f"Analyzing event log: {event_log_path}")

    # Check if file exists
    if not Path(event_log_path).exists():
        print(f"✗ File not found: {event_log_path}")
        return 1

    # Load events
    print("Loading events...")
    events = load_events(event_log_path)
    print(f"  Loaded {len(events)} events")

    # Initialize analyzer
    analyzer = EventAnalyzer()

    if not analyzer.check_connection():
        print("✗ Cannot connect to Ollama")
        print(f"  Host: {analyzer.host}")
        print("  Run: scout-ai check")
        return 1

    # Collect events by type
    next_data_events = [
        e for e in events if e.get("event_type") == "next_data.discovered"
    ]
    api_events = [e for e in events if e.get("event_type") == "api.discovered"]
    url_events = [e for e in events if e.get("event_type") == "url.discovered"]

    print("\nEvent summary:")
    print(f"  __NEXT_DATA__ blocks: {len(next_data_events)}")
    print(f"  API endpoints: {len(api_events)}")
    print(f"  URLs discovered: {len(url_events)}")

    insights = {
        "next_data_analysis": [],
        "api_analysis": [],
        "filter_suggestions": None,
        "summary": None,
    }

    # Analyze __NEXT_DATA__ blocks (sample first 5)
    if next_data_events:
        sample_count = min(5, len(next_data_events))
        print(f"\nAnalyzing __NEXT_DATA__ blocks (sample of {sample_count})...")
        for event in next_data_events[:5]:
            data = event.get("data", {}).get("data", {})
            if data:
                try:
                    result = analyzer.categorize_next_data(data)
                    insights["next_data_analysis"].append(
                        {
                            "url": event["data"]["url"],
                            "analysis": result,
                        }
                    )
                    print(f"  ✓ {event['data']['url'][:60]}... → {result['category']}")
                except Exception as e:  # pylint: disable=broad-except
                    print(f"  ✗ Error analyzing event: {e}")

    # Analyze API endpoints (sample first 10)
    if api_events:
        print(f"\nAnalyzing API endpoints (sample of {min(10, len(api_events))})...")
        for event in api_events[:10]:
            url = event.get("data", {}).get("url", "")
            if url:
                try:
                    result = analyzer.categorize_api(url)
                    insights["api_analysis"].append(
                        {
                            "url": url,
                            "analysis": result,
                        }
                    )
                    print(f"  ✓ {url[:60]}... → {result['category']}")
                except Exception as e:  # pylint: disable=broad-except
                    print(f"  ✗ Error analyzing event: {e}")

    # Suggest filter patterns
    if url_events:
        print(f"\nGenerating filter pattern suggestions from {len(url_events)} URLs...")
        urls = [
            e.get("data", {}).get("url", "")
            for e in url_events
            if e.get("data", {}).get("url")
        ]
        try:
            result = analyzer.suggest_filters(urls)
            insights["filter_suggestions"] = result
            print(f"  ✓ Generated {len(result.get('patterns', []))} filter suggestions")
        except Exception as e:  # pylint: disable=broad-except
            print(f"  ✗ Error generating suggestions: {e}")

    # Generate summary
    print("\nGenerating discovery summary...")
    stats = {
        "total_events": len(events),
        "next_data_blocks": len(next_data_events),
        "api_endpoints": len(api_events),
        "urls_discovered": len(url_events),
    }
    sample_urls = [e.get("data", {}).get("url", "") for e in url_events[:20]]
    try:
        result = analyzer.summarize_discoveries(stats, sample_urls)
        insights["summary"] = result
        print("  ✓ Summary generated")
    except Exception as e:  # pylint: disable=broad-except
        print(f"  ✗ Error generating summary: {e}")

    # Write insights to file
    output_path = event_log_path.replace(".jsonl", "_insights.json")
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(insights, f, indent=2)

    print(f"\n✓ Analysis complete: {output_path}")

    # Print summary if available
    summary: Dict[str, Any] = insights.get("summary")  # type: ignore
    if summary:
        print("\n=== Summary ===")
        if "key_findings" in summary:
            print("\nKey Findings:")
            for finding in summary["key_findings"]:
                print(f"  • {finding}")
        if "recommended_next_steps" in summary:
            print("\nRecommended Next Steps:")
            for step in summary["recommended_next_steps"]:
                print(f"  • {step}")

    return 0


def main():
    """Main CLI entry point."""
    if len(sys.argv) < 2:
        print(__doc__)
        return 1

    command = sys.argv[1]

    if command == "check":
        return check_connection()

    if command == "pull":
        return pull_model()

    if command == "analyze":
        if len(sys.argv) < 3:
            print("Usage: scout-ai analyze <events.jsonl>")
            return 1
        return analyze_events(sys.argv[2])

    print(f"Unknown command: {command}")
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main())
