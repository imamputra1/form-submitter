# strategies/probability_engine.py
from __future__ import annotations

import random
from typing import Any


class ProbabilityEngineError(Exception):
    """Raised when probability calculation fails."""


def normalize_weights(weights: list[float]) -> list[float]:
    """Normalize weight array so sum equals 1.0.

    Args:
        weights: Raw weight values.

    Returns:
        Normalized weights summing to 1.0.

    Raises:
        ProbabilityEngineError: If weights array is empty or sum is zero.
    """
    if not weights:
        raise ProbabilityEngineError("Weights array cannot be empty")

    total = sum(weights)
    if total == 0:
        n = len(weights)
        return [1.0 / n] * n

    return [w / total for w in weights]


def weighted_choice(
    options: list[str],
    weights: list[float],
    seed: int | None = None,
) -> str:
    """Select one option using weighted random sampling.

    Args:
        options: Available option texts.
        weights: Corresponding weight values.
        seed: Optional random seed for reproducibility.

    Returns:
        Selected option text.

    Raises:
        ProbabilityEngineError: If options and weights length mismatch.
    """
    if len(options) != len(weights):
        raise ProbabilityEngineError(
            f"Options ({len(options)}) and weights ({len(weights)}) length mismatch"
        )

    if not options:
        raise ProbabilityEngineError("Options cannot be empty")

    if seed is not None:
        random.seed(seed)

    normalized = normalize_weights(weights)
    return random.choices(options, weights=normalized, k=1)[0]


def distribute_fallback_weights(
    options: list[str],
    primary_weights: dict[str, float],
) -> list[float]:
    """Distribute remaining probability evenly among unspecified options.

    Args:
        options: All available options.
        primary_weights: Mapping of option text to its assigned weight.

    Returns:
        Complete weight array aligned with options order.
    """
    if not options:
        raise ProbabilityEngineError("Options cannot be empty")

    assigned_total = sum(primary_weights.get(opt, 0.0) for opt in options)
    remaining = max(0.0, 1.0 - assigned_total)
    unassigned = [opt for opt in options if opt not in primary_weights]

    raw_weights: list[float] = []
    for opt in options:
        if opt in primary_weights:
            raw_weights.append(primary_weights[opt])
        elif unassigned:
            raw_weights.append(remaining / len(unassigned))
        else:
            raw_weights.append(0.0)

    return normalize_weights(raw_weights)
