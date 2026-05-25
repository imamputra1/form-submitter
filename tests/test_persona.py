# tests/test_persona.py
from __future__ import annotations

from pathlib import Path

import pytest

from core.persona import PersonaEngine


class TestPersonaEngine:
    def test_generate_persona_structure(self, tmp_path: Path) -> None:
        bank = {
            "word_bank": {
                "gender": ["Laki-laki", "Perempuan"],
                "age_by_education": {"S1": [22, 23, 24]},
                "education_by_gender": {
                    "Laki-laki": {"weights": [1.0], "values": ["S1"]},
                    "Perempuan": {"weights": [1.0], "values": ["S1"]},
                },
                "first_names": {
                    "Laki-laki": ["Budi"],
                    "Perempuan": ["Ani"],
                },
                "last_names": ["Wijaya"],
                "phone_prefix": {
                    "Depok": ["0812"],
                },
                "domicile": {"weights": [1.0], "values": ["Depok"]},
                "work_location_by_domicile": {
                    "Depok": {"weights": [1.0], "values": ["Jakarta Selatan"]},
                },
                "station_by_domicile": {
                    "Depok": {
                        "origin": ["Depok"],
                        "destination": ["Manggarai"],
                    },
                },
                "krl_line_by_origin": {
                    "Depok": ["Bogor Line"],
                },
                "commute_duration": {"weights": [1.0], "values": [90]},
                "work_mode": {"weights": [1.0], "values": ["WFO"]},
                "job_sector": {"weights": [1.0], "values": ["IT"]},
                "informed_consent": ["Ya"],
            }
        }
        bank_file = tmp_path / "word_bank.yaml"
        import yaml
        with bank_file.open("w", encoding="utf-8") as f:
            yaml.dump(bank, f)

        engine = PersonaEngine(word_bank_path=bank_file, seed=42)
        persona = engine.generate_persona()

        assert persona["gender"] in {"Laki-laki", "Perempuan"}
        assert persona["education"] == "S1"
        assert persona["age"] in {22, 23, 24}
        assert persona["full_name"] == f"{persona['first_name']} Wijaya"
        assert persona["domicile"] == "Depok"
        assert persona["work_location"] == "Jakarta Selatan"
        assert persona["origin_station"] == "Depok"
        assert persona["destination_station"] == "Manggarai"
        assert persona["krl_line"] == "Bogor Line"
        assert persona["commute_duration"] == 90
        assert persona["work_mode"] == "WFO"
        assert persona["job_sector"] == "IT"
        assert persona["informed_consent"] == "Ya"
        assert len(persona["phone"]) == 12

    def test_get_attribute_name(self, tmp_path: Path) -> None:
        bank = {
            "word_bank
