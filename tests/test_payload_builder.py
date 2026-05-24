# tests/test_payload_builder.py
from __future__ import annotations

from adapters.payload_builder import build_submission_payload


class TestPayloadBuilder:
    def test_build_payload_with_answers_and_tokens(self) -> None:
        answers = {"entry.1": "Yes", "entry.2": ["A", "B"]}
        tokens = {"fbzx": "abc"}
        payload = build_submission_payload(answers, tokens)
        assert payload["entry.1"] == "Yes"
        assert payload["fbzx"] == "abc"
        assert "pageHistory" not in payload

    def test_build_with_page_history(self) -> None:
        payload = build_submission_payload({}, {}, "0,1,2")
        assert payload["pageHistory"] == "0,1,2"

    def test_answers_override_tokens_on_collision(self) -> None:
        answers = {"fbzx": "from_answers"}
        tokens = {"fbzx": "from_tokens"}
        payload = build_submission_payload(answers, tokens)
        assert payload["fbzx"] == "from_answers"

    def test_checkbox_list_preserved(self) -> None:
        answers = {"entry.1": ["X", "Y"]}
        payload = build_submission_payload(answers, {})
        assert payload["entry.1"] == ["X", "Y"]
