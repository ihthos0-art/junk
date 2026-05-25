"""ViralFlow caching infrastructure.

Provides two storage backends:

1. **SQLite cache** — structured key/value pairs with TTL-based expiration.
   Used for trend data, sound metadata, video attributes, and deduplication.

2. **JSON file snapshots** — gzip-compressed raw HTML snapshots keyed by URL
   hash and calendar date. Deduplicates identical URLs scraped on the same day.

Thread-safety is enforced via a ``threading.RLock`` around all SQLite and
filesystem operations. The module uses *synchronous* ``sqlite3`` (not
``aiosqlite``) to keep the public API simple and avoid forcing ``async``
up the call-stack. Blocking I/O is acceptable because scrapers already run in
thread/process pools and the cache calls are fast (local disk + small blobs).

Usage::

    from workflow.core.cache import CacheManager
    from workflow.config import CONFIG

    cache = CacheManager()
    cache.set("trend:uk:fashion", {"videos": [...]}, ttl_hours=6)
    data = cache.get("trend:uk:fashion")

    snap_path = cache.save_snapshot("https://tiktok.com/...", html_text)
    html = cache.load_snapshot("https://tiktok.com/...", max_age_hours=24)
"""

from __future__ import annotations

import gzip
import hashlib
import json
import sqlite3
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from workflow.config import CONFIG


class CacheManager:
    """Unified cache manager for ViralFlow.

    Parameters
    ----------
    db_path:
        Path to the SQLite database. Defaults to
        ``CONFIG.viral_patterns_db`` so that cached trends and viral
        patterns live in the same file, simplifying backups and analytics.
    """

    # ------------------------------------------------------------------ #
    # Schema
    # ------------------------------------------------------------------ #
    _SCHEMA = """
    CREATE TABLE IF NOT EXISTS cache (
        key TEXT PRIMARY KEY,
        namespace TEXT DEFAULT 'default' NOT NULL,
        value TEXT NOT NULL,               -- JSON serialized
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
        expires_at TIMESTAMP
    );
    CREATE INDEX IF NOT EXISTS idx_cache_ns     ON cache(namespace);
    CREATE INDEX IF NOT EXISTS idx_cache_expires ON cache(expires_at);
    """

    # ------------------------------------------------------------------ #
    # Construction
    # ------------------------------------------------------------------ #
    def __init__(self, db_path: Path | None = None) -> None:
        self._db_path: Path = db_path or CONFIG.viral_patterns_db
        self._cache_dir: Path = CONFIG.cache_dir
        self._lock = threading.RLock()

        # Ensure filesystem directories exist
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._cache_dir.mkdir(parents=True, exist_ok=True)

        # Initialise schema
        with self._lock:
            self._ensure_table()

    # ------------------------------------------------------------------ #
    # SQLite helpers
    # ------------------------------------------------------------------ #
    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(
            self._db_path,
            timeout=10.0,
            isolation_level=None,          # autocommit mode
            check_same_thread=False,        # we use RLock manually
        )
        conn.row_factory = sqlite3.Row
        return conn

    def _ensure_table(self) -> None:
        with self._connect() as conn:
            conn.executescript(self._SCHEMA)

    @staticmethod
    def _now() -> datetime:
        """Return timezone-aware UTC now."""
        return datetime.now(timezone.utc)

    @staticmethod
    def _to_iso(dt: datetime) -> str:
        return dt.isoformat()

    @staticmethod
    def _from_iso(s: str) -> datetime:
        # Python 3.11+ handles Z suffix; for 3.10 compatibility strip it
        s = s.replace("Z", "+00:00")
        return datetime.fromisoformat(s)

    # ------------------------------------------------------------------ #
    # Public API — structured SQLite cache
    # ------------------------------------------------------------------ #
    def get(self, key: str, namespace: str = "default") -> dict[str, Any] | None:
        """Retrieve a cached JSON value if it exists and has not expired.

        Parameters
        ----------
        key:
            Cache key (unique within *namespace*).
        namespace:
            Logical grouping — e.g. ``"trends"``, ``"sounds"``, ``"videos"``.

        Returns
        -------
        The deserialized dict, or ``None`` when missing or expired.
        """
        with self._lock:
            with self._connect() as conn:
                row = conn.execute(
                    "SELECT value, expires_at FROM cache WHERE key = ? AND namespace = ?",
                    (key, namespace),
                ).fetchone()

        if row is None:
            return None

        expires_at = row["expires_at"]
        if expires_at is not None:
            if self._now() >= self._from_iso(expires_at):
                # Lazy eviction
                self.delete(key, namespace)
                return None

        return json.loads(row["value"])

    def set(
        self,
        key: str,
        value: dict[str, Any],
        namespace: str = "default",
        ttl_hours: int = 24,
    ) -> None:
        """Store a JSON-serializable dict with optional TTL.

        Parameters
        ----------
        key:
            Cache key.
        value:
            Must be JSON-serializable (``dict``).
        namespace:
            Logical grouping.
        ttl_hours:
            Hours until expiration. Use ``0`` or negative for *no*
            expiration (persist until explicit deletion).
        """
        now = self._now()
        expires_at = (now + timedelta(hours=ttl_hours)) if ttl_hours > 0 else None
        payload = json.dumps(value, separators=(",", ":"), ensure_ascii=False)

        with self._lock:
            with self._connect() as conn:
                conn.execute(
                    """
                    INSERT INTO cache(key, namespace, value, created_at, expires_at)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(key) DO UPDATE SET
                        namespace = excluded.namespace,
                        value = excluded.value,
                        created_at = excluded.created_at,
                        expires_at = excluded.expires_at
                    """,
                    (
                        key,
                        namespace,
                        payload,
                        self._to_iso(now),
                        self._to_iso(expires_at) if expires_at else None,
                    ),
                )

    def delete(self, key: str, namespace: str = "default") -> None:
        """Remove a single key from the cache."""
        with self._lock:
            with self._connect() as conn:
                conn.execute(
                    "DELETE FROM cache WHERE key = ? AND namespace = ?",
                    (key, namespace),
                )

    def clear_expired(self, namespace: str = "default") -> int:
        """Delete all entries whose ``expires_at`` has passed.

        Returns
        -------
        Number of rows removed.
        """
        with self._lock:
            with self._connect() as conn:
                cur = conn.execute(
                    "DELETE FROM cache WHERE namespace = ? AND expires_at < ?",
                    (namespace, self._to_iso(self._now())),
                )
                return cur.rowcount

    def clear_namespace(self, namespace: str = "default") -> int:
        """Delete every key in a namespace.

        Returns
        -------
        Number of rows removed.
        """
        with self._lock:
            with self._connect() as conn:
                cur = conn.execute(
                    "DELETE FROM cache WHERE namespace = ?",
                    (namespace,),
                )
                return cur.rowcount

    def keys(self, namespace: str = "default") -> list[str]:
        """Return all non-expired keys in a namespace."""
        now_iso = self._to_iso(self._now())
        with self._lock:
            with self._connect() as conn:
                rows = conn.execute(
                    """
                    SELECT key FROM cache
                    WHERE namespace = ?
                      AND (expires_at IS NULL OR expires_at > ?)
                    ORDER BY created_at DESC
                    """,
                    (namespace, now_iso),
                ).fetchall()
        return [r["key"] for r in rows]

    # ------------------------------------------------------------------ #
    # Public API — raw HTML snapshots (gzip-compressed JSON files)
    # ------------------------------------------------------------------ #
    def snapshot_path(self, url: str) -> Path:
        """Return the deterministic filesystem path for a URL snapshot.

        The path follows ``{cache_dir}/{YYYY-MM-DD}/{url_hash}.html.gz``
        so that the same URL on the same day maps to exactly one file.
        """
        today = self._now().strftime("%Y-%m-%d")
        url_hash = hashlib.sha256(url.encode("utf-8")).hexdigest()
        return self._cache_dir / today / f"{url_hash}.html.gz"

    def save_snapshot(self, url: str, html: str) -> Path:
        """Write a gzip-compressed HTML snapshot to disk.

        If a snapshot for the same URL already exists today it is
        overwritten with the fresh content.

        Parameters
        ----------
        url:
            Original request URL (used for hashing and deduplication).
        html:
            Raw HTML string.

        Returns
        -------
        Absolute path to the written ``.html.gz`` file.
        """
        path = self.snapshot_path(url)
        path.parent.mkdir(parents=True, exist_ok=True)

        payload = html.encode("utf-8")
        with self._lock:
            with gzip.open(path, "wb", compresslevel=6) as fh:
                fh.write(payload)

        return path.resolve()

    def load_snapshot(self, url: str, max_age_hours: int = 24) -> str | None:
        """Load a cached HTML snapshot if it exists and is fresh enough.

        Parameters
        ----------
        url:
            Original request URL.
        max_age_hours:
            Maximum age since the snapshot was written. The file mtime
            is compared against ``now - max_age_hours``.

        Returns
        -------
        Decompressed HTML string, or ``None`` when missing or stale.
        """
        path = self.snapshot_path(url)
        if not path.exists():
            return None

        # Check mtime against max_age_hours
        mtime = datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc)
        if self._now() - mtime > timedelta(hours=max_age_hours):
            return None

        with self._lock:
            with gzip.open(path, "rb") as fh:
                raw = fh.read()

        return raw.decode("utf-8")

    def delete_snapshot(self, url: str) -> bool:
        """Remove a snapshot for *today*.

        Returns
        -------
        ``True`` if a file was deleted.
        """
        path = self.snapshot_path(url)
        if not path.exists():
            return False
        path.unlink()
        return True

    def prune_snapshots(self, keep_days: int = 7) -> int:
        """Remove snapshot directories older than *keep_days*.

        Returns
        -------
        Number of directories removed.
        """
        cutoff = self._now() - timedelta(days=keep_days)
        removed = 0
        with self._lock:
            for child in self._cache_dir.iterdir():
                if not child.is_dir():
                    continue
                try:
                    child_date = datetime.strptime(child.name, "%Y-%m-%d").replace(
                        tzinfo=timezone.utc
                    )
                except ValueError:
                    continue
                if child_date < cutoff:
                    import shutil

                    shutil.rmtree(child)
                    removed += 1
        return removed
