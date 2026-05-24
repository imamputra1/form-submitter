# utils/payload_dry_run.py
from __future__ import annotations

import json
import sys
from pathlib import Path

from adapters.config_loader import load_all_configs
from adapters.gform_parser import extract_fb_public_load_data, map_raw_to_parsed_form, sanitize_fb_data
from adapters.network_fetcher import GFormNetworkFetcher
from core.models import ParsedForm, RuleDistribution
from strategies.classic_strategy import ClassicStrategy


def dry_run(url: str, count: int = 10) -> None:
    """Generate payload samples without submitting to server.

    Args:
        url: Target Google Form URL.
        count: Number of sample payloads to generate.

    Fungsi:
        Menguji distribusi Faker dan probabilitas YAML Anda **tanpa** mengirimkannya ke server Google. Skrip ini akan mencetak _output_ JSON di terminal sebanyak 10 kali (misalnya), agar Anda bisa memverifikasi secara visual apakah nama, email, dan pilihan _radio button_ yang dihasilkan sudah masuk akal sebelum peluncuran sesungguhnya.
    """
    fetcher = GFormNetworkFetcher()
    html = fetcher.fetch(url)
    raw_js = extract_fb_public_load_data(html)
    raw_data = sanitize_fb_data(raw_js)
    parsed_form = map_raw_to_parsed_form(raw_data)

    _, rules, _ = load_all_configs()

    strategy = ClassicStrategy()

    print(f"Form: {parsed_form.title}")
    print(f"Fields: {len(parsed_form.fields)}")
    print("-" * 60)

    for i in range(count):
        payload = strategy.generate_payload(parsed_form, rules)
        print(f"\n--- Sample {i + 1}/{count} ---")
        print(json.dumps(payload, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: uv run utils/payload_dry_run.py <form_url> [count]")
        sys.exit(1)

    target_url = sys.argv[1]
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 10
    dry_run(target_url, n)
