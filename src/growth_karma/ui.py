from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone

import streamlit as st

from growth_karma.config import database_path, load_config
from growth_karma.pipeline import run_scan
from growth_karma.storage import Store


def _args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="config.yaml")
    return parser.parse_args(sys.argv[1:])


def _time_label(timestamp: int) -> str:
    if not timestamp:
        return "-"
    dt = datetime.fromtimestamp(timestamp, tz=timezone.utc)
    return dt.strftime("%Y-%m-%d %H:%M UTC")


def main() -> None:
    args = _args()
    config = load_config(args.config)
    store = Store(database_path(config))
    store.init()

    st.set_page_config(page_title="Growth Karma", layout="wide")
    st.title("Growth Karma")

    with st.sidebar:
        st.caption(f"Config: {args.config}")
        if st.button("Run scan", type="primary"):
            with st.spinner("Scanning..."):
                result = run_scan(config)
            st.success(f"Saved {result['items_saved']} items")
            for warning in result.get("warnings", []):
                st.warning(warning)
        statuses = st.multiselect(
            "Status",
            ["new", "replied", "dismissed"],
            default=["new"],
        )
        limit = st.number_input("Limit", min_value=10, max_value=500, value=100, step=10)

    rows = store.list_items(tuple(statuses), int(limit))
    if not rows:
        st.info("No items yet. Run a scan from the sidebar.")
        return

    left, right = st.columns([0.42, 0.58], gap="large")
    with left:
        options = {
            row["id"]: f"{row['opportunity_score']:03d} | {row['platform']} | {row['community']} | {row['title'][:80]}"
            for row in rows
        }
        selected_id = st.radio("Review queue", list(options.keys()), format_func=options.get)

    item = store.get_item(int(selected_id))
    if not item:
        st.error("Selected item was not found.")
        return

    with right:
        st.subheader(item["title"])
        meta_cols = st.columns(5)
        meta_cols[0].metric("Score", item["opportunity_score"])
        meta_cols[1].metric("Risk", item["rule_risk"])
        meta_cols[2].metric("Comments", item["comment_count"])
        meta_cols[3].metric("Source score", item["source_score"])
        meta_cols[4].write(_time_label(item["created_utc"]))

        st.link_button("Open thread", item["url"])

        if item["body"]:
            st.markdown("#### Body")
            st.write(item["body"], unsafe_allow_html=False)

        if item["parent_context"]:
            st.markdown("#### Context")
            st.write(item["parent_context"], unsafe_allow_html=False)

        st.markdown("#### Rule and Reply Notes")
        constraints = json.loads(item["detected_constraints"] or "[]")
        if constraints:
            st.write("\n".join(f"- {constraint}" for constraint in constraints))
        else:
            st.write("No obvious public-rule constraints detected.")
        st.text_area("Hints", item["hint"], height=160)

        if item["platform"] == "reddit":
            st.markdown("#### Draft")
            st.text_area("Edit before posting manually", item["draft"], height=220)
        else:
            st.warning("HN mode does not generate full comments. Use the notes above to write your own reply.")

        note = st.text_input("Optional note")
        action_cols = st.columns(3)
        if action_cols[0].button("Mark replied"):
            store.set_item_status(item["id"], "replied", note)
            st.rerun()
        if action_cols[1].button("Dismiss"):
            store.set_item_status(item["id"], "dismissed", note)
            st.rerun()
        if action_cols[2].button("Save rule note"):
            if note.strip():
                store.append_rule_note(item["platform"], item["community"], note)
                st.success("Saved rule note.")
            else:
                st.warning("Add a note first.")


if __name__ == "__main__":
    main()

