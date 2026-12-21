"""Approval, from the plan a person reads to the run it opens."""

from plans import COORDINATED, TO_EXIT


def test_only_the_plan_the_person_read_can_be_approved(cli) -> None:
    runbook = cli.plan([*COORDINATED, *TO_EXIT])
    shown = cli.home / "quiet-otter.md"
    publish = {"plan_mode_file": str(shown)}

    cli.ok("publish", publish, runbook=runbook)
    assert shown.read_bytes() == (runbook / "plan.md").read_bytes()

    cli.ok("plan set", {"goal": "The meter draws in truecolor alone."}, runbook=runbook)
    assert cli.refused("approve", runbook=runbook) == (1, {"reason": "plan_changed"})

    cli.ok("publish", publish, runbook=runbook)
    assert b"The meter draws in truecolor alone." in shown.read_bytes()
    assert cli.ok("approve", runbook=runbook)["worked_by"] == "coordinator"
    assert cli.ok("status", runbook=runbook)["stage"] == "approved"
