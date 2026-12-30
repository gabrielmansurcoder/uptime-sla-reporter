"""Command-line interface."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .core import load_checks, summarize
from .report import render_json, render_markdown


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="uptime-sla-reporter",
        description="Gera relatório de disponibilidade, incidentes, MTTR e SLA a partir de verificações CSV/JSON.",
    )
    parser.add_argument("input", help="arquivo .csv, .json ou .jsonl com as verificações")
    parser.add_argument("--sla", type=float, default=99.0, help="meta de disponibilidade em %% (padrão: 99)")
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown")
    parser.add_argument("--output", help="arquivo de saída; sem esta opção, imprime no terminal")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        checks = load_checks(args.input)
        if not checks:
            raise ValueError("nenhuma verificação encontrada")
        summaries = summarize(checks, args.sla)
    except (OSError, ValueError) as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 2
    content = render_json(summaries) if args.format == "json" else render_markdown(summaries)
    if args.output:
        Path(args.output).write_text(content, encoding="utf-8")
    else:
        print(content, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
