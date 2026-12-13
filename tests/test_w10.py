import pytest

from dd.fake import FakeLLM
from dd.gateway import Breaker, Gateway, Route, TokenBucket
from dd.llm import LLMError, LLMResponse

pytestmark = pytest.mark.w10


class Down:
    model = "down"

    def __init__(self):
        self.n = 0

    def chat(self, *a, **k):
        self.n += 1
        raise LLMError("503", retryable=True)


def test_token_bucket():
    t = [0.0]
    b = TokenBucket(rate=1, capacity=2, clock=lambda: t[0])
    assert b.allow() and b.allow() and not b.allow()
    t[0] = 1.0
    assert b.allow()


def test_breaker_opens_and_half_opens():
    t = [0.0]
    br = Breaker(threshold=2, cooldown_s=10, clock=lambda: t[0])
    br.record(False); br.record(False)
    assert not br.available()
    t[0] = 10.0
    assert br.available()


def test_fallback_and_breaker_skip():
    down = Down()
    gw = Gateway({"small": [Route("primary", down, Breaker(threshold=1)), Route("backup", FakeLLM())]})
    r1 = gw.chat("small", [{"role": "user", "content": "hi"}], feature="t")
    r2 = gw.chat("small", [{"role": "user", "content": "hello"}], feature="t")
    assert r1.text == "OK" and r2.text == "OK" and down.n == 1   # breaker open: primary skipped the 2nd time


def test_exact_cache_and_cost_ledger():
    fake = FakeLLM()
    gw = Gateway({"small": [Route("fake", fake)]})
    m = [{"role": "user", "content": "same"}]
    gw.chat("small", m, feature="classify"); gw.chat("small", m, feature="classify")
    assert len(fake.calls) == 1
    assert gw.cost_by_feature()["classify"] == {"calls": 2, "cached": 1, "in": gw.ledger[0]["in"],
                                                "out": gw.ledger[0]["out"]}


def test_all_routes_failing_raises():
    gw = Gateway({"small": [Route("a", Down()), Route("b", Down())]})
    with pytest.raises(LLMError):
        gw.chat("small", [{"role": "user", "content": "x"}])
