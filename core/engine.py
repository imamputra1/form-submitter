# core/engine.py
from __future__ import annotations

from pathlib import Path

from adapters.config_loader import load_app_config, load_form_rules
from adapters.gform_parser import (
    extract_fb_public_load_data,
    map_raw_to_parsed_form,
    sanitize_fb_data,
)
from adapters.network_fetcher import GFormNetworkFetcher
from core.models import AppConfig, ParsedForm, RuleDistribution


class Engine:
    """Orchestrates config loading and form parsing."""

    def __init__(
        self,
        url: str,
        config_path: str | Path = "config/app_settings.yaml",
        rules_path: str | Path = "config/form_rules.yaml",
    ) -> None:
        self._url = url
        self._config_path = Path(config_path)
        self._rules_path = Path(rules_path)
        self._config: AppConfig | None = None
        self._rules: RuleDistribution | None = None

    def load_configs(self) -> None:
        self._config = load_app_config(self._config_path)
        self._rules = load_form_rules(self._rules_path)

    def parse_form(self) -> ParsedForm:
        fetcher = GFormNetworkFetcher()
        html = fetcher.fetch(self._url)
        raw_js = extract_fb_public_load_data(html)
        raw_data = sanitize_fb_data(raw_js)
        return map_raw_to_parsed_form(raw_data)

    def run(self) -> ParsedForm:
        self.load_configs()
        return self.parse_form()
