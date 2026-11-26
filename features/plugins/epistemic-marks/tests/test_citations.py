"""Contract test for the citation grammar, run from the plugin root.

    uv run --no-project --python 3.14 python -m unittest discover -s tests -p test_citations.py -v

Each case is a hand-written line labeled with the citations a reader would
count in it.
"""

import shutil
import unittest

from epistemic_marks.citations import (
    BadRange,
    CommandCitation,
    PathCitation,
    UrlCitation,
    extract,
)


def tokens(text: str) -> list[str]:
    return [citation.token for citation in extract(text)]


class ACitationIsATokenThatNamesASource(unittest.TestCase):
    def test_a_path_with_a_line_is_a_citation_bare_or_alone_in_a_code_span(self) -> None:
        for text in (
            "The key is set in hooks/scan.py:18 only.",
            "The key is set in `hooks/scan.py:18`.",
        ):
            with self.subTest(text=text):
                assert extract(text) == [PathCitation("hooks/scan.py:18", "hooks/scan.py", 18, 18)]

    def test_a_range_a_column_and_a_github_anchor_name_their_lines(self) -> None:
        assert extract("a.py:12:5") == [PathCitation("a.py:12:5", "a.py", 12, 12)]
        assert extract("a.py:3-9") == [PathCitation("a.py:3-9", "a.py", 3, 9)]
        assert extract("README.md#L12-L20") == [
            PathCitation("README.md#L12-L20", "README.md", 12, 20)
        ]

    def test_a_range_that_ends_before_it_starts_or_a_line_zero_is_a_bad_range(self) -> None:
        assert extract("a.py:30-12") == [BadRange("a.py:30-12")]
        assert extract("a.py:0") == [BadRange("a.py:0")]

    def test_a_path_inside_a_longer_code_span_is_no_citation(self) -> None:
        found = extract("Run `grep -n needle src/a.py:12` to see.")
        assert not any(isinstance(citation, PathCitation) for citation in found)

    def test_fenced_block_quoted_and_quoted_text_holds_no_citation(self) -> None:
        assert extract("```\nsrc/a.py:12\n```") == []
        assert extract("> src/a.py:12") == []
        assert extract('He wrote "see src/a.py:12 for it" there.') == []

    def test_a_time_a_host_and_port_and_a_reserved_host_are_no_citation(self) -> None:
        assert extract("At 11:58 the server on localhost:3000 answered.") == []
        assert extract("See https://example.com/x for the shape.") == []

    def test_a_url_keeps_its_balanced_parenthesis_and_loses_its_fragment_and_trailing_dot(
        self,
    ) -> None:
        assert extract("[x](https://a.org/p_(q))") == [
            UrlCitation("https://a.org/p_(q)", "https://a.org/p_(q)")
        ]
        assert extract("See https://a.org/doc#part.") == [
            UrlCitation("https://a.org/doc#part", "https://a.org/doc")
        ]

    @unittest.skipUnless(shutil.which("git"), "needs git on PATH")
    def test_a_code_span_with_a_program_on_the_path_and_arguments_is_a_command(self) -> None:
        assert extract("`git log -3`") == [CommandCitation("git log -3", "git")]
        assert extract("`git`") == []
        assert extract("`no-such-program-xyz --flag`") == []

    def test_citations_come_back_in_the_order_written(self) -> None:
        assert tokens("a.py:1 then https://a.org/x then `b.py:2` then c.py:3") == [
            "a.py:1",
            "https://a.org/x",
            "b.py:2",
            "c.py:3",
        ]


class ABareLineReferenceCitesTheFileNamedMostRecentlyBeforeIt(unittest.TestCase):
    def test_each_line_form_resolves_to_the_anchor_in_a_span_or_in_prose(self) -> None:
        text = "The spec is `src/a.py`. The key is set at `:17`, then :20-22, :3:5 and #L8-L9."
        assert extract(text) == [
            PathCitation("src/a.py:17", "src/a.py", 17, 17),
            PathCitation("src/a.py:20-22", "src/a.py", 20, 22),
            PathCitation("src/a.py:3:5", "src/a.py", 3, 3),
            PathCitation("src/a.py#L8-L9", "src/a.py", 8, 9),
        ]

    def test_the_anchor_is_a_path_with_or_without_a_line_bare_or_in_a_span_on_an_earlier_line(
        self,
    ) -> None:
        text = "See packages/x/y.cy.ts first.\nIt fails at :4.\n\nThen b/c.ts:12 and `:30`."
        assert [(c.path, c.start) for c in extract(text) if isinstance(c, PathCitation)] == [
            ("packages/x/y.cy.ts", 4),
            ("b/c.ts", 12),
            ("b/c.ts", 30),
        ]

    def test_the_nearest_earlier_anchor_wins(self) -> None:
        found = extract("`a/one.py` then `a/two.py` and :5")
        assert found == [PathCitation("a/two.py:5", "a/two.py", 5, 5)]

    def test_a_name_without_a_slash_or_a_line_leaves_the_anchor_in_place(self) -> None:
        text = (
            "The module is `src/cache/store.py`. A helper sets it"
            " (in `helpers.js`), so the check at `:52` passes; in Node.js :54 runs."
        )
        assert [c.token for c in extract(text)] == [
            "src/cache/store.py:52",
            "src/cache/store.py:54",
        ]

    def test_a_bare_line_with_no_anchor_before_it_is_no_citation(self) -> None:
        assert extract("It fails at `:17` and :20.\nSee `src/a.py` after.") == []

    def test_a_bad_range_after_an_anchor_is_a_bad_range(self) -> None:
        assert extract("`src/a.py` at :0") == [BadRange("src/a.py:0")]

    def test_a_time_or_a_ratio_after_an_anchor_is_no_citation(self) -> None:
        assert extract("See src/a.py. The job ran at 12:30 with a ratio of 3:2.") == []


if __name__ == "__main__":
    unittest.main()
