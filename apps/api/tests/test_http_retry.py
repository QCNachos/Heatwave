from unittest.mock import MagicMock, patch

import pytest
import requests

from heatwave.social_ingestion.http import call_with_retry


def test_call_with_retry_succeeds_on_second_attempt():
    attempts = {"n": 0}

    def flaky():
        attempts["n"] += 1
        if attempts["n"] < 2:
            raise requests.HTTPError(response=MagicMock(status_code=503))
        return "ok"

    with patch("heatwave.social_ingestion.http.time.sleep"):
        assert call_with_retry(flaky, max_attempts=3) == "ok"
    assert attempts["n"] == 2


def test_call_with_retry_raises_on_non_transient():
    def bad():
        raise ValueError("nope")

    with pytest.raises(ValueError):
        call_with_retry(bad, max_attempts=3)
