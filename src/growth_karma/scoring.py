from __future__ import annotations

import time

from growth_karma.models import SourceItem


QUESTION_WORDS = ("how", "what", "why", "should", "anyone", "help", "advice", "?")


def _matches(text: str, terms: list[str]) -> int:
    haystack = text.lower()
    return sum(1 for term in terms if term and term.lower() in haystack)


def score_item(
    item: SourceItem,
    keywords: list[str],
    expertise: list[str],
    constraints: list[str],
) -> int:
    text = " ".join([item.title, item.body, item.parent_context])
    score = 0

    score += min(_matches(text, keywords) * 12, 36)
    score += min(_matches(text, expertise) * 8, 24)

    age_hours = max((time.time() - item.created_utc) / 3600, 0) if item.created_utc else 999
    if age_hours <= 1:
        score += 20
    elif age_hours <= 6:
        score += 14
    elif age_hours <= 24:
        score += 6

    if item.comment_count <= 5:
        score += 15
    elif item.comment_count <= 20:
        score += 8

    if any(word in text.lower() for word in QUESTION_WORDS):
        score += 15

    if "self-promotion risk" in constraints:
        score -= 25
    if "AI content may be restricted" in constraints:
        score -= 15
    if "possible minimum karma requirement" in constraints:
        score -= 10
    if "link restriction" in constraints:
        score -= 8

    return max(min(score, 100), 0)

