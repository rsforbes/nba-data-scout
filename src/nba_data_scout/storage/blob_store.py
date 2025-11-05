"""Content-addressable blob storage using SHA256 hashing."""

import hashlib
from pathlib import Path
from typing import Dict


class BlobStore:
    """
    Content-addressable storage for large content (HTML, JSON, images).

    Uses SHA256 hashing for:
    - Automatic deduplication (same content = same hash)
    - Immutable storage (hash guarantees integrity)
    - Idempotent writes (safe to store same content multiple times)

    Storage organization:
    - 2-char prefix sharding (prevents filesystem slowdown)
    - Content-based extensions (.html, .json, etc.)
    - Base path: data/blobs/

    Example:
        store = BlobStore("data/blobs")
        ref = store.store("<html>...</html>", "text/html")
        # ref = {
        #     "hash": "sha256:abc123...",
        #     "path": "ab/abc123...def.html",
        #     "content_type": "text/html",
        #     "size": 1234,
        #     "encoding": "utf-8"
        # }

        content = store.retrieve(ref["hash"])
    """

    CONTENT_TYPE_EXTENSIONS = {
        "text/html": ".html",
        "application/json": ".json",
        "text/javascript": ".js",
        "text/css": ".css",
        "image/png": ".png",
        "image/jpeg": ".jpg",
        "image/gif": ".gif",
    }

    def __init__(self, base_path: str):
        """
        Initialize BlobStore.

        Args:
            base_path: Root directory for blob storage (e.g., "data/blobs")
        """
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)

    def store(self, content: str, content_type: str = "text/html") -> Dict[str, any]:
        """
        Store content and return reference metadata.

        This operation is idempotent - storing the same content multiple times
        will return the same hash and not duplicate storage.

        Args:
            content: Content to store
            content_type: MIME type (default: "text/html")

        Returns:
            Reference dict with: hash, path, content_type, size, encoding
        """
        # Calculate hash
        content_bytes = content.encode("utf-8")
        hash_hex = hashlib.sha256(content_bytes).hexdigest()
        hash_with_prefix = f"sha256:{hash_hex}"

        # Determine file extension
        extension = self.CONTENT_TYPE_EXTENSIONS.get(content_type, ".bin")

        # Create sharded path (2-char prefix)
        shard = hash_hex[:2]
        filename = f"{hash_hex}{extension}"
        relative_path = Path(shard) / filename

        # Full filesystem path
        full_path = self.base_path / relative_path

        # Write file (only if doesn't exist - idempotent)
        if not full_path.exists():
            full_path.parent.mkdir(parents=True, exist_ok=True)
            full_path.write_text(content, encoding="utf-8")

        # Return reference
        return {
            "hash": hash_with_prefix,
            "path": str(relative_path),
            "content_type": content_type,
            "size": len(content_bytes),
            "encoding": "utf-8",
        }

    def retrieve(self, hash_str: str) -> str:
        """
        Retrieve content by hash.

        Args:
            hash_str: Hash with or without "sha256:" prefix

        Returns:
            Original content

        Raises:
            FileNotFoundError: If blob doesn't exist
        """
        path = self.get_path(hash_str)
        return path.read_text(encoding="utf-8")

    def exists(self, hash_str: str) -> bool:
        """
        Check if blob exists.

        Args:
            hash_str: Hash with or without "sha256:" prefix

        Returns:
            True if blob exists, False otherwise
        """
        try:
            path = self.get_path(hash_str)
            return path.exists()
        except (ValueError, FileNotFoundError):
            return False

    def get_path(self, hash_str: str) -> Path:
        """
        Get filesystem path for a hash.

        Args:
            hash_str: Hash with or without "sha256:" prefix

        Returns:
            Absolute path to blob file

        Raises:
            FileNotFoundError: If blob doesn't exist
        """
        # Strip "sha256:" prefix if present
        hash_hex = hash_str.replace("sha256:", "")

        # Find file with this hash (any extension)
        shard = hash_hex[:2]
        shard_dir = self.base_path / shard

        if not shard_dir.exists():
            raise FileNotFoundError(f"Blob not found: {hash_str}")

        # Find file starting with hash
        for blob_file in shard_dir.iterdir():
            if blob_file.name.startswith(hash_hex):
                return blob_file

        raise FileNotFoundError(f"Blob not found: {hash_str}")
