"""Refresh daily Wikipedia views every six hours or run once on a schedule."""
import argparse
import logging
import time

from heatwave.attention import ARTICLES, AttentionCache, attention_feed
from heatwave.attention_refresh import refresh
from heatwave.db import get_engine


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="Return failure if any article remains stale")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    AttentionCache.__table__.create(get_engine(), checkfirst=True)
    while True:
        delay = refresh()
        fresh = sum(m["status"] == "fresh" for m in attention_feed()["markets"])
        logging.info("Wikimedia refresh complete, %s/%s fresh", fresh, len(ARTICLES))
        if args.once:
            return int(fresh != len(ARTICLES))
        time.sleep(max(6 * 3600, delay))


if __name__ == "__main__":
    raise SystemExit(main())
