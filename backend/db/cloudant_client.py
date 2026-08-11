"""
backend/db/cloudant_client.py
-------------------------------
IBM Cloudant NoSQL database helper.

Responsibilities:
  - Create databases on first run if they don't exist
  - CRUD operations for all 7 Cloudant databases
  - Graceful fallback when Cloudant is unavailable (returns None / empty list)
  - All writes include is_simulated flag propagation from source documents

Usage:
    from db.cloudant_client import CloudantClient, get_cloudant_client
    db = get_cloudant_client()
    doc = db.get_document("fields", "field-bhav-001")
"""

from __future__ import annotations

import logging
import sys
import os
from typing import Any, Optional

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from config import settings

logger = logging.getLogger(__name__)


def _build_client():
    """
    Build the IBM Cloudant client using the ibmcloudant SDK.
    Returns None if credentials are not configured (graceful degradation).
    """
    if not settings.is_cloudant_configured:
        logger.warning(
            "Cloudant credentials not configured. "
            "All DB operations will use in-memory fallback."
        )
        return None

    try:
        from ibmcloudant.cloudant_v1 import CloudantV1
        from ibm_cloud_sdk_core.authenticators import IAMAuthenticator

        authenticator = IAMAuthenticator(settings.CLOUDANT_APIKEY)
        client = CloudantV1(authenticator=authenticator)
        client.set_service_url(settings.CLOUDANT_URL)
        return client
    except ImportError:
        logger.error(
            "ibmcloudant SDK not installed. Run: pip install ibmcloudant"
        )
        return None
    except Exception as exc:
        logger.error("Failed to initialise Cloudant client: %s", exc)
        return None


class CloudantClient:
    """
    High-level Cloudant operations with automatic in-memory fallback.

    When Cloudant is unavailable, results are stored in self._memory_store
    (a dict keyed by database name → dict of doc_id → doc).
    The API layer still works; data just doesn't persist across restarts.
    """

    # Database names defined in config
    ALL_DATABASES: list[str] = [
        settings.DB_FIELDS,
        settings.DB_SENSOR_READINGS,
        settings.DB_SALINITY_REPORTS,
        settings.DB_CROP_RECOMMENDATIONS,
        settings.DB_IRRIGATION_PLANS,
        settings.DB_ALERTS,
        settings.DB_FARMERS,
    ]

    def __init__(self) -> None:
        self._client = _build_client()
        # In-memory store: {db_name: {doc_id: doc_dict}}
        self._memory_store: dict[str, dict[str, dict]] = {
            db: {} for db in self.ALL_DATABASES
        }
        if self._client:
            self._ensure_databases_exist()

    # ── Database setup ────────────────────────────────────────────────────

    def _ensure_databases_exist(self) -> None:
        """Create any missing Cloudant databases on startup."""
        for db_name in self.ALL_DATABASES:
            try:
                self._client.get_database_information(db=db_name).get_result()
                logger.debug("Cloudant DB '%s' already exists.", db_name)
            except Exception:
                try:
                    self._client.put_database(db=db_name).get_result()
                    logger.info("Created Cloudant database: %s", db_name)
                except Exception as exc:
                    logger.error(
                        "Could not create Cloudant database '%s': %s", db_name, exc
                    )

    # ── Read ──────────────────────────────────────────────────────────────

    def get_document(self, db_name: str, doc_id: str) -> Optional[dict]:
        """Return a single Cloudant document by ID, or None if not found."""
        if self._client:
            try:
                return (
                    self._client.get_document(db=db_name, doc_id=doc_id)
                    .get_result()
                )
            except Exception as exc:
                logger.error(
                    "Cloudant get_document failed [%s/%s]: %s", db_name, doc_id, exc
                )
                # Fall through to memory store
        return self._memory_store.get(db_name, {}).get(doc_id)

    def query_documents(
        self,
        db_name: str,
        selector: dict,
        fields: Optional[list[str]] = None,
        limit: int = 100,
        sort: Optional[list[dict]] = None,
    ) -> list[dict]:
        """
        Run a Cloudant Query (Mango) against a database.
        Falls back to an in-memory linear scan if Cloudant is unavailable.
        """
        if self._client:
            try:
                body: dict[str, Any] = {
                    "selector": selector,
                    "limit": limit,
                }
                if fields:
                    body["fields"] = fields
                if sort:
                    body["sort"] = sort
                result = self._client.post_find(
                    db=db_name, selector=selector, limit=limit
                ).get_result()
                return result.get("docs", [])
            except Exception as exc:
                logger.error(
                    "Cloudant query failed [%s]: %s", db_name, exc
                )
                # Fall through to memory scan

        # In-memory fallback: simple equality match on selector keys
        docs = list(self._memory_store.get(db_name, {}).values())
        for key, value in selector.items():
            docs = [d for d in docs if d.get(key) == value]
        return docs[:limit]

    def get_all_documents(self, db_name: str, limit: int = 200) -> list[dict]:
        """Return all documents in a database (up to limit)."""
        if self._client:
            try:
                result = self._client.post_all_docs(
                    db=db_name, include_docs=True, limit=limit
                ).get_result()
                return [row["doc"] for row in result.get("rows", []) if "doc" in row]
            except Exception as exc:
                logger.error(
                    "Cloudant get_all_documents failed [%s]: %s", db_name, exc
                )
        return list(self._memory_store.get(db_name, {}).values())[:limit]

    # ── Write ─────────────────────────────────────────────────────────────

    def upsert_document(self, db_name: str, doc: dict) -> Optional[str]:
        """
        Create or update a document.  Returns the document _id on success.
        If Cloudant is unavailable, saves to the in-memory store.
        """
        doc_id: str = doc.get("_id", "")
        if not doc_id:
            logger.error("upsert_document: document missing '_id' field")
            return None

        if self._client:
            try:
                # Fetch existing _rev to perform an update (not create)
                existing = self.get_document(db_name, doc_id)
                if existing and "_rev" in existing:
                    doc["_rev"] = existing["_rev"]
                self._client.put_document(
                    db=db_name, doc_id=doc_id, document=doc
                ).get_result()
                # Also mirror to memory store for fallback reads
                self._memory_store.setdefault(db_name, {})[doc_id] = doc
                return doc_id
            except Exception as exc:
                logger.error(
                    "Cloudant upsert failed [%s/%s]: %s", db_name, doc_id, exc
                )
                # Fall through to memory-only write

        # Memory-only write
        self._memory_store.setdefault(db_name, {})[doc_id] = doc
        logger.debug("Document stored in memory (Cloudant unavailable): %s/%s", db_name, doc_id)
        return doc_id

    def delete_document(self, db_name: str, doc_id: str) -> bool:
        """Delete a document. Returns True on success."""
        if self._client:
            try:
                existing = self.get_document(db_name, doc_id)
                if existing and "_rev" in existing:
                    self._client.delete_document(
                        db=db_name, doc_id=doc_id, rev=existing["_rev"]
                    ).get_result()
                self._memory_store.get(db_name, {}).pop(doc_id, None)
                return True
            except Exception as exc:
                logger.error(
                    "Cloudant delete failed [%s/%s]: %s", db_name, doc_id, exc
                )
                return False
        # Memory delete
        deleted = doc_id in self._memory_store.get(db_name, {})
        self._memory_store.get(db_name, {}).pop(doc_id, None)
        return deleted

    # ── Convenience helpers ───────────────────────────────────────────────

    def is_available(self) -> bool:
        """Return True if Cloudant client is configured and reachable."""
        if not self._client:
            return False
        try:
            self._client.get_server_information().get_result()
            return True
        except Exception:
            return False

    def seed_document(self, db_name: str, doc: dict) -> None:
        """
        Write a document only if it doesn't already exist.
        Used during demo data seeding so re-runs are idempotent.
        """
        doc_id = doc.get("_id")
        existing = self.get_document(db_name, doc_id)
        if existing is None:
            self.upsert_document(db_name, doc)
            logger.debug("Seeded: %s/%s", db_name, doc_id)
        else:
            logger.debug("Already exists, skipping seed: %s/%s", db_name, doc_id)


# ── Module-level singleton ─────────────────────────────────────────────────

_cloudant_client: Optional[CloudantClient] = None


def get_cloudant_client() -> CloudantClient:
    """Return the module-level CloudantClient singleton."""
    global _cloudant_client
    if _cloudant_client is None:
        _cloudant_client = CloudantClient()
    return _cloudant_client
