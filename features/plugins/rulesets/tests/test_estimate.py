r"""The `estimate` command prints each context's size and estimated tokens, and the change since a snapshot.

Run with `uv run --frozen pytest features/plugins/rulesets/tests/test_estimate.py`.

The fixture pool holds rules `alpha` and `beta`, neither opening with its own heading. One
context's delivered text is `<!-- rule: alpha -->\n\nalpha beta gamma\n` (39 characters) then
`<!-- rule: beta -->\n\ndelta\n` (27 characters): 66 characters and 12 words. At 3.5 characters
per token and a multiplier of 1.30, that is 66 / 3.5 * 1.30 = 24.51 tokens, which rounds to 25.
"""

import pathlib
import re
import subprocess
import sys

import pytest
from rulesets.cli import main
from rulesets.estimate import figures

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
IMPACT = PLUGIN_ROOT / "skills" / "rulesets" / "scripts" / "impact.py"

KNOWN_MODELS = ("opus", "sonnet", "haiku", "fable")

SESSION_OPUS = "kind=session model=opus agent=- flag=- tools=-"
SESSION_HAIKU = "kind=session model=haiku agent=- flag=- tools=-"
SESSION_UNNAMED = "kind=session model=- agent=- flag=- tools=-"
SESSION_STRANGER = "kind=session model=stranger agent=- flag=- tools=-"


def pool(root: pathlib.Path, models: str, beta: str = "delta\n") -> pathlib.Path:
    (root / "rules").mkdir(parents=True)
    (root / "rules" / "alpha.md").write_text("alpha beta gamma\n", encoding="utf-8")
    (root / "rules" / "beta.md").write_text(beta, encoding="utf-8")
    (root / "config.yaml").write_text(f"models: {models}\ndefaults: alpha beta\n", encoding="utf-8")
    return root


def estimate(capsys, *arguments: object) -> tuple[int, dict[str, list[str]]]:
    """The exit status and each printed row's columns, keyed by its context name."""
    status = main(["estimate", *map(str, arguments)])
    lines = capsys.readouterr().out.splitlines()
    rows = {
        columns[0]: columns[1:]
        for columns in (re.split(r"\s{2,}", line.strip()) for line in lines[1:])
        if columns[0]
    }
    return status, rows


def snapshot(root: pathlib.Path, out: pathlib.Path) -> None:
    done = subprocess.run(
        [sys.executable, str(IMPACT), "snapshot", "--root", str(root), "--out", str(out)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 0, done.stderr


class TestTheCount:
    def test_each_context_prints_its_model_characters_words_and_tokens(
        self, tmp_path, capsys
    ) -> None:
        root = pool(tmp_path / "rulesets", "opus haiku")

        status, rows = estimate(capsys, "--root", root)

        assert status == 0
        assert rows[SESSION_OPUS][:4] == ["opus", "66", "12", "25"]
        assert len(rows) == 6


class TestThePerModelFigure:
    def test_a_models_own_figure_sets_its_tokens(self, tmp_path, capsys, monkeypatch) -> None:
        root = pool(tmp_path / "rulesets", "opus haiku")
        monkeypatch.setitem(
            figures.FIGURES,
            "haiku",
            figures.Figure(5.0, "https://example.test/a", 1.0, "https://example.test/b"),
        )

        _, rows = estimate(capsys, "--root", root)

        assert rows[SESSION_HAIKU][3] == "13"
        assert rows[SESSION_OPUS][3] == "25"

    def test_a_model_the_table_lacks_and_a_context_with_no_model_take_the_default_and_say_so(
        self, tmp_path, capsys
    ) -> None:
        root = pool(tmp_path / "rulesets", "stranger")

        _, rows = estimate(capsys, "--root", root)

        assert rows[SESSION_STRANGER][3] == "25"
        assert rows[SESSION_STRANGER][-1] == "default"
        assert rows[SESSION_UNNAMED][-1] == "default"

    @pytest.mark.parametrize("name", KNOWN_MODELS)
    def test_a_model_the_table_knows_says_table(self, tmp_path, capsys, name) -> None:
        root = pool(tmp_path / "rulesets", name)

        _, rows = estimate(capsys, "--root", root)

        assert rows[f"kind=session model={name} agent=- flag=- tools=-"][-1] == "table"


class TestTheDeltaAgainstABaseline:
    def test_an_edit_shows_as_the_change_in_tokens(self, tmp_path, capsys) -> None:
        before = pool(tmp_path / "before-root", "opus")
        snapshot(before, tmp_path / "snapshot")
        (before / "rules" / "beta.md").write_text("delta epsilon\n", encoding="utf-8")

        status, rows = estimate(capsys, "--root", before, "--baseline", tmp_path / "snapshot")

        assert status == 0
        assert rows[SESSION_OPUS][:7] == ["opus", "74", "13", "27", "25", "+2", "table"]

    def test_an_unchanged_pool_shows_a_delta_of_zero_everywhere(self, tmp_path, capsys) -> None:
        root = pool(tmp_path / "rulesets", "opus haiku")
        snapshot(root, tmp_path / "snapshot")

        status, rows = estimate(capsys, "--root", root, "--baseline", tmp_path / "snapshot")

        assert status == 0
        assert {columns[5] for columns in rows.values()} == {"0"}

    def test_a_directory_that_is_no_snapshot_is_a_usage_error(self, tmp_path, capsys) -> None:
        root = pool(tmp_path / "rulesets", "opus")

        status = main(["estimate", "--root", str(root), "--baseline", str(tmp_path)])

        assert status == 2
        assert "no snapshot" in capsys.readouterr().err
