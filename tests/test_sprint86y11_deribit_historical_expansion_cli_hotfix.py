import json
from pathlib import Path
from meta_data_factory.cli import build_parser, _cmd_deribit_options_historical_expansion


def test_86y11_output_root_alias_maps_to_raw_root(tmp_path):
    parser = build_parser()
    args = parser.parse_args([
        "deribit-options-historical-expansion",
        "--currency", "BTC",
        "--start", "2023-01-01",
        "--end", "2023-02-01",
        "--output-root", str(tmp_path / "raw_alias"),
        "--dry-run",
    ])
    assert args.raw_root == str(tmp_path / "raw_alias")


def test_86y11_coverage_report_is_written(tmp_path, capsys):
    parser = build_parser()
    coverage = tmp_path / "reports" / "coverage.json"
    args = parser.parse_args([
        "deribit-options-historical-expansion",
        "--currency", "BTC",
        "--start", "2023-01-01",
        "--end", "2023-02-01",
        "--manifest-root", str(tmp_path / "manifests"),
        "--coverage-report", str(coverage),
        "--dry-run",
    ])
    code = _cmd_deribit_options_historical_expansion(args)
    assert code == 0
    out = json.loads(capsys.readouterr().out)
    assert Path(out["coverage_report_path"]).exists()
    assert coverage.exists()
