# utils/json_schema_dump.py
from __future__ import annotations

import json
import sys
from pathlib import Path

from adapters.gform_parser import extract_fb_public_load_data, sanitize_fb_data
from adapters.network_fetcher import GFormNetworkFetcher


def dump_schema(url: str, output_path: str | None = None) -> None:
    """Fetch Google Form and dump raw JSON schema to file.

    Args:
        url: Target Google Form URL.
        output_path: Optional output file path (default: schema.json).

    Fungsi:
        Mengubah HTML Google Form menjadi file `schema.json` yang rapi. Ini berguna ketika Anda menghadapi form "Mutan" (Level 3) dan bingung bagaimana Google menyusun _Grid Matrix_-nya. Anda bisa membaca JSON mentahnya secara langsung.
    """
    fetcher = GFormNetworkFetcher()
    html = fetcher.fetch(url)
    raw_js = extract_fb_public_load_data(html)
    raw_data = sanitize_fb_data(raw_js)

    out = Path(output_path or "schema.json")
    with out.open("w", encoding="utf-8") as f:
        json.dump(raw_data, f, indent=2, ensure_ascii=False)

    print(f"Schema dumped to {out.resolve()}")
    print(f"Top-level keys: {list(raw_data.keys()) if isinstance(raw_data, dict) else 'list'}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: uv run utils/json_schema_dump.py <form_url> [output.json]")
        sys.exit(1)

    target_url = sys.argv[1]
    out_file = sys.argv[2] if len(sys.argv) > 2 else None
    dump_schema(target_url, out_file)
