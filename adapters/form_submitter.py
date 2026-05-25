# adapters/form_submitter.py
from __future__ import annotations

import time
from typing import Any

import requests

from adapters.fingerprint import FingerprintRotator
from adapters.payload_builder import build_submission_payload
from adapters.token_extractor import extract_hidden_tokens
from core.models import GFormSubmitError


class FormSubmitter:
    """HTTP client with per-request session isolation and fingerprint rotation."""

    def __init__(
        self,
        session: requests.Session | None = None,
        rotator: FingerprintRotator | None = None,
    ) -> None:
        self._session = session
        self._rotator = rotator or FingerprintRotator()

    def _create_isolated_session(self) -> requests.Session:
        """Build fresh session with rotated fingerprint."""
        session = requests.Session()
        headers = self._rotator.rotate()
        session.headers.update(headers)
        return session

    @staticmethod
    def _to_response_url(view_url: str) -> str:
        return view_url.replace("/viewform", "/formResponse")

    def submit(
        self,
        response_url: str,
        payload: dict[str, Any],
        timeout: int = 30,
        max_retries: int = 3,
    ) -> requests.Response:
        last_exception: Exception | None = None
        session = self._session or self._create_isolated_session()

        for attempt in range(max_retries + 1):
            try:
                # PERBAIKAN UTAMA: Tidak ada lagi tanda titik-titik ( ... )
                response = session.post(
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
                
        # Jaring pengaman mutlak agar linter tidak protes "response is possibly unbound"
        raise GFormSubmitError(f"Max retries exceeded: {last_exception}") from last_exception

    def submit_linear_bypass(
        self,
        view_url: str,
        answers: dict[str, Any],
        page_count: int,
    ) -> requests.Response:
        session = self._create_isolated_session()
        html = self._fetch_view_page(view_url, session)
        tokens = extract_hidden_tokens(html)
        page_history = ",".join(str(i) for i in range(page_count + 1))
        payload = build_submission_payload(answers, tokens, page_history)
        response_url = self._to_response_url(view_url)
        return self._post_with_session(session, response_url, payload)

    def submit_progressive(
        self,
        view_url: str,
        answers_by_page: list[dict[str, Any]],
    ) -> requests.Response:
        session = self._create_isolated_session()
        current_url = view_url
        draft_response: str | None = None

        for page_idx, page_answers in enumerate(answers_by_page):
            html = self._fetch_view_page(current_url, session)
            tokens = extract_hidden_tokens(html)

            if draft_response:
                tokens["draftResponse"] = draft_response

            tokens["pageHistory"] = ",".join(str(i) for i in range(page_idx + 1))
            payload = build_submission_payload(page_answers, tokens)
            response_url = self._to_response_url(current_url)

            response = self._post_with_session(session, response_url, payload)

            if self.is_submission_successful(response.text):
                return response

            draft_response = self._extract_draft_response(response.text)
            if draft_response is None and page_idx < len(answers_by_page) - 1:
                raise GFormSubmitError("Cannot extract draftResponse for next page")

            current_url = response.url

        return response

    def is_submission_successful(self, html: str) -> bool:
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

    def _fetch_view_page(self, url: str, session: requests.Session) -> str:
        response = session.get(url, timeout=30, allow_redirects=True)
        response.raise_for_status()
        return response.text

    def _post_with_session(
        self,
        session: requests.Session,
        response_url: str,
        payload: dict[str, Any],
    ) -> requests.Response:
        try:
            response = session.post(
                response_url,
                data=payload,
                timeout=30,
                allow_redirects=True,
            )
            response.raise_for_status()
            return response
        except (requests.ConnectionError, requests.ReadTimeout) as exc:
            raise GFormSubmitError(f"Network error: {exc}") from exc
        except requests.HTTPError as exc:
            raise GFormSubmitError(
                f"HTTP {exc.response.status_code if exc.response else 'unknown'}"
            ) from exc

    def _extract_draft_response(self, html: str) -> str | None:
        tokens = extract_hidden_tokens(html)
        return tokens.get("draftResponse")
