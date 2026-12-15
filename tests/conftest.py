from __future__ import annotations

from copy import deepcopy

import pytest

from core.sample_data import SAMPLES


@pytest.fixture
def valid_data() -> dict:
    return deepcopy(SAMPLES["quotation"])
