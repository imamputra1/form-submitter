# strategies/classic_strategy.py
from __future__ import annotations

import random
from typing import Any

from core.models import FormField, ParsedForm, RuleDistribution
from strategies.base_strategy import BaseStrategy
from strategies.faker_generator import FakerGenerator
from strategies.probability_engine import weighted_choice
from strategies.rule_resolver import HierarchicalRuleResolver


class ClassicStrategy(BaseStrategy):
    """Deterministic weighted-random form filling strategy."""

    def __init__(
        self,
        resolver: HierarchicalRuleResolver | None = None,
        generator: FakerGenerator | None = None,
    ) -> None:
        self._resolver = resolver
        self._generator = generator

    def generate_payload(
        self,
        parsed_form: ParsedForm,
        rules: RuleDistribution,
    ) -> dict[str, Any]:
        """Generate payload combining rule resolver and data generator.

        Args:
            parsed_form: Parsed form with entry IDs and field metadata.
            rules: Rule distribution configuration.

        Returns:
            Dictionary mapping entry_id to generated answer value.
        """
        generator = self._generator
        if generator is None and rules.global_seed is not None:
            generator = FakerGenerator(seed=rules.global_seed)
        elif generator is None:
            generator = FakerGenerator()

        resolver = self._resolver or HierarchicalRuleResolver(rules)

        if rules.global_seed is not None:
            random.seed(rules.global_seed)

        payload: dict[str, Any] = {}

        for field in parsed_form.fields:
            if field.field_type in {"RADIO", "DROPDOWN", "SCALE"}:
                if field.options:
                    weights = resolver.resolve_for_field(field)
                    payload[field.entry_id] = weighted_choice(
                        field.options, weights, seed=None
                    )
                else:
                    payload[field.entry_id] = ""

            elif field.field_type == "CHECKBOX":
                if field.options:
                    weights = resolver.resolve_for_field(field)
                    selected = weighted_choice(
                        field.options, weights, seed=None
                    )
                    payload[field.entry_id] = [selected]
                else:
                    payload[field.entry_id] = []

            elif field.field_type == "GRID":
                if field.options:
                    weights = resolver.resolve_for_field(field)
                    payload[field.entry_id] = weighted_choice(
                        field.options, weights, seed=None
                    )
                else:
                    payload[field.entry_id] = ""

            else:
                payload[field.entry_id] = generator.generate(
                    field.title, field.field_type
                )

        return payload
