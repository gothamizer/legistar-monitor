# legistar-monitor — maintenance notes

## How it runs
- `.github/workflows/check_hearings.yml` runs daily (08:17 UTC) and on manual
  dispatch, from `main`. It runs `check_new_hearings.py`, then
  `generate_web_page.py`, and deploys `docs/` to the `gh-pages` branch.
- The event history, `data/seen_events.json`, lives only on `gh-pages`. Each run
  restores it from there, updates it, and deploys it back. `gh-pages` history is
  the only backup: to undo a bad run, restore the file from an earlier commit on
  that branch.
- The API token is the `LEGISTAR_API_TOKEN` repository secret, passed to the
  script as an environment variable.

## When Legistar can't be read
- The script leaves the history untouched and publishes the last known schedule
  with a notice saying how old it is. The run still passes.
- After 3 days without a successful fetch the run fails (after deploying), which
  is what triggers GitHub's failure email. If you get that email, read the
  "Check for new hearings" step log for the HTTP status.
- If the history can't be restored or parsed, the run fails before doing
  anything. That is deliberate: starting from an empty history would mark every
  hearing as new and overwrite the real history.

## Things that have broken before
- June 2026: the API timed out and crashed the run. `legistar_api.py` now
  retries with backoff and has a timeout.
- December 2026: Legistar's edge (Akamai) began returning 403 "Access Denied" to
  default tool user agents (`python-requests`, `curl`) and to user agents
  containing a URL. The client now sends the plain name `legistar-monitor`. A
  403 with an HTML "Access Denied" body is this edge block; a 403 with an empty
  body is the API rejecting the token.
- December 2026: the Council's API page announced that every API key requested
  before December 14, 2026 must be re-registered. An old key gets a 403 with an
  empty body, the same as no key. A new key comes by email from the form at
  https://council.nyc.gov/legislation/api/ and goes in the `LEGISTAR_API_TOKEN`
  repository secret (Settings > Secrets and variables > Actions).
- A hearing's topic comes from a separate agenda-items lookup, not the event
  record. It used to be dropped whenever an event's date, time, location or
  status changed, which also stopped deferred hearings from being matched to
  their rescheduled dates. It is now carried over, and looked up again for
  recent hearings that have none.
