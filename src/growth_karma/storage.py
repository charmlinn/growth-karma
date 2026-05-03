from __future__ import annotations

import json
import sqlite3
import time
from pathlib import Path
from typing import Any

from growth_karma.models import RuleSnapshot, SourceItem


SCHEMA = """
CREATE TABLE IF NOT EXISTS items (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  platform TEXT NOT NULL,
  community TEXT NOT NULL,
  external_id TEXT NOT NULL,
  title TEXT NOT NULL,
  url TEXT NOT NULL,
  body TEXT NOT NULL DEFAULT '',
  author TEXT NOT NULL DEFAULT '',
  source_score INTEGER NOT NULL DEFAULT 0,
  comment_count INTEGER NOT NULL DEFAULT 0,
  created_utc INTEGER NOT NULL DEFAULT 0,
  parent_context TEXT NOT NULL DEFAULT '',
  opportunity_score INTEGER NOT NULL DEFAULT 0,
  rule_risk TEXT NOT NULL DEFAULT 'unknown',
  detected_constraints TEXT NOT NULL DEFAULT '[]',
  draft TEXT NOT NULL DEFAULT '',
  hint TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT 'new',
  raw_json TEXT NOT NULL DEFAULT '{}',
  first_seen_utc INTEGER NOT NULL,
  updated_utc INTEGER NOT NULL,
  UNIQUE(platform, external_id)
);

CREATE TABLE IF NOT EXISTS community_rules (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  platform TEXT NOT NULL,
  community TEXT NOT NULL,
  public_rules TEXT NOT NULL DEFAULT '',
  sidebar_text TEXT NOT NULL DEFAULT '',
  wiki_text TEXT NOT NULL DEFAULT '',
  detected_constraints TEXT NOT NULL DEFAULT '[]',
  manual_notes TEXT NOT NULL DEFAULT '',
  fetched_at_utc INTEGER NOT NULL,
  UNIQUE(platform, community)
);

CREATE TABLE IF NOT EXISTS actions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  item_id INTEGER NOT NULL,
  action TEXT NOT NULL,
  note TEXT NOT NULL DEFAULT '',
  created_utc INTEGER NOT NULL,
  FOREIGN KEY(item_id) REFERENCES items(id)
);
"""


class Store:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        return conn

    def init(self) -> None:
        with self.connect() as conn:
            conn.executescript(SCHEMA)

    def upsert_rule_snapshot(self, snapshot: RuleSnapshot) -> None:
        now = int(time.time())
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO community_rules (
                  platform, community, public_rules, sidebar_text, wiki_text,
                  detected_constraints, fetched_at_utc
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(platform, community) DO UPDATE SET
                  public_rules=excluded.public_rules,
                  sidebar_text=excluded.sidebar_text,
                  wiki_text=excluded.wiki_text,
                  detected_constraints=excluded.detected_constraints,
                  fetched_at_utc=excluded.fetched_at_utc
                """,
                (
                    snapshot.platform,
                    snapshot.community,
                    snapshot.public_rules,
                    snapshot.sidebar_text,
                    snapshot.wiki_text,
                    json.dumps(snapshot.detected_constraints, ensure_ascii=False),
                    now,
                ),
            )

    def get_rule(self, platform: str, community: str) -> sqlite3.Row | None:
        with self.connect() as conn:
            return conn.execute(
                "SELECT * FROM community_rules WHERE platform=? AND community=?",
                (platform, community),
            ).fetchone()

    def upsert_item(
        self,
        item: SourceItem,
        opportunity_score: int,
        rule_risk: str,
        detected_constraints: list[str],
        draft: str,
        hint: str,
    ) -> None:
        now = int(time.time())
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO items (
                  platform, community, external_id, title, url, body, author,
                  source_score, comment_count, created_utc, parent_context,
                  opportunity_score, rule_risk, detected_constraints, draft, hint,
                  raw_json, first_seen_utc, updated_utc
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(platform, external_id) DO UPDATE SET
                  title=excluded.title,
                  url=excluded.url,
                  body=excluded.body,
                  author=excluded.author,
                  source_score=excluded.source_score,
                  comment_count=excluded.comment_count,
                  created_utc=excluded.created_utc,
                  parent_context=excluded.parent_context,
                  opportunity_score=excluded.opportunity_score,
                  rule_risk=excluded.rule_risk,
                  detected_constraints=excluded.detected_constraints,
                  draft=excluded.draft,
                  hint=excluded.hint,
                  raw_json=excluded.raw_json,
                  updated_utc=excluded.updated_utc
                """,
                (
                    item.platform,
                    item.community,
                    item.external_id,
                    item.title,
                    item.url,
                    item.body,
                    item.author,
                    item.score,
                    item.comment_count,
                    item.created_utc,
                    item.parent_context,
                    opportunity_score,
                    rule_risk,
                    json.dumps(detected_constraints, ensure_ascii=False),
                    draft,
                    hint,
                    json.dumps(item.raw, ensure_ascii=False),
                    now,
                    now,
                ),
            )

    def list_items(self, statuses: tuple[str, ...] = ("new",), limit: int = 100) -> list[sqlite3.Row]:
        placeholders = ",".join("?" for _ in statuses)
        with self.connect() as conn:
            return conn.execute(
                f"""
                SELECT * FROM items
                WHERE status IN ({placeholders})
                ORDER BY opportunity_score DESC, created_utc DESC
                LIMIT ?
                """,
                (*statuses, limit),
            ).fetchall()

    def get_item(self, item_id: int) -> sqlite3.Row | None:
        with self.connect() as conn:
            return conn.execute("SELECT * FROM items WHERE id=?", (item_id,)).fetchone()

    def set_item_status(self, item_id: int, status: str, note: str = "") -> None:
        now = int(time.time())
        with self.connect() as conn:
            conn.execute(
                "UPDATE items SET status=?, updated_utc=? WHERE id=?",
                (status, now, item_id),
            )
            conn.execute(
                "INSERT INTO actions (item_id, action, note, created_utc) VALUES (?, ?, ?, ?)",
                (item_id, status, note, now),
            )

    def append_rule_note(self, platform: str, community: str, note: str) -> None:
        existing = self.get_rule(platform, community)
        old_note = existing["manual_notes"] if existing else ""
        combined = "\n".join(part for part in [old_note, note.strip()] if part)
        now = int(time.time())
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO community_rules (
                  platform, community, manual_notes, fetched_at_utc
                )
                VALUES (?, ?, ?, ?)
                ON CONFLICT(platform, community) DO UPDATE SET
                  manual_notes=excluded.manual_notes,
                  fetched_at_utc=excluded.fetched_at_utc
                """,
                (platform, community, combined, now),
            )

