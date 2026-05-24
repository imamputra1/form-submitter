# adapters/config_loader.py
from pathlib import Path
from typing import Any

import yaml
from pydantic import ValidationError

from core.models import AppConfig, RuleDistribution


class ConfigLoaderError(Exception):
    """Raised when YAML parsing or Pydantic schema validation fails."""


def load_app_config(path: Path) -> AppConfig:
    """Load and validate app_settings.yaml into AppConfig.

    Args:
        path: Filesystem path to the YAML configuration file.

    Returns:
        Validated AppConfig instance.

    Raises:
        ConfigLoaderError: If file missing, YAML malformed, or schema mismatch.
    """
    raw: Any = _read_yaml(path)
    try:
        return AppConfig.model_validate(raw)
    except ValidationError as exc:
        raise ConfigLoaderError(f"Schema mismatch in app_settings: {exc}") from exc


def load_form_rules(path: Path) -> RuleDistribution:
    """Load and validate form_rules.yaml into RuleDistribution.

    Args:
        path: Filesystem path to the YAML rules file.

    Returns:
        Validated RuleDistribution instance.

    Raises:
        ConfigLoaderError: If file missing, YAML malformed, or schema mismatch.
    """
    raw: Any = _read_yaml(path)
    try:
        return RuleDistribution.model_validate(raw)
    except ValidationError as exc:
        raise ConfigLoaderError(f"Schema mismatch in form_rules: {exc}") from exc


def _read_yaml(path: Path) -> Any:
    """Read a YAML file and return its parsed content.

    Args:
        path: Filesystem path to the YAML file.

    Returns:
        Parsed YAML content as a Python object.

    Raises:
        ConfigLoaderError: If file not found or YAML syntax is invalid.
    """
    if not path.exists():
        raise ConfigLoaderError(f"File not found: {path}")
    try:
        with path.open("r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    except yaml.YAMLError as exc:
        raise ConfigLoaderError(f"YAML syntax error: {exc}") from exc
