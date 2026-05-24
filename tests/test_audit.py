# tests/test_audit.py
from __future__ import annotations

import json
import logging
import tempfile
from pathlib import Path

from core.scheduler import ConcurrencyScheduler


class TestPostMortemAudit:
    def test_distribution_audit(self) -> None:
        """Verify weighted distribution matches target within 5% MoE."""
        target_weights = [0.4, 0.3, 0.2, 0.1]
        options = ["A", "B", "C", "D"]
        counts = {opt: 0 for opt in options}

        def task(seed: int) -> bool:
            import random
            random.seed(seed)
            choice = random.choices(options, weights=target_weights, k=1)[0]
            counts[choice] += 1
            return True

        scheduler = ConcurrencyScheduler(max_workers=4, delay_min=0.0, delay_max=0.0)
        n = 1000
        scheduler.run(task, count=n)

        for idx, opt in enumerate(options):
            observed = counts[opt] / n
            expected = target_weights[idx]
            moe = abs(observed - expected)
            assert moe <= 0.05, f"{opt}: observed={observed:.3f}, expected={expected:.3f}, moe={moe:.3f}"

    def test_log_parsing_audit(self) -> None:
        """Verify log file contains expected submission traces."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".log", delete=False) as f:
            log_path = Path(f.name)
            handler = logging.FileHandler(log_path)
            handler.setLevel(logging.INFO)
            logger = logging.getLogger("test_audit")
            logger.addHandler(handler)
            logger.setLevel(logging.INFO)

            logger.info("Submission 1/10 succeeded")
            logger.info("Submission 2/10 succeeded")
            logger.warning("Submission 3/10 failed validation")

        content = log_path.read_text(encoding="utf-8")
        assert "Submission 1/10 succeeded" in content
        assert "Submission 3/10 failed validation" in content
        log_path.unlink()

    def test_success_rate_threshold(self) -> None:
        scheduler = ConcurrencyScheduler(max_workers=2, delay_min=0.0, delay_max=0.0)

        def task(seed: int) -> bool:
            return seed % 10 != 0

        scheduler.run(task, count=100)
        rate = scheduler.get_success_rate()
        assert rate >= 90.0

    def test_audit_json_export(self) -> None:
        results = {"total": 100, "success": 95, "failed": 5}
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump(results, f)
            path = Path(f.name)

        loaded = json.loads(path.read_text(encoding="utf-8"))
        assert loaded["success"] / loaded["total"] == 0.95
        path.unlink()
