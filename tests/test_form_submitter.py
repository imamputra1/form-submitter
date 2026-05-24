# tests/test_form_submitter.py
from __future__ import annotations

from unittest.mock import MagicMock

import pytest
import requests

from adapters.form_submitter import FormSubmitter
from core.models import GFormSubmitError


class TestFormSubmitter:
    def test_to_response_url(self) -> None:
        sub = FormSubmitter(session=MagicMock())
        result = sub._to_response_url(
            "https://docs.google.com/forms/d/e/xxx/viewform"
        )
        assert result == "https://docs.google.com/forms/d/e/xxx/formResponse"

    def test_submit_success(self) -> None:
        mock_session = MagicMock()
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.raise_for_status.return_value = None
        mock_session.post.return_value = mock_resp

        sub = FormSubmitter(session=mock_session)
        resp = sub.submit("https://example.com/formResponse", {"entry.1": "A"})
        assert resp.status_code == 200
        mock_session.post.assert_called_once()

    def test_submit_retry_on_connection_error(self) -> None:
        mock_session = MagicMock()
        mock_resp_ok = MagicMock()
        mock_resp_ok.status_code = 200
        mock_resp_ok.raise_for_status.return_value = None

        mock_session.post.side_effect = [
            requests.ConnectionError("fail"),
            mock_resp_ok,
        ]

        sub = FormSubmitter(session=mock_session)
        resp = sub.submit(
            "https://example.com/formResponse", {"entry.1": "A"}, max_retries=1
        )
        assert resp.status_code == 200
        assert mock_session.post.call_count == 2

    def test_submit_retry_on_read_timeout(self) -> None:
        mock_session = MagicMock()
        mock_resp_ok = MagicMock()
        mock_resp_ok.status_code = 200
        mock_resp_ok.raise_for_status.return_value = None

        mock_session.post.side_effect = [
            requests.ReadTimeout("timeout"),
            mock_resp_ok,
        ]

        sub = FormSubmitter(session=mock_session)
        resp = sub.submit(
            "https://example.com/formResponse", {"entry.1": "A"}, max_retries=1
        )
        assert resp.status_code == 200
        assert mock_session.post.call_count == 2

    def test_submit_retry_exhausted_raises(self) -> None:
        mock_session = MagicMock()
        mock_session.post.side_effect = requests.ConnectionError("fail")

        sub = FormSubmitter(session=mock_session)
        with pytest.raises(GFormSubmitError):
            sub.submit(
                "https://example.com/formResponse", {"entry.1": "A"}, max_retries=1
            )

    def test_submit_http_error_not_retryable(self) -> None:
        mock_session = MagicMock()
        mock_resp = MagicMock()
        mock_resp.status_code = 403
        mock_resp.raise_for_status.side_effect = requests.HTTPError(
            response=mock_resp
        )
        mock_session.post.return_value = mock_resp

        sub = FormSubmitter(session=mock_session)
        with pytest.raises(GFormSubmitError):
            sub.submit("https://example.com/formResponse", {"entry.1": "A"})

    def test_is_submission_successful_indonesian(self) -> None:
        sub = FormSubmitter(session=MagicMock())
        html = "<html><body>Tanggapan Anda telah direkam</body></html>"
        assert sub.is_submission_successful(html) is True

    def test_is_submission_successful_english(self) -> None:
        sub = FormSubmitter(session=MagicMock())
        html = "<html><body>Your response has been recorded</body></html>"
        assert sub.is_submission_successful(html) is True

    def test_is_submission_successful_false(self) -> None:
        sub = FormSubmitter(session=MagicMock())
        html = "<html><body>Please fill out this form</body></html>"
        assert sub.is_submission_successful(html) is False

    def test_submit_linear_bypass(self) -> None:
        mock_session = MagicMock()

        mock_view_resp = MagicMock()
        mock_view_resp.text = '<input type="hidden" name="fbzx" value="token123">'
        mock_view_resp.raise_for_status.return_value = None
        mock_session.get.return_value = mock_view_resp

        mock_post_resp = MagicMock()
        mock_post_resp.status_code = 200
        mock_post_resp.raise_for_status.return_value = None
        mock_session.post.return_value = mock_post_resp

        sub = FormSubmitter(session=mock_session)
        answers = {"entry.1": "A", "entry.2": "B"}
        resp = sub.submit_linear_bypass(
            "https://example.com/viewform", answers, page_count=2
        )

        assert resp.status_code == 200
        call_args = mock_session.post.call_args
        payload = call_args.kwargs.get("data") or call_args[1].get("data")
        assert payload["fbzx"] == "token123"
        assert payload["pageHistory"] == "0,1,2"
        assert payload["entry.1"] == "A"

    def test_submit_progressive_success_on_first_page(self) -> None:
        mock_session = MagicMock()

        mock_view_resp = MagicMock()
        mock_view_resp.text = '<input type="hidden" name="fbzx" value="tok1">'
        mock_view_resp.raise_for_status.return_value = None
        mock_session.get.return_value = mock_view_resp

        mock_post_resp = MagicMock()
        mock_post_resp.text = "<html>Tanggapan Anda telah direkam</html>"
        mock_post_resp.status_code = 200
        mock_post_resp.raise_for_status.return_value = None
        mock_session.post.return_value = mock_post_resp

        sub = FormSubmitter(session=mock_session)
        result = sub.submit_progressive(
            "https://example.com/viewform", [{"entry.1": "A"}]
        )
        assert result is True
        assert mock_session.post.call_count == 1

    def test_submit_progressive_multi_page(self) -> None:
        mock_session = MagicMock()

        view_resp1 = MagicMock()
        view_resp1.text = '<input type="hidden" name="fbzx" value="tok1">'
        view_resp1.raise_for_status.return_value = None

        view_resp2 = MagicMock()
        view_resp2.text = '<input type="hidden" name="fbzx" value="tok2">'
        view_resp2.raise_for_status.return_value = None

        mock_session.get.side_effect = [view_resp1, view_resp2]

        post_resp1 = MagicMock()
        post_resp1.text = (
            '<html>Page 2 <input type="hidden" name="draftResponse" value="dummy_draft_token"></html>'
        )
        post_resp1.status_code = 200
        post_resp1.raise_for_status.return_value = None
        post_resp1.url = "https://example.com/viewform?page=2"

        post_resp2 = MagicMock()
        post_resp2.text = "<html>Tanggapan Anda telah direkam</html>"
        post_resp2.status_code = 200
        post_resp2.raise_for_status.return_value = None

        mock_session.post.side_effect = [post_resp1, post_resp2]

        sub = FormSubmitter(session=mock_session)
        answers = [{"entry.1": "A"}, {"entry.2": "B"}]
        result = sub.submit_progressive("https://example.com/viewform", answers)

        assert result is True
        assert mock_session.post.call_count == 2

        calls = mock_session.post.call_args_list
        payload1 = calls[0].kwargs.get("data") or calls[0][1].get("data")
        payload2 = calls[1].kwargs.get("data") or calls[1][1].get("data")
        assert payload1["pageHistory"] == "0"
        assert payload2["pageHistory"] == "0,1"
