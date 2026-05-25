# core/engine.py
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from adapters.config_loader import load_app_settings, load_form_rules
from adapters.form_submitter import FormSubmitter
from adapters.gform_parser import (
    extract_fb_public_load_data,
    map_raw_to_parsed_form,
    sanitize_fb_data,
)
from adapters.network_fetcher import GFormNetworkFetcher
from core.models import AppSettings, GFormFetchError, GFormMappingError, GFormParseError, GFormSubmitError, ParsedForm, RuleDistribution
from strategies.base_strategy import BaseStrategy
from strategies.classic_strategy import ClassicStrategy

logger = logging.getLogger(__name__)


class Engine:
    """Facade orchestrating config loading, parsing, payload generation, and submission."""

    def __init__(
        self,
        url: str,
        config_path: str | Path = "config/app_settings.yaml",
        rules_path: str | Path = "config/form_rules.yaml",
        strategy: BaseStrategy | None = None,
    ) -> None:
        self._url = url
        self._config_path = Path(config_path)
        self._rules_path = Path(rules_path)
        self._strategy = strategy or ClassicStrategy()
        self._config: AppSettings | None = None
        self._rules: RuleDistribution | None = None
        self._parsed_form: ParsedForm | None = None
        self._payload: dict[str, Any] | None = None

    def load_configs(self) -> None:
        """Load YAML configs into Pydantic models."""
        logger.info("Loading configurations...")
        self._config = load_app_settings(self._config_path)
        self._rules = load_form_rules(self._rules_path)
        logger.info("Configurations loaded successfully.")

    def parse_form(self) -> ParsedForm:
        """Fetch and parse Google Form from URL."""
        if self._parsed_form:
            return self._parsed_form

        logger.info(f"Fetching form from {self._url}")
        fetcher = GFormNetworkFetcher()
        html = fetcher.fetch(self._url)
        raw_js = extract_fb_public_load_data(html)
        raw_data = sanitize_fb_data(raw_js)

        try:
            page_breaks = sum(1 for item in raw_data[1][1] if isinstance(item, list) and len(item) > 3 and item[3] == 8)
        except Exception as e:
            logger.warning(f"Gagal menghitung halaman, default ke 0: {e}")
            page_breaks = 0
        
        self._page_count = page_breaks

        self._parsed_form = map_raw_to_parsed_form(raw_data)
        logger.info(f"Parsed form: {self._parsed_form.title} with {len(self._parsed_form.fields)} fields")
        return self._parsed_form

    def generate_payload(self) -> dict[str, Any]:
        """Generate submission payload using configured strategy."""
        if self._parsed_form is None:
            raise RuntimeError("Form not parsed. Call parse_form() first.")
        if self._rules is None:
            raise RuntimeError("Rules not loaded. Call load_configs() first.")

        logger.info("Generating payload via strategy...")
        self._payload = self._strategy.generate_payload(self._parsed_form, self._rules)
        logger.info(f"Payload generated with {len(self._payload)} entries")
        return self._payload

    def submit(self) -> bool:
        """Submit payload to Google Form."""
        # 1. Gunakan 'is None' agar linter tahu variabel ini 100% aman
        if self._payload is None:
            raise RuntimeError("Payload empty. Call generate_payload() first.")
        if self._config is None:
            raise RuntimeError("Config not loaded.")

        logger.info("Submitting form...")
        
        # 2. Hapus parameter timeout & max_retries dari sini
        submitter = FormSubmitter()

        response = submitter.submit_linear_bypass(
            self._url,
            self._payload,
            page_count=self._count_pages(),
        )

        is_success = submitter.is_submission_successful(response.text)
        if is_success:
            logger.info("Submission successful!")
        else:
            logger.error("Submission failed: success criteria not met.")
        return is_success

    def _count_pages(self) -> int:
        """Count pages from raw HTML (placeholder, actual count from parsed data)."""
        return getattr(self, '_page_count', 0)

    def run(self) -> bool:
        """Execute full pipeline: config -> parse -> payload -> submit.

        Returns:
            True if submission confirmed successful.
        """
        try:
            self.load_configs()
            self.parse_form()
            self.generate_payload()
            return self.submit()
        except (GFormFetchError, GFormParseError, GFormMappingError, GFormSubmitError) as exc:
            logger.error(f"Pipeline failed: {exc}")
            raise
        except Exception as exc:
            logger.exception(f"Unexpected error in pipeline: {exc}")
            raise

    def override_seed(self, seed: int) -> None:
        """Override global seed at runtime.

        Args:
            seed: New deterministic seed value.
        """
        if self._rules is not None:
            self._rules.global_seed = seed
            logger.info(f"Global seed overridden to {seed}")

    def override_rule(self, field_title: str, forced_value: str) -> None:
        """Force a specific value for a field by title match at runtime.

        Args:
            field_title: Substring to match against field titles.
            forced_value: Value to inject for matched fields.
        """
        if self._rules is None:
            raise RuntimeError("Rules not loaded. Call load_configs() first.")

        if field_title not in self._rules.distributions:
            self._rules.distributions[field_title] = [1.0]
            logger.info(f"Forced rule override for '{field_title}' -> {forced_value}")
