"""Consume public Jetstream v2 commits. Run one worker per Heatwave database."""
import argparse
import json
import logging
import time
from pathlib import Path

from websockets.exceptions import InvalidStatus, WebSocketException
from websockets.sync.client import connect

from heatwave.sky_feed import ingest, init_sky, interrupted, resume_cursor, sky_feed

URL = ("wss://jetstream.us-east.bsky.network/xrpc/network.bsky.jetstream.subscribeEvents"
       "?collections=app.bsky.feed.post&kinds=commit")
LOG = logging.getLogger("sky_worker")
INFO = "network.bsky.jetstream.subscribeEvents#info"


def _expired(exc):
    if not isinstance(exc, InvalidStatus) or exc.response.status_code != 400:
        return False
    try:
        return json.loads(exc.response.body).get("error") == "CursorTooOld"
    except (ValueError, TypeError, AttributeError):
        return False


def run(seconds=0, replay_minutes=0):
    deadline = time.monotonic() + seconds if seconds else float("inf")
    retry, events, reset = 1, 0, False
    while time.monotonic() < deadline:
        cursor = resume_cursor()
        if not cursor and replay_minutes:
            cursor = int((time.time() - 60 * replay_minutes) * 1_000_000)
        target = URL + (f"&cursor={cursor}" if cursor and not reset else "")
        resumed = True
        try:
            with connect(target, subprotocols=["xrpc.v1.json"], open_timeout=12, close_timeout=3) as ws:
                batch = []
                last = time.monotonic()
                while time.monotonic() < deadline:
                    frame = json.loads(ws.recv(timeout=20))
                    event = frame["payload"]
                    if not isinstance(event, dict):
                        raise ValueError("malformed feed")
                    if event.get("$type") == INFO:
                        if event.get("name") in {"FutureCursor", "OutdatedCursor"}:
                            reset = True
                            interrupted()
                        continue
                    batch.append(event)
                    if len(batch) >= 500 or time.monotonic() - last >= 5:
                        ingest(batch, resumed=resumed, reset=reset)
                        events += len(batch)
                        resumed, reset, retry, last = False, False, 1, time.monotonic()
                        batch.clear()
                ingest(batch, resumed=resumed, reset=reset)
                events += len(batch)
        except (OSError, WebSocketException, ValueError, KeyError, TypeError) as exc:
            interrupted()
            if _expired(exc):
                reset = True
                LOG.warning("Cursor expired, restarting coverage at live tip")
            LOG.warning("Jetstream unavailable (%s), retry in %ds", type(exc).__name__, retry)
            time.sleep(max(0, min(retry, deadline - time.monotonic())))
            retry = min(retry * 2, 60)
    LOG.info("Processed %s commit frames", events)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", type=int, default=0, help="Run continuously unless a positive duration is specified")
    parser.add_argument("--replay-minutes", type=int, choices=range(16), default=0,
                        help="Request a limited lookback on the first run only")
    parser.add_argument("--output", type=Path, help="Save aggregate metrics when a timed run completes")
    args = parser.parse_args()
    if args.seconds < 0 or (args.output and not args.seconds):
        parser.error("Use a positive --seconds duration with --output")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    init_sky()
    run(args.seconds, args.replay_minutes)
    result = sky_feed()
    if args.output:
        args.output.write_text(json.dumps(result, indent=2) + "\n")
    return int(not all(r["status"] == "fresh" for r in result.values()))


if __name__ == "__main__":
    raise SystemExit(main())
