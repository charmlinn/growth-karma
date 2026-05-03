# Growth Karma

Local tool for finding Reddit and Hacker News discussions where you may be able to add useful manual replies.

It does not auto-post. Reddit drafts are local starting points for you to edit. Hacker News only shows participation hints because HN guidelines are not friendly to AI-written comments.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install -e . --no-build-isolation
cp config.example.yaml config.yaml
cp .env.example .env
```

Fill `.env` with Reddit API credentials if you want Reddit scanning. HN scanning works without credentials.

## Run a Scan

```bash
source .venv/bin/activate
python -m growth_karma.cli scan --config config.yaml
```

## Open the Review UI

```bash
source .venv/bin/activate
streamlit run src/growth_karma/ui.py -- --config config.yaml
```

## Run Periodically

```bash
source .venv/bin/activate
python -m growth_karma.cli watch --config config.yaml
```

## Notes

- Reddit community karma and account-age thresholds are often hidden in AutoModerator rules. This tool reads public rules/sidebar/wiki where available and lets you add manual notes.
- For low-karma accounts, prefer thoughtful comments without links, promotion, or generic advice.
- HN API is read-only for this tool. It summarizes and suggests angles only; write HN comments yourself.
