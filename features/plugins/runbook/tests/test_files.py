"""Tests for the show, read, put, edit, plan new, and file new commands.

Expected values come from the design of the CLI and its state file, sections 2.1
and 2.2 and 2.4 and test 9 and 14 of 6.1, and from the plan's Amendments: put
and edit take `--from`, and plan new and file new find each template by its
heading and fenced block. The forms are fixtures written beside the copied
CLI, so the tests hold while the real assets are rewritten.
"""

import hashlib
from pathlib import Path

import pytest
from conftest import first_line, set_state, state_of

BRIEF = """# Brief plan

## Brief plan template

````markdown
# [what changes]

[the Run line, from the Run line template whose heading fits this run book]

## Glossary

- run book: [the run book's absolute path]; plan [the absolute path of `plan.md` in the run book]
- `runbook`: `[the CLI prefix in full, with the script's absolute path]`
````

## Run line, worked by a coordinator

```markdown
Run: coordinator of <[the run book's absolute path]>
```

## Run line, worked by the session

```markdown
Run: session
```

## Run line, in a subplan worked by a coordinator

```markdown
Run: subplan coordinator under `[the parent plan's absolute path]`
```

## Run line, in a subplan worked by one agent

```markdown
Run: subplan agent under `[the parent plan's absolute path]`
```
"""
LEAN = """# Lean plan

## Lean plan template

````markdown
# [what changes]

Run: you work this plan yourself.

- run book: [the run book's absolute path]
- `runbook`: `[the CLI prefix in full, with the script's absolute path]`
````
"""
RUN_BOOK_FILE = """# Run-book file

## Header

```markdown
# [reader]: [what it builds]

- reader: [the one agent or lane, by its Roster name]
- plan: [the absolute path of `plan.md` in the run book]; contracts [names]
- run book: [the run book's absolute path]
- notes: through `runbook edit --file [this file's name]`
```

## Unit body

```markdown
- owns: [paths]

## Notes
```

## Researcher body

```markdown
- question: [the unknown]

## Notes
```
"""
LANE_BLOCK = """# Lane block

## Lane file body

```markdown
- isolation: you work in <workspace>

## Notes
```
"""
PLAN_TEXT = """# Plan

## Contracts

```python
# not a heading
x = 1
```

### Inner

inner text

## Work

work text
"""


@pytest.fixture
def forms(cli) -> None:
    for name, text in (
        ("plan-brief.md", BRIEF),
        ("plan-lean.md", LEAN),
        ("run-book-file.md", RUN_BOOK_FILE),
        ("lane-block.md", LANE_BLOCK),
    ):
        (cli.skill / "assets" / name).write_text(text)


def unit(name: str, **fields: object) -> dict:
    return {
        "kind": "unit", "id": name, "changes": "c", "owns": [], "provides": [], "consumes": [],
        "waits": [], **fields,
    }  # fmt: skip


def set_units(runbook: Path, *names: str) -> None:
    set_state(runbook, readiness=[unit(name) for name in names])


def set_pass(runbook: Path, name: str) -> None:
    state = state_of(runbook)
    state["planning"]["pass"] = name
    set_state(runbook, planning=state["planning"])


def body_after_json(result) -> str:
    return result.stdout.split("\n", 2)[2]


def test_show_prints_each_listed_name_as_the_file_on_disk_and_refuses_an_unknown_one(
    cli, forms
) -> None:
    listing = cli("show", "--list")
    names = first_line(listing)["names"]
    assert listing.returncode == 0
    assert {"plan-brief", "workers", "lane-block"} <= set(names)
    for name in names:
        shown = cli("show", name)
        directory = "references" if (cli.skill / "references" / f"{name}.md").exists() else "assets"
        expected = (cli.skill / directory / f"{name}.md").read_bytes()
        assert shown.returncode == 0
        assert body_after_json(shown).encode() == expected
        assert first_line(shown)["bytes"] == len(expected)
    unknown = cli("show", "nothing-here")
    assert unknown.returncode == 2
    assert "workers" in unknown.stderr


def test_read_prints_a_whole_file_or_one_section_and_ignores_headings_inside_fences(
    cli, runbook_dir: Path
) -> None:
    (runbook_dir / "plan.md").write_text(PLAN_TEXT)
    whole = cli("read", "--runbook", str(runbook_dir), "--file", "plan.md")
    assert whole.returncode == 0
    assert body_after_json(whole) == PLAN_TEXT
    assert first_line(whole)["sha256"] == hashlib.sha256(PLAN_TEXT.encode()).hexdigest()

    section = cli(
        "read", "--runbook", str(runbook_dir), "--file", "plan.md", "--section", "Contracts"
    )
    assert section.returncode == 0
    text = body_after_json(section)
    assert "# not a heading" in text
    assert "inner text" in text
    assert "work text" not in text
    start, end = first_line(section)["lines"]
    assert PLAN_TEXT.splitlines()[start - 1 : end] == text.splitlines()

    inner = cli("read", "--runbook", str(runbook_dir), "--file", "plan.md", "--section", "Inner")
    assert body_after_json(inner) == "### Inner\n\ninner text\n\n"


def test_read_refuses_a_path_outside_the_run_book_and_a_missing_heading(
    cli, runbook_dir: Path
) -> None:
    (runbook_dir.parent / "outside.md").write_text("secret\n")
    (runbook_dir / "plan.md").write_text(PLAN_TEXT)
    escape = cli("read", "--runbook", str(runbook_dir), "--file", "../outside.md")
    assert escape.returncode == 2
    assert "secret" not in escape.stdout
    absolute = cli(
        "read", "--runbook", str(runbook_dir), "--file", str(runbook_dir.parent / "outside.md")
    )
    assert absolute.returncode == 2
    heading = cli("read", "--runbook", str(runbook_dir), "--file", "plan.md", "--section", "Nope")
    assert heading.returncode == 2
    missing = cli("read", "--runbook", str(runbook_dir), "--file", "gone.md")
    assert missing.returncode == 3


def test_read_reaches_a_nested_run_books_plan(cli, runbook_dir: Path) -> None:
    nested = runbook_dir / "subplans/s.runbook"
    nested.mkdir(parents=True)
    (nested / "plan.md").write_text(PLAN_TEXT)
    result = cli(
        "read", "--runbook", str(runbook_dir), "--file", "subplans/s.runbook/plan.md",
        "--section", "Work",
    )  # fmt: skip
    assert result.returncode == 0
    assert "work text" in body_after_json(result)


def test_put_writes_the_whole_file_from_stdin_or_from_a_file(
    cli, runbook_dir: Path, tmp_path
) -> None:
    first = cli("put", "--runbook", str(runbook_dir), "--file", "plan.md", stdin="one\n")
    assert first.returncode == 0
    assert first_line(first)["created"] is True
    assert (runbook_dir / "plan.md").read_text() == "one\n"
    source = tmp_path / "source.md"
    source.write_text("two\n")
    second = cli("put", "--runbook", str(runbook_dir), "--file", "plan.md", "--from", str(source))
    assert second.returncode == 0
    assert first_line(second)["created"] is False
    assert first_line(second)["sha256"] == hashlib.sha256(b"two\n").hexdigest()
    assert (runbook_dir / "plan.md").read_text() == "two\n"


def test_put_under_artifacts_records_the_kind_and_demands_one(cli, runbook_dir: Path) -> None:
    bare = cli("put", "--runbook", str(runbook_dir), "--file", "artifacts/notes.md", stdin="n\n")
    assert bare.returncode == 2
    assert not (runbook_dir / "artifacts/notes.md").exists()
    design = cli(
        "put",
        "--runbook",
        str(runbook_dir),
        "--file",
        "artifacts/notes.md",
        "--design",
        stdin="n\n",
    )
    assert design.returncode == 0
    output = cli(
        "put",
        "--runbook",
        str(runbook_dir),
        "--file",
        "artifacts/notes.md",
        "--output",
        stdin="m\n",
    )
    assert output.returncode == 0
    records = [r for r in state_of(runbook_dir)["artifacts"] if r["path"] == "artifacts/notes.md"]
    assert [r["kind"] for r in records] == ["output"]
    both = cli("put", "--runbook", str(runbook_dir), "--file", "plan.md", "--output", stdin="x\n")
    assert both.returncode == 2


@pytest.mark.parametrize(
    "target", ["state.json", ".state.lock", "artifacts/readiness.md", "logs/coordinator-log.md",
               "../x.md", "subplans/s.runbook/state.json"]
)  # fmt: skip
def test_put_and_edit_refuse_the_state_the_views_and_paths_outside(
    cli, runbook_dir: Path, target: str
) -> None:
    before = (runbook_dir / "state.json").read_bytes()
    put = cli("put", "--runbook", str(runbook_dir), "--file", target, "--design", stdin="x\n")
    assert put.returncode == 2
    block = "<<<<<<< old\na\n=======\nb\n>>>>>>> new\n"
    edit = cli("edit", "--runbook", str(runbook_dir), "--file", target, stdin=block)
    assert edit.returncode == 2
    assert (runbook_dir / "state.json").read_bytes() == before


def test_edit_changes_the_file_only_where_the_old_text_matches_exactly_once(
    cli, runbook_dir: Path
) -> None:
    path = runbook_dir / "plan.md"
    path.write_text("alpha\nbeta\nalpha beta\n")
    base = ["edit", "--runbook", str(runbook_dir), "--file", "plan.md"]

    zero = cli(*base, stdin="<<<<<<< old\ngamma\n=======\nx\n>>>>>>> new\n")
    assert zero.returncode == 1
    assert first_line(zero)["matched"] == 0
    several = cli(*base, stdin="<<<<<<< old\nalpha\n=======\nx\n>>>>>>> new\n")
    assert several.returncode == 1
    assert first_line(several)["matched"] == 2
    assert path.read_text() == "alpha\nbeta\nalpha beta\n"

    one = cli(*base, stdin="<<<<<<< old\nbeta\nalpha beta\n=======\nB\n>>>>>>> new\n")
    assert one.returncode == 0
    assert first_line(one)["blocks"] == 1
    assert path.read_text() == "alpha\nB\n"


def test_edit_applies_several_blocks_in_order_or_none(cli, runbook_dir: Path, tmp_path) -> None:
    path = runbook_dir / "plan.md"
    path.write_text("one\ntwo\n")
    base = ["edit", "--runbook", str(runbook_dir), "--file", "plan.md"]
    blocks = (
        "<<<<<<< old\none\n=======\ntwo\n>>>>>>> new\n"
        "<<<<<<< old\ntwo\ntwo\n=======\nthree\n>>>>>>> new\n"
    )
    ordered = cli(*base, stdin=blocks)
    assert ordered.returncode == 0
    assert path.read_text() == "three\n"

    path.write_text("one\ntwo\n")
    broken = (
        "<<<<<<< old\none\n=======\n1\n>>>>>>> new\n<<<<<<< old\nmissing\n=======\nx\n>>>>>>> new\n"
    )
    failed = cli(*base, stdin=broken)
    assert failed.returncode == 1
    assert first_line(failed)["block"] == 2
    assert path.read_text() == "one\ntwo\n"

    source = tmp_path / "blocks.txt"
    source.write_text("<<<<<<< old\ntwo\n=======\n2\n>>>>>>> new\n")
    from_file = cli(*base, "--from", str(source))
    assert from_file.returncode == 0
    assert path.read_text() == "one\n2\n"


def test_edit_refuses_text_that_is_no_edit_block(cli, runbook_dir: Path) -> None:
    (runbook_dir / "plan.md").write_text("a\n")
    result = cli("edit", "--runbook", str(runbook_dir), "--file", "plan.md", stdin="just text\n")
    assert result.returncode == 2


def make_planning(runbook: Path, *units: str) -> None:
    set_units(runbook, *units)
    set_pass(runbook, "settle")


def test_plan_new_writes_the_lean_plan_with_the_paths_filled_and_moves_the_pass_to_write(
    cli, forms, runbook_dir: Path
) -> None:
    make_planning(runbook_dir, "only")
    result = cli("plan", "new", "--runbook", str(runbook_dir))
    assert result.returncode == 0, result.stderr
    report = first_line(result)
    text = (runbook_dir / "plan.md").read_text()
    assert report["form"] == "lean"
    assert report["worked_by"] == "session"
    assert f"- run book: {runbook_dir}" in text
    assert f"`uv run --python 3.15 --no-project {cli.skill}/scripts/runbook.py`" in text
    assert "[the" not in text
    state = state_of(runbook_dir)
    assert state["planning"]["pass"] == "write"
    assert {"kind": "pass", "from": "settle", "to": "write"}.items() <= state["events"][-1].items()


@pytest.mark.parametrize("start", ["settle", "ask", "write"])
def test_plan_new_enters_write_and_keeps_an_existing_plan(
    cli, forms, runbook_dir: Path, start: str
) -> None:
    set_units(runbook_dir, "only")
    set_pass(runbook_dir, start)
    (runbook_dir / "plan.md").write_text("mine\n")
    result = cli("plan", "new", "--runbook", str(runbook_dir))
    assert result.returncode == 0, result.stderr
    assert first_line(result)["created"] is False
    assert (runbook_dir / "plan.md").read_text() == "mine\n"
    assert state_of(runbook_dir)["planning"]["pass"] == "write"


def test_plan_new_waits_on_an_open_question(cli, forms, runbook_dir: Path) -> None:
    make_planning(runbook_dir, "only")
    question = {"kind": "must-determine", "id": "q-1", "text": "a or b?", "status": "open"}
    set_state(runbook_dir, readiness=[*state_of(runbook_dir)["readiness"], question])
    result = cli("plan", "new", "--runbook", str(runbook_dir))
    assert result.returncode == 1
    assert any("q-1" in item for item in first_line(result)["unmet"])
    assert not (runbook_dir / "plan.md").exists()


def test_plan_new_refuses_a_pass_that_does_not_lead_to_write(cli, forms, runbook_dir: Path) -> None:
    set_units(runbook_dir, "only")
    for name in ("gather", "verify"):
        set_pass(runbook_dir, name)
        result = cli("plan", "new", "--runbook", str(runbook_dir))
        assert result.returncode == 1
        assert first_line(result)["refused"] is True
    assert not (runbook_dir / "plan.md").exists()


def test_plan_new_with_no_unit_record_names_the_missing_units_as_unmet(
    cli, forms, runbook_dir: Path
) -> None:
    set_pass(runbook_dir, "settle")
    result = cli("plan", "new", "--runbook", str(runbook_dir))
    assert result.returncode == 1
    assert "unit" in " ".join(first_line(result)["unmet"])
    assert not (runbook_dir / "plan.md").exists()


def test_plan_new_refuses_a_form_that_disagrees_with_the_derived_one(
    cli, forms, runbook_dir: Path
) -> None:
    make_planning(runbook_dir, "a", "b")
    result = cli("plan", "new", "--runbook", str(runbook_dir), "--form", "lean")
    assert result.returncode == 1
    report = first_line(result)
    assert (report["form"], report["derived"]) == ("lean", "brief")
    assert not (runbook_dir / "plan.md").exists()


def test_plan_new_picks_the_run_line_by_worked_by_and_by_a_parent(
    cli, forms, runbook_dir: Path
) -> None:
    make_planning(runbook_dir, "a", "b")
    cli("plan", "new", "--runbook", str(runbook_dir))
    text = (runbook_dir / "plan.md").read_text()
    assert f"Run: coordinator of <{runbook_dir}>" in text
    assert "[the Run line" not in text
    assert f"plan {runbook_dir}/plan.md" in text

    child = cli("init", "--parent", str(runbook_dir), "--plan-name", "kid")
    assert child.returncode == 0, child.stderr
    kid = Path(first_line(child)["runbook"])
    set_units(kid, "x", "y")
    set_pass(kid, "settle")
    assert cli("plan", "new", "--runbook", str(kid)).returncode == 0
    assert (
        f"Run: subplan coordinator under `{runbook_dir}/plan.md`" in (kid / "plan.md").read_text()
    )


def test_plan_new_takes_the_form_status_derives_in_a_subplan_too(
    cli, forms, runbook_dir: Path
) -> None:
    child = cli("init", "--parent", str(runbook_dir), "--plan-name", "kid")
    kid = Path(first_line(child)["runbook"])
    set_units(kid, "solo")
    set_pass(kid, "settle")
    assert cli("plan", "new", "--runbook", str(kid), "--form", "brief").returncode == 1
    result = cli("plan", "new", "--runbook", str(kid))
    assert result.returncode == 0, result.stderr
    assert first_line(result)["form"] == first_line(cli("status", "--runbook", str(kid)))["form"]
    assert first_line(result)["form"] == "lean"


def test_file_new_writes_the_header_and_the_body_its_prefix_selects(
    cli, forms, runbook_dir: Path
) -> None:
    set_units(runbook_dir, "a", "b")
    bodies = {
        "unit-a.md": "- owns: [paths]",
        "lane-a.md": "- isolation: you work in <workspace>",
        "agent-q.md": "- question: [the unknown]",
    }
    for name, marker in bodies.items():
        result = cli(
            "file", "new", "--runbook", str(runbook_dir), "--name", name,
            "--reader", "rb-x", "--unit", "a",
        )  # fmt: skip
        assert result.returncode == 0, result.stderr
        text = (runbook_dir / name).read_text()
        assert text.startswith("# rb-x: [what it builds]\n")
        assert "- reader: rb-x" in text
        assert f"- plan: {runbook_dir}/plan.md; contracts [names]" in text
        assert f"- run book: {runbook_dir}" in text
        assert f"through `runbook edit --file {name}`" in text
        assert marker in text
        assert text.endswith("## Notes\n")
        others = [m for n, m in bodies.items() if n != name]
        assert not any(other in text for other in others)
    records = state_of(runbook_dir)["files"]
    assert records == [
        {"name": "unit-a.md", "kind": "unit", "reader": "rb-x", "units": ["a"]},
        {"name": "lane-a.md", "kind": "lane", "reader": "rb-x", "units": ["a"]},
        {"name": "agent-q.md", "kind": "researcher", "reader": "rb-x", "units": ["a"]},
    ]


def test_file_new_refuses_a_bad_name_and_an_unknown_unit(cli, forms, runbook_dir: Path) -> None:
    set_units(runbook_dir, "a")
    base = ["file", "new", "--runbook", str(runbook_dir), "--reader", "r"]
    assert cli(*base, "--name", "notes.md").returncode == 2
    assert cli(*base, "--name", "unit-a/b.md").returncode == 2
    assert cli(*base, "--name", "unit-a.md", "--unit", "ghost").returncode == 2
    assert not (runbook_dir / "unit-a.md").exists()


def test_file_new_on_an_existing_file_changes_its_record_and_keeps_its_text(
    cli, forms, runbook_dir: Path
) -> None:
    set_units(runbook_dir, "a", "b")
    base = ["file", "new", "--runbook", str(runbook_dir)]
    for name in ("a", "b"):
        assert cli(*base, "--name", f"unit-{name}.md", "--reader", name).returncode == 0
    (runbook_dir / "unit-a.md").write_text("filled\n")
    (runbook_dir / "unit-b.md").unlink()

    both = ("--unit", "a", "--unit", "b")
    result = cli(*base, "--name", "unit-a.md", "--reader", "solo", *both)

    assert result.returncode == 0, result.stderr
    assert first_line(result)["created"] is False
    assert (runbook_dir / "unit-a.md").read_text() == "filled\n"
    assert state_of(runbook_dir)["files"] == [
        {"name": "unit-a.md", "kind": "unit", "reader": "solo", "units": ["a", "b"]}
    ]


def test_a_file_that_is_no_text_or_a_directory_is_refused_in_one_line(
    cli, runbook_dir: Path
) -> None:
    raw = runbook_dir / "artifacts/raw.bin"
    raw.write_bytes(b"\xff\xfe\n")
    rb = ("--runbook", str(runbook_dir))
    block = "<<<<<<< old\na\n=======\nb\n>>>>>>> new\n"
    refused = {
        3: [
            cli("read", *rb, "--file", "artifacts/raw.bin"),
            cli("edit", *rb, "--file", "artifacts/raw.bin", stdin=block),
            cli("waves", "--readiness", str(raw)),
        ],
        2: [
            cli("put", *rb, "--file", ".", stdin="x"),
            cli("put", *rb, "--file", "artifacts", "--design", stdin="x"),
        ],
    }
    for code, results in refused.items():
        for result in results:
            assert result.returncode == code, result.args
            assert len(result.stderr.splitlines()) == 1
