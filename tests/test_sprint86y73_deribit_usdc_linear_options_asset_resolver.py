import pandas as pd

from meta_data_factory.sources.deribit.options_history import (
    _deribit_strike_to_numeric,
    _parse_deribit_option_instrument_name,
    resolve_deribit_options_asset_route,
)


def test_86y73_resolves_usdc_settled_linear_option_assets():
    assert resolve_deribit_options_asset_route("SOL")["api_currency"] == "USDC"
    assert resolve_deribit_options_asset_route("SOL")["instrument_prefix"] == "SOL_USDC-"
    assert resolve_deribit_options_asset_route("XRP")["instrument_prefix"] == "XRP_USDC-"
    assert resolve_deribit_options_asset_route("BNB")["instrument_prefix"] == "BNB_USDC-"
    assert resolve_deribit_options_asset_route("PAXG")["instrument_prefix"] == "PAXG_USDC-"


def test_86y73_keeps_classic_inverse_btc_eth_routes():
    assert resolve_deribit_options_asset_route("BTC")["api_currency"] == "BTC"
    assert resolve_deribit_options_asset_route("BTC")["instrument_prefix"] == "BTC-"
    assert resolve_deribit_options_asset_route("ETH")["api_currency"] == "ETH"
    assert resolve_deribit_options_asset_route("ETH")["instrument_prefix"] == "ETH-"


def test_86y73_parses_inverse_and_usdc_linear_option_instruments():
    parsed = _parse_deribit_option_instrument_name(
        pd.Series([
            "BTC-26JAN24-40000-C",
            "SOL_USDC-1JAN25-194-P",
            "AVAX_USDC-15JUN26-6d2-C",
        ])
    )
    assert parsed.loc[0, "underlying"] == "BTC"
    assert parsed.loc[1, "underlying"] == "SOL"
    assert parsed.loc[2, "underlying"] == "AVAX"
    assert _deribit_strike_to_numeric(parsed["strike"]).tolist() == [40000.0, 194.0, 6.2]
