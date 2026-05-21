from __future__ import annotations

import logging
import time

from apscheduler.schedulers.background import BackgroundScheduler

from heatwave.creator_registry import all_creators
from heatwave.db import session_scope
from heatwave.rain_live_oracle import process_publish_retries, refresh_social_oracle

log = logging.getLogger("heatwave.oracle_loop")


def refresh_symbol(symbol: str) -> dict:
    with session_scope() as session:
        return refresh_social_oracle(session, symbol)


def refresh_all_symbols() -> None:
    for creator in all_creators():
        try:
            payload = refresh_symbol(creator.symbol)
            log.info("%s oracleStatus=%s", creator.symbol, payload.get("oracleStatus"))
        except Exception as exc:
            log.warning("%s refresh failed: %s", creator.symbol, exc)


def retry_failed_publishes() -> None:
    with session_scope() as session:
        stats = process_publish_retries(session)
    if stats["attempted"]:
        log.info("publish retries attempted=%s succeeded=%s failed=%s", stats["attempted"], stats["succeeded"], stats["failed"])


def start() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    scheduler = BackgroundScheduler(timezone="UTC")
    scheduler.add_job(refresh_all_symbols, "interval", minutes=15, id="refresh-all-social-oracles", coalesce=True, max_instances=1)
    scheduler.add_job(lambda: refresh_symbol("RAIN"), "interval", minutes=1, id="refresh-rain-fast", coalesce=True, max_instances=1)
    scheduler.add_job(retry_failed_publishes, "interval", minutes=1, id="retry-failed-publishes", coalesce=True, max_instances=1)
    scheduler.start()
    refresh_symbol("RAIN")
    try:
        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        scheduler.shutdown()
