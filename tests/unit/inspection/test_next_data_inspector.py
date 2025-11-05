"""Unit tests for NextDataInspector.

Tests are organized by feature area:

- TestNextDataInspectorInterface: Basic interface and setup
- TestInspectNextData: Unit tests for inspect_next_data method
- TestNextDataInspectorEventPublishing: Event publishing behavior
- TestNextDataInspectorBlobStorage: BlobStore integration
"""

import json

from bs4 import BeautifulSoup

from nba_data_scout.storage.blob_store import BlobStore
from tests.fakes.fake_event_log import FakeEventLog


class TestNextDataInspectorInterface:
    """Test NextDataInspector interface and setup."""

    def test_can_be_instantiated(self):
        """NextDataInspector can be instantiated with event_log."""
        from nba_data_scout.inspection.next_data_inspector import NextDataInspector

        log = FakeEventLog()
        inspector = NextDataInspector(log)
        assert inspector is not None

    def test_subscribes_to_dom_loaded(self):
        """NextDataInspector subscribes to dom.loaded events."""
        from nba_data_scout.inspection.next_data_inspector import NextDataInspector

        log = FakeEventLog()
        _ = NextDataInspector(log)

        assert "dom.loaded" in log.subscribers
        assert len(log.subscribers["dom.loaded"]) >= 1

    def test_stores_event_log_reference(self):
        """NextDataInspector stores reference to event log."""
        from nba_data_scout.inspection.next_data_inspector import NextDataInspector

        log = FakeEventLog()
        inspector = NextDataInspector(log)
        assert inspector.log is log


class TestInspectNextData:
    """Unit tests for inspect_next_data method."""

    def test_extracts_next_data_from_script_tag(self):
        """Extracts __NEXT_DATA__ from script tag."""
        from nba_data_scout.inspection.next_data_inspector import NextDataInspector

        log = FakeEventLog()
        inspector = NextDataInspector(log)

        next_data = {"props": {"pageProps": {"data": "test"}}}
        html = (
            f'<script id="__NEXT_DATA__" type="application/json">'
            f"{json.dumps(next_data)}</script>"
        )
        soup = BeautifulSoup(html, "html.parser")

        inspector.inspect(soup, "https://www.nba.com/game/test")

        events = [e for e in log.events if e.event_type == "next_data.discovered"]
        assert len(events) == 1
        assert events[0].data["url"] == "https://www.nba.com/game/test"
        assert events[0].data["data"] == next_data

    def test_skips_page_without_next_data(self):
        """Skips pages without __NEXT_DATA__ tag."""
        from nba_data_scout.inspection.next_data_inspector import NextDataInspector

        log = FakeEventLog()
        inspector = NextDataInspector(log)

        html = "<html><body>No Next.js data here</body></html>"
        soup = BeautifulSoup(html, "html.parser")

        inspector.inspect(soup, "https://www.nba.com")

        events = [e for e in log.events if e.event_type == "next_data.discovered"]
        assert len(events) == 0

    def test_handles_malformed_json(self):
        """Publishes parse_failed event for malformed JSON."""
        from nba_data_scout.inspection.next_data_inspector import (
            NextDataInspector,
        )

        log = FakeEventLog()
        inspector = NextDataInspector(log)

        html = (
            '<script id="__NEXT_DATA__" type="application/json">'
            "{invalid json}</script>"
        )
        soup = BeautifulSoup(html, "html.parser")

        inspector.inspect(soup, "https://www.nba.com/game/test")

        events = [e for e in log.events if e.event_type == "next_data.parse_failed"]
        assert len(events) == 1
        assert events[0].data["url"] == "https://www.nba.com/game/test"
        assert "error" in events[0].data

    def test_handles_empty_script_tag(self):
        """Handles empty __NEXT_DATA__ script tag."""
        from nba_data_scout.inspection.next_data_inspector import NextDataInspector

        log = FakeEventLog()
        inspector = NextDataInspector(log)

        html = '<script id="__NEXT_DATA__" type="application/json"></script>'
        soup = BeautifulSoup(html, "html.parser")

        inspector.inspect(soup, "https://www.nba.com/game/test")

        # Should publish parse_failed for empty content
        events = [e for e in log.events if e.event_type == "next_data.parse_failed"]
        assert len(events) == 1

    def test_handles_multiple_next_data_blocks(self):
        """Handles multiple __NEXT_DATA__ blocks on one page."""
        from nba_data_scout.inspection.next_data_inspector import NextDataInspector

        log = FakeEventLog()
        inspector = NextDataInspector(log)

        next_data_1 = {"props": {"page": "1"}}
        next_data_2 = {"props": {"page": "2"}}
        html = (
            f'<script id="__NEXT_DATA__" type="application/json">'
            f"{json.dumps(next_data_1)}</script>"
            f'<script id="__NEXT_DATA__" type="application/json">'
            f"{json.dumps(next_data_2)}</script>"
        )
        soup = BeautifulSoup(html, "html.parser")

        inspector.inspect(soup, "https://www.nba.com/game/test")

        events = [e for e in log.events if e.event_type == "next_data.discovered"]
        assert len(events) == 2
        assert events[0].data["data"] == next_data_1
        assert events[1].data["data"] == next_data_2


class TestNextDataInspectorEventPublishing:
    """Test NextDataInspector event publishing behavior."""

    def test_publishes_next_data_discovered_events(self):
        """Publishes next_data.discovered events when data found."""
        from nba_data_scout.inspection.next_data_inspector import (
            NextDataInspector,
        )

        log = FakeEventLog()
        _ = NextDataInspector(log)

        next_data = {"props": {"test": "data"}}
        html = (
            f'<script id="__NEXT_DATA__" type="application/json">'
            f"{json.dumps(next_data)}</script>"
        )
        log.append("dom.loaded", {"url": "https://www.nba.com", "html": html})

        events = [e for e in log.events if e.event_type == "next_data.discovered"]
        assert len(events) == 1

    def test_event_contains_required_fields(self):
        """next_data.discovered events contain url and data or data_ref fields."""
        from nba_data_scout.inspection.next_data_inspector import (
            NextDataInspector,
        )

        log = FakeEventLog()
        _ = NextDataInspector(log)

        next_data = {"props": {"test": "data"}}
        html = (
            f'<script id="__NEXT_DATA__" type="application/json">'
            f"{json.dumps(next_data)}</script>"
        )
        log.append("dom.loaded", {"url": "https://www.nba.com", "html": html})

        event = [e for e in log.events if e.event_type == "next_data.discovered"][0]
        assert "url" in event.data
        assert "json_length" in event.data
        # Should have either data (inline) or data_ref (blob)
        assert "data" in event.data or "data_ref" in event.data

    def test_publishes_parse_failed_on_error(self):
        """Publishes next_data.parse_failed events on JSON parse errors."""
        from nba_data_scout.inspection.next_data_inspector import NextDataInspector

        log = FakeEventLog()
        _ = NextDataInspector(log)

        html = '<script id="__NEXT_DATA__" type="application/json">{bad json}</script>'
        log.append("dom.loaded", {"url": "https://www.nba.com", "html": html})

        events = [e for e in log.events if e.event_type == "next_data.parse_failed"]
        assert len(events) == 1
        assert "url" in events[0].data
        assert "error" in events[0].data


class TestNextDataInspectorBlobStorage:
    """Test NextDataInspector integration with BlobStore."""

    def test_small_json_stored_inline(self):
        """Small JSON (<4KB) is stored inline without blob_store."""
        from nba_data_scout.inspection.next_data_inspector import NextDataInspector

        log = FakeEventLog()
        inspector = NextDataInspector(log)

        next_data = {"props": {"small": "data"}}
        html = (
            f'<script id="__NEXT_DATA__" type="application/json">'
            f"{json.dumps(next_data)}</script>"
        )
        soup = BeautifulSoup(html, "html.parser")

        inspector.inspect(soup, "https://www.nba.com")

        events = [e for e in log.events if e.event_type == "next_data.discovered"]
        assert len(events) == 1
        assert "data" in events[0].data  # Inline
        assert "data_ref" not in events[0].data
        assert events[0].data["data"] == next_data

    def test_large_json_stored_in_blob(self, tmp_path):
        """Large JSON (>4KB) is stored in blob_store with reference."""
        from nba_data_scout.inspection.next_data_inspector import NextDataInspector

        log = FakeEventLog()
        blob_store = BlobStore(str(tmp_path / "blobs"))
        inspector = NextDataInspector(log, blob_store)

        # Create large JSON (>4KB)
        large_data = {"props": {"data": "x" * 5000}}
        html = (
            f'<script id="__NEXT_DATA__" type="application/json">'
            f"{json.dumps(large_data)}</script>"
        )
        soup = BeautifulSoup(html, "html.parser")

        inspector.inspect(soup, "https://www.nba.com")

        events = [e for e in log.events if e.event_type == "next_data.discovered"]
        assert len(events) == 1
        assert "data_ref" in events[0].data  # Blob reference
        assert "data" not in events[0].data  # NOT inline
        assert events[0].data["json_length"] > 4096

        # Verify reference structure
        ref = events[0].data["data_ref"]
        assert "hash" in ref
        assert "path" in ref
        assert "content_type" in ref
        assert ref["content_type"] == "application/json"

        # Verify can retrieve
        json_content = blob_store.retrieve(ref["hash"])
        retrieved_data = json.loads(json_content)
        assert retrieved_data == large_data

    def test_without_blob_store_stores_inline(self):
        """Without blob_store, even large JSON is stored inline."""
        from nba_data_scout.inspection.next_data_inspector import NextDataInspector

        log = FakeEventLog()
        inspector = NextDataInspector(log)  # No blob_store

        # Create large JSON (>4KB)
        large_data = {"props": {"data": "x" * 5000}}
        html = (
            f'<script id="__NEXT_DATA__" type="application/json">'
            f"{json.dumps(large_data)}</script>"
        )
        soup = BeautifulSoup(html, "html.parser")

        inspector.inspect(soup, "https://www.nba.com")

        events = [e for e in log.events if e.event_type == "next_data.discovered"]
        assert len(events) == 1
        assert "data" in events[0].data  # Inline (no blob_store available)
        assert "data_ref" not in events[0].data
        assert events[0].data["data"] == large_data

    def test_has_blob_threshold_constant(self):
        """NextDataInspector defines BLOB_THRESHOLD constant."""
        from nba_data_scout.inspection.next_data_inspector import NextDataInspector

        assert hasattr(NextDataInspector, "BLOB_THRESHOLD")
        assert NextDataInspector.BLOB_THRESHOLD == 4096  # 4KB
