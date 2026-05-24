# strategies/faker_generator.py
from __future__ import annotations

import re

from faker import Faker


class FakerGenerator:
    """Deterministic synthetic data generator with Indonesian locale."""

    _KEYWORD_MAP: dict[str, str] = {
        r"nama\s+(?:lengkap|depan|anda)|\bnama\b": "name",
        r"email|e[-]?mail|surel": "email",
        r"telepon|telp|hp|handphone|nomor\s+telepon|no\s+(?:telp|hp)": "phone_number",
        r"alamat": "address",
        r"tanggal\s+lahir|tgl\s+lahir|birth\s*date": "date_of_birth",
        r"\btanggal\b|\btgl\b|\bdate\b": "date",
        r"\bwaktu\b|\bjam\b|\btime\b": "time",
        r"perusahaan|company|instansi|organisasi": "company",
        r"jabatan|posisi|pekerjaan|profesi|job": "job",
        r"cerita|pengalaman|ulasan|review|feedback|komentar|esai|essay|paragraf|textarea": "paragraph",
    }

    def __init__(self, locale: str = "id_ID", seed: int | None = None) -> None:
        self._faker = Faker(locale)
        if seed is not None:
            self._faker.seed_instance(seed)

    def generate(self, title: str, field_type: str) -> str:
        """Produce synthetic value based on title keyword and field type.

        Args:
            title: Question title for keyword detection.
            field_type: Parsed field type (TEXT, DATE, etc.).

        Returns:
            Generated string value.
        """
        category = self._detect_category(title)

        match category:
            case "name":
                return self._faker.name()
            case "email":
                return self._faker.email()
            case "phone_number":
                return self._faker.phone_number()
            case "address":
                return self._faker.address().replace("\n", ", ")
            case "date_of_birth":
                return self._faker.date_of_birth(minimum_age=18, maximum_age=65).isoformat()
            case "date":
                return str(self._faker.date_this_decade())
            case "time":
                return self._faker.time()
            case "company":
                return self._faker.company()
            case "job":
                return self._faker.job()
            case "paragraph":
                return self._faker.paragraph(nb_sentences=5)
            case _:
                if field_type in {"TEXT", "UNKNOWN"}:
                    return self._faker.sentence(nb_words=6)
                return self._faker.word()

    def _detect_category(self, title: str) -> str:
        lower = title.lower()
        for pattern, category in self._KEYWORD_MAP.items():
            if re.search(pattern, lower):
                return category
        return "default"
