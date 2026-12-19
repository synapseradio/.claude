"""Fixtures for the run commands: approved plans, and commits in the run book's repository."""

from pathlib import Path

import pytest
from run_plans import Plans


class Repo:
    """The git repository the run book records, on its branch `trunk`."""

    def __init__(self, cli, runbook: Path) -> None:
        self.cli = cli
        self.path = Path(cli.state(runbook)["repositories"][0]["root"])

    def head(self) -> str:
        return self.cli.git(self.path, "rev-parse", "HEAD")

    def commit(self, subject: str) -> str:
        """Commit on the branch checked out, and return the new commit's SHA."""
        self.cli.git(self.path, "commit", "--allow-empty", "-m", subject)
        return self.head()

    def off_trunk(self, subject: str) -> str:
        """Commit on a branch of its own, leave `trunk` checked out, and return the SHA."""
        self.cli.git(self.path, "switch", "--create", "side")
        sha = self.commit(subject)
        self.cli.git(self.path, "switch", "trunk")
        return sha


@pytest.fixture
def plans(cli) -> Plans:
    return Plans(cli)


@pytest.fixture
def session(plans: Plans, runbook: Path) -> Path:
    """An approved plan one session works itself, its run not started."""
    return plans.session(runbook)


@pytest.fixture
def coordinated(plans: Plans, runbook: Path) -> Path:
    """An approved plan a coordinator runs in two waves, its run not started."""
    return plans.coordinated(runbook)


@pytest.fixture
def repo(cli, runbook: Path) -> Repo:
    return Repo(cli, runbook)
