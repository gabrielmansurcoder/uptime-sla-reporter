import json

from uptime_sla_reporter.cli import main


def test_cli_markdown_and_json(tmp_path, capsys):
    source = tmp_path / "checks.csv"
    source.write_text(
        "service,checked_at,status,response_ms\n"
        "portal,2026-01-01T00:00:00Z,online,40\n"
        "portal,2026-01-01T00:05:00Z,offline,\n",
        encoding="utf-8",
    )
    assert main([str(source), "--sla", "99"]) == 0
    assert "não cumprido" in capsys.readouterr().out
    output = tmp_path / "report.json"
    assert main([str(source), "--format", "json", "--output", str(output)]) == 0
    data = json.loads(output.read_text(encoding="utf-8"))
    assert data["services"][0]["availability_percent"] == 50


def test_cli_rejects_empty_file(tmp_path, capsys):
    source = tmp_path / "checks.csv"
    source.write_text("service,checked_at,status,response_ms\n", encoding="utf-8")
    assert main([str(source)]) == 2
    assert "nenhuma verificação" in capsys.readouterr().err
