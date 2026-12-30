"""Markdown and JSON report rendering."""

from __future__ import annotations

import json
from .core import ServiceSummary


def _number(value: float | None, suffix: str = "") -> str:
    return "—" if value is None else f"{value:,.2f}{suffix}".replace(",", "X").replace(".", ",").replace("X", ".")


def render_markdown(summaries: list[ServiceSummary]) -> str:
    lines = [
        "# Relatório de disponibilidade e SLA",
        "",
        "| Serviço | Disponibilidade | Meta | SLA | Verificações | Incidentes | MTTR | Resp. média | Resp. p95 |",
        "|---|---:|---:|---|---:|---:|---:|---:|---:|",
    ]
    for item in summaries:
        lines.append(
            f"| {item.service} | {_number(item.availability_percent, '%')} | "
            f"{_number(item.sla_target_percent, '%')} | {'cumprido' if item.sla_met else 'não cumprido'} | "
            f"{item.checks} | {len(item.incidents)} | {_number(item.mttr_seconds, ' s')} | "
            f"{_number(item.average_response_ms, ' ms')} | {_number(item.p95_response_ms, ' ms')} |"
        )
    lines.extend(["", "## Incidentes", ""])
    found = False
    for item in summaries:
        for incident in item.incidents:
            found = True
            end = incident.ended_at.isoformat() if incident.ended_at else "em aberto"
            lines.append(
                f"- **{item.service}**: {incident.started_at.isoformat()} → {end} "
                f"({incident.failed_checks} verificações com falha)"
            )
    if not found:
        lines.append("Nenhum incidente registrado no período.")
    lines.extend([
        "",
        "> Disponibilidade calculada pela proporção de verificações online no arquivo analisado. "
        "Para representar tempo real de indisponibilidade, as verificações devem ter intervalo regular.",
        "",
    ])
    return "\n".join(lines)


def render_json(summaries: list[ServiceSummary]) -> str:
    return json.dumps({"services": [item.to_dict() for item in summaries]}, ensure_ascii=False, indent=2) + "\n"
