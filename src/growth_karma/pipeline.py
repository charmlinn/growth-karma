from __future__ import annotations

from typing import Any

from growth_karma.collectors.hn import collect_hn
from growth_karma.collectors.reddit import collect_reddit
from growth_karma.config import database_path
from growth_karma.generator import draft_for_item
from growth_karma.models import RuleSnapshot, SourceItem
from growth_karma.rules import detect_constraints, risk_level
from growth_karma.scoring import score_item
from growth_karma.storage import Store


HN_GUIDELINE_SNAPSHOT = RuleSnapshot(
    platform="hackernews",
    community="global",
    public_rules=(
        "HN participation should be thoughtful, substantive, and written by the user. "
        "This tool intentionally does not generate full Hacker News comments."
    ),
    detected_constraints=["AI content may be restricted", "be civil / no attacks"],
)


def _keywords_for(config: dict[str, Any], item: SourceItem) -> list[str]:
    if item.platform == "reddit":
        return list(config.get("reddit", {}).get("keywords", []))
    return list(config.get("hackernews", {}).get("keywords", []))


def run_scan(config: dict[str, Any]) -> dict[str, int | list[str]]:
    store = Store(database_path(config))
    store.init()
    profile = config.get("profile", {})
    expertise = list(profile.get("expertise", []))
    warnings: list[str] = []
    items: list[SourceItem] = []

    if config.get("hackernews", {}).get("enabled", True):
        try:
            items.extend(collect_hn(config))
            store.upsert_rule_snapshot(HN_GUIDELINE_SNAPSHOT)
        except Exception as exc:
            warnings.append(f"Hacker News scan failed: {exc}")

    if config.get("reddit", {}).get("enabled", False):
        try:
            reddit_items, reddit_rules = collect_reddit(config)
            items.extend(reddit_items)
            for snapshot in reddit_rules:
                store.upsert_rule_snapshot(snapshot)
        except Exception as exc:
            warnings.append(f"Reddit scan failed: {exc}")

    saved = 0
    for item in items:
        rule = store.get_rule(item.platform, item.community)
        global_rule = store.get_rule(item.platform, "global")
        rule_texts = []
        if rule:
            rule_texts.extend([rule["public_rules"], rule["sidebar_text"], rule["wiki_text"], rule["manual_notes"]])
        if global_rule:
            rule_texts.extend([global_rule["public_rules"], global_rule["manual_notes"]])
        constraints = detect_constraints(item.title, item.body, item.parent_context, *rule_texts)
        score = score_item(item, _keywords_for(config, item), expertise, constraints)
        draft, hint = draft_for_item(item, expertise, constraints)
        store.upsert_item(
            item=item,
            opportunity_score=score,
            rule_risk=risk_level(item.platform, constraints),
            detected_constraints=constraints,
            draft=draft,
            hint=hint,
        )
        saved += 1

    return {"items_seen": len(items), "items_saved": saved, "warnings": warnings}

