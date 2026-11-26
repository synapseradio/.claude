"""Contract test for resolving a cited path to a file holding the line, run from the plugin root.

    uv run --no-project --python 3.14 python -m unittest discover -s tests -p test_paths.py -v

Every file the cases resolve against is written into a temporary tree, with
HOME and git configuration isolated.
"""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from support import isolated_environment

from epistemic_marks.citations import PathCitation
from epistemic_marks.paths import PathOutcome, Roots, check_paths, git_listing, roots_from


def cite(path: str, start: int = 1, end: int | None = None) -> PathCitation:
    return PathCitation(f"{path}:{start}", path, start, end or start)


class ACitedPathMustHoldTheCitedLine(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name).resolve()
        self.home = self.root / "home"
        self.work = self.root / "work"
        self.home.mkdir()
        self.work.mkdir()
        (self.work / "three.txt").write_text("a\nb\nc\n")
        (self.work / "no_newline.txt").write_text("a\nb")
        (self.home / "notes.txt").write_text("a\nb\n")
        (self.work / "dir").mkdir()
        self.roots = Roots(self.home, (self.work,))

    def outcome(
        self, citation: PathCitation, roots: Roots | None = None
    ) -> tuple[PathOutcome, str]:
        found = check_paths([citation], roots or self.roots, list_files=lambda _: [])
        return found[citation]

    def test_an_absolute_path_holding_the_line_is_found(self) -> None:
        assert self.outcome(cite(str(self.work / "three.txt"), 3))[0] is PathOutcome.FOUND

    def test_a_tilde_and_a_home_variable_expand_under_the_inherited_home(self) -> None:
        assert self.outcome(cite("~/notes.txt", 2))[0] is PathOutcome.FOUND
        assert self.outcome(cite("$HOME/notes.txt", 2))[0] is PathOutcome.FOUND

    def test_a_relative_path_is_tried_under_each_base_in_order(self) -> None:
        roots = Roots(self.home, (self.home, self.work))
        assert self.outcome(cite("three.txt", 1), roots)[0] is PathOutcome.FOUND

    def test_a_file_with_fewer_lines_than_cited_is_short_and_says_how_many(self) -> None:
        assert self.outcome(cite("three.txt", 4)) == (PathOutcome.SHORT, "holds 3 lines")

    def test_a_range_ending_past_the_end_of_the_file_is_short(self) -> None:
        assert self.outcome(cite("three.txt", 2, 9))[0] is PathOutcome.SHORT

    def test_a_last_line_without_a_newline_still_counts(self) -> None:
        assert self.outcome(cite("no_newline.txt", 2))[0] is PathOutcome.FOUND
        assert self.outcome(cite("no_newline.txt", 3))[0] is PathOutcome.SHORT

    def test_a_directory_is_not_a_file(self) -> None:
        assert self.outcome(cite("dir", 1))[0] is PathOutcome.NOT_A_FILE

    def test_a_path_nothing_reaches_is_not_found_and_names_where_it_was_tried_from(self) -> None:
        assert self.outcome(cite("missing/file.py", 1)) == (
            PathOutcome.NOT_FOUND,
            f"from {self.work}",
        )

    @unittest.skipIf(os.geteuid() == 0, "root reads a file of mode 000")
    def test_a_file_the_hook_may_not_read_is_unreadable_and_passes(self) -> None:
        locked = self.work / "locked.txt"
        locked.write_text("a\n")
        locked.chmod(0)
        self.addCleanup(locked.chmod, 0o600)
        assert self.outcome(cite("locked.txt", 1))[0] is PathOutcome.UNREADABLE

    def test_a_relative_path_missing_under_every_base_is_found_by_suffix_in_the_repository(
        self,
    ) -> None:
        repo = self.root / "repo"
        (repo / "pkg" / "sub").mkdir(parents=True)
        (repo / "pkg" / "sub" / "deep.py").write_text("a\nb\n")
        env = isolated_environment(self.home)
        with mock.patch.dict(os.environ, env):
            subprocess.run(["git", "init", "-q", str(repo)], check=True, env=env)
            assert "pkg/sub/deep.py" in git_listing(repo)
            roots = roots_from({"cwd": str(repo / "pkg")}, {"HOME": str(self.home)})
            citation = cite("sub/deep.py", 2)
            found = check_paths([citation], roots)
            missing = cite("sub/other.py", 1)
            absent = check_paths([missing], roots)
        assert found[citation][0] is PathOutcome.FOUND
        assert absent[missing][0] is PathOutcome.NOT_FOUND

    def test_the_bases_are_the_working_directory_the_repository_above_it_and_the_project_directory(
        self,
    ) -> None:
        repo = self.root / "repo2"
        (repo / ".git").mkdir(parents=True)
        (repo / "a").mkdir()
        project = self.root / "project"
        project.mkdir()
        roots = roots_from(
            {"cwd": str(repo / "a")}, {"HOME": str(self.home), "CLAUDE_PROJECT_DIR": str(project)}
        )
        assert roots.bases == (repo / "a", repo, project)
        assert roots.home == self.home


if __name__ == "__main__":
    unittest.main()
