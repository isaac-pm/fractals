import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fractalgen.config import Thresholds  # noqa: E402

PHASE1 = ["additive-cellular-automata", "recursive-percolation", "multiplicative-cascade"]


@pytest.fixture(scope="session")
def thr():
    return Thresholds.load()
