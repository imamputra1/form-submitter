# tests/test_utils.py
from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

from utils.json_schema_dump import dump_schema
from utils.payload_dry_run import dry_run
from utils.proxy_checker import check_proxy, load_proxy_list


class TestPayloadDryRun:
    @patch("utils.payload_dry_run.GFormNetworkFetcher")
    @patch("utils.payload_dry_run.extract_fb_public_load_data")
    @patch("utils.payload_dry_run.sanitize_fb_data")
    @patch("utils.payload_dry_run.map_raw_to_parsed_form")
    @patch("utils.payload_dry_run.load_all_configs")
    def test_dry_run_outputs_json(
        self, mock_load, mock_map, mock_sanitize, mock_extract, mock_fetcher, capsys
    ) -> None:
        mock_fetcher_instance = MagicMock()
        mock_fetcher_instance.fetch.return_value = "<html>test</html>"
        mock_fetcher.return_value = mock_fetcher_instance

        mock_extract.return_value = "var FB_PUBLIC_LOAD_DATA_ = []"
        mock_sanitize.return_value = []
        from core.models import FormField, FormSchema, ParsedForm, QuestionRule, RuleDistribution
        mock_map.return_value = ParsedForm(
            title="Test Form",
            fields=[FormField(entry_id="entry.1", title="Q1", field_type="TEXT")],
        )
        mock_load.return_value = (
            MagicMock(),
            RuleDistribution(
                form_schema=FormSchema(form_id="f1", title="Test", questions=[QuestionRule(question_id="q1", question_type="text")]),
                global_seed=42,
            ),
            MagicMock(),
        )

        dry_run("https://example.com/form", count=2)
        captured = capsys.readouterr()
        assert "Test Form" in captured.out
        assert "entry.1" in captured.out


class TestProxyChecker:
    def test_load_proxy_list(self, tmp_path: Path) -> None:
        proxy_file = tmp_path / "proxies.txt"
        proxy_file.write_text("http://proxy1:8080\n\nsocks5://proxy2:1080\n", encoding="utf-8")
        result = load_proxy_list(str(proxy_file))
        assert result == ["http://proxy1:8080", "socks5://proxy2:1080"]

    @patch("utils.proxy_checker.requests.get")
    def test_check_proxy_alive(self, mock_get) -> None:
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_get.return_value = mock_resp

        result = check_proxy("http://proxy1:8080")
        assert result["status"] == "alive"
        assert result["http_code"] == 200
        assert result["latency_ms"] is not None

    @patch("utils.proxy_checker.requests.get")
    def test_check_proxy_dead(self, mock_get) -> None:
        from requests import RequestException
        mock_get.side_effect = RequestException("timeout")

        result = check_proxy("http://dead:8080")
        assert result["status"] == "dead"
        assert result["error"] is not None


class TestJsonSchemaDump:
    @patch("utils.json_schema_dump.GFormNetworkFetcher")
    @patch("utils.json_schema_dump.extract_fb_public_load_data")
    @patch("utils.json_schema_dump.sanitize_fb_data")
    def test_dump_schema_creates_file(
        self, mock_sanitize, mock_extract, mock_fetcher, tmp_path: Path
    ) -> None:
        mock_fetcher_instance = MagicMock()
        mock_fetcher_instance.fetch.return_value = "<html>test</html>"
        mock_fetcher.return_value = mock_fetcher_instance

        mock_extract.return_value = "var FB_PUBLIC_LOAD_DATA_ = {}"
        mock_sanitize.return_value = {"key": "value", "nested": [1, 2, 3]}

        out_file = tmp_path / "test_schema.json"
        dump_schema("https://example.com/form", str(out_file))

        assert out_file.exists()
        data = json.loads(out_file.read_text(encoding="utf-8"))
        assert data["key"] == "value"
        assert data["nested"] == [1, 2, 3]
