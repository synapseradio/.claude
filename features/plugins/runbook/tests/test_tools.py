"""What the repository offers a planner, and what of its remote the run book keeps."""

from pathlib import Path

PASSWORD = "hunter2-invented"
USER = "deploy-bot"


def test_a_planner_learns_the_repositorys_tools_and_the_run_book_keeps_no_credential(cli) -> None:
    (cli.repo / "lefthook.yml").write_text("pre-commit:\n  commands: {}\n")
    (cli.repo / "Makefile").write_text("test:\n\ttrue\n")
    remote = f"https://{USER}:{PASSWORD}@git.example.invalid/term-app.git"
    cli.git(cli.repo, "remote", "add", "origin", remote)
    runbook = cli.open()

    found = cli.ok("tools", {"path": str(cli.repo)}, runbook=runbook)
    assert found["repository"]["remote_host"] == "git.example.invalid"
    records = {r["id"]: r for r in cli.ok("record list", runbook=runbook)["records"]}
    learned = {records[tool]["job"]: records[tool]["text"] for tool in found["tools"]}
    assert set(learned) == {"commit_hooks", "task_runner"}
    assert "lefthook" in learned["commit_hooks"]
    assert "make" in learned["task_runner"]

    again = cli.ok("tools", {"path": str(cli.repo)}, runbook=runbook)
    assert again["tools"] == found["tools"]

    for path in sorted(Path(runbook).rglob("*")):
        if path.is_file():
            kept = path.read_bytes()
            assert PASSWORD.encode() not in kept, f"{path.name} keeps the remote's password"
            assert USER.encode() not in kept, f"{path.name} keeps the remote's user"
