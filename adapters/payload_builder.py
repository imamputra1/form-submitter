# adapters/payload_builder.py
from __future__ import annotations

from typing import Any


def build_submission_payload(
    answers: dict[str, Any],
    tokens: dict[str, str],
    page_history: str | None = None,
) -> dict[str, Any]:
    """Merge answers with hidden tokens into final POST payload.

    Args:
        answers: Mapping of entry IDs to generated values.
        tokens: Hidden session tokens (fbzx, draftResponse, etc.).
        page_history: Comma-separated page indices for multi-page bypass.

    Returns:
        Combined dictionary ready for x-www-form-urlencoded encoding.
    """
    payload: dict[str, Any] = {}
    payload.update(tokens)
    payload.update(answers)

    if page_history is not None:
        payload["pageHistory"] = page_history

    return payload
