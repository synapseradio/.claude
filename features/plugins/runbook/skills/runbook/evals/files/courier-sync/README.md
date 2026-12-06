# courier-sync

A nightly job that copies parcel statuses from the courier API into the local store.

## How a run goes

The scheduler starts `src/sync_job.py` at 02:00 by the cron line in `config/sync.toml`.
The job asks the courier API for one page of parcels after another, about 400 pages a night, and stores each page as it arrives.

## The two limits

| Setting | Where it applies | What happens when it is passed |
| --- | --- | --- |
| `request_timeout_seconds` | one request to the courier API | the request fails and the run ends |
| `run_limit_seconds` | the whole run | the scheduler stops the run |

The job log reports either event with the word `timeout`.

## Checks

`make test` runs the unit tests.
