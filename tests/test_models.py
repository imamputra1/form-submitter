# tests/test_models.py
import pytest
from pydantic import ValidationError

from core.models import AppConfig, FormSchema, Mode, OptionWeight, QuestionRule, RuleDistribution


class TestAppConfig:
    def test_default_mode_is_classic(self) -> None:
        config = AppConfig(target_url="https://example.com/form")
        assert config.mode == Mode.CLASSIC
        assert config.timeout == 30
        assert config.max_retries == 3

    def test_ai_mode_accepted(self) -> None:
        config = AppConfig(mode=Mode.AI, target_url="https://example.com/form")
        assert config.mode == Mode.AI

    def test_invalid_url_raises(self) -> None:
        with pytest.raises(ValidationError):
            AppConfig(target_url="not-a-url")

    def test_timeout_bounds(self) -> None:
        with pytest.raises(ValidationError):
            AppConfig(target_url="https://example.com", timeout=0)


class TestFormSchema:
    def test_valid_schema(self) -> None:
        schema = FormSchema(
            form_id="f001",
            title="Test Form",
            questions=[
                QuestionRule(
                    question_id="q1",
                    question_type="radio",
                    options=[OptionWeight(option_text="Yes", weight=0.5)],
                )
            ],
        )
        assert schema.form_id == "f001"
        assert len(schema.questions) == 1


class TestRuleDistribution:
    def test_with_global_seed(self) -> None:
        schema = FormSchema(
            form_id="f001",
            title="Test",
            questions=[QuestionRule(question_id="q1", question_type="text")],
        )
        rules = RuleDistribution(form_schema=schema, global_seed=42)
        assert rules.global_seed == 42
        assert rules.distributions == {}
