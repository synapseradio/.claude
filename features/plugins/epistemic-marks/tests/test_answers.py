"""Contract test for matching a reply line to the sent-back line it answers, run from the plugin root.

    uv run --no-project --python 3.14 python -m unittest discover -s tests -p test_answers.py -v

The pairs are labeled by hand: each reply line is what a writer could put
where the sent-back line stood.
"""

import unittest

from epistemic_marks.answers import unanswered

SENT = {"[?]": ["The editor builds these files without that config [?]."]}


class ASentBackLineIsAnsweredByTheReplyLineThatHoldsItsWords(unittest.TestCase):
    def reply(self, *lines: str) -> dict[str, list[str]]:
        return unanswered(SENT, list(lines))

    def test_the_line_returned_with_only_its_mark_gone_is_bare(self) -> None:
        line = "The editor builds these files without that config."
        assert self.reply("Intro.", line) == {"[?]": [line]}

    def test_a_hedge_added_to_the_claim_leaves_it_bare(self) -> None:
        line = "The editor probably builds these files without that config."
        assert self.reply(line) == {"[?]": [line]}

    def test_a_claim_folded_into_a_longer_line_is_bare(self) -> None:
        line = "In short, the editor builds these files without that config, and the errors follow."
        assert self.reply(line) == {"[?]": [line]}

    def test_a_reworded_line_with_a_citation_is_cited(self) -> None:
        assert (
            self.reply("The editor builds these files without that config (`ide/build.py:40`).")
            == {}
        )

    def test_a_line_that_kept_its_mark_is_not_bare(self) -> None:
        assert self.reply("The editor builds these files without that config [?].") == {}

    def test_a_claim_removed_from_the_reply_is_cut_and_passes(self) -> None:
        assert self.reply("The build is green.", "Nothing else changed.") == {}


if __name__ == "__main__":
    unittest.main()
