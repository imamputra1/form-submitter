# tests/test_config_models.py
from __future__ import annotations

from datetime import datetime

import pytest
from pydantic import ValidationError

from core.models import AppSettings, FormRules, SubmitterConfig


class TestAppSettings:
    def test_default_values(self) -> None:
        settings = AppSettings()
        assert settings.mode.value == "classic"
        assert settings.timeout == 30
        assert settings.max_retries == 3
        assert settings.delay_min == 0.5
        assert settings.delay_max == 2.0
        assert settings.count == 1

    def test_url_validation(self) -> None:
        with pytest.raises(ValidationError):
            AppSettings(target_url="not-a-url")

    def test_delay_max_less_than_min_raises(self) -> None:
        with pytest.raises(ValidationError):
            AppSettings(delay_min=5.0, delay_max=1.0)

    def test_count_bounds(self) -> None:
        with pytest.raises(ValidationError):
            AppSettings(count=0)
        with pytest.raises(ValidationError):
            AppSettings(count=10001)

    def test_start_time_optional(self) -> None:
        settings = AppSettings(start_time=datetime.now())
        assert settings.start_time is not None

    def test_mode_enum(self) -> None:
        settings = AppSettings(mode="ai")
        assert settings.mode.value == "ai"


class TestSubmitterConfig:
    def test_default_locale(self) -> None:
        config = SubmitterConfig()
        assert config.faker_locale == "id_ID"

    def test_keyword_map(self) -> None:
        config = SubmitterConfig(keyword_map={"nama": "name", "email": "email"})
        assert config.keyword_map["nama"] == "name"

    def test_fallback_values(self) -> None:
        config = SubmitterConfig(fallback_values={"text": "default"})
        assert config.fallback_values["text"] == "default"

    def test_user_agent_default(self) -> None:
        config = SubmitterConfig()
        assert "Mozilla" in config.user_agent


class TestFormRules:
    def test_seed_validation(self) -> None:
        with pytest.raises(ValidationError):
            FormRules(global_seed=-1)

    def test_distributions(self) -> None:
        from core.models import FormSchema, QuestionRule
        rules = FormRules(
            form_schema=FormSchema(
                form_id="f1",
                title="Test",
                questions=[QuestionRule(question_id="q1", question_type="text")],
            ),
            distributions={"q1": [0.5, 0.5]},
        )
        assert rules.distributions["q1"] == [0.5, 0.5]
