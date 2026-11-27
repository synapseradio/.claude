import importlib
import os

import pytest
from verify_fixtures import load_cli


@pytest.fixture
def make4() -> str:
    """The GNU make 4 the host has; the test skips where it has none."""
    load_cli()
    stamps = importlib.import_module("stamps")
    found = stamps.find_make(os.environ)
    if isinstance(found, stamps.Off):
        pytest.skip(f"needs GNU make 4; run make tools ({found.reason})")
    return found
