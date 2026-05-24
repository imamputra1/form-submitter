# tests/test_fingerprint.py
from __future__ import annotations

from adapters.fingerprint import FingerprintRotator


class TestFingerprintRotator:
    def test_rotate_returns_headers(self) -> None:
        rotator = FingerprintRotator()
        headers = rotator.rotate()
        assert "User-Agent" in headers
        assert "Accept" in headers
        assert "Accept-Language" in headers

    def test_user_agent_variation(self) -> None:
        rotator = FingerprintRotator()
        uas: set[str] = set()
        for _ in range(50):
            headers = rotator.rotate()
            uas.add(headers["User-Agent"])
        assert len(uas) > 1

    def test_sec_ch_ua_present_for_chrome(self) -> None:
        rotator = FingerprintRotator()
        for _ in range(20):
            headers = rotator.rotate()
            if "Chrome" in headers["User-Agent"] and "Edg" not in headers["User-Agent"]:
                assert "Sec-Ch-Ua" in headers
                assert "Chromium" in headers["Sec-Ch-Ua"]
                break

    def test_platform_matches_ua(self) -> None:
        rotator = FingerprintRotator()
        for _ in range(50):
            headers = rotator.rotate()
            ua = headers["User-Agent"]
            platform = headers.get("Sec-Ch-Ua-Platform", "")
            if "Windows" in ua:
                assert platform == '"Windows"'
            elif "Macintosh" in ua:
                assert platform == '"macOS"'
            elif "Linux" in ua:
                assert platform == '"Linux"'
            elif "Android" in ua:
                assert platform == '"Android"'

    def test_mobile_flag(self) -> None:
        rotator = FingerprintRotator()
        found_mobile = False
        for _ in range(100):
            headers = rotator.rotate()
            if "Mobile" in headers["User-Agent"]:
                assert headers.get("Sec-Ch-Ua-Mobile") == "?1"
                found_mobile = True
                break
        assert found_mobile

    def test_no_cookie_leak_between_rotations(self) -> None:
        import requests
        from adapters.form_submitter import FormSubmitter

        submitter = FormSubmitter()
        session1 = submitter._create_isolated_session()
        session2 = submitter._create_isolated_session()

        session1.cookies.set("test", "value1")
        assert "test" not in session2.cookies

    def test_header_consistency(self) -> None:
        rotator = FingerprintRotator()
        headers = rotator.rotate()
        required = {"User-Agent", "Accept", "Accept-Language", "Accept-Encoding"}
        assert required.issubset(headers.keys())
