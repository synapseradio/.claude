"""`unit land`: `command-line.md` section 3.29."""

from pathlib import Path

import pytest


def land(cli, runbook: Path, **data: object) -> tuple[int, dict]:
    result = cli("unit land", {"unit": "palette", **data}, runbook=runbook)
    return result.code, result.response


@pytest.fixture
def running(cli, coordinated: Path) -> Path:
    cli.ok("run start", runbook=coordinated)
    return coordinated


def test_unit_land_stores_the_landing_on_the_unit(cli, running: Path, repo) -> None:
    base = repo.head()
    landed = repo.commit("feat(meter): add the palette module")
    code, response = land(cli, running, base=base, landed=landed, branch="palette", rebase="clean")
    assert (code, response) == (
        0,
        {
            "ok": True,
            "landing": {
                "unit": "palette",
                "worker": "palette-worker",
                "base_sha": base,
                "landed_sha": landed,
                "range": f"{base}..{landed}",
                "diff": f"git -C {repo.path} diff {base}..{landed}",
                "subject": "feat(meter): add the palette module",
                "branch": "palette",
                "rebase": "clean",
            },
        },
    )
    units = {entry["name"]: entry["landed"] for entry in cli.ok("status", runbook=running)["units"]}
    assert units == {"palette": True, "legend": False}


def test_a_session_records_its_landing_with_no_worker(cli, session: Path, repo) -> None:
    cli.ok("run start", runbook=session)
    base = repo.head()
    code, response = land(cli, session, base=base, landed=repo.commit("feat: palette"))
    assert code == 0
    assert response["landing"]["worker"] is None


def test_unit_land_keeps_the_files_a_resolved_rebase_touched(cli, running: Path, repo) -> None:
    base = repo.head()
    code, response = land(
        cli,
        running,
        base=base,
        landed=repo.commit("feat: palette"),
        rebase="resolved",
        resolved_files=["src/meter/index.ts"],
    )
    assert code == 0
    assert response["landing"]["resolved_files"] == ["src/meter/index.ts"]


@pytest.mark.parametrize(
    ("extra", "reason", "field"),
    [
        ({"rebase": "resolved"}, "field_missing", "resolved_files"),
        ({"rebase": "clean", "resolved_files": ["a.ts"]}, "field_invalid", "resolved_files"),
        ({"landed": "not-a-sha"}, "field_invalid", "landed"),
    ],
)
def test_unit_land_with_malformed_fields_is_refused(
    cli, running: Path, repo, extra: dict, reason: str, field: str
) -> None:
    data = {"base": repo.head(), "landed": repo.head(), **extra}
    assert land(cli, running, **data) == (2, {"ok": False, "reason": reason, "field": field})


def test_unit_land_before_the_run_starts_is_refused(cli, coordinated: Path, repo) -> None:
    assert land(cli, coordinated, base=repo.head(), landed=repo.head()) == (
        1,
        {"ok": False, "reason": "run_not_live", "run": "not_started"},
    )


def test_unit_land_of_no_unit_is_refused(cli, running: Path, repo) -> None:
    code, response = land(cli, running, unit="swatch", base=repo.head(), landed=repo.head())
    assert (code, response) == (1, {"ok": False, "reason": "record_missing", "id": "swatch"})


def test_unit_land_of_a_unit_that_holds_units_is_refused(cli, plans, runbook: Path, repo) -> None:
    plans.coordinated(runbook, held=True)
    cli.ok("run start", runbook=runbook)
    code, response = land(cli, runbook, unit="meter", base=repo.head(), landed=repo.head())
    assert (code, response) == (
        1,
        {"ok": False, "reason": "unit_has_units", "unit": "meter", "units": ["palette", "legend"]},
    )


def test_a_second_landing_of_one_unit_is_refused(cli, running: Path, repo) -> None:
    base = repo.head()
    landed = repo.commit("feat: palette")
    land(cli, running, base=base, landed=landed)
    again = repo.commit("feat: palette again")
    assert land(cli, running, base=landed, landed=again) == (
        1,
        {"ok": False, "reason": "already_landed", "unit": "palette"},
    )


def test_unit_land_without_a_recorded_repository_is_refused(cli, plans) -> None:
    directory = cli.root / "plain"
    directory.mkdir()
    runbook = plans.session(cli.open(directory=directory))
    cli.ok("run start", runbook=runbook)
    assert land(cli, runbook, base="4be1c02", landed="9d3e7aa") == (
        1,
        {"ok": False, "reason": "no_repository"},
    )


def test_unit_land_of_an_unknown_commit_is_refused(cli, running: Path, repo) -> None:
    assert land(cli, running, base=repo.head(), landed="deadbeef") == (
        1,
        {"ok": False, "reason": "commit_unknown", "sha": "deadbeef"},
    )


def test_unit_land_once_the_trunk_is_gone_is_refused(cli, running: Path, repo) -> None:
    base = repo.head()
    landed = repo.commit("feat: palette")
    cli.git(repo.path, "branch", "-m", "trunk", "main")
    assert land(cli, running, base=base, landed=landed) == (
        1,
        {"ok": False, "reason": "no_trunk", "root": str(repo.path)},
    )


def test_unit_land_of_a_commit_off_the_trunk_is_refused(cli, running: Path, repo) -> None:
    base = repo.head()
    landed = repo.off_trunk("feat: palette on a side branch")
    assert land(cli, running, base=base, landed=landed) == (
        1,
        {"ok": False, "reason": "not_on_trunk", "sha": landed},
    )


def test_unit_land_whose_base_follows_the_landing_is_refused(cli, running: Path, repo) -> None:
    landed = repo.commit("feat: palette")
    base = repo.commit("chore: later")
    assert land(cli, running, base=base, landed=landed) == (
        1,
        {"ok": False, "reason": "base_not_ancestor", "sha": base},
    )
