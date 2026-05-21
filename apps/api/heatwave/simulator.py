from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from heatwave.data_loader import default_row_index, get_row_at_index, total_rows
from heatwave.models import SimState


def get_or_create_sim_state(session: Session) -> SimState:
    row = session.get(SimState, 1)
    if row is None:
        idx = default_row_index()
        mr = get_row_at_index(idx)
        row = SimState(
            id=1,
            current_timestamp_utc=mr.timestamp_utc.isoformat(),
            current_row_index=idx,
        )
        session.add(row)
        session.flush()
    return row


def sim_public_dict(session: Session) -> dict:
    st = get_or_create_sim_state(session)
    mr = get_row_at_index(st.current_row_index)
    rows = total_rows()
    return {
        "currentTimestampUtc": st.current_timestamp_utc,
        "currentRowIndex": st.current_row_index,
        "datasetRows": rows,
        "loopEnabled": True,
        "progressPct": (100.0 * st.current_row_index / max(rows - 1, 1)),
        "markPriceUsd": mr.market_close_usd,
        "oraclePriceUsd": mr.fair_price_usd,
    }


def advance_steps(session: Session, steps: int = 1) -> dict:
    st = get_or_create_sim_state(session)
    rows = total_rows()
    if rows <= 0:
        return sim_public_dict(session)
    st.current_row_index = (st.current_row_index + max(int(steps), 0)) % rows
    mr = get_row_at_index(st.current_row_index)
    st.current_timestamp_utc = mr.timestamp_utc.isoformat()
    session.flush()
    return sim_public_dict(session)


def advance_hour(session: Session) -> dict:
    return advance_steps(session, 1)


def advance_day(session: Session) -> dict:
    return advance_steps(session, 24)


def reset_sim(session: Session) -> dict:
    st = get_or_create_sim_state(session)
    idx = default_row_index()
    mr = get_row_at_index(idx)
    st.current_row_index = idx
    st.current_timestamp_utc = mr.timestamp_utc.isoformat()
    session.flush()
    return sim_public_dict(session)


def current_row_index(session: Session) -> int:
    return get_or_create_sim_state(session).current_row_index
