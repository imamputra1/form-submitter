# tests/test_strategies.py
from __future__ import annotations

from typing import Any

import pytest

from core.models import FormField, FormSchema, GridField, OptionWeight, ParsedForm, QuestionRule, RuleDistribution
from strategies.ai_strategy import AIStrategy
from strategies.base_strategy import BaseStrategy
from strategies.classic_strategy import ClassicStrategy
from strategies.faker_generator import FakerGenerator
from strategies.probability_engine import (
    ProbabilityEngineError,
    distribute_fallback_weights,
    normalize_weights,
    weighted_choice,
)
from strategies.rule_resolver import HierarchicalRuleResolver


_DUMMY_QUESTION = QuestionRule(question_id="dummy_q", question_type="text", options=[])


class TestBaseStrategy:
    def test_cannot_instantiate_directly(self) -> None:
        with pytest.raises(TypeError):
            BaseStrategy()

    def test_subclass_must_override(self) -> None:
        class IncompleteStrategy(BaseStrategy):
            pass

        with pytest.raises(TypeError):
            IncompleteStrategy()


class TestProbabilityEngine:
    def test_normalize_weights_basic(self) -> None:
        weights = [0.4, 0.3, 0.2, 0.1]
        result = normalize_weights(weights)
        assert abs(sum(result) - 1.0) < 1e-10
        assert len(result) == 4

    def test_normalize_weights_zero_sum_fallback(self) -> None:
        weights = [0.0, 0.0, 0.0]
        result = normalize_weights(weights)
        assert abs(sum(result) - 1.0) < 1e-10
        assert all(r == pytest.approx(1.0 / 3) for r in result)

    def test_normalize_weights_empty_raises(self) -> None:
        with pytest.raises(ProbabilityEngineError):
            normalize_weights([])

    def test_weighted_choice_deterministic(self) -> None:
        options = ["A", "B", "C"]
        weights = [0.0, 1.0, 0.0]
        result = weighted_choice(options, weights, seed=42)
        assert result == "B"

    def test_weighted_choice_length_mismatch_raises(self) -> None:
        with pytest.raises(ProbabilityEngineError):
            weighted_choice(["A", "B"], [0.5])

    def test_distribute_fallback_weights(self) -> None:
        options = ["A", "B", "C", "D"]
        primary = {"A": 0.5, "B": 0.3}
        result = distribute_fallback_weights(options, primary)
        assert abs(sum(result) - 1.0) < 1e-10
        assert len(result) == 4
        assert result[0] == 0.5
        assert result[1] == 0.3
        assert result[2] == pytest.approx(0.1)
        assert result[3] == pytest.approx(0.1)

    def test_distribute_fallback_no_primary(self) -> None:
        options = ["A", "B"]
        result = distribute_fallback_weights(options, {})
        assert abs(sum(result) - 1.0) < 1e-10
        assert result[0] == pytest.approx(0.5)
        assert result[1] == pytest.approx(0.5)


class TestHierarchicalRuleResolver:
    def _make_rules(self, **kwargs: Any) -> RuleDistribution:
        question = QuestionRule(
            question_id="q1",
            question_type="radio",
            options=[
                OptionWeight(option_text="Yes", weight=0.5),
                OptionWeight(option_text="No", weight=0.5),
            ],
        )
        return RuleDistribution(
            form_schema=FormSchema(form_id="f1", title="Test", questions=[question]),
            **kwargs,
        )

    def test_question_specific_priority(self) -> None:
        rules = self._make_rules(distributions={"q1": [0.9, 0.1]})
        resolver = HierarchicalRuleResolver(rules)
        question = rules.form_schema.questions[0]

        result = resolver.resolve_weights(question)
        assert result == [0.9, 0.1]

    def test_section_match_priority(self) -> None:
        rules = self._make_rules(
            section_rules={"Satisfaction.*": [0.7, 0.3]},
        )
        resolver = HierarchicalRuleResolver(rules)
        question = rules.form_schema.questions[0]

        result = resolver.resolve_weights(question, section_title="Customer Satisfaction")
        assert result == [0.7, 0.3]

    def test_global_default_priority(self) -> None:
        rules = self._make_rules(global_default_weights=[0.6, 0.4])
        resolver = HierarchicalRuleResolver(rules)
        question = rules.form_schema.questions[0]

        result = resolver.resolve_weights(question)
        assert result == [0.6, 0.4]

    def test_uniform_fallback(self) -> None:
        rules = self._make_rules()
        resolver = HierarchicalRuleResolver(rules)
        question = rules.form_schema.questions[0]

        result = resolver.resolve_weights(question)
        assert result == [0.5, 0.5]

    def test_section_regex_case_insensitive(self) -> None:
        rules = self._make_rules(section_rules={"satisfaction": [0.8, 0.2]})
        resolver = HierarchicalRuleResolver(rules)
        question = rules.form_schema.questions[0]

        result = resolver.resolve_weights(question, section_title="SATISFACTION")
        assert result == [0.8, 0.2]

    def test_question_specific_overrides_section(self) -> None:
        rules = self._make_rules(
            distributions={"q1": [0.9, 0.1]},
            section_rules={".*": [0.1, 0.9]},
        )
        resolver = HierarchicalRuleResolver(rules)
        question = rules.form_schema.questions[0]

        result = resolver.resolve_weights(question, section_title="Any")
        assert result == [0.9, 0.1]

    def test_resolve_for_field_entry_id_priority(self) -> None:
        rules = self._make_rules(distributions={"entry.999": [0.9, 0.1]})
        resolver = HierarchicalRuleResolver(rules)
        field = FormField(
            entry_id="entry.999",
            title="Anything",
            field_type="RADIO",
            options=["X", "Y"],
        )
        result = resolver.resolve_for_field(field)
        assert result == [0.9, 0.1]

    def test_resolve_for_field_section_match(self) -> None:
        rules = self._make_rules(section_rules={".*Satisfaction.*": [0.8, 0.2]})
        resolver = HierarchicalRuleResolver(rules)
        field = FormField(
            entry_id="entry.999",
            title="Customer Satisfaction",
            field_type="RADIO",
            options=["X", "Y"],
        )
        result = resolver.resolve_for_field(field)
        assert result == [0.8, 0.2]

    def test_resolve_for_field_uniform_fallback(self) -> None:
        rules = self._make_rules()
        resolver = HierarchicalRuleResolver(rules)
        field = FormField(
            entry_id="entry.999",
            title="Unknown",
            field_type="RADIO",
            options=["X", "Y"],
        )
        result = resolver.resolve_for_field(field)
        assert result == [0.5, 0.5]


class TestClassicStrategy:
    def _make_parsed_form(self) -> ParsedForm:
        return ParsedForm(
            title="Test Form",
            fields=[
                FormField(
                    entry_id="entry.1001",
                    title="Pilihan Anda",
                    field_type="RADIO",
                    required=True,
                    options=["A", "B", "C"],
                ),
                FormField(
                    entry_id="entry.1002",
                    title="Nama Lengkap",
                    field_type="TEXT",
                    required=True,
                    options=[],
                ),
                FormField(
                    entry_id="entry.1003",
                    title="Bahasa",
                    field_type="CHECKBOX",
                    required=False,
                    options=["Python", "Go"],
                ),
            ],
        )

    def test_generate_payload_structure(self) -> None:
        parsed = self._make_parsed_form()
        rules = RuleDistribution(
            form_schema=FormSchema(form_id="f1", title="Test", questions=[_DUMMY_QUESTION]),
            global_seed=42,
        )
        strategy = ClassicStrategy()

        payload = strategy.generate_payload(parsed, rules)

        assert isinstance(payload, dict)
        assert "entry.1001" in payload
        assert "entry.1002" in payload
        assert "entry.1003" in payload
        assert payload["entry.1001"] in {"A", "B", "C"}
        assert isinstance(payload["entry.1002"], str)
        assert len(payload["entry.1002"]) > 0
        assert isinstance(payload["entry.1003"], list)

    def test_generate_payload_deterministic_with_seed(self) -> None:
        parsed = self._make_parsed_form()
        rules = RuleDistribution(
            form_schema=FormSchema(form_id="f1", title="Test", questions=[_DUMMY_QUESTION]),
            global_seed=42,
        )
        strategy = ClassicStrategy()

        payload1 = strategy.generate_payload(parsed, rules)
        payload2 = strategy.generate_payload(parsed, rules)

        assert payload1 == payload2

    def test_generate_payload_with_grid(self) -> None:
        parsed = ParsedForm(
            title="Test",
            fields=[
                GridField(
                    entry_id="entry.2001",
                    title="Matrix Row 1",
                    field_type="GRID",
                    required=True,
                    options=["Col A", "Col B"],
                    rows=["Row 1"],
                    columns=["Col A", "Col B"],
                ),
            ],
        )
        rules = RuleDistribution(
            form_schema=FormSchema(form_id="f1", title="Test", questions=[_DUMMY_QUESTION]),
            global_seed=42,
        )
        strategy = ClassicStrategy()

        payload = strategy.generate_payload(parsed, rules)
        assert payload["entry.2001"] in {"Col A", "Col B"}

    def test_generate_payload_with_text_field(self) -> None:
        parsed = ParsedForm(
            title="Test",
            fields=[
                FormField(
                    entry_id="entry.3001",
                    title="Email Address",
                    field_type="TEXT",
                    required=True,
                    options=[],
                ),
            ],
        )
        rules = RuleDistribution(
            form_schema=FormSchema(form_id="f1", title="Test", questions=[_DUMMY_QUESTION]),
            global_seed=42,
        )
        strategy = ClassicStrategy()

        payload = strategy.generate_payload(parsed, rules)
        assert "@" in payload["entry.3001"]

    def test_generate_payload_checkbox_returns_list(self) -> None:
        parsed = ParsedForm(
            title="Test",
            fields=[
                FormField(
                    entry_id="entry.4001",
                    title="Pilihan",
                    field_type="CHECKBOX",
                    required=True,
                    options=["X", "Y", "Z"],
                ),
            ],
        )
        rules = RuleDistribution(
            form_schema=FormSchema(form_id="f1", title="Test", questions=[_DUMMY_QUESTION]),
            global_seed=42,
        )
        strategy = ClassicStrategy()

        payload = strategy.generate_payload(parsed, rules)
        assert isinstance(payload["entry.4001"], list)
        assert len(payload["entry.4001"]) == 1
        assert payload["entry.4001"][0] in {"X", "Y", "Z"}


class TestAIStrategy:
    def test_raises_not_implemented(self) -> None:
        parsed = ParsedForm(
            title="Test",
            fields=[FormField(entry_id="entry.1", title="Q1", field_type="TEXT")],
        )
        rules = RuleDistribution(
            form_schema=FormSchema(form_id="f1", title="Test", questions=[_DUMMY_QUESTION])
        )
        strategy = AIStrategy()

        with pytest.raises(NotImplementedError):
            strategy.generate_payload(parsed, rules)
