# tests/test_token_extractor.py
from __future__ import annotations

from adapters.token_extractor import extract_hidden_tokens


class TestTokenExtractor:
    def test_extract_all_tokens(self) -> None:
        html = """
        <form>
            <input type="hidden" name="fbzx" value="abc123">
            <input type="hidden" name="pageHistory" value="0,1">
            <input type="hidden" name="draftResponse" value="[]">
        </form>
        """
        tokens = extract_hidden_tokens(html)
        assert tokens["fbzx"] == "abc123"
        assert tokens["pageHistory"] == "0,1"
        assert tokens["draftResponse"] == "[]"

    def test_extract_missing_tokens(self) -> None:
        html = "<form></form>"
        tokens = extract_hidden_tokens(html)
        assert tokens == {}

    def test_extract_partial_tokens(self) -> None:
        html = '<input type="hidden" name="fbzx" value="tok">'
        tokens = extract_hidden_tokens(html)
        assert tokens == {"fbzx": "tok"}

    def test_ignores_non_hidden_inputs(self) -> None:
        html = '<input type="text" name="fbzx" value="nope">'
        tokens = extract_hidden_tokens(html)
        assert "fbzx" not in tokens
