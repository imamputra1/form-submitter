# tests/test_engine.py
from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from core.engine import Engine
from core.models import AppConfig, FormField, Mode, ParsedForm


class TestEngine:
    def test_init(self) -> None:
        engine = Engine("https://example.com/form")
        assert engine._url == "https://example.com/form"

    @patch("core.engine.load_app_config")
    @patch("core.engine.load_form_rules")
    def test_load_configs(self, mock_rules, mock_config) -> None:
        mock_config.return_value = AppConfig(
            mode=Mode.CLASSIC, target_url="https://example.com"
        )
        mock_rules.return_value = MagicMock()

        engine = Engine("https://example.com/form")
        engine.load_configs()

        assert engine._config is not None
        assert engine._config.mode == Mode.CLASSIC

    @patch("core.engine.GFormNetworkFetcher")
    @patch("core.engine.extract_fb_public_load_data")
    @patch("core.engine.sanitize_fb_data")
    @patch("core.engine.map_raw_to_parsed_form")
    def test_parse_form(self, mock_map, mock_sanitize, mock_extract, mock_fetcher) -> None:
        mock_fetcher_instance = MagicMock()
        mock_fetcher_instance.fetch.return_value = "<html>test</html>"
        mock_fetcher.return_value = mock_fetcher_instance

        mock_extract.return_value = "var FB_PUBLIC_LOAD_DATA_ = []"
        mock_sanitize.return_value = []
        expected = ParsedForm(
            title="Test",
            fields=[FormField(entry_id="entry.1", title="Q1", field_type="TEXT")],
        )
        mock_map.return_value = expected

        engine = Engine("https://example.com/form")
        result = engine.parse_form()

        assert result.title == "Test"
        assert len(result.fields) == 1
