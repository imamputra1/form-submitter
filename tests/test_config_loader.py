# tests/test_config_loader.py
from pathlib import Path

import pytest

from adapters.config_loader import ConfigLoaderError, load_app_config, load_form_rules
from core.models import AppConfig, RuleDistribution


class TestLoadAppConfig:
    def test_load_valid_config(self, tmp_path: Path) -> None:
        config_file = tmp_path / "app_settings.yaml"
        config_file.write_text(
            "mode: classic\ntarget_url: https://example.com/form\ntimeout: 10\n",
            encoding="utf-8",
        )
        config = load_app_config(config_file)
        assert isinstance(config, AppConfig)
        assert config.timeout == 10
        assert config.mode.value == "classic"

    def test_load_missing_file(self, tmp_path: Path) -> None:
        with pytest.raises(ConfigLoaderError):
            load_app_config(tmp_path / "missing.yaml")

    def test_load_invalid_schema(self, tmp_path: Path) -> None:
        config_file = tmp_path / "app_settings.yaml"
        config_file.write_text(
            "mode: invalid_mode\ntarget_url: https://example.com\n",
            encoding="utf-8",
        )
        with pytest.raises(ConfigLoaderError):
            load_app_config(config_file)


class TestLoadFormRules:
    def test_load_valid_rules(self, tmp_path: Path) -> None:
        rules_file = tmp_path / "form_rules.yaml"
        rules_file.write_text(
            "form_schema:\n  form_id: f001\n  title: Test\n  questions:\n    - question_id: q1\n      question_type: text\n",
            encoding="utf-8",
        )
        rules = load_form_rules(rules_file)
        assert isinstance(rules, RuleDistribution)
        assert rules.form_schema.form_id == "f001"

    def test_load_missing_file(self, tmp_path: Path) -> None:
        with pytest.raises(ConfigLoaderError):
            load_form_rules(tmp_path / "missing.yaml")

    def test_load_yaml_syntax_error(self, tmp_path: Path) -> None:
        rules_file = tmp_path / "form_rules.yaml"
        rules_file.write_text("form_schema: {invalid", encoding="utf-8")
        with pytest.raises(ConfigLoaderError):
            load_form_rules(rules_file)
