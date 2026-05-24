# strategies/rule_resolver.py
from __future__ import annotations

import re
from typing import Any

from core.models import FormField, QuestionRule, RuleDistribution
from strategies.probability_engine import normalize_weights


class RuleResolverError(Exception):
    """Raised when rule resolution fails."""


class HierarchicalRuleResolver:
    """Resolves rules with cascading priority: Specific -> Section -> Global."""

    def __init__(self, rules: RuleDistribution) -> None:
        self._rules = rules

    def match_section(self, section_title: str) -> list[float] | None:
        """Find section rule matching title via regex.

        Args:
            section_title: Title of the form section.

        Returns:
            Matching weight array or None.
        """
        for pattern, weights in self._rules.section_rules.items():
            if re.search(pattern, section_title, re.IGNORECASE):
                return weights
        return None

    def resolve_weights(
        self,
        question: QuestionRule,
        section_title: str = "",
    ) -> list[float]:
        """Resolve final weights for a question using hierarchy.

        Priority:
        1. Question-specific distribution (by question_id)
        2. Section-level rule (regex match on section_title)
        3. Global default weights
        4. Uniform fallback

        Args:
            question: Question rule from schema.
            section_title: Optional section title for matching.

        Returns:
            Weight array aligned with question options.
        """
        option_texts = [o.option_text for o in question.options]

        if question.question_id in self._rules.distributions:
            return _align_weights(
                self._rules.distributions[question.question_id],
                len(option_texts),
            )

        section_weights = self.match_section(section_title) if section_title else None
        if section_weights is not None:
            return _align_weights(section_weights, len(option_texts))

        if self._rules.global_default_weights:
            return _align_weights(self._rules.global_default_weights, len(option_texts))

        n = len(option_texts)
        return [1.0 / n] * n if n > 0 else []

    def resolve_for_field(self, field: FormField) -> list[float]:
        """Resolve weights for a parsed form field using entry_id and title.

        Priority:
        1. Entry-specific distribution (by entry_id)
        2. Section-level rule (regex match on title)
        3. Global default weights
        4. Uniform fallback

        Args:
            field: Parsed form field with options.

        Returns:
            Weight array aligned with field options.
        """
        option_texts = field.options
        n = len(option_texts)

        if field.entry_id in self._rules.distributions:
            return _align_weights(self._rules.distributions[field.entry_id], n)

        section_weights = self.match_section(field.title)
        if section_weights is not None:
            return _align_weights(section_weights, n)

        if self._rules.global_default_weights:
            return _align_weights(self._rules.global_default_weights, n)

        return [1.0 / n] * n if n > 0 else []


def _align_weights(weights: list[float], target_length: int) -> list[float]:
    """Align weight array to target length; normalize to sum 1.0."""
    if len(weights) < target_length:
        total = sum(weights)
        remaining = max(0.0, 1.0 - total)
        extra_count = target_length - len(weights)
        weights = list(weights) + [remaining / extra_count] * extra_count
    elif len(weights) > target_length:
        weights = weights[:target_length]
    return normalize_weights(weights)
