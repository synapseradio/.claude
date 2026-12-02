"""Gives each pytest run its own temp folder and removes it when the run ends."""

import os
import shutil
import tempfile

import pytest


# Without --basetemp, pytest keeps the folders of the last 3 runs under a
# shared pytest-of-<user> folder, and no setting makes that folder unique to
# a run. A folder of its own per run lets the end of the run remove all of it,
# pass or fail, and leaves a concurrent run's folder alone. xdist workers get
# their basetemp from the controller, so only the controller makes one.
# https://docs.pytest.org/en/stable/how-to/tmp_path.html#temporary-directory-location-and-retention
@pytest.hookimpl(tryfirst=True)
def pytest_configure(config: pytest.Config) -> None:
    if config.option.basetemp is not None or "PYTEST_XDIST_WORKER" in os.environ:
        return
    run_folder = tempfile.mkdtemp(prefix="pytest-run-")
    config.option.basetemp = run_folder
    config.add_cleanup(lambda: shutil.rmtree(run_folder, ignore_errors=True))
