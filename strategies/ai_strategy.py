# strategies/ai_strategy.py
from __future__ import annotations

from typing import Any

from core.models import ParsedForm, RuleDistribution
from strategies.base_strategy import BaseStrategy


class AIStrategy(BaseStrategy):
    """AI-powered form filling strategy (placeholder for future implementation)."""

    def generate_payload(
        self,
        parsed_form: ParsedForm,
        rules: RuleDistribution,
    ) -> dict[str, Any]:
        """Generate payload using AI generation (not yet implemented).

        Raises:
            NotImplementedError: Always, until AI integration is built.
        """
        raise NotImplementedError(
            "AI strategy payload generation is not yet implemented. "
            "Use ClassicStrategy for deterministic filling."
        )
