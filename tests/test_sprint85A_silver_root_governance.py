from pathlib import Path

from meta_data_factory.cli import build_parser
from meta_data_factory.sources.dune.incremental import plan_dune_incremental_windows, run_dune_incremental_orchestrator


def test_sprint85a_dune_incremental_output_root_defaults_to_silver_root(tmp_path: Path):
    silver_root = tmp_path / "custom_silver"
    result = run_dune_incremental_orchestrator(
        metrics=["bridge_chain_netflow"],
        start="2024-01-01",
        end="2024-02-01",
        granularity="4h",
        config_path="config/dune/dune_metrics.yml",
        raw_root=tmp_path / "raw",
        bronze_root=tmp_path / "bronze",
        binance_silver_root=silver_root,
        output_root=None,
        dry_run=True,
    )
    assert result.status == "planned"
    assert result.planned_windows
    first = result.planned_windows[0]
    assert str(silver_root) in first.silver_output_path
    assert "data_silver_dune" not in first.silver_output_path


def test_sprint85a_dune_incremental_explicit_output_root_is_preserved(tmp_path: Path):
    silver_root = tmp_path / "base_silver"
    output_root = tmp_path / "enriched_silver"
    windows = plan_dune_incremental_windows(
        metrics=["bridge_chain_netflow"],
        start="2024-01-01",
        end="2024-02-01",
        granularity="4h",
        config_path="config/dune/dune_metrics.yml",
        raw_root=tmp_path / "raw",
        bronze_root=tmp_path / "bronze",
        silver_output_root=output_root,
        symbol="BTCUSDT",
        interval="1h",
    )
    assert windows
    assert str(output_root) in windows[0].silver_output_path
    assert str(silver_root) not in windows[0].silver_output_path


def test_sprint85a_cli_output_root_is_optional_for_dune_commands():
    parser = build_parser()
    args = parser.parse_args([
        "dune-incremental-e2e",
        "--metrics", "bridge_chain_netflow",
        "--start", "2024-01-01",
        "--end", "2024-01-02",
        "--silver-root", "my_silver_root",
    ])
    assert args.output_root is None
    assert args.binance_silver_root == "my_silver_root"

    args2 = parser.parse_args([
        "dune-silver-merge",
        "--symbol", "BTCUSDT",
        "--interval", "1h",
        "--date-token", "2024-01",
        "--silver-root", "my_silver_root",
    ])
    assert args2.output_root is None
    assert args2.binance_silver_root == "my_silver_root"
