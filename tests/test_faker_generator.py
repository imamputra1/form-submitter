# tests/test_faker_generator.py
from __future__ import annotations

from strategies.faker_generator import FakerGenerator


class TestFakerGenerator:
    def test_detect_name_keyword(self) -> None:
        gen = FakerGenerator(seed=42)
        result = gen.generate("Nama Lengkap Anda", "TEXT")
        assert len(result) > 3

    def test_detect_email_keyword(self) -> None:
        gen = FakerGenerator(seed=42)
        result = gen.generate("Alamat Email", "TEXT")
        assert "@" in result

    def test_detect_phone_keyword(self) -> None:
        gen = FakerGenerator(seed=42)
        result = gen.generate("Nomor Telepon", "TEXT")
        assert len(result) > 0

    def test_detect_paragraph_keyword(self) -> None:
        gen = FakerGenerator(seed=42)
        result = gen.generate("Ceritakan pengalaman Anda", "TEXT")
        assert len(result) > 50

    def test_detect_date_keyword(self) -> None:
        gen = FakerGenerator(seed=42)
        result = gen.generate("Tanggal Lahir", "TEXT")
        assert len(result) > 0

    def test_deterministic_with_seed(self) -> None:
        gen1 = FakerGenerator(seed=42)
        gen2 = FakerGenerator(seed=42)
        r1 = gen1.generate("Nama Anda", "TEXT")
        r2 = gen2.generate("Nama Anda", "TEXT")
        assert r1 == r2

    def test_default_for_unknown(self) -> None:
        gen = FakerGenerator(seed=42)
        result = gen.generate("Random Field XYZ", "TEXT")
        assert len(result) > 0

    def test_field_type_date(self) -> None:
        gen = FakerGenerator(seed=42)
        result = gen.generate("Tanggal", "DATE")
        assert len(result) > 0

    def test_field_type_time(self) -> None:
        gen = FakerGenerator(seed=42)
        result = gen.generate("Waktu", "TIME")
        assert ":" in result
