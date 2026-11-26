"""Contract test for the URL check, run from the plugin root.

    uv run --no-project --python 3.14 python -m unittest discover -s tests -p test_urls.py -v

Requests go to a server on 127.0.0.1 that this test starts, through an opener
that admits loopback, or to a stub opener; no test reaches the network.
"""

import functools
import http.server
import json
import socket
import tempfile
import threading
import time
import unittest
from pathlib import Path
from typing import ClassVar

from epistemic_marks import urls
from epistemic_marks.citations import UrlCitation
from epistemic_marks.ledger import read_url_cache, write_url_cache
from epistemic_marks.urls import (
    NotPublic,
    Unreachable,
    UrlOutcome,
    check_urls,
    public_opener,
)

LOOPBACK = functools.partial(public_opener, admit=lambda _: True)


def cites(*urls: str) -> list[UrlCitation]:
    return [UrlCitation(url, url) for url in urls]


class Scripted(http.server.BaseHTTPRequestHandler):
    """Answers by path: `/<code>` with that code, `/head405` 405 to HEAD and 200 to GET, `/slow` late, `/hop` 301 to `/200`."""

    seen: ClassVar[list[tuple[str, str]]] = []
    release = threading.Event()

    def respond(self) -> None:
        self.seen.append((self.command, self.path))
        name = self.path.strip("/")
        if name == "slow":
            self.release.wait(5)
            code = 200
        elif name == "hop":
            self.send_response(301)
            self.send_header("Location", "/200")
            self.end_headers()
            return
        elif name == "private":
            self.send_response(302)
            self.send_header("Location", f"http://internal.test:{self.server.server_port}/200")
            self.end_headers()
            return
        elif name == "head405":
            code = 405 if self.command == "HEAD" else 200
        else:
            code = int(name)
        self.send_response(code)
        self.end_headers()

    do_HEAD = respond
    do_GET = respond

    def log_message(self, *args) -> None:
        return


class AServedPageIsClassifiedByItsStatus(unittest.TestCase):
    def setUp(self) -> None:
        Scripted.seen = []
        Scripted.release = threading.Event()
        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Scripted)
        self.server.daemon_threads = True
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.addCleanup(Scripted.release.set)
        self.base = f"http://127.0.0.1:{self.server.server_port}"

    def outcome(self, path: str, **kwargs) -> UrlOutcome:
        url = f"{self.base}{path}"
        return check_urls(cites(url), {}, "p1", opener=LOOPBACK, **kwargs).results[url].outcome

    def test_each_status_lands_in_its_class(self) -> None:
        expected = {
            "/200": UrlOutcome.EXISTS,
            "/404": UrlOutcome.MISSING,
            "/410": UrlOutcome.MISSING,
            "/401": UrlOutcome.WALLED,
            "/403": UrlOutcome.WALLED,
            "/500": UrlOutcome.EXISTS,
        }
        for path, outcome in expected.items():
            with self.subTest(path=path):
                assert self.outcome(path) is outcome

    def test_a_redirect_is_followed_with_head_kept(self) -> None:
        assert self.outcome("/hop") is UrlOutcome.EXISTS
        assert Scripted.seen == [("HEAD", "/hop"), ("HEAD", "/200")]

    def test_a_head_refused_with_405_is_retried_as_get(self) -> None:
        assert self.outcome("/head405") is UrlOutcome.EXISTS
        assert [method for method, _ in Scripted.seen] == ["HEAD", "GET"]

    def test_a_closed_port_cannot_be_reached(self) -> None:
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        url = f"http://127.0.0.1:{port}/x"
        assert (
            check_urls(cites(url), {}, "p1", opener=LOOPBACK).results[url].outcome
            is UrlOutcome.UNREACHABLE
        )

    def test_a_handler_slower_than_the_deadline_is_skipped_within_the_deadline(self) -> None:
        started = time.monotonic()
        outcome = self.outcome("/slow", deadline=0.3)
        assert outcome is UrlOutcome.SKIPPED
        assert time.monotonic() - started < 1.3

    def test_a_redirect_to_a_private_address_is_skipped_and_never_connected_to(self) -> None:
        def resolve(host: str, port: int) -> list[str]:
            return ["127.0.0.1"] if host == "127.0.0.1" else ["10.0.0.1"]

        opener = functools.partial(
            public_opener, resolve=resolve, admit=lambda ip: str(ip) == "127.0.0.1"
        )
        url = f"{self.base}/private"
        assert (
            check_urls(cites(url), {}, "p1", opener=opener).results[url].outcome
            is UrlOutcome.SKIPPED
        )
        assert Scripted.seen == [("HEAD", "/private")]


def refuses(url: str, *addresses: str) -> bool:
    """Whether the public opener refuses `url` when its host resolves to `addresses`."""
    try:
        public_opener("HEAD", url, 1, resolve=lambda host, port: list(addresses))
    except NotPublic:
        return True
    return False


class TheAddressGuardRefusesNonPublicHosts(unittest.TestCase):
    def test_a_host_resolving_to_a_private_loopback_or_link_local_address_is_refused(self) -> None:
        for address in ("10.0.0.1", "127.0.0.1", "169.254.169.254", "::1", "::ffff:10.0.0.1"):
            with self.subTest(address=address):
                assert refuses("http://anywhere.test/", address)

    def test_a_host_with_one_private_address_among_public_ones_is_refused(self) -> None:
        assert refuses("http://anywhere.test/", "93.184.216.34", "10.0.0.1")

    def test_a_scheme_other_than_http_is_refused(self) -> None:
        assert refuses("ftp://anywhere.test/", "93.184.216.34")

    def test_a_dns_failure_cannot_be_reached(self) -> None:
        def fail(host: str, port: int) -> list[str]:
            raise Unreachable(host)

        url = "http://no-such-host.test/x"
        result = check_urls(
            cites(url), {}, "p1", opener=functools.partial(public_opener, resolve=fail)
        )
        assert result.results[url].outcome is UrlOutcome.UNREACHABLE


class TheCacheKeepsWhatWasFoundAndForgetsWhatWasNot(unittest.TestCase):
    def stub(self, status: int) -> tuple[urls.Opener, list[str]]:
        calls: list[str] = []

        def opener(method: str, url: str, timeout: float) -> int:
            calls.append(url)
            return status

        return opener, calls

    def test_a_page_found_is_reused_under_a_new_prompt(self) -> None:
        opener, calls = self.stub(200)
        first = check_urls(cites("https://a.org/x"), {}, "p1", opener=opener)
        check_urls(cites("https://a.org/x"), first.cache, "p2", opener=opener)
        assert len(calls) == 1

    def test_a_wall_is_reused_under_a_new_prompt(self) -> None:
        opener, calls = self.stub(403)
        first = check_urls(cites("https://a.org/x"), {}, "p1", opener=opener)
        second = check_urls(cites("https://a.org/x"), first.cache, "p2", opener=opener)
        assert second.results["https://a.org/x"].outcome is UrlOutcome.WALLED
        assert len(calls) == 2, (
            "a 403 on HEAD retries as GET once, and the second prompt does not fetch"
        )

    def test_a_missing_page_is_reused_within_its_prompt_and_refetched_under_the_next(self) -> None:
        opener, calls = self.stub(404)
        first = check_urls(cites("https://a.org/x"), {}, "p1", opener=opener)
        same = check_urls(cites("https://a.org/x"), first.cache, "p1", opener=opener)
        assert len(calls) == 2, "HEAD then GET once, and no fetch within the prompt"
        assert same.results["https://a.org/x"].outcome is UrlOutcome.MISSING
        check_urls(cites("https://a.org/x"), first.cache, "p2", opener=opener)
        assert len(calls) == 4

    def test_an_unreachable_page_is_refetched_under_the_next_prompt(self) -> None:
        calls: list[str] = []

        def down(method: str, url: str, timeout: float) -> int:
            calls.append(url)
            raise Unreachable(url)

        first = check_urls(cites("https://a.org/x"), {}, "p1", opener=down)
        check_urls(cites("https://a.org/x"), first.cache, "p2", opener=down)
        assert len(calls) == 2

    def test_the_stored_cache_holds_no_url_text(self) -> None:
        opener, _ = self.stub(200)
        checked = check_urls(cites("https://secret-host.org/private/path"), {}, "p1", opener=opener)
        with tempfile.TemporaryDirectory() as scratch:
            path = Path(scratch) / "session-urls.json"
            write_url_cache(path, checked.cache)
            text = path.read_text()
            assert "secret-host" not in text
            assert read_url_cache(path) == json.loads(text)


class APassIsBoundedByItsDeadline(unittest.TestCase):
    def test_thirty_urls_against_a_stuck_server_finish_within_the_deadline_and_leave_daemon_threads(
        self,
    ) -> None:
        release = threading.Event()
        self.addCleanup(release.set)

        def stuck(method: str, url: str, timeout: float) -> int:
            release.wait(30)
            return 200

        before = set(threading.enumerate())
        urls = [f"https://a.org/{number}" for number in range(30)]
        started = time.monotonic()
        result = check_urls(cites(*urls), {}, "p1", opener=stuck, deadline=0.3)
        assert time.monotonic() - started < 1.3
        assert {r.outcome for r in result.results.values()} == {UrlOutcome.SKIPPED}
        assert len(result.results) == 30
        started_here = set(threading.enumerate()) - before
        assert started_here
        assert all(thread.daemon for thread in started_here)

    def test_no_more_than_twenty_uncached_urls_are_fetched_in_a_pass(self) -> None:
        calls: list[str] = []

        def opener(method: str, url: str, timeout: float) -> int:
            calls.append(url)
            return 200

        result = check_urls(
            cites(*[f"https://a.org/{n}" for n in range(30)]), {}, "p1", opener=opener
        )
        assert len(calls) == 20
        skipped = [r for r in result.results.values() if r.outcome is UrlOutcome.SKIPPED]
        assert len(skipped) == 10


if __name__ == "__main__":
    unittest.main()
