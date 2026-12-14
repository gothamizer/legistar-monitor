#!/usr/bin/env python3
"""Legistar Web API client: only the two calls the monitor makes."""
import os

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

TIMEOUT = (10, 60)  # (connect, read) seconds
PAGE_SIZE = 1000

# Legistar's edge (Akamai) answers 403 "Access Denied" to default tool user agents
# (python-requests, curl) and to ones that contain a URL. A plain name passes.
USER_AGENT = "legistar-monitor"


class LegistarError(Exception):
    """A request failed after retries, or returned something other than 200."""


class LegistarAPI:
    def __init__(self, client="nyc", token=None):
        self.base_url = f"https://webapi.legistar.com/v1/{client}"
        self.token = token or os.environ.get("LEGISTAR_API_TOKEN")
        self.session = requests.Session()
        self.session.headers["User-Agent"] = USER_AGENT
        # The API drops connections and returns 5xx now and then; retry with backoff.
        retry = Retry(total=4, backoff_factor=2, status_forcelist=(429, 500, 502, 503, 504),
                      allowed_methods=frozenset(["GET"]), raise_on_status=False)
        self.session.mount("https://", HTTPAdapter(max_retries=retry))

    def get(self, endpoint, params=None):
        params = dict(params or {})
        if self.token:
            params["token"] = self.token
        try:
            response = self.session.get(f"{self.base_url}/{endpoint}", params=params, timeout=TIMEOUT)
        except requests.exceptions.RequestException as e:
            # Only the exception type: its message carries the URL, token included.
            raise LegistarError(f"{endpoint}: {type(e).__name__}") from None
        if response.status_code != 200:
            raise LegistarError(f"{endpoint}: HTTP {response.status_code} {response.text[:200]!r}")
        return response.json()

    def get_events_since(self, start_date):
        """All events dated on or after start_date. Raises if any page fails, so a
        partial list is never mistaken for the full calendar."""
        events = []
        while True:
            page = self.get("events", {
                "$filter": f"EventDate ge datetime'{start_date:%Y-%m-%d}'",
                "$top": PAGE_SIZE,
                "$skip": len(events),
            })
            events.extend(page)
            if len(page) < PAGE_SIZE:
                return events

    def get_event_items(self, event_id):
        return self.get(f"events/{event_id}/eventitems")
