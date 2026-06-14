import json
from pathlib import Path

from meta_data_factory.cli import build_parser, _iter_deribit_expansion_windows_86y1, _cmd_deribit_options_historical_expansion


def test_sprint86y1_parser_exposes_historical_expansion():
    parser = build_parser()
    args = parser.parse_args([
        "deribit-options-historical-expansion",
        "--currency", "BTC",
        "--symbol", "BTCUSDT",
        "--interval", "1h",
        "--start", "2024-01-01",
        "--end", "2024-04-01",
        "--window", "monthly",
        "--dry-run",
    ])
    assert args.command == "deribit-options-historical-expansion"
    assert args.currency == "BTC"
    assert args.window == "monthly"
    assert args.dry_run is True


def test_sprint86y1_monthly_windows_are_start_end_exclusive():
    assert list(_iter_deribit_expansion_windows_86y1("2024-01-15", "2024-03-10", "monthly")) == [
        ("2024-01-15", "2024-02-01"),
        ("2024-02-01", "2024-03-01"),
        ("2024-03-01", "2024-03-10"),
    ]


def test_sprint86y1_dry_run_writes_manifest(tmp_path, capsys):
    parser = build_parser()
    args = parser.parse_args([
        "deribit-options-historical-expansion",
        "--currency", "BTC",
        "--symbol", "BTCUSDT",
        "--interval", "1h",
        "--start", "2024-01-01",
        "--end", "2024-03-01",
        "--manifest-root", str(tmp_path / "manifests"),
        "--dry-run",
    ])
    code = _cmd_deribit_options_historical_expansion(args)
    assert code == 0
    out = json.loads(capsys.readouterr().out)
    assert out["summary"]["window_count"] == 2
    assert out["summary"]["skipped_count"] == 2
    assert Path(out["manifest_path"]).exists()
    assert out["governance"]["settlements_policy"].startswith("excluded")
