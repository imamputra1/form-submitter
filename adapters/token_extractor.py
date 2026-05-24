# adapters/token_extractor.py
from __future__ import annotations

from bs4 import BeautifulSoup


def extract_hidden_tokens(html: str) -> dict[str, str]:
    """Extract hidden session tokens from Google Form HTML.

    Args:
        html: Raw HTML from form view page.

    Returns:
        Dictionary of token names to values (fbzx, pageHistory, draftResponse).
    """
    soup = BeautifulSoup(html, "html.parser")
    tokens: dict[str, str] = {}

    for name in ("fbzx", "pageHistory", "draftResponse"):
        tag = soup.find("input", attrs={"name": name, "type": "hidden"})
        if tag and tag.get("value"):
            tokens[name] = str(tag["value"])

    return tokens
