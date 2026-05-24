# tests/test_cli.py
from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from main import _build_parser, _override_from_cli, main


class TestArgparseCLI:
    def test_help_flag(self, capsys: pytest.CaptureFixture[str]) -> None:
        parser = _build_parser()
        with pytest.raises(SystemExit) as exc_info:
            parser.parse_args(["--help"])
        assert exc_info.value.code == 0

    def test_url_argument(self) -> None:
        parser = _build_parser()
        args = parser.parse_args(["--url", "https://example.com/form"])
        assert args.url == "https://example.com/form"

    def test_count_argument(self) -> None:
        parser = _build_parser()
        args = parser.parse_args(["--count", "100"])
        assert args.count == 100

    def test_mode_argument(self) -> None:
        parser = _build_parser()
        args = parser.parse_args(["--mode", "classic"])
        assert args.mode == "classic"

    def test_seed_argument(self) -> None:
        parser = _build_parser()
        args = parser.parse_args(["--seed", "42"])
        assert args.seed == 42

    def test_debug_flag(self) -> None:
        parser = _build_parser()
        args = parser.parse_args(["--debug"])
        assert args.debug is True

    def test_short_debug_flag(self) -> None:
        parser = _build_parser()
        args = parser.parse_args(["-v"])
        assert args.debug is True


class TestRuntimeOverride:
    def test_override_url(self) -> None:
        settings = MagicMock()
        args = MagicMock(url="https://new.com", count=None, mode=None)
        _override_from_cli(settings, args)
        assert settings.target_url == "https://new.com"

    def test_override_count(self) -> None:
        settings = MagicMock()
        args = MagicMock(url=None, count=50, mode=None)
        _override_from_cli(settings, args)
        assert settings.count == 50

    def test_override_mode(self) -> None:
        settings = MagicMock()
        args = MagicMock(url=None, count=None, mode="ai")
        _override_from_cli(settings, args)
        assert settings.mode == "ai"

    def test_no_override_when_none(self) -> None:
        settings = MagicMock()
        settings.target_url = "https://old.com"
        settings.count = 10
        args = MagicMock(url=None, count=None, mode=None)
        _override_from_cli(settings, args)
        assert settings.target_url == "https://old.com"
        assert settings.count == 10


class TestMainExecution:
    @patch("main.load_all_configs")
    @patch("main.Engine")
    def test_main_success(self, mock_engine_class, mock_load) -> None:
        mock_settings = MagicMock()
        mock_settings.target_url = "https://example.com/form"
        mock_settings.count = 1
        mock_rules = MagicMock()
        mock_submitter = MagicMock()
        mock_load.return_value = (mock_settings, mock_rules, mock_submitter)

        mock_engine = MagicMock()
        mock_engine.run.return_value = True
        mock_engine_class.return_value = mock_engine

        result = main(["--url", "https://example.com/form", "--count", "1"])
        assert result == 0
        mock_engine.run.assert_called_once()

    @patch("main.load_all_configs")
    def test_main_no_url(self, mock_load) -> None:
        mock_settings = MagicMock()
        mock_settings.target_url = None
        mock_settings.count = 1
        mock_rules = MagicMock()
        mock_submitter = MagicMock()
        mock_load.return_value = (mock_settings, mock_rules, mock_submitter)

        result = main(["--count", "1"])
        assert result == 1

    @patch("main.load_all_configs")
    @patch("main.Engine")
    def test_main_submission_failure(self, mock_engine_class, mock_load) -> None:
        mock_settings = MagicMock()
        mock_settings.target_url = "https://example.com/form"
        mock_settings.count = 1
        mock_rules = MagicMock()
        mock_submitter = MagicMock()
        mock_load.return_value = (mock_settings, mock_rules, mock_submitter)

        mock_engine = MagicMock()
        mock_engine.run.side_effect = Exception("Crash")
        mock_engine_class.return_value = mock_engine

        result = main(["--url", "https://example.com/form"])
        assert result == 1
