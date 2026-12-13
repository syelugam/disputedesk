import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ["DD_PROVIDER"] = "fake"          # tests never call a paid API
os.environ["DD_EMBED_PROVIDER"] = "hashing"


@pytest.fixture(autouse=True)
def _clean_approvals():
    from dd.tools import APPROVALS

    APPROVALS.items.clear()
    yield
