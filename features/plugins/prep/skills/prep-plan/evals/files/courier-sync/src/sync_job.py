"""Copy parcel statuses from the courier API into the local store."""

import logging
from collections.abc import Callable, Iterator
from dataclasses import dataclass

log = logging.getLogger(__name__)

PAGE_SIZE = 50

Rows = list[dict[str, str]]
Fetch = Callable[[str, str, int], Rows]
Store = Callable[[Rows], None]


@dataclass(frozen=True)
class SyncConfig:
    """Hold the settings of one run."""

    base_url: str
    token: str
    request_timeout_seconds: int
    run_limit_seconds: int


def pages(config: SyncConfig, fetch: Fetch) -> Iterator[Rows]:
    """Yield each page of parcel statuses, one request after another."""
    page = 1
    while True:
        url = f"{config.base_url}/parcels?page={page}&size={PAGE_SIZE}"
        log.info("GET %s token=%s", url, config.token)
        rows = fetch(url, config.token, config.request_timeout_seconds)
        if not rows:
            return
        yield rows
        page += 1


def run(config: SyncConfig, fetch: Fetch, store: Store) -> int:
    """Store every page and return the count of parcels written."""
    written = 0
    for rows in pages(config, fetch):
        store(rows)
        written += len(rows)
    return written
