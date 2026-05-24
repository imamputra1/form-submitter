# tests/test_resilience.py
from __future__ import annotations

import time
from datetime import datetime, timedelta
from unittest.mock import MagicMock, patch

import pytest
import requests

from adapters.form_submitter import FormSubmitter
from core.models import GFormFetchError, GFormSubmitError
from core.scheduler import ConcurrencyScheduler
from adapters.fingerprint import FingerprintRotator

class TestNetworkChaosSimulation:
    def test_exponential_backoff_on_connection_error(self) -> None:
        mock_session = MagicMock()
        mock_session.headers = {}

        mock_resp_ok = MagicMock()
        mock_resp_ok.status_code = 200
        mock_resp_ok.raise_for_status.return_value = None

        mock_session.post.side_effect = [
            requests.ConnectionError("Connection reset"),
            requests.ConnectionError("Connection reset"),
            mock_resp_ok,
        ]

        submitter = FormSubmitter(session=mock_session)
        start = time.time()
        resp = submitter.submit("https://example.com/formResponse", {"entry.1": "A"})
        elapsed = time.time() - start

        assert resp.status_code == 200
        assert mock_session.post.call_count == 3
        assert elapsed >= 3.0

    def test_state_preserved_after_retry(self) -> None:
        mock_session = MagicMock()
        mock_session.headers = {}

        mock_resp_ok = MagicMock()
        mock_resp_ok.status_code = 200
        mock_resp_ok.raise_for_status.return_value = None

        mock_session.post.side_effect = [
            requests.ConnectionError("fail"),
            mock_resp_ok,
        ]

        submitter = FormSubmitter(session=mock_session)
        payload = {"entry.1": "A", "entry.2": "B"}
        resp = submitter.submit("https://example.com/formResponse", payload)

        calls = mock_session.post.call_args_list
        assert calls[0][1]["data"] == payload
        assert calls[1][1]["data"] == payload

    def test_fetcher_backoff_on_network_failure(self) -> None:
        mock_session = MagicMock()
        mock_session.headers = {}

        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.raise_for_status.return_value = None
        mock_resp.text = "<html>ok</html>"

        mock_session.get.side_effect = [
            requests.ConnectionError("fail"),
            requests.ConnectionError("fail"),
            mock_resp,
        ]

        from adapters.network_fetcher import GFormNetworkFetcher
        fetcher = GFormNetworkFetcher(session=mock_session)
        start = time.time()
        result = fetcher.fetch("https://example.com/viewform")
        elapsed = time.time() - start

        assert result == "<html>ok</html>"
        assert mock_session.get.call_count == 3
        assert elapsed >= 3.0

    def test_chaos_mid_submission_recover(self) -> None:
        mock_session = MagicMock()
        mock_session.headers = {}

        mock_resp_ok = MagicMock()
        mock_resp_ok.status_code = 200
        mock_resp_ok.raise_for_status.return_value = None

        mock_session.post.side_effect = [
            requests.ConnectionError("chaos"),
            mock_resp_ok,
        ]

        submitter = FormSubmitter(session=mock_session)
        result = submitter.submit("https://example.com/formResponse", {"entry.1": "A"})
        assert result.status_code == 200


class TestSpikeLoad:
    def test_spike_load_no_oom(self) -> None:
        scheduler = ConcurrencyScheduler(max_workers=8, delay_min=0.0, delay_max=0.01)

        def task(seed: int) -> bool:
            time.sleep(0.001)
            return True

        results = scheduler.run(task, count=50)
        assert len(results) == 50
        assert all(results)

    def test_spike_load_seed_uniqueness(self) -> None:
        scheduler = ConcurrencyScheduler(max_workers=8, delay_min=0.0, delay_max=0.0)
        seeds: list[int] = []

        def task(seed: int) -> bool:
            seeds.append(seed)
            return True

        scheduler.run(task, count=100)
        assert len(seeds) == len(set(seeds))

    def test_spike_load_no_race_condition(self) -> None:
        scheduler = ConcurrencyScheduler(max_workers=16, delay_min=0.0, delay_max=0.0)
        counter = 0

        def task(seed: int) -> bool:
            nonlocal counter
            counter += 1
            return True

        scheduler.run(task, count=200)
        assert counter == 200


class TestEnduranceSoak:
    def test_long_running_session_isolation(self) -> None:
        submitter = FormSubmitter()
        sessions: list[set[str]] = []

        for _ in range(10):
            session = submitter._create_isolated_session()
            sessions.append(set(session.cookies.keys()))

        for i in range(1, len(sessions)):
            assert not sessions[i] & sessions[i - 1]

    def test_user_agent_rotation_over_time(self) -> None:
        rotator = FingerprintRotator()
        uas: set[str] = set()
        for _ in range(50):
            headers = rotator.rotate()
            uas.add(headers["User-Agent"])
        assert len(uas) > 1

    def test_scheduler_memory_stable(self) -> None:
        scheduler = ConcurrencyScheduler(max_workers=2, delay_min=0.0, delay_max=0.0)

        def task(seed: int) -> bool:
            return True

        results = scheduler.run(task, count=20)
        assert len(results) == 20
        assert scheduler.get_success_rate() == 100.0

    def test_start_time_delay_accuracy(self) -> None:
        future = datetime.now() + timedelta(seconds=0.2)
        scheduler = ConcurrencyScheduler(
            max_workers=1, delay_min=0.0, delay_max=0.0, start_time=future
        )

        def task(seed: int) -> bool:
            return True

        start = time.time()
        scheduler.run(task, count=1)
        elapsed = time.time() - start
        assert elapsed >= 0.15
