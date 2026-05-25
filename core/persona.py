# core/engine.py
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from adapters.config_loader import load_app_settings, load_form_rules, load_submitter_config
from adapters.form_submitter import FormSubmitter
from adapters.gform_parser import (
    extract_fb_public_load_data,
    map_raw_to_parsed_form,
    sanitize_fb_data,
)
from adapters.network_fetcher import GFormNetworkFetcher
from core.models import (
    AppSettings,
    GFormFetchError,
    GFormMappingError,
    GFormParseError,
    GFormSubmitError,
    ParsedForm,
    RuleDistribution,
    SubmitterConfig,
)
from core.persona import PersonaEngine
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
        submitter_path: str | Path = "config/submitter_config.yaml",
        strategy: BaseStrategy | None = None,
        persona_engine: PersonaEngine | None = None,
    ) -> None:
        self._url = url
        self._config_path = Path(config_path)
        self._rules_path = Path(rules_path)
        self._submitter_path = Path(submitter_path)
        self._persona_engine = persona_engine
        self._strategy = strategy or ClassicStrategy(
            persona_engine=self._persona_engine
        )
        self._config: AppSettings | None = None
        self._rules: RuleDistribution | None = None
        self._submitter_config: SubmitterConfig | None = None
        self._parsed_form: ParsedForm | None = None
        self._payload: dict[str, Any] | None = None
        self._page_count: int = 0

    def load_configs(self) -> None:
        """Load all three YAML configs into Pydantic models."""
        logger.info("Loading configurations...")
        self._config = load_app_settings(self._config_path)
        self._rules = load_form_rules(self._rules_path)
        self._submitter_config = load_submitter_config(self._submitter_path)
        logger.info("Configurations loaded successfully.")

    def parse_form(self) -> ParsedForm:
        """Fetch and parse Google Form from URL with dynamic page detection."""
        logger.info(f"Fetching form from {self._url}")
        fetcher = GFormNetworkFetcher()
        html = fetcher.fetch(self._url)
        raw_js = extract_fb_public_load_data(html)
        raw_data = sanitize_fb_data(raw_js)

        self._page_count = self._count_page_breaks(raw_data)
        logger.info(f"Detected {self._page_count} page breaks")

        self._parsed_form = map_raw_to_parsed_form(raw_data)
        logger.info(
            f"Parsed form: {self._parsed_form.title} with "
            f"{len(self._parsed_form.fields)} fields"
        )
        return self._parsed_form

    @staticmethod
    def _count_page_breaks(raw_data: Any) -> int:
        """Count page break items (type 8) in raw FB data."""
        try:
            if isinstance(raw_data, list) and len(raw_data) > 1:
                questions = raw_data[1][1]
                if isinstance(questions, list):
                    return sum(
                        1
                        for item in questions
                        if isinstance(item, list)
                        and len(item) > 3
                        and item[3] == 8
                    )
        except (IndexError, TypeError):
            pass
        return 0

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
        if self._payload is None:
            raise RuntimeError("Payload not generated. Call generate_payload() first.")
        if self._config is None:
            raise RuntimeError("Config not loaded. Call load_configs() first.")

        logger.info("Submitting form...")
        submitter = FormSubmitter()

        if self._page_count > 0:
            response = submitter.submit_progressive(
                self._url,
                [self._payload],
            )
        else:
            response = submitter.submit_linear_bypass(
                self._url,
                self._payload,
                page_count=self._page_count,
            )

        result = submitter.is_submission_successful(response.text)
        logger.info(f"Submission result: {result}")
        return result

    def run(self) -> bool:
        """Execute full pipeline: config -> parse -> payload -> submit."""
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
        """Override global seed at runtime."""
        if self._rules is not None:
            self._rules.global_seed = seed
            logger.info(f"Global seed overridden to {seed}")

    def override_rule(self, field_title: str, forced_value: str) -> None:
        """Force a specific value for a field by title match at runtime."""
        if self._rules is None:
            raise RuntimeError("Rules not loaded. Call load_configs() first.")
        self._rules.distributions[field_title] = [1.0]
        logger.info(f"Forced rule override for '{field_title}' -> {forced_value}")
