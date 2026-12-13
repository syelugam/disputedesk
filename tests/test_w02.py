import pytest

from dd.tokens import measure_ttft, rough_tokens

pytestmark = pytest.mark.w02


def test_rough_tokens():
    assert rough_tokens("abcd" * 10) == 10


def test_ttft_measures_first_piece_before_total():
    m = measure_ttft("I was charged twice at QuickRide")
    assert 0 <= m["ttft_s"] <= m["total_s"]
    assert m["output"] == "processing_error"
