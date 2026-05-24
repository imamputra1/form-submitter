# utils/proxy_checker.py
from __future__ import annotations

import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import requests

"""Fungsi:
    Karena Anda merencanakan eksekusi masif (Soak/Spike Test), IP asli Anda bisa saja di-_banned_ sementara oleh Google. Utilitas ini akan mengambil daftar HTTP Proxy dari file `.txt`, mencoba mem- _ping_ server Google melaluinya, dan mencetak proksi mana yang masih "hidup" dan cepat untuk digunakan oleh `FormSubmitter` nantinya.
"""

def check_proxy(proxy_url: str, timeout: int = 10) -> dict[str, Any]:
    """Test proxy connectivity and latency against Google.

    Args:
        proxy_url: Proxy URL (http://host:port or socks5://host:port).
        timeout: Request timeout in seconds.

    Returns:
        Dict with status, latency_ms, and error message.
    """
    start = time.time()
    try:
        proxies = {"http": proxy_url, "https": proxy_url}
        response = requests.get(
            "https://docs.google.com/forms",
            proxies=proxies,
            timeout=timeout,
            allow_redirects=True,
        )
        latency = (time.time() - start) * 1000
        return {
            "proxy": proxy_url,
            "status": "alive",
            "latency_ms": round(latency, 2),
            "http_code": response.status_code,
            "error": None,
        }
    except requests.RequestException as exc:
        return {
            "proxy": proxy_url,
            "status": "dead",
            "latency_ms": None,
            "http_code": None,
            "error": str(exc),
        }


def load_proxy_list(path: str) -> list[str]:
    """Read proxy URLs from text file, one per line."""
    content = Path(path).read_text(encoding="utf-8")
    return [line.strip() for line in content.splitlines() if line.strip()]


def check_all_proxies(proxy_path: str, max_workers: int = 10) -> None:
    """Check all proxies from file and print results.

    Args:
        proxy_path: Path to proxy list file.
        max_workers: Number of concurrent checks.
    """
    proxies = load_proxy_list(proxy_path)
    alive: list[dict[str, Any]] = []
    dead: list[dict[str, Any]] = []

    print(f"Checking {len(proxies)} proxies with {max_workers} workers...\n")

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(check_proxy, p): p for p in proxies}
        for future in as_completed(futures):
            result = future.result()
            if result["status"] == "alive":
                alive.append(result)
            else:
                dead.append(result)

    alive.sort(key=lambda x: x["latency_ms"])

    print(f"\n=== ALIVE ({len(alive)}/{len(proxies)}) ===")
    for p in alive:
        print(f"  {p['proxy']} | {p['latency_ms']}ms | HTTP {p['http_code']}")

    print(f"\n=== DEAD ({len(dead)}/{len(proxies)}) ===")
    for p in dead:
        print(f"  {p['proxy']} | {p['error']}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: uv run utils/proxy_checker.py <proxy_list.txt> [max_workers]")
        sys.exit(1)

    proxy_file = sys.argv[1]
    workers = int(sys.argv[2]) if len(sys.argv) > 2 else 10
    check_all_proxies(proxy_file, workers)
