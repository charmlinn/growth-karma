from __future__ import annotations

import re


RULE_PATTERNS: list[tuple[str, str]] = [
    ("possible minimum karma requirement", r"\b(karma|comment karma|post karma)\b"),
    ("possible account age requirement", r"\b(account age|new account|new accounts|days old)\b"),
    ("self-promotion risk", r"\b(self[- ]?promotion|promotional|spam|advertis(e|ing)|affiliate)\b"),
    ("link restriction", r"\b(no links|link posts|external links|blogspam|url shortener)\b"),
    ("flair may be required", r"\b(flair|required flair|post flair)\b"),
    ("weekly or megathread may be required", r"\b(weekly|megathread|pinned thread|daily thread)\b"),
    ("AI content may be restricted", r"\b(ai[- ]?generated|chatgpt|llm|artificial intelligence)\b"),
    ("be civil / no attacks", r"\b(civil|personal attacks|harassment|be nice|respectful)\b"),
]


def detect_constraints(*texts: str) -> list[str]:
    haystack = "\n".join(text for text in texts if text).lower()
    found: list[str] = []
    for label, pattern in RULE_PATTERNS:
        if re.search(pattern, haystack, flags=re.IGNORECASE):
            found.append(label)
    return found


def risk_level(platform: str, constraints: list[str]) -> str:
    if platform == "hackernews":
        return "medium"
    high_markers = {"self-promotion risk", "AI content may be restricted"}
    medium_markers = {
        "possible minimum karma requirement",
        "possible account age requirement",
        "link restriction",
        "weekly or megathread may be required",
    }
    if any(item in high_markers for item in constraints):
        return "high"
    if any(item in medium_markers for item in constraints):
        return "medium"
    return "low"

