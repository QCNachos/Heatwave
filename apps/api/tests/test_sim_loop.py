from heatwave.data_loader import get_candles_interval, total_rows
from heatwave.simulator import advance_steps, get_or_create_sim_state


def test_advance_wraps_at_dataset_end(flask_client):
    from heatwave.db import session_scope

    with session_scope() as session:
        st = get_or_create_sim_state(session)
        st.current_row_index = total_rows() - 1
        out = advance_steps(session, 1)

    assert out["currentRowIndex"] == 0
    assert out["loopEnabled"] is True


def test_calendar_resample_produces_unique_times(flask_client):
    candles = get_candles_interval(total_rows() - 1, "1d", max_bars=90)
    times = [c["time"] for c in candles]
    assert candles
    assert times == sorted(times)
    assert len(times) == len(set(times))

