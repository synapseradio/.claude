"""Checking that a cited URL names a page that exists.

A hook's request bypasses the permission system, and a cited URL can come
from text a fetched page planted, so every connect goes only to a public
address. The whole phase runs under one deadline: a DNS lookup ignores the
socket timeout, so the lookups run in daemon threads that are joined against
the deadline and left behind when it passes.
"""

import contextlib
import http.client
import ipaddress
import queue
import socket
import ssl
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum
from typing import NamedTuple
from urllib.parse import urljoin, urlsplit

from .citations import UrlCitation
from .ledger import UrlCache, fingerprint

DEADLINE = 4.0
PER_REQUEST = 3.0
WORKERS = 8
PER_PASS = 20
MAX_REDIRECTS = 10

USER_AGENT = "epistemic-marks-citation-check"
REDIRECTS = frozenset({301, 302, 303, 307, 308})
MISSING_STATUSES = frozenset({404, 410})
WALLED_STATUSES = frozenset({401, 403, 407, 429, 451})
# A HEAD answer a server may give only to HEAD, or in place of the page.
RETRY_AS_GET = frozenset({403, 404, 405, 501})


class UrlOutcome(StrEnum):
    EXISTS = "exists"  # any HTTP answer outside the classes below, a 5xx included
    WALLED = "walled"  # 401, 403, 407, 429, 451: a wall in front of a page that may exist
    MISSING = "missing"  # 404, 410
    UNREACHABLE = "unreachable"  # no answer: DNS, connect, TLS or the request's own timeout
    SKIPPED = "skipped"  # a non-public address, past the per-pass cap, or past the deadline


@dataclass(frozen=True)
class UrlResult:
    outcome: UrlOutcome
    status: int | None


class NotPublic(Exception):
    """The URL's host resolves to an address outside the public internet, or the URL is not http(s)."""


class Unreachable(Exception):
    """The request got no HTTP answer."""


# (method, url, timeout seconds) -> the HTTP status of the final answer.
Opener = Callable[[str, str, float], int]


class UrlChecks(NamedTuple):
    results: dict[str, UrlResult]
    cache: UrlCache


def is_public(address) -> bool:
    mapped = getattr(address, "ipv4_mapped", None)
    address = mapped or address
    return address.is_global and not address.is_multicast


def resolve_host(host, port) -> list[str]:
    """The addresses `host` resolves to, in the resolver's order."""
    try:
        found = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except OSError as failure:
        raise Unreachable(str(failure)) from failure
    return list(dict.fromkeys(str(item[4][0]) for item in found))


class _Pinned(http.client.HTTPConnection):
    """A connection that connects to an address already checked, not to a second lookup of the host."""

    def __init__(self, host, port, address, timeout) -> None:
        super().__init__(host, port, timeout=timeout)
        self.address = address

    def connect(self) -> None:
        self.sock = socket.create_connection((self.address, self.port), self.timeout)


class _PinnedTls(_Pinned):
    def __init__(self, host, port, address, timeout) -> None:
        super().__init__(host, port, address, timeout)
        self.tls = ssl.create_default_context()

    def connect(self) -> None:
        super().connect()
        self.sock = self.tls.wrap_socket(self.sock, server_hostname=self.host)


def _request(method, parts, host, port, address, timeout) -> tuple[int, str | None]:
    """One request with no cookies, credentials or body, read as far as the status line and headers."""
    connect = _PinnedTls if parts.scheme == "https" else _Pinned
    connection = connect(host, port, address, timeout)
    headers = {"User-Agent": USER_AGENT, "Accept": "*/*", "Connection": "close"}
    if method == "GET":
        headers["Range"] = "bytes=0-0"
    target = parts.path or "/"
    if parts.query:
        target += f"?{parts.query}"
    try:
        connection.request(method, target, headers=headers)
        response = connection.getresponse()
        return response.status, response.getheader("Location")
    except (OSError, http.client.HTTPException) as failure:
        raise Unreachable(str(failure)) from failure
    finally:
        connection.close()


def public_opener(
    method,
    url,
    timeout,
    *,
    resolve: Callable[[str, int], list[str]] = resolve_host,
    admit: Callable[[ipaddress.IPv4Address | ipaddress.IPv6Address], bool] = is_public,
) -> int:
    """The status of `url`, following up to MAX_REDIRECTS redirects, each hop checked before it is connected to.

    Raises NotPublic where any hop resolves to an address `admit` refuses.
    """
    status = 0
    for _ in range(MAX_REDIRECTS + 1):
        parts = urlsplit(url)
        try:
            host = (parts.hostname or "").encode("idna").decode("ascii")
            port = parts.port or (443 if parts.scheme == "https" else 80)
        except ValueError as failure:
            raise NotPublic(url) from failure
        if parts.scheme not in {"http", "https"} or not host:
            raise NotPublic(url)
        addresses = resolve(host, port)
        if not addresses or not all(admit(ipaddress.ip_address(item)) for item in addresses):
            raise NotPublic(host)
        status, location = _request(method, parts, host, port, addresses[0], timeout)
        if status not in REDIRECTS or not location:
            return status
        url = urljoin(url, location)
    return status


def classify(status) -> UrlOutcome:
    if status in MISSING_STATUSES:
        return UrlOutcome.MISSING
    if status in WALLED_STATUSES:
        return UrlOutcome.WALLED
    return UrlOutcome.EXISTS


def _probe(opener, url) -> UrlResult:
    """HEAD first, then a one-byte GET where HEAD may have been refused or answered in the page's place."""
    try:
        status = opener("HEAD", url, PER_REQUEST)
        if status in RETRY_AS_GET:
            with contextlib.suppress(Unreachable):
                status = opener("GET", url, PER_REQUEST)
    except NotPublic:
        return UrlResult(UrlOutcome.SKIPPED, None)
    except Unreachable:
        return UrlResult(UrlOutcome.UNREACHABLE, None)
    return UrlResult(classify(status), status)


def _reusable(entry, prompt_id) -> UrlResult | None:
    """The cached result, where it still holds.

    A page found stays found for the session. A page missing or unreachable
    holds only for the prompt that found it, so a fix or a network that
    came back shows on the next prompt.
    """
    outcome = entry.get("outcome")
    status = entry.get("status")
    if outcome in {UrlOutcome.EXISTS, UrlOutcome.WALLED}:
        return UrlResult(UrlOutcome(outcome), status)
    held_for_prompt = outcome in {UrlOutcome.MISSING, UrlOutcome.UNREACHABLE}
    if held_for_prompt and prompt_id is not None and entry.get("prompt_id") == prompt_id:
        return UrlResult(UrlOutcome(outcome), status)
    return None


def _fetch_all(urls, opener, deadline) -> dict[str, UrlResult]:
    """Every URL probed on at most WORKERS daemon threads, the unfinished ones left out at the deadline."""
    pending: queue.SimpleQueue[str] = queue.SimpleQueue()
    for url in urls:
        pending.put(url)
    results: dict[str, UrlResult] = {}

    def work() -> None:
        while True:
            try:
                url = pending.get_nowait()
            except queue.Empty:
                return
            results[url] = _probe(opener, url)

    threads = [threading.Thread(target=work, daemon=True) for _ in range(min(WORKERS, len(urls)))]
    for thread in threads:
        thread.start()
    stop = time.monotonic() + deadline
    for thread in threads:
        thread.join(max(0.0, stop - time.monotonic()))
    return dict(results)


def check_urls(
    cites: list[UrlCitation],
    cache: UrlCache,
    prompt_id: str | None,
    *,
    opener: Opener | None = None,
    deadline: float = DEADLINE,
) -> UrlChecks:
    """What each cited URL answered, and the cache with this pass's answers added.

    `opener` defaults to public_opener, looked up when the pass runs. A URL
    past PER_PASS uncached ones, or unfinished at `deadline`, is SKIPPED.
    """
    fetch = opener or public_opener
    results: dict[str, UrlResult] = {}
    todo = []
    for url in dict.fromkeys(cite.url for cite in cites):
        reused = _reusable(cache.get(fingerprint(url), {}), prompt_id)
        if reused:
            results[url] = reused
        else:
            todo.append(url)
    for url in todo[PER_PASS:]:
        results[url] = UrlResult(UrlOutcome.SKIPPED, None)
    fetched = _fetch_all(todo[:PER_PASS], fetch, deadline) if todo else {}
    updated = dict(cache)
    for url in todo[:PER_PASS]:
        result = fetched.get(url, UrlResult(UrlOutcome.SKIPPED, None))
        results[url] = result
        if result.outcome is not UrlOutcome.SKIPPED:
            updated[fingerprint(url)] = {
                "outcome": result.outcome.value,
                "prompt_id": prompt_id,
                "status": result.status,
            }
    return UrlChecks(results, updated)
