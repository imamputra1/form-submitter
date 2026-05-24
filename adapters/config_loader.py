# adapters/config_loader.py
from pathlib import Path
from typing import Any

import yaml
from pydantic import ValidationError

from core.models import AppSettings, FormRules, RuleDistribution, SubmitterConfig


class ConfigLoaderError(Exception):
    """Raised when YAML parsing or Pydantic schema validation fails."""


def load_app_settings(path: Path) -> AppSettings:
    """Load and validate app_settings.yaml into AppSettings."""
    raw: Any = _read_yaml(path)
    try:
        return AppSettings.model_validate(raw)
    except ValidationError as exc:
        raise ConfigLoaderError(f"Schema mismatch in app_settings: {exc}") from exc


def load_form_rules(path: Path) -> RuleDistribution:
    """Load and validate form_rules.yaml into RuleDistribution."""
    raw: Any = _read_yaml(path)
    try:
        return RuleDistribution.model_validate(raw)
    except ValidationError as exc:
        raise ConfigLoaderError(f"Schema mismatch in form_rules: {exc}") from exc


def load_submitter_config(path: Path) -> SubmitterConfig:
    """Load and validate submitter_config.yaml into SubmitterConfig."""
    raw: Any = _read_yaml(path)
    try:
        return SubmitterConfig.model_validate(raw)
    except ValidationError as exc:
        raise ConfigLoaderError(f"Schema mismatch in submitter_config: {exc}") from exc


def load_all_configs(
    app_settings_path: str | Path = "config/app_settings.yaml",
    form_rules_path: str | Path = "config/form_rules.yaml",
    submitter_config_path: str | Path = "config/submitter_config.yaml",
) -> tuple[AppSettings, RuleDistribution, SubmitterConfig]:
    """Load all three config files into a unified execution context.

    Args:
        app_settings_path: Path to app_settings.yaml.
        form_rules_path: Path to form_rules.yaml.
        submitter_config_path: Path to submitter_config.yaml.

    Returns:
        Tuple of (AppSettings, RuleDistribution, SubmitterConfig).
    """
    return (
        load_app_settings(Path(app_settings_path)),
        load_form_rules(Path(form_rules_path)),
        load_submitter_config(Path(submitter_config_path)),
    )


def _read_yaml(path: Path) -> Any:
    """Read a YAML file and return its parsed content."""
    if not path.exists():
        raise ConfigLoaderError(f"File not found: {path}")
    try:
        with path.open("r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    except yaml.YAMLError as exc:
        raise ConfigLoaderError(f"YAML syntax error: {exc}") from exc
