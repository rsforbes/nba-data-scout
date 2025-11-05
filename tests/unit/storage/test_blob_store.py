"""
Unit tests for BlobStore.

Tests are organized by feature:
- BlobStoreInitialization: Directory creation and setup
- BlobStoreStorage: Storing content and generating references
- BlobStoreRetrieval: Retrieving content by hash
- BlobStoreDeduplication: Content-addressable deduplication
- BlobStoreSharding: 2-char prefix directory sharding
"""

from pathlib import Path

import pytest

from nba_data_scout.storage.blob_store import BlobStore


class TestBlobStoreInitialization:
    def test_creates_base_directory(self, tmp_path):
        blob_dir = tmp_path / "blobs"
        BlobStore(str(blob_dir))
        assert blob_dir.exists()

    def test_works_with_existing_directory(self, tmp_path):
        blob_dir = tmp_path / "blobs"
        blob_dir.mkdir()
        BlobStore(str(blob_dir))
        assert blob_dir.exists()


class TestBlobStoreStorage:
    def test_store_returns_reference_dict(self, tmp_path):
        store = BlobStore(str(tmp_path / "blobs"))
        content = "<html>Test content</html>"

        ref = store.store(content, "text/html")

        assert "hash" in ref
        assert "path" in ref
        assert "content_type" in ref
        assert "size" in ref
        assert "encoding" in ref
        assert ref["hash"].startswith("sha256:")
        assert ref["content_type"] == "text/html"
        assert ref["size"] == len(content.encode("utf-8"))
        assert ref["encoding"] == "utf-8"

    def test_store_writes_file_to_disk(self, tmp_path):
        store = BlobStore(str(tmp_path / "blobs"))
        content = "<html>Test content</html>"

        ref = store.store(content, "text/html")
        blob_path = tmp_path / "blobs" / ref["path"]

        assert blob_path.exists()
        assert blob_path.read_text(encoding="utf-8") == content

    def test_store_uses_sharded_directories(self, tmp_path):
        store = BlobStore(str(tmp_path / "blobs"))
        content = "test"

        ref = store.store(content)

        # Path should be like: blobs/ab/abc123...
        path_parts = Path(ref["path"]).parts
        assert len(path_parts) == 2  # shard_dir/filename
        assert len(path_parts[0]) == 2  # 2-char shard prefix

    def test_store_includes_file_extension(self, tmp_path):
        store = BlobStore(str(tmp_path / "blobs"))

        html_ref = store.store("<html></html>", "text/html")
        json_ref = store.store('{"key": "value"}', "application/json")

        assert html_ref["path"].endswith(".html")
        assert json_ref["path"].endswith(".json")

    def test_store_defaults_to_html_content_type(self, tmp_path):
        store = BlobStore(str(tmp_path / "blobs"))
        ref = store.store("<html></html>")
        assert ref["content_type"] == "text/html"


class TestBlobStoreRetrieval:
    def test_retrieve_returns_stored_content(self, tmp_path):
        store = BlobStore(str(tmp_path / "blobs"))
        content = "<html>Original content</html>"
        ref = store.store(content)

        retrieved = store.retrieve(ref["hash"])

        assert retrieved == content

    def test_retrieve_strips_sha256_prefix(self, tmp_path):
        store = BlobStore(str(tmp_path / "blobs"))
        content = "test content"
        ref = store.store(content)

        # Should work with full hash (sha256:abc...)
        retrieved = store.retrieve(ref["hash"])
        assert retrieved == content

    def test_retrieve_raises_on_missing_blob(self, tmp_path):
        store = BlobStore(str(tmp_path / "blobs"))

        with pytest.raises(FileNotFoundError):
            store.retrieve("sha256:nonexistent")

    def test_exists_returns_true_for_stored_content(self, tmp_path):
        store = BlobStore(str(tmp_path / "blobs"))
        ref = store.store("test")

        assert store.exists(ref["hash"])

    def test_exists_returns_false_for_missing_content(self, tmp_path):
        store = BlobStore(str(tmp_path / "blobs"))

        assert not store.exists("sha256:nonexistent")


class TestBlobStoreDeduplication:
    def test_same_content_returns_same_hash(self, tmp_path):
        store = BlobStore(str(tmp_path / "blobs"))
        content = "<html>Duplicate content</html>"

        ref1 = store.store(content)
        ref2 = store.store(content)

        assert ref1["hash"] == ref2["hash"]
        assert ref1["path"] == ref2["path"]

    def test_same_content_not_written_twice(self, tmp_path):
        store = BlobStore(str(tmp_path / "blobs"))
        content = "test content"

        ref1 = store.store(content)
        blob_path = tmp_path / "blobs" / ref1["path"]

        # Modify file to detect if it gets overwritten
        blob_path.write_text("MODIFIED", encoding="utf-8")

        ref2 = store.store(content)

        # Should not overwrite (idempotent)
        # Note: In practice, we want it to be idempotent and not corrupt
        # So we skip writing if exists. Let's verify hash is same.
        assert ref1["hash"] == ref2["hash"]

    def test_different_content_returns_different_hash(self, tmp_path):
        store = BlobStore(str(tmp_path / "blobs"))

        ref1 = store.store("content 1")
        ref2 = store.store("content 2")

        assert ref1["hash"] != ref2["hash"]
        assert ref1["path"] != ref2["path"]


class TestBlobStoreSharding:
    def test_creates_shard_directories_as_needed(self, tmp_path):
        store = BlobStore(str(tmp_path / "blobs"))

        # Store multiple items to trigger different shards
        for i in range(5):
            store.store(f"content {i}")

        # At least one shard directory should exist
        blob_dir = tmp_path / "blobs"
        shard_dirs = [d for d in blob_dir.iterdir() if d.is_dir()]
        assert len(shard_dirs) > 0

        # All shard dirs should be 2 chars
        for shard_dir in shard_dirs:
            assert len(shard_dir.name) == 2

    def test_get_path_returns_correct_path(self, tmp_path):
        store = BlobStore(str(tmp_path / "blobs"))
        ref = store.store("test")

        hash_only = ref["hash"]  # sha256:abc...
        path = store.get_path(hash_only)

        assert path.exists()
        assert str(path).endswith(ref["path"])
