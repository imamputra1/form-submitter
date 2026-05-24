# main.py
from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from adapters.config_loader import load_all_configs
from core.engine import Engine
from strategies.classic_strategy import ClassicStrategy


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="form-prefiller",
        description="Automated Google Form submission with configurable strategies.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--url",
        type=str,
        help="Target Google Form URL (overrides YAML config)",
    )
    parser.add_argument(
        "--count",
        type=int,
        help="Number of submissions to generate (overrides YAML config)",
    )
    parser.add_argument(
        "--mode",
        type=str,
        choices=["classic", "ai"],
        help="Execution mode: classic (weighted random) or ai (AI-powered)",
    )
    parser.add_argument(
        "--seed",
        type=int,
        help="Deterministic seed for reproducible submissions",
    )
    parser.add_argument(
        "--config",
        type=str,
        default="config/app_settings.yaml",
        help="Path to app_settings.yaml",
    )
    parser.add_argument(
        "--rules",
        type=str,
        default="config/form_rules.yaml",
        help="Path to form_rules.yaml",
    )
    parser.add_argument(
        "--submitter",
        type=str,
        default="config/submitter_config.yaml",
        help="Path to submitter_config.yaml",
    )
    parser.add_argument(
        "--debug",
        "-v",
        action="store_true",
        help="Enable verbose DEBUG logging",
    )
    return parser


def _configure_logging(debug: bool) -> None:
    level = logging.DEBUG if debug else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        stream=sys.stdout,
    )
    if not debug:
        logging.getLogger("urllib3").setLevel(logging.WARNING)


def _override_from_cli(
    settings: Any,
    args: argparse.Namespace,
) -> None:
    """Apply CLI argument overrides to loaded settings."""
    if args.url is not None:
        settings.target_url = args.url
    if args.count is not None:
        settings.count = args.count
    if args.mode is not None:
        settings.mode = args.mode


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    _configure_logging(args.debug)

    try:
        app_settings, rules, submitter_config = load_all_configs(
            app_settings_path=args.config,
            form_rules_path=args.rules,
            submitter_config_path=args.submitter,
        )
    except Exception as exc:
        logging.error(f"Config loading failed: {exc}")
        return 1

    _override_from_cli(app_settings, args)

    if app_settings.target_url is None:
        logging.error("No target URL provided. Use --url or set in YAML.")
        return 1

    if args.seed is not None:
        rules.global_seed = args.seed

    strategy = ClassicStrategy()
    engine = Engine(
        url=app_settings.target_url,
        config_path=args.config,
        rules_path=args.rules,
        strategy=strategy,
    )

    success_count = 0
    for i in range(app_settings.count):
        try:
            result = engine.run()
            if result:
                success_count += 1
                logging.info(f"Submission {i + 1}/{app_settings.count} succeeded")
            else:
                logging.warning(f"Submission {i + 1}/{app_settings.count} failed validation")
        except Exception as exc:
            logging.error(f"Submission {i + 1}/{app_settings.count} crashed: {exc}")
            return 1

    logging.info(f"Completed: {success_count}/{app_settings.count} submissions successful")
    return 0


if __name__ == "__main__":
    sys.exit(main())
