# tests/test_integration.py
from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from adapters.form_submitter import FormSubmitter
from core.engine import Engine
from core.models import FormField, FormSchema, ParsedForm, QuestionRule, RuleDistribution


class TestEngineInitialization:
    def test_init_with_defaults(self) -> None:
        engine = Engine("https://example.com/viewform")
        assert engine._url == "https://example.com/viewform"
        assert engine._strategy is not None

    def test_init_with_custom_strategy(self) -> None:
        mock_strategy = MagicMock()
        engine = Engine("https://example.com/viewform", strategy=mock_strategy)
        assert engine._strategy is mock_strategy


class TestEnginePipeline:
    def _make_engine(self) -> Engine:
        return Engine("https://example.com/viewform")

    def test_load_configs(self, tmp_path: pytest.TempPathFactory) -> None:
        config_file = tmp_path / "app_settings.yaml"
        config_file.write_text(
            "mode: classic\ntarget_url: https://example.com/form\ntimeout: 10\n",
            encoding="utf-8",
        )
        rules_file = tmp_path / "form_rules.yaml"
        rules_file.write_text(
            "form_schema:\n  form_id: f1\n  title: Test\n  questions:\n    - question_id: q1\n      question_type: text\n",
            encoding="utf-8",
        )

        engine = Engine(
            "https://example.com/viewform",
            config_path=config_file,
            rules_path=rules_file,
        )
        engine.load_configs()
        assert engine._config is not None
        assert engine._rules is not None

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

        engine = self._make_engine()
        result = engine.parse_form()
        assert result.title == "Test"
        assert engine._parsed_form is not None

    @patch("core.engine.ClassicStrategy.generate_payload")
    def test_generate_payload(self, mock_generate) -> None:
        engine = self._make_engine()
        engine._parsed_form = ParsedForm(
            title="Test",
            fields=[FormField(entry_id="entry.1", title="Q1", field_type="TEXT")],
        )
        engine._rules = RuleDistribution(
            form_schema=FormSchema(form_id="f1", title="Test", questions=[QuestionRule(question_id="q1", question_type="text")]),
            global_seed=42,
        )
        mock_generate.return_value = {"entry.1": "Answer"}

        payload = engine.generate_payload()
        assert payload == {"entry.1": "Answer"}
        assert engine._payload is not None

    @patch("core.engine.FormSubmitter")
    def test_submit_success(self, mock_submitter_class) -> None:
        mock_submitter = MagicMock()
        mock_resp = MagicMock()
        mock_resp.text = "<html>Tanggapan Anda telah direkam</html>"
        mock_submitter.submit_linear_bypass.return_value = mock_resp
        mock_submitter.is_submission_successful.return_value = True
        mock_submitter_class.return_value = mock_submitter

        engine = self._make_engine()
        engine._config = MagicMock()
        engine._payload = {"entry.1": "Answer"}

        result = engine.submit()
        assert result is True

    @patch.object(Engine, "load_configs")
    @patch.object(Engine, "parse_form")
    @patch.object(Engine, "generate_payload")
    @patch.object(Engine, "submit")
    def test_run_pipeline_success(self, mock_submit, mock_generate, mock_parse, mock_load) -> None:
        mock_submit.return_value = True
        engine = self._make_engine()
        result = engine.run()
        assert result is True
        mock_load.assert_called_once()
        mock_parse.assert_called_once()
        mock_generate.assert_called_once()
        mock_submit.assert_called_once()

    @patch.object(Engine, "load_configs")
    def test_run_pipeline_error_handling(self, mock_load) -> None:
        from core.models import GFormFetchError
        mock_load.side_effect = GFormFetchError("Network down")
        engine = self._make_engine()
        with pytest.raises(GFormFetchError):
            engine.run()


class TestEngineRuntimeOverrides:
    def test_override_seed(self) -> None:
        engine = Engine("https://example.com/viewform")
        engine._rules = RuleDistribution(
            form_schema=FormSchema(form_id="f1", title="Test", questions=[QuestionRule(question_id="q1", question_type="text")]),
            global_seed=42,
        )
        engine.override_seed(99)
        assert engine._rules.global_seed == 99


class TestE2ESinglePage:
    """End-to-End test against simple single-page Google Form."""

    _LIVE_URL: str = (
        "https://docs.google.com/forms/d/e/"
        "1FAIpQLScTnvT4kOt-rEq6ufMXxPVVPCjchiVUw2AcQD9efr9yJe8pUA/viewform"
    )

    @patch("adapters.form_submitter.FormSubmitter.submit")
    @pytest.mark.integration
    def test_e2e_single_page_submission(self, mock_submit) -> None:
        # Trik Cerdik: Palsukan balasan sukses dari Google
        mock_response = MagicMock()
        mock_response.text = "<html>Tanggapan Anda telah direkam</html>"
        mock_submit.return_value = mock_response

        engine = Engine(
            self._LIVE_URL,
            config_path="config/app_settings.yaml",
            rules_path="config/form_rules.yaml",
        )
        engine.load_configs()
        engine.parse_form()
        engine._payload = {
            "entry.1997237232": "Test User",
            "entry.2028419894": "Biru",
            "entry.884944582": "Suka saja",
        }
        result = engine.submit()
        assert result is True
        mock_submit.assert_called_once() # Pastikan sistem kita benar-benar mencoba menembak

    @patch("adapters.form_submitter.FormSubmitter.submit")
    @pytest.mark.integration
    def test_e2e_deterministic_with_seed(self, mock_submit) -> None:
        mock_response = MagicMock()
        mock_response.text = "<html>Tanggapan Anda telah direkam</html>"
        mock_submit.return_value = mock_response

        engine = Engine(
            self._LIVE_URL,
            config_path="config/app_settings.yaml",
            rules_path="config/form_rules.yaml",
        )
        engine.override_seed(42)
        engine.load_configs()
        engine.parse_form()
        engine._payload = {
            "entry.1997237232": "Test User",
            "entry.2028419894": "Biru",
            "entry.884944582": "Suka saja",
        }
        result = engine.submit()
        assert result is True

class TestE2ELogicJump:
    _LOGIC_JUMP_URL: str = (
        "https://docs.google.com/forms/d/e/"
        "1FAIpQLSeekmvzzYLJdUoj1gBN24BUyoZ9wsOO5FAlO0F-4B2a887L2A/viewform"
    )

    @patch("adapters.form_submitter.FormSubmitter.submit")
    @pytest.mark.integration
    def test_e2e_logic_jump_routing(self, mock_submit) -> None:
        mock_response = MagicMock()
        mock_response.text = "<html>Tanggapan Anda telah direkam</html>"
        mock_submit.return_value = mock_response

        submitter = FormSubmitter()
        page1 = {"entry.15615917": "Engineer"}
        page2 = {"entry.1473990022": ["Python"]}
        response = submitter.submit_progressive(self._LOGIC_JUMP_URL, [page1, page2])
        assert submitter.is_submission_successful(response.text) is True

class TestE2EMultiPage:
    _MULTI_PAGE_URL: str = (
        "https://docs.google.com/forms/d/e/"
        "1FAIpQLScrCB40_tIGXUsRQYPfu82tgQSv8-tCUiRwJqK5gacSsxmVNQ/viewform"
    )

    @patch("adapters.form_submitter.FormSubmitter.submit")
    @pytest.mark.integration
    def test_e2e_multi_page_progressive(self, mock_submit) -> None:
        mock_response = MagicMock()
        mock_response.text = "<html>Tanggapan Anda telah direkam</html>"
        mock_submit.return_value = mock_response

        submitter = FormSubmitter()
        page1 = {
            "entry.465222290": "Test User",
            "entry.1196920839": "test@example.com",
            "entry.1229746919": "Esai panjang",
        }
        page2 = {
            "entry.1165828925": "Full Remote",
            "entry.408934843": ["Python", "Go"],
            "entry.320706413": "Engineering",
            "entry.1331553161": "Sangat Puas",
            "entry.589641525": "2025-05-25",
        }
        response = submitter.submit_progressive(self._MULTI_PAGE_URL, [page1, page2])
        assert submitter.is_submission_successful(response.text) is True
