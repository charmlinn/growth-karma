from __future__ import annotations

from growth_karma.models import SourceItem


def generate_hint(item: SourceItem, constraints: list[str]) -> str:
    base = [
        "Read the full thread before replying.",
        "Use a specific experience, number, tradeoff, or example you can honestly stand behind.",
        "Avoid links, promotion, generic praise, and claims you cannot verify.",
    ]
    if item.platform == "hackernews":
        base.append(
            "HN: do not use an AI-written comment. Treat this as a context brief and write the reply yourself."
        )
    if "self-promotion risk" in constraints:
        base.append("This community appears sensitive to promotion; do not mention your product unless asked.")
    if "possible minimum karma requirement" in constraints:
        base.append("There may be a karma filter; start with short, useful comments before posting links.")
    if "weekly or megathread may be required" in constraints:
        base.append("Check whether this belongs in a pinned weekly or megathread.")
    return "\n".join(f"- {line}" for line in base)


def generate_reddit_draft(item: SourceItem, expertise: list[str]) -> str:
    topic = item.title.strip() or "this"
    expertise_text = ", ".join(expertise[:3]) if expertise else "similar problems"
    return (
        f"I have run into a similar version of this around {expertise_text}.\n\n"
        f"For \"{topic}\", I would first separate the problem into two parts: what is observable "
        "right now, and what decision you need to make next. The useful signal usually comes from "
        "one concrete constraint, not from a broad best-practice answer.\n\n"
        "If you can share one more detail about the current stage, traffic/source of users, or what "
        "you have already tried, I can give a more specific take."
    )


def draft_for_item(item: SourceItem, expertise: list[str], constraints: list[str]) -> tuple[str, str]:
    hint = generate_hint(item, constraints)
    if item.platform == "reddit":
        return generate_reddit_draft(item, expertise), hint
    return "", hint

