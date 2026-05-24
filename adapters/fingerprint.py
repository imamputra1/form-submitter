# adapters/fingerprint.py
from __future__ import annotations

import random


class FingerprintRotator:
    """Rotates browser fingerprints to avoid detection."""

    _USER_AGENTS: list[str] = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:121.0) Gecko/20100101 Firefox/121.0",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0",
        "Mozilla/5.0 (Linux; Android 14; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    ]

    _SEC_CH_UA: dict[str, str] = {
        "Chrome": '"Not_A Brand";v="8", "Chromium";v="120", "Google Chrome";v="120"',
        "Firefox": "",
        "Safari": '"Not_A Brand";v="8", "Safari";v="17"',
        "Edg": '"Not_A Brand";v="8", "Chromium";v="120", "Microsoft Edge";v="120"',
    }

    def rotate(self) -> dict[str, str]:
        """Generate a random browser fingerprint with matching headers."""
        ua = random.choice(self._USER_AGENTS)
        sec_ch_ua = self._resolve_sec_ch_ua(ua)
        platform = self._extract_platform(ua)

        headers: dict[str, str] = {
            "User-Agent": ua,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
            "Accept-Language": random.choice([
                "en-US,en;q=0.5",
                "id-ID,id;q=0.9,en-US;q=0.8,en;q=0.7",
                "en-GB,en;q=0.9",
            ]),
            "Accept-Encoding": "gzip, deflate, br",
            "DNT": "1",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "same-origin",
            "Sec-Fetch-User": "?1",
            "Cache-Control": "max-age=0",
            "Sec-Ch-Ua-Platform": platform,
            "Sec-Ch-Ua-Mobile": "?0" if "Mobile" not in ua else "?1",
        }

        if sec_ch_ua:
            headers["Sec-Ch-Ua"] = sec_ch_ua

        return headers

    def _resolve_sec_ch_ua(self, ua: str) -> str:
        for key, value in self._SEC_CH_UA.items():
            if key in ua:
                return value
        return self._SEC_CH_UA["Chrome"]

    def _extract_platform(self, ua: str) -> str:
        if "Windows" in ua:
            return '"Windows"'
        if "Macintosh" in ua or "Mac OS" in ua:
            return '"macOS"'
        if "Linux" in ua:
            return '"Linux"'
        if "Android" in ua:
            return '"Android"'
        if "iPhone" in ua or "iPad" in ua:
            return '"iOS"'
        return '""'
