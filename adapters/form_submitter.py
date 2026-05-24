# adapters/form_submitter.py
from __future__ import annotations

import time
from typing import Any

import requests
from bs4 import BeautifulSoup

from adapters.payload_builder import build_submission_payload
from adapters.token_extractor import extract_hidden_tokens
from core.models import GFormSubmitError


class FormSubmitter:
    """HTTP client for submitting Google Forms with resiliency and state machine support."""

    _DEFAULT_HEADERS: dict[str, str] = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
        "Accept-Encoding": "gzip, deflate, br",
        "Referer": "",
    }

    def __init__(self, session: requests.Session | None = None) -> None:
        self._session = session or requests.Session()
        self._session.headers.update(self._DEFAULT_HEADERS)

    @staticmethod
    def _to_response_url(view_url: str) -> str:
        """Convert viewform URL to formResponse endpoint."""
        return view_url.replace("/viewform", "/formResponse")

    def submit(
        self,
        response_url: str,
        payload: dict[str, Any],
        timeout: int = 30,
        max_retries: int = 3,
    ) -> requests.Response:
        """Execute POST with exponential backoff retry.

        Args:
            response_url: Target /formResponse URL.
            payload: Final payload dictionary.
            timeout: Request timeout in seconds.
            max_retries: Number of retry attempts on transient failures.

        Returns:
            HTTP Response object.

        Raises:
            GFormSubmitError: On persistent failure or non-retryable HTTP error.
        """
        last_exception: Exception | None = None

        for attempt in range(max_retries + 1):
            try:
                response = self._session.post(
                    response_url,
                    data=payload,
                    timeout=timeout,
                    allow_redirects=True,
                )
                response.raise_for_status()
                return response
            except (requests.ConnectionError, requests.ReadTimeout) as exc:
                last_exception = exc
                if attempt < max_retries:
                    time.sleep(2 ** attempt)
            except requests.HTTPError as exc:
                raise GFormSubmitError(
                    f"HTTP {exc.response.status_code if exc.response else 'unknown'}"
                ) from exc

        raise GFormSubmitError(
            f"Failed after {max_retries} retries: {last_exception}"
        ) from last_exception

    def submit_linear_bypass(
        self,
        view_url: str,
        answers: dict[str, Any],
        page_count: int,
    ) -> requests.Response:
        """Submit multi-page linear form in a single POST.

        Args:
            view_url: Public viewform URL.
            answers: Complete answers for all pages.
            page_count: Number of pages (pageHistory will be 0..page_count).

        Returns:
            HTTP Response from final submission.
        """
        html = self._fetch_view_page(view_url)
        tokens = extract_hidden_tokens(html)
        page_history = ",".join(str(i) for i in range(page_count + 1))
        payload = build_submission_payload(answers, tokens, page_history)
        response_url = self._to_response_url(view_url)
        return self.submit(response_url, payload)

    def submit_progressive(
        self,
        view_url: str,
        answers_by_page: list[dict[str, Any]],
    ) -> requests.Response:
        """State machine for multi-page branching forms.

        Args:
            view_url: Initial public viewform URL.
            answers_by_page: List of answer dicts per page index.

        Returns:
            Final HTTP Response object.
        """
        current_url = view_url
        draft_response: str | None = None

        for page_idx, page_answers in enumerate(answers_by_page):
            html = self._fetch_view_page(current_url)
            tokens = extract_hidden_tokens(html)

            if draft_response:
                tokens["draftResponse"] = draft_response

            tokens["pageHistory"] = ",".join(str(i) for i in range(page_idx + 1))
            payload = build_submission_payload(page_answers, tokens)
            response_url = self._to_response_url(current_url)

            response = self.submit(response_url, payload)

            if self.is_submission_successful(response.text):
                return response

            draft_response = self._extract_draft_response(response.text)
            if draft_response is None and page_idx < len(answers_by_page) - 1:
                raise GFormSubmitError("Cannot extract draftResponse for next page")

            current_url = response.url

        return response

    def is_submission_successful(self, html: str) -> bool:
        """Scan confirmation indicators in response HTML.

        Args:
            html: Raw HTML from POST response.

        Returns:
            True if confirmation string detected.
        """
        indicators = [
            "Tanggapan Anda telah direkam",
            "Response telah direkam",
            "Your response has been recorded",
            "Thanks for submitting",
            "Terima kasih telah mengirimkan",
            "Formulir telah disubmit",
            "Form telah terkirim",
        ]
        lower_html = html.lower()
        return any(ind.lower() in lower_html for ind in indicators)

    def _fetch_view_page(self, url: str) -> str:
        """GET form view page and return raw HTML."""
        response = self._session.get(url, timeout=30, allow_redirects=True)
        response.raise_for_status()
        return response.text

    def _extract_draft_response(self, html: str) -> str | None:
        """Extract draftResponse token from response HTML."""
        tokens = extract_hidden_tokens(html)
        return tokens.get("draftResponse")
