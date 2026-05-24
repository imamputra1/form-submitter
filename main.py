# main.py
from pathlib import Path

from adapters.config_loader import load_app_config, load_form_rules
from core.models import AppConfig, RuleDistribution


def main() -> None:
    app_config: AppConfig = load_app_config(Path("config/app_settings.yaml"))
    rules: RuleDistribution = load_form_rules(Path("config/form_rules.yaml"))
    print(f"Mode: {app_config.mode.value}")
    print(f"Form: {rules.form_schema.title}")
    print(f"Questions count: {len(rules.form_schema.questions)}")


if __name__ == "__main__":
    main()
