# tests/test_gform_parser.py
from __future__ import annotations

import pytest

from adapters.gform_parser import (
    extract_fb_public_load_data,
    map_raw_to_parsed_form,
    sanitize_fb_data,
)
from core.models import GFormMappingError, GFormParseError, ParsedForm


class TestExtractFbPublicLoadData:
    def test_extract_success(self) -> None:
        html = (
            "<html><head></head><body>"
            '<script>var FB_PUBLIC_LOAD_DATA_ = [null, null];</script>'
            "</body></html>"
        )
        result = extract_fb_public_load_data(html)
        assert "FB_PUBLIC_LOAD_DATA_" in result

    def test_extract_missing_raises(self) -> None:
        html = "<html><body><script>var OTHER = 1;</script></body></html>"
        with pytest.raises(GFormParseError):
            extract_fb_public_load_data(html)


class TestSanitizeFbData:
    def test_sanitize_valid(self) -> None:
        raw = 'var FB_PUBLIC_LOAD_DATA_ = [null, [1, "Title", null, null]];'
        result = sanitize_fb_data(raw)
        assert isinstance(result, list)
        assert result[1] == [1, "Title", None, None]

    def test_sanitize_invalid_json(self) -> None:
        raw = "var FB_PUBLIC_LOAD_DATA_ = [invalid;"
        with pytest.raises(GFormParseError):
            sanitize_fb_data(raw)

    def test_sanitize_no_match(self) -> None:
        raw = "var OTHER = 1;"
        with pytest.raises(GFormParseError):
            sanitize_fb_data(raw)


class TestMapRawToParsedForm:
    def test_map_minimal_valid(self) -> None:
        # Menggunakan struktur pembungkus baru yang sesuai dengan form nyata
        raw = [
            None,  # Index 0
            [
                "Test Form",  # Index 1[0]: Judul Form
                [
                    # Index 1[1]: Array pertanyaan dimasukkan di sini
                    [
                        1000001,       # item[0]: ID Pertanyaan
                        "Question 1",  # item[1]: Teks Pertanyaan
                        None,          # item[2]: Deskripsi
                        3,             # item[3]: Tipe 3 (RADIO)
                        [
                            [
                                1000001,  # entry_id
                                [
                                    ["Option A"], 
                                    ["Option B"]
                                ],        # Pilihan opsi jawaban
                                1         # Status wajib (1 = Wajib)
                            ]
                        ],
                    ]
                ],
            ],
        ]
        
        parsed = map_raw_to_parsed_form(raw)
        assert isinstance(parsed, ParsedForm)
        assert parsed.title == "Test Form"
        assert len(parsed.fields) == 1
        assert parsed.fields[0].entry_id == "entry.1000001"
        assert parsed.fields[0].title == "Question 1"
        assert parsed.fields[0].field_type == "RADIO"
        assert parsed.fields[0].options == ["Option A", "Option B"]

    def test_map_missing_title_raises(self) -> None:
        raw = [None, [None, []]]
        with pytest.raises(GFormMappingError):
            map_raw_to_parsed_form(raw)

    def test_map_no_fields_raises(self) -> None:
        raw = [None, ["Empty Form", [[]]]]
        with pytest.raises(GFormMappingError):
            map_raw_to_parsed_form(raw)
