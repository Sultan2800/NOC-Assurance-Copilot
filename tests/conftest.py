from __future__ import annotations

import pytest

from noc_assurance.models import Scenario
from noc_assurance.synthetic import get_scenario


@pytest.fixture
def scenario1() -> Scenario:
    return get_scenario("SCN-001")


@pytest.fixture
def scenario2() -> Scenario:
    return get_scenario("SCN-002")


@pytest.fixture
def scenario3() -> Scenario:
    return get_scenario("SCN-003")
