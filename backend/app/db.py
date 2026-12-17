"""Durable SQLite persistence for the offline-first demo."""
from __future__ import annotations
import json
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

def database_path() -> Path:
    path = Path(os.getenv("LOANLENS_DB_PATH", "data/loanlens.sqlite3"))
    path.parent.mkdir(parents=True, exist_ok=True)
    return path

@contextmanager
def connection() -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(database_path(), timeout=15, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    try:
        yield conn
    finally:
        conn.close()

def initialize_database() -> None:
    with connection() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS schema_migrations(version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS applications (
          id TEXT PRIMARY KEY, applicant_name TEXT NOT NULL,
          declared_monthly_income REAL NOT NULL CHECK(declared_monthly_income > 0),
          loan_amount REAL NOT NULL CHECK(loan_amount > 0), property_value REAL NOT NULL CHECK(property_value > 0),
          monthly_debts REAL NOT NULL DEFAULT 0 CHECK(monthly_debts >= 0),
          monthly_housing_payment REAL NOT NULL CHECK(monthly_housing_payment > 0),
          credit_score INTEGER NOT NULL CHECK(credit_score BETWEEN 300 AND 850),
          monthly_reserves REAL NOT NULL DEFAULT 0 CHECK(monthly_reserves >= 0),
          status TEXT NOT NULL DEFAULT 'created' CHECK(status IN ('created','uploaded','processing','needs_review','approved','referred','declined','failed')),
          created_at TEXT NOT NULL, updated_at TEXT NOT NULL, decision_json TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_applications_status_created ON applications(status, created_at DESC);
        CREATE TABLE IF NOT EXISTS documents (
          id TEXT PRIMARY KEY, application_id TEXT NOT NULL REFERENCES applications(id) ON DELETE CASCADE,
          document_type TEXT NOT NULL, filename TEXT NOT NULL, storage_path TEXT NOT NULL, sha256 TEXT NOT NULL,
          page_count INTEGER NOT NULL DEFAULT 0, is_scanned INTEGER NOT NULL DEFAULT 0,
          extracted_text TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL, UNIQUE(application_id, sha256)
        );
        CREATE INDEX IF NOT EXISTS idx_documents_application ON documents(application_id, created_at);
        CREATE TABLE IF NOT EXISTS extracted_fields (
          id TEXT PRIMARY KEY, application_id TEXT NOT NULL REFERENCES applications(id) ON DELETE CASCADE,
          document_id TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE, name TEXT NOT NULL,
          value_json TEXT NOT NULL, confidence REAL NOT NULL CHECK(confidence BETWEEN 0 AND 1),
          page INTEGER, extractor TEXT NOT NULL, created_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_fields_application ON extracted_fields(application_id, name);
        CREATE TABLE IF NOT EXISTS check_results (
          id TEXT PRIMARY KEY, application_id TEXT NOT NULL REFERENCES applications(id) ON DELETE CASCADE,
          rule_id TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN ('pass','fail','warn')),
          observed_json TEXT, threshold_json TEXT, message TEXT NOT NULL, guideline_ref TEXT, created_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_checks_application ON check_results(application_id, status);
        CREATE TABLE IF NOT EXISTS memos (
          id TEXT PRIMARY KEY, application_id TEXT NOT NULL REFERENCES applications(id) ON DELETE CASCADE,
          markdown TEXT NOT NULL, created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS human_decisions (
          id TEXT PRIMARY KEY, application_id TEXT NOT NULL REFERENCES applications(id) ON DELETE CASCADE,
          decision TEXT NOT NULL CHECK(decision IN ('approve','refer','decline')),
          reason TEXT NOT NULL, decided_by TEXT NOT NULL, decided_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS audit_log (
          id TEXT PRIMARY KEY, application_id TEXT NOT NULL REFERENCES applications(id) ON DELETE CASCADE,
          actor TEXT NOT NULL, action TEXT NOT NULL, payload_json TEXT NOT NULL, created_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_audit_application_created ON audit_log(application_id, created_at DESC);
        CREATE TABLE IF NOT EXISTS rate_buckets(bucket_key TEXT PRIMARY KEY, tokens REAL NOT NULL, updated_at REAL NOT NULL);
        INSERT OR IGNORE INTO schema_migrations(version) VALUES (1);
        """)

def json_dump(value: Any) -> str:
    return json.dumps(value, separators=(",", ":"), sort_keys=True)

def row_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    return dict(row) if row is not None else None
