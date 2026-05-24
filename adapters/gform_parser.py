# adapters/gform_parser.py
from __future__ import annotations

import json
import logging
from pathlib import Path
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
logger = logging.getLogger(__name__)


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
        return json.loads(payload)
    except json.JSONDecodeError as exc:
        raise GFormParseError(f"Invalid JSON after sanitization: {exc}") from exc


def dump_raw_structure(raw_data: Any, path: Path = Path("debug_mutant.json")) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(raw_data, f, indent=2, ensure_ascii=False)


def _extract_entry_id_and_required(item: list[Any]) -> tuple[str | None, bool]:
    if len(item) <= 4:
        return None, False

    meta = item[4]
    if not isinstance(meta, list) or len(meta) == 0:
        return None, False

    first_meta = meta[0]
    if not isinstance(first_meta, list) or len(first_meta) == 0:
        return None, False

    entry_id_raw = first_meta[0]
    if not isinstance(entry_id_raw, (int, float)):
        return None, False

    entry_id = f"entry.{int(entry_id_raw)}"

    required = False
    if len(first_meta) > 2 and first_meta[2] == 1:
        required = True

    return entry_id, required


def _extract_options(item: list[Any]) -> list[str]:
    """Extract option texts from item[4][0][1] for choice fields."""
    options: list[str] = []
    if len(item) <= 4:
        return options

    meta = item[4]
    if not isinstance(meta, list) or len(meta) == 0:
        return options

    first_meta = meta[0]
    if not isinstance(first_meta, list) or len(first_meta) <= 1:
        return options

    options_raw = first_meta[1]
    if options_raw is None:
        return options
    if not isinstance(options_raw, list):
        return options

    for opt in options_raw:
        if isinstance(opt, list) and len(opt) > 0 and isinstance(opt[0], str):
            text = opt[0].strip()
            if text and text != "Other":
                options.append(text)
        elif isinstance(opt, str):
            text = opt.strip()
            if text and text != "Other":
                options.append(text)

    return list(dict.fromkeys(options))


def _extract_grid_rows(item: list[Any]) -> list[FormField]:
    fields: list[FormField] = []
    if len(item) <= 4:
        return fields

    meta = item[4]
    if not isinstance(meta, list):
        return fields

    title = str(item[1]) if item[1] is not None else "Untitled Grid"

    for row_data in meta:
        if not isinstance(row_data, list) or len(row_data) == 0:
            continue

        try:
            row_title = ""
            row_entry_id: str | None = None
            columns: list[str] = []

            if isinstance(row_data[0], str):
                row_title = row_data[0]

            for cell in row_data[1:]:
                if isinstance(cell, (int, float)) and row_entry_id is None:
                    row_entry_id = f"entry.{int(cell)}"
                elif isinstance(cell, list):
                    for col in cell:
                        if isinstance(col, list) and len(col) > 0 and isinstance(col[0], str):
                            text = col[0].strip()
                            if text:
                                columns.append(text)
                        elif isinstance(col, str):
                            text = col.strip()
                            if text:
                                columns.append(col)

            if row_entry_id is None or row_entry_id in {"entry.0", "entry.1"}:
                continue

            fields.append(
                GridField(
                    entry_id=row_entry_id,
                    title=f"{title} — {row_title}" if row_title else title,
                    field_type="GRID",
                    required=True,
                    options=columns,
                    rows=[row_title] if row_title else [],
                    columns=list(dict.fromkeys(columns)),
                )
            )
        except Exception as exc:
            logger.warning(f"Grid row parse failed: {exc}")
            continue

    return fields


def _parse_single_question(item: Any) -> FormField | list[FormField] | None:
    if not isinstance(item, list) or len(item) < 5:
        return None

    try:
        question_type = item[3]
        if not isinstance(question_type, int):
            return None

        title = str(item[1]) if item[1] is not None else "Untitled"

        match question_type:
            case 8 | 11:
                return None

            case 0 | 1 | 2:
                entry_id, required = _extract_entry_id_and_required(item)
                if entry_id is None or entry_id in {"entry.0", "entry.1"}:
                    return None
                return FormField(
                    entry_id=entry_id,
                    title=title,
                    field_type="TEXT",
                    required=required,
                    options=[],
                )

            case 3:
                entry_id, required = _extract_entry_id_and_required(item)
                if entry_id is None or entry_id in {"entry.0", "entry.1"}:
                    return None
                return FormField(
                    entry_id=entry_id,
                    title=title,
                    field_type="RADIO",
                    required=required,
                    options=_extract_options(item),
                )

            case 4:
                entry_id, required = _extract_entry_id_and_required(item)
                if entry_id is None or entry_id in {"entry.0", "entry.1"}:
                    return None
                return FormField(
                    entry_id=entry_id,
                    title=title,
                    field_type="CHECKBOX",
                    required=required,
                    options=_extract_options(item),
                )

            case 5:
                entry_id, required = _extract_entry_id_and_required(item)
                if entry_id is None or entry_id in {"entry.0", "entry.1"}:
                    return None
                return FormField(
                    entry_id=entry_id,
                    title=title,
                    field_type="DROPDOWN",
                    required=required,
                    options=_extract_options(item),
                )

            case 6:
                entry_id, required = _extract_entry_id_and_required(item)
                if entry_id is None or entry_id in {"entry.0", "entry.1"}:
                    return None
                return FormField(
                    entry_id=entry_id,
                    title=title,
                    field_type="FILE_UPLOAD",
                    required=required,
                    options=[],
                )

            case 7 | 9:
                return _extract_grid_rows(item)

            case 10:
                entry_id, required = _extract_entry_id_and_required(item)
                if entry_id is None or entry_id in {"entry.0", "entry.1"}:
                    return None
                return FormField(
                    entry_id=entry_id,
                    title=title,
                    field_type="DATE",
                    required=required,
                    options=[],
                )

            case _:
                entry_id, required = _extract_entry_id_and_required(item)
                if entry_id is None or entry_id in {"entry.0", "entry.1"}:
                    return None
                return FormField(
                    entry_id=entry_id,
                    title=title,
                    field_type="UNKNOWN",
                    required=required,
                    options=_extract_options(item),
                )

    except Exception as exc:
        logger.warning(f"Question parse failed: {exc}")
        return None


def _extract_questions(raw_data: Any) -> list[FormField]:
    if not isinstance(raw_data, list):
        raise GFormMappingError("Top-level data is not a list")

    try:
        questions_array = raw_data[1][1]
    except (IndexError, TypeError):
        raise GFormMappingError("Cannot locate questions array at data[1][1]")

    if not isinstance(questions_array, list):
        raise GFormMappingError("Questions array is not a list")

    fields: list[FormField] = []

    for idx, item in enumerate(questions_array):
        try:
            result = _parse_single_question(item)
            if result is None:
                continue
            if isinstance(result, list):
                fields.extend(result)
            else:
                fields.append(result)
        except Exception as exc:
            logger.warning(f"Skipping element {idx}: {exc}")
            continue

    if not fields:
        raise GFormMappingError("No valid fields could be extracted from form data")

    return fields


def _extract_title(raw_data: Any) -> str:
    try:
        title = raw_data[1][0]
        if isinstance(title, str):
            return title
    except (IndexError, TypeError):
        pass
    raise GFormMappingError("Cannot extract form title")


def map_raw_to_parsed_form(raw_data: Any) -> ParsedForm:
    title = _extract_title(raw_data)
    fields = _extract_questions(raw_data)
    return ParsedForm(title=title, fields=fields)
