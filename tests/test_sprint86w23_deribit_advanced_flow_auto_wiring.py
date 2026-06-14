from meta_data_factory.cli import build_parser


def test_sprint86w23_global_parser_exposes_deribit_advanced_flow_flags():
    parser = build_parser()
    args = parser.parse_args([
        "global-cross-exchange-e2e",
        "--symbol", "BTCUSDT",
        "--interval", "1h",
        "--start", "2024-01-01",
        "--end", "2024-01-08",
        "--include-deribit-advanced-flow",
        "--deribit-advanced-flow-mode", "required",
        "--deribit-advanced-output-root", "data_silver_global_deribit_advanced_flow",
    ])
    assert args.include_deribit_advanced_flow is True
    assert args.deribit_advanced_flow_mode == "required"
    assert args.deribit_advanced_output_root == "data_silver_global_deribit_advanced_flow"


def test_sprint86w23_global_parser_defaults_keep_legacy_behavior():
    parser = build_parser()
    args = parser.parse_args([
        "global-cross-exchange-e2e",
        "--symbol", "BTCUSDT",
        "--interval", "1h",
        "--start", "2024-01-01",
        "--end", "2024-01-08",
    ])
    assert args.include_deribit_advanced_flow is False
    assert args.deribit_advanced_flow_mode == "off"
