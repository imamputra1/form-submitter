# adapters/gform_parser.py
from __future__ import annotations

import json
from typing import Any

from bs4 import BeautifulSoup

from core.models import (
    FormField,
    GFormMappingError,
    GFormParseError,
    GridField,
    ParsedForm,
)

_FB_DATA_MARKER = "var FB_PUBLIC_LOAD_DATA_ = "


def extract_fb_public_load_data(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for script in soup.find_all("script"):
        if script.string and _FB_DATA_MARKER in script.string:
            return script.string.strip()

    raise GFormParseError("FB_PUBLIC_LOAD_DATA_ declaration not found in HTML")


def sanitize_fb_data(raw_js: str) -> Any:
    idx = raw_js.find(_FB_DATA_MARKER)
    if idx == -1:
        raise GFormParseError("Cannot locate JSON payload inside script")

    payload = raw_js[idx + len(_FB_DATA_MARKER) :].strip()

    if payload.endswith("</script>"):
        payload = payload[:-9].strip()
    if payload.endswith(";"):
        payload = payload[:-1].strip()

    try:
        parsed: Any = json.loads(payload)
    except json.JSONDecodeError as exc:
        raise GFormParseError(f"Invalid JSON after sanitization: {exc}") from exc

    if not isinstance(parsed, (dict, list)):
        raise GFormParseError(
            f"Expected top-level dict or list, got {type(parsed).__name__}"
        )

    return parsed


def _extract_title(raw_data: Any) -> str:
    try:
        title = raw_data[1][0]
        if not isinstance(title, str):
            raise GFormMappingError("Form title is not a string")
        return title
    except (IndexError, TypeError, KeyError) as exc:
        raise GFormMappingError(f"Cannot extract form title: {exc}") from exc


def _extract_questions(raw_data: Any) -> list[FormField]:
    fields: list[FormField] = []

    try:
        question_list = raw_data[1][1]
        if not isinstance(question_list, list):
            raise GFormMappingError("Question list is not an array")
    except (IndexError, TypeError, KeyError) as exc:
        raise GFormMappingError(f"Cannot locate question array: {exc}") from exc

    for idx, question_container in enumerate(question_list):
        if not isinstance(question_container, list) or len(question_container) < 2:
            continue

        question_array = question_container[1]
        if not isinstance(question_array, list):
            continue

        for q in question_array:
            if not isinstance(q, list) or len(q) < 4:
                continue

            try:
                entry_id_num = q[0]
                title = q[1] or f"Untitled Question {idx}"
                field_type = q[3]

                if not isinstance(entry_id_num, (int, float)):
                    continue
                if not isinstance(field_type, int):
                    continue

                entry_id = f"entry.{int(entry_id_num)}"
                raw_type = field_type

                options: list[str] = []
                rows: list[str] = []
                columns: list[str] = []

                if len(q) > 4 and isinstance(q[4], list):
                    if raw_type in {8, 12, 13}:
                        rows, columns = _extract_grid_options(q[4])
                    else:
                        for opt in q[4]:
                            if (
                                isinstance(opt, list)
                                and len(opt) > 0
                                and isinstance(opt[0], str)
                            ):
                                options.append(opt[0])

                required = False
                if (
                    len(q) > 4
                    and isinstance(q[4], list)
                    and len(q[4]) > 1
                    and isinstance(q[4][1], int)
                    and q[4][1] == 1
                ):
                    required = True

                field_type_str = _map_field_type(raw_type)

                if raw_type in {8, 12, 13}:
                    fields.append(
                        GridField(
                            entry_id=entry_id,
                            title=str(title),
                            field_type=field_type_str,
                            required=required,
                            options=options,
                            rows=rows,
                            columns=columns,
                        )
                    )
                else:
                    fields.append(
                        FormField(
                            entry_id=entry_id,
                            title=str(title),
                            field_type=field_type_str,
                            required=required,
                            options=options,
                        )
                    )
            except (IndexError, TypeError, ValueError):
                continue

    if not fields:
        raise GFormMappingError(
            "No valid fields could be extracted from form data"
        )

    return fields


def _extract_grid_options(raw_options: list[Any]) -> tuple[list[str], list[str]]:
    rows: list[str] = []
    columns: list[str] = []

    for item in raw_options:
        if not isinstance(item, list):
            continue
        if len(item) >= 1 and isinstance(item[0], str):
            rows.append(item[0])
        if len(item) >= 2 and isinstance(item[1], list):
            for col in item[1]:
                if isinstance(col, list) and len(col) > 0 and isinstance(col[0], str):
                    columns.append(col[0])

    return rows, list(dict.fromkeys(columns))


def _map_field_type(raw_type: int) -> str:
    mapping = {
        0: "TEXT",
        1: "TEXT",
        2: "TEXT",
        3: "RADIO",
        4: "CHECKBOX",
        5: "DROPDOWN",
        6: "FILE_UPLOAD",
        7: "SCALE",
        8: "GRID",
        9: "DATE",
        10: "TIME",
        11: "DATE_TIME",
        12: "GRID",
        13: "GRID",
    }
    return mapping.get(raw_type, "UNKNOWN")


def map_raw_to_parsed_form(raw_data: Any) -> ParsedForm:
    title = _extract_title(raw_data)
    fields = _extract_questions(raw_data)
    return ParsedForm(title=title, fields=fields)
