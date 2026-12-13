import pytest

from dd.rag import REFUSAL, answer

pytestmark = pytest.mark.w05


def test_answer_cites_a_real_source():
    a = answer("Above what amount does a provisional credit need a second approver?")
    assert not a.refused and a.sources and "$500" in a.text


def test_refuses_out_of_scope():
    a = answer("What is the interest rate on the Northwind rewards card?")
    assert a.refused and a.text == REFUSAL
