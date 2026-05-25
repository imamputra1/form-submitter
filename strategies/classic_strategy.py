# strategies/classic_strategy.py
from __future__ import annotations

import random
from typing import Any

from core.models import ParsedForm, RuleDistribution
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
        """Generate payload combining rule resolver and data generator."""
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
            # 0. Ekstrak aturan spesifik dari YAML untuk ID pertanyaan ini
            rule = next((r for r in rules.form_schema.questions if r.question_id == field.entry_id), None)

            # 1. PRIORITAS UTAMA: Patuhi YAML jika menggunakan random_weighted dan ada opsi (mengatasi fallback TEXT)
            if rule and rule.fill_strategy == "random_weighted" and rule.options:
                opts = [opt.option_text for opt in rule.options]
                w = [opt.weight for opt in rule.options]
                selected_option = weighted_choice(opts, w, seed=None)
                
                # Pastikan format output sesuai dengan kebutuhan Google (Checkbox butuh list)
                if field.field_type == "CHECKBOX" or rule.question_type == "checkbox":
                    payload[field.entry_id] = [selected_option]
                else:
                    payload[field.entry_id] = selected_option
                continue

            # 2. PRIORITAS KEDUA: Jika YAML secara eksplisit memaksa Faker tertentu
            if rule and rule.fill_strategy.startswith("faker_"):
                payload[field.entry_id] = generator.generate(field.title, "TEXT")
                continue

            # 3. JIKA TIDAK ADA DI YAML ATAU TIDAK MATCH: Fallback ke logika bawaan Parser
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
