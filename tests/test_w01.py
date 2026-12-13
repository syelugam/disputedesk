import pytest

from dd.classify import classify_v0
from dd.llm import LLMError, LLMResponse, with_retries

pytestmark = pytest.mark.w01


def test_v0_returns_a_known_category():
    cat, r = classify_v0("Someone charged me twice at BrightCart Online, two charges of $20.00.")
    assert cat == "processing_error"
    assert r.usage.input_tokens > 0


def test_v0_maps_garbage_to_unknown():
    from dd.fake import FakeLLM

    fake = FakeLLM(script=[LLMResponse("I think it's probably fraud?")])
    assert classify_v0("anything", fake)[0] == "unknown"


def test_retries_then_succeeds():
    calls, sleeps = [], []

    def flaky():
        calls.append(1)
        if len(calls) < 3:
            raise LLMError("429", retryable=True)
        return LLMResponse("ok")

    assert with_retries(flaky, max_retries=4, sleep=sleeps.append).text == "ok"
    assert len(calls) == 3 and len(sleeps) == 2


def test_no_retry_on_permanent_error():
    calls = []

    def bad():
        calls.append(1)
        raise LLMError("400 bad request", retryable=False)

    with pytest.raises(LLMError):
        with_retries(bad, max_retries=4, sleep=lambda s: None)
    assert len(calls) == 1


def test_backoff_is_capped():
    sleeps = []

    def always():
        raise LLMError("503", retryable=True)

    with pytest.raises(LLMError):
        with_retries(always, max_retries=6, base=1, cap=4, sleep=sleeps.append)
    assert len(sleeps) == 6 and max(sleeps) <= 4
