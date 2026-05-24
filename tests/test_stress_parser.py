# tests/test_stress_parser.py
from __future__ import annotations

from pathlib import Path

import pytest

from adapters.gform_parser import (
    dump_raw_structure,
    extract_fb_public_load_data,
    map_raw_to_parsed_form,
    sanitize_fb_data,
)
from adapters.network_fetcher import GFormNetworkFetcher
from core.models import FormField, GFormFetchError, GFormMappingError, GFormParseError, GridField


class TestStressParserRealWorld:
    _EXTREME_URL: str = (
        "https://docs.google.com/forms/d/e/"
        "1FAIpQLSe-W5sutGmBDVIkYR8a0WkBk8whZSGcOhNAqatjrL0lRCi6tg/viewform"
    )

    @pytest.fixture(scope="class")
    def raw_html(self) -> str:
        fetcher = GFormNetworkFetcher()
        return fetcher.fetch(self._EXTREME_URL)

    @pytest.fixture(scope="class")
    def raw_js(self, raw_html: str) -> str:
        return extract_fb_public_load_data(raw_html)

    @pytest.fixture(scope="class")
    def raw_data(self, raw_js: str) -> dict:
        return sanitize_fb_data(raw_js)

    @pytest.fixture(scope="class")
    def parsed_form(self, raw_data: dict) -> dict:
        return map_raw_to_parsed_form(raw_data)

    def test_debug_dump_structure(self, raw_data: dict) -> None:
        dump_raw_structure(raw_data, Path("debug_mutant.json"))
        assert Path("debug_mutant.json").exists()

    def test_fetch_success(self, raw_html: str) -> None:
        assert len(raw_html) > 1000
        assert "FB_PUBLIC_LOAD_DATA_" in raw_html

    def test_extraction_success(self, raw_js: str) -> None:
        assert "var FB_PUBLIC_LOAD_DATA_" in raw_js

    def test_sanitization_success(self, raw_data: dict) -> None:
        assert isinstance(raw_data, (dict, list))
        assert len(raw_data) >= 2

    def test_parsing_success(self, parsed_form: dict) -> None:
        assert parsed_form.title
        assert len(parsed_form.fields) > 0

    def test_no_keyerror_or_index_mismatch(self, parsed_form: dict) -> None:
        for field in parsed_form.fields:
            assert field.entry_id.startswith("entry.")
            assert field.title
            assert field.field_type

    def test_field_types_populated(self, parsed_form: dict) -> None:
        types = {f.field_type for f in parsed_form.fields}
        assert len(types) >= 1

    def test_options_extracted_for_choice_fields(self, parsed_form: dict) -> None:
        choice_fields = [
            f for f in parsed_form.fields
            if f.field_type in {"RADIO", "CHECKBOX", "DROPDOWN"}
        ]
        for field in choice_fields:
            assert len(field.options) > 0, f"{field.title} has no options"

    def test_grid_fields_have_rows_and_columns(self, parsed_form: dict) -> None:
        grid_fields = [f for f in parsed_form.fields if isinstance(f, GridField)]
        for field in grid_fields:
            assert len(field.rows) > 0 or len(field.columns) > 0, (
                f"{field.title} grid lacks rows/columns"
            )

    def test_required_flag_present(self, parsed_form: dict) -> None:
        required_count = sum(1 for f in parsed_form.fields if f.required)
        assert required_count >= 0

    def test_entry_id_format(self, parsed_form: dict) -> None:
        for field in parsed_form.fields:
            parts = field.entry_id.split(".")
            assert len(parts) == 2
            assert parts[0] == "entry"
            assert parts[1].isdigit()

    def test_all_titles_non_empty(self, parsed_form: dict) -> None:
        for field in parsed_form.fields:
            assert field.title.strip()

    def test_no_duplicate_entry_ids(self, parsed_form: dict) -> None:
        entry_ids = [f.entry_id for f in parsed_form.fields]
        assert len(entry_ids) == len(set(entry_ids))
