from pathlib import Path

from meta_data_factory.cli import _find_deribit_options_history_simple_silver_path


def test_deribit_path_resolver_finds_exact_monthly_file(tmp_path):
    root = tmp_path / "data_silver_deribit_options_history"
    f = (
        root
        / "BTC"
        / "1h"
        / "2023-01-01_2023-02-01_exclusive"
        / "silver_deribit_options_history_simple_BTC_1h_2023-01-01_2023-02-01_exclusive.parquet"
    )
    f.parent.mkdir(parents=True)
    f.write_bytes(b"placeholder")

    found = _find_deribit_options_history_simple_silver_path(
        options_silver_root=root,
        currency="BTC",
        interval="1h",
        start="2023-01-01",
        end="2023-02-01",
    )
    assert found == f


def test_deribit_path_resolver_searches_sibling_workspace(tmp_path, monkeypatch):
    project = tmp_path / "GOLD-hotfix-project"
    project.mkdir()
    sibling_root = tmp_path / "GOLD-previous-sprint" / "86w2_work" / "data_silver_deribit_options_history"
    f = (
        sibling_root
        / "BTC"
        / "1h"
        / "2023-01-01_2023-02-01_exclusive"
        / "silver_deribit_options_history_simple_BTC_1h_2023-01-01_2023-02-01_exclusive.parquet"
    )
    f.parent.mkdir(parents=True)
    f.write_bytes(b"placeholder")
    monkeypatch.chdir(project)

    found = _find_deribit_options_history_simple_silver_path(
        options_silver_root="data_silver_deribit_options_history",
        currency="BTC",
        interval="1h",
        start="2023-01-01",
        end="2023-02-01",
    )
    assert found == f
