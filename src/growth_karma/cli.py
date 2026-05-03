from __future__ import annotations

import argparse
import json
import time

from apscheduler.schedulers.blocking import BlockingScheduler

from growth_karma.config import load_config
from growth_karma.pipeline import run_scan


def _scan(args: argparse.Namespace) -> None:
    config = load_config(args.config)
    result = run_scan(config)
    print(json.dumps(result, indent=2, ensure_ascii=False))


def _watch(args: argparse.Namespace) -> None:
    config = load_config(args.config)
    interval = int(config.get("scan", {}).get("interval_minutes", 20))
    scheduler = BlockingScheduler()

    def job() -> None:
        result = run_scan(config)
        print(json.dumps({"ran_at": int(time.time()), **result}, ensure_ascii=False))

    scheduler.add_job(job, "interval", minutes=interval, next_run_time=None)
    job()
    scheduler.start()


def main() -> None:
    parser = argparse.ArgumentParser(description="Growth Karma local scanner")
    parser.add_argument("--config", default="config.yaml")
    subparsers = parser.add_subparsers(dest="command", required=True)

    scan = subparsers.add_parser("scan", help="Run one scan")
    scan.add_argument("--config", default="config.yaml")
    scan.set_defaults(func=_scan)

    watch = subparsers.add_parser("watch", help="Run scans on an interval")
    watch.add_argument("--config", default="config.yaml")
    watch.set_defaults(func=_watch)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()

