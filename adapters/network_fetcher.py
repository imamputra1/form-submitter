# adapters/network_fetcher.py
from __future__ import annotations

import time

import requests

from adapters.fingerprint import FingerprintRotator
from core.models import GFormFetchError


class GFormNetworkFetcher:
    """HTTP client for fetching Google Form public HTML."""

    _DEFAULT_HEADERS: dict[str, str] = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
        "Accept-Encoding": "gzip, deflate, br",
        "DNT": "1",
        "Connection": "keep-alive",
    }

    def __init__(self, session: requests.Session | None = None) -> None:
        self._session = session or requests.Session()
        if not hasattr(self._session, "headers"):
            self._session.headers = {}  # type: ignore[attr-defined]
        self._session.headers.update(self._DEFAULT_HEADERS)

    def fetch(self, url: str, timeout: int = 30, max_retries: int = 3) -> str:
        """Perform HTTP GET with retries.

        Args:
            url: Public Google Form URL.
            timeout: Request timeout in seconds.
            max_retries: Number of retry attempts on failure.

        Returns:
            Raw HTML response body.

        Raises:
            GFormFetchError: On persistent network failure or non-200 status.
        """
        last_exception: Exception | None = None

        for attempt in range(max_retries + 1):
            try:
                response = self._session.get(url, timeout=timeout, allow_redirects=True)
                response.raise_for_status()
                return response.text
            except requests.HTTPError as exc:
                if exc.response is not None and exc.response.status_code in (404, 410):
                    raise GFormFetchError(
                        f"Form unavailable (HTTP {exc.response.status_code})"
                    ) from exc
                last_exception = exc
            except requests.RequestException as exc:
                last_exception = exc

            if attempt < max_retries:
                time.sleep(2 ** attempt)

        raise GFormFetchError(
            f"Failed after {max_retries} retries: {last_exception}"
        ) from last_exception
