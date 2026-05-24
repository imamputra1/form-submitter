# tests/test_network_fetcher.py
from __future__ import annotations

from unittest.mock import MagicMock

import pytest
import requests

from adapters.network_fetcher import GFormNetworkFetcher
from core.models import GFormFetchError


class TestGFormNetworkFetcher:
    def test_fetch_success(self) -> None:
        mock_session = MagicMock(spec=requests.Session)
        mock_session.headers = {}
        mock_response = MagicMock()
        mock_response.text = "<html>form</html>"
        mock_response.status_code = 200
        mock_response.raise_for_status.return_value = None
        mock_session.get.return_value = mock_response

        fetcher = GFormNetworkFetcher(session=mock_session)
        result = fetcher.fetch("https://docs.google.com/forms/d/e/test/viewform")

        assert result == "<html>form</html>"
        mock_session.get.assert_called_once()

    def test_fetch_404_raises(self) -> None:
        mock_session = MagicMock(spec=requests.Session)
        mock_session.headers = {}
        mock_response = MagicMock()
        mock_response.status_code = 404
        mock_response.raise_for_status.side_effect = requests.HTTPError(
            response=mock_response
        )
        mock_session.get.return_value = mock_response

        fetcher = GFormNetworkFetcher(session=mock_session)
        with pytest.raises(GFormFetchError):
            fetcher.fetch("https://example.com/form")

    def test_fetch_retry_then_success(self) -> None:
        mock_session = MagicMock(spec=requests.Session)
        mock_session.headers = {}
        mock_response_ok = MagicMock()
        mock_response_ok.text = "ok"
        mock_response_ok.status_code = 200
        mock_response_ok.raise_for_status.return_value = None

        mock_response_err = MagicMock()
        mock_response_err.status_code = 500
        mock_response_err.raise_for_status.side_effect = requests.HTTPError(
            response=mock_response_err
        )

        mock_session.get.side_effect = [mock_response_err, mock_response_ok]

        fetcher = GFormNetworkFetcher(session=mock_session)
        result = fetcher.fetch("https://example.com/form", max_retries=1)

        assert result == "ok"
        assert mock_session.get.call_count == 2
