"""Core calculations for availability, downtime incidents and SLA targets."""

from __future__ import annotations

import csv
import json
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

ONLINE = {"online", "up", "ok", "available", "1", "true"}
OFFLINE = {"offline", "down", "error", "unavailable", "0", "false"}


@dataclass(frozen=True)
class Check:
    service: str
    checked_at: datetime
    online: bool
    response_ms: float | None = None


@dataclass(frozen=True)
class Incident:
    service: str
    started_at: datetime
    ended_at: datetime | None
    failed_checks: int

    @property
    def duration_seconds(self) -> float | None:
        if self.ended_at is None:
            return None
        return (self.ended_at - self.started_at).total_seconds()


@dataclass(frozen=True)
class ServiceSummary:
    service: str
    checks: int
    online_checks: int
    offline_checks: int
    availability_percent: float
    sla_target_percent: float
    sla_met: bool
    incidents: tuple[Incident, ...]
    mttr_seconds: float | None
    average_response_ms: float | None
    p95_response_ms: float | None

    def to_dict(self) -> dict:
        return {
            "service": self.service,
            "checks": self.checks,
            "online_checks": self.online_checks,
            "offline_checks": self.offline_checks,
            "availability_percent": round(self.availability_percent, 4),
            "sla_target_percent": self.sla_target_percent,
            "sla_met": self.sla_met,
            "incident_count": len(self.incidents),
            "open_incidents": sum(1 for item in self.incidents if item.ended_at is None),
            "mttr_seconds": None if self.mttr_seconds is None else round(self.mttr_seconds, 2),
            "average_response_ms": None if self.average_response_ms is None else round(self.average_response_ms, 2),
            "p95_response_ms": None if self.p95_response_ms is None else round(self.p95_response_ms, 2),
            "incidents": [
                {
                    "started_at": item.started_at.isoformat(),
                    "ended_at": None if item.ended_at is None else item.ended_at.isoformat(),
                    "failed_checks": item.failed_checks,
                    "duration_seconds": item.duration_seconds,
                }
                for item in self.incidents
            ],
        }


def parse_timestamp(value: str) -> datetime:
    text = value.strip().replace("Z", "+00:00")
    parsed = datetime.fromisoformat(text)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def parse_status(value: object) -> bool:
    if isinstance(value, bool):
        return value
    normalized = str(value).strip().lower()
    if normalized in ONLINE:
        return True
    if normalized in OFFLINE:
        return False
    raise ValueError(f"status desconhecido: {value!r}")


def _check_from_record(record: dict, line: int) -> Check:
    try:
        service = str(record["service"]).strip()
        timestamp = record.get("checked_at") or record.get("timestamp") or record.get("time")
        status = record.get("status")
        if status is None:
            status = record.get("online")
        response = record.get("response_ms")
        if not service or timestamp is None or status is None:
            raise KeyError("service, checked_at/timestamp e status/online são obrigatórios")
        return Check(
            service=service,
            checked_at=parse_timestamp(str(timestamp)),
            online=parse_status(status),
            response_ms=None if response in (None, "") else float(response),
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"registro inválido na linha/item {line}: {exc}") from exc


def load_checks(path: str | Path) -> list[Check]:
    source = Path(path)
    suffix = source.suffix.lower()
    if suffix == ".csv":
        with source.open(newline="", encoding="utf-8-sig") as handle:
            return [_check_from_record(row, index) for index, row in enumerate(csv.DictReader(handle), start=2)]
    if suffix in {".json", ".jsonl"}:
        text = source.read_text(encoding="utf-8")
        records = [json.loads(line) for line in text.splitlines() if line.strip()] if suffix == ".jsonl" else json.loads(text)
        if isinstance(records, dict):
            records = records.get("checks", [])
        if not isinstance(records, list):
            raise ValueError("JSON deve ser uma lista de verificações ou conter a chave 'checks'")
        return [_check_from_record(row, index) for index, row in enumerate(records, start=1)]
    raise ValueError("formato não suportado; use .csv, .json ou .jsonl")


def _incidents(checks: list[Check]) -> tuple[Incident, ...]:
    incidents: list[Incident] = []
    start: datetime | None = None
    failed = 0
    for check in checks:
        if not check.online:
            if start is None:
                start = check.checked_at
                failed = 0
            failed += 1
        elif start is not None:
            incidents.append(Incident(check.service, start, check.checked_at, failed))
            start = None
            failed = 0
    if start is not None:
        incidents.append(Incident(checks[-1].service, start, None, failed))
    return tuple(incidents)


def _percentile(values: list[float], percentile: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, round((len(ordered) - 1) * percentile)))
    return ordered[index]


def summarize(checks: Iterable[Check], sla_target_percent: float = 99.0) -> list[ServiceSummary]:
    if not 0 <= sla_target_percent <= 100:
        raise ValueError("meta de SLA deve estar entre 0 e 100")
    grouped: dict[str, list[Check]] = defaultdict(list)
    for check in checks:
        grouped[check.service].append(check)
    summaries = []
    for service in sorted(grouped):
        ordered = sorted(grouped[service], key=lambda item: item.checked_at)
        online = sum(1 for item in ordered if item.online)
        availability = online / len(ordered) * 100
        incidents = _incidents(ordered)
        durations = [item.duration_seconds for item in incidents if item.duration_seconds is not None]
        responses = [item.response_ms for item in ordered if item.online and item.response_ms is not None]
        summaries.append(ServiceSummary(
            service=service,
            checks=len(ordered),
            online_checks=online,
            offline_checks=len(ordered) - online,
            availability_percent=availability,
            sla_target_percent=sla_target_percent,
            sla_met=availability >= sla_target_percent,
            incidents=incidents,
            mttr_seconds=sum(durations) / len(durations) if durations else None,
            average_response_ms=sum(responses) / len(responses) if responses else None,
            p95_response_ms=_percentile(responses, 0.95),
        ))
    return summaries
