"""One shared Twitch sampler independent of slower search providers."""
import argparse
import logging
import time

import requests
from heatwave.streams import init_streams, refresh_streams, stream_feed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    init_streams()
    last = None
    with requests.Session() as http:
        while True:
            ok = refresh_streams(http)
            channels = stream_feed()["channels"]
            fresh = [c for c in channels if c["status"] == "fresh"]
            live = sum(c["history"][-1]["session"] is not None for c in fresh)
            state = (len(fresh),len(channels),live)
            if state != last:
                logging.info("Twitch %d/%d current, %d online", *state)
                last = state
            if args.once:
                return int(not ok or len(fresh) != len(channels))
            time.sleep(20)


if __name__ == "__main__":
    raise SystemExit(main())
