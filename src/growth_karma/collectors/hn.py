from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from typing import Any

from growth_karma.models import SourceItem


BASE_URL = "https://hacker-news.firebaseio.com/v0"
HN_WEB = "https://news.ycombinator.com/item?id="


def _get_json(path: str, timeout: int = 15) -> Any:
    url = f"{BASE_URL}/{path}"
    with urllib.request.urlopen(url, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def _item(item_id: int) -> dict[str, Any]:
    return _get_json(f"item/{item_id}.json") or {}


def _comment_context(kids: list[int], max_comments: int) -> str:
    comments: list[str] = []
    for kid in kids[:max_comments]:
        try:
            comment = _item(kid)
        except (urllib.error.URLError, TimeoutError):
            continue
        text = (comment.get("text") or "").replace("<p>", "\n").replace("&quot;", '"')
        if text:
            comments.append(text[:500])
    return "\n\n".join(comments[:max_comments])


def collect_hn(config: dict[str, Any]) -> list[SourceItem]:
    hn_config = config.get("hackernews", {})
    scan_config = config.get("scan", {})
    feeds: list[str] = hn_config.get("feeds", ["askstories"])
    max_items = int(scan_config.get("max_items_per_source", 30))
    max_comments = int(scan_config.get("max_hn_comments_per_story", 20))
    collected: list[SourceItem] = []

    for feed in feeds:
        ids = _get_json(f"{feed}.json") or []
        for item_id in ids[:max_items]:
            try:
                data = _item(item_id)
            except (urllib.error.URLError, TimeoutError):
                continue
            if not data or data.get("deleted") or data.get("dead"):
                continue
            kids = data.get("kids") or []
            title = data.get("title") or "(untitled)"
            body = data.get("text") or ""
            collected.append(
                SourceItem(
                    platform="hackernews",
                    community=feed,
                    external_id=str(item_id),
                    title=title,
                    url=f"{HN_WEB}{item_id}",
                    body=body,
                    author=data.get("by") or "",
                    score=int(data.get("score") or 0),
                    comment_count=len(kids),
                    created_utc=int(data.get("time") or time.time()),
                    parent_context=_comment_context(kids, max_comments),
                    raw=data,
                )
            )
    return collected

