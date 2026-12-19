"""Fixtures holding plans built through the script, from `machine_plans`."""

from pathlib import Path

import pytest
from machine_plans import Plans


@pytest.fixture
def plans(cli) -> Plans:
    return Plans(cli)


@pytest.fixture
def brief(plans: Plans, runbook: Path) -> Path:
    """An opened run book holding a brief plan with no validation problem."""
    return plans.brief(runbook)


@pytest.fixture
def lean(plans: Plans, runbook: Path) -> Path:
    """An opened run book holding a lean plan with no validation problem."""
    return plans.lean(runbook)
