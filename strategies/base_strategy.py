# strategies/base_strategy.py
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from core.models import ParsedForm, RuleDistribution


class BaseStrategy(ABC):
    """Abstract base class for form filling strategies."""

    @abstractmethod
    def generate_payload(
        self,
        parsed_form: ParsedForm,
        rules: RuleDistribution,
    ) -> dict[str, Any]:
        """Generate submission payload from parsed form and rules.

        Args:
            parsed_form: Parsed form structure with entry IDs.
            rules: Rule distribution with weights and strategies.

        Returns:
            Dictionary mapping entry IDs to generated values.
        """
        ...
