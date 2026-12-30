import json
from datetime import datetime, timedelta, timezone

import pytest

from uptime_sla_reporter.core import Check, load_checks, parse_status, summarize


def check(minute, online, response=None, service="portal"):
    return Check(service, datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(minutes=minute), online, response)


def test_availability_incident_and_mttr():
    summary = summarize([check(0, True, 40), check(5, False), check(10, False), check(15, True, 60)], 70)[0]
    assert summary.availability_percent == 50
    assert summary.sla_met is False
    assert len(summary.incidents) == 1
    assert summary.incidents[0].failed_checks == 2
    assert summary.mttr_seconds == 600
    assert summary.average_response_ms == 50


def test_open_incident_has_no_mttr():
    summary = summarize([check(0, True, 10), check(5, False)])[0]
    assert summary.incidents[0].ended_at is None
    assert summary.mttr_seconds is None


def test_groups_and_sorts_services():
    summaries = summarize([check(5, True, 20, "b"), check(0, True, 10, "a"), check(0, True, 30, "b")])
    assert [item.service for item in summaries] == ["a", "b"]
    assert summaries[1].average_response_ms == 25


def test_status_aliases_and_invalid_status():
    assert parse_status("UP") is True
    assert parse_status("down") is False
    assert parse_status(1) is True
    with pytest.raises(ValueError):
        parse_status("talvez")


def test_load_csv_and_json(tmp_path):
    csv_file = tmp_path / "checks.csv"
    csv_file.write_text("service,checked_at,status,response_ms\nportal,2026-01-01T00:00:00Z,online,42\n", encoding="utf-8")
    assert load_checks(csv_file)[0].response_ms == 42
    json_file = tmp_path / "checks.json"
    json_file.write_text(json.dumps([{"service": "api", "timestamp": "2026-01-01T00:00:00-03:00", "online": False}]), encoding="utf-8")
    loaded = load_checks(json_file)[0]
    assert loaded.online is False
    assert loaded.checked_at.hour == 3


def test_invalid_sla_target():
    with pytest.raises(ValueError):
        summarize([check(0, True)], 101)
