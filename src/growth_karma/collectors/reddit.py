from __future__ import annotations

import os
from typing import Any

from growth_karma.models import RuleSnapshot, SourceItem
from growth_karma.rules import detect_constraints


def _client():
    try:
        import praw
    except ImportError as exc:
        raise RuntimeError("PRAW is not installed. Run `python -m pip install -r requirements.txt`.") from exc

    missing = [
        name
        for name in ["REDDIT_CLIENT_ID", "REDDIT_CLIENT_SECRET", "REDDIT_USER_AGENT"]
        if not os.environ.get(name)
    ]
    if missing:
        raise RuntimeError(f"Missing Reddit environment variables: {', '.join(missing)}")

    return praw.Reddit(
        client_id=os.environ["REDDIT_CLIENT_ID"],
        client_secret=os.environ["REDDIT_CLIENT_SECRET"],
        user_agent=os.environ["REDDIT_USER_AGENT"],
    )


def collect_reddit(config: dict[str, Any]) -> tuple[list[SourceItem], list[RuleSnapshot]]:
    reddit_config = config.get("reddit", {})
    scan_config = config.get("scan", {})
    max_items = int(scan_config.get("max_items_per_source", 30))
    listing = reddit_config.get("listing", "new")
    reddit = _client()
    items: list[SourceItem] = []
    snapshots: list[RuleSnapshot] = []

    for name in reddit_config.get("subreddits", []):
        subreddit = reddit.subreddit(name)
        public_rules = ""
        try:
            public_rules = "\n".join(f"{rule.short_name}: {rule.description}" for rule in subreddit.rules)
        except Exception as exc:  # PRAW raises several API exceptions depending on permissions.
            public_rules = f"Could not fetch rules: {exc}"

        sidebar = ""
        try:
            sidebar = subreddit.public_description or ""
        except Exception:
            sidebar = ""

        wiki_text = ""
        for wiki_name in ("rules", "index"):
            try:
                wiki_text += f"\n\n[{wiki_name}]\n{subreddit.wiki[wiki_name].content_md}"
            except Exception:
                continue

        constraints = detect_constraints(public_rules, sidebar, wiki_text)
        snapshots.append(
            RuleSnapshot(
                platform="reddit",
                community=f"r/{name}",
                public_rules=public_rules,
                sidebar_text=sidebar,
                wiki_text=wiki_text,
                detected_constraints=constraints,
            )
        )

        try:
            source = getattr(subreddit, listing)(limit=max_items)
        except AttributeError:
            source = subreddit.new(limit=max_items)

        for submission in source:
            body = submission.selftext or ""
            items.append(
                SourceItem(
                    platform="reddit",
                    community=f"r/{name}",
                    external_id=submission.id,
                    title=submission.title or "(untitled)",
                    url=f"https://www.reddit.com{submission.permalink}",
                    body=body,
                    author=str(submission.author) if submission.author else "",
                    score=int(submission.score or 0),
                    comment_count=int(submission.num_comments or 0),
                    created_utc=int(submission.created_utc or 0),
                    raw={
                        "id": submission.id,
                        "permalink": submission.permalink,
                        "link_flair_text": submission.link_flair_text,
                    },
                )
            )

    return items, snapshots

