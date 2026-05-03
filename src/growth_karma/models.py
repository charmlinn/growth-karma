from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class SourceItem:
    platform: str
    community: str
    external_id: str
    title: str
    url: str
    body: str = ""
    author: str = ""
    score: int = 0
    comment_count: int = 0
    created_utc: int = 0
    parent_context: str = ""
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class RuleSnapshot:
    platform: str
    community: str
    public_rules: str = ""
    sidebar_text: str = ""
    wiki_text: str = ""
    detected_constraints: list[str] = field(default_factory=list)

