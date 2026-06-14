from meta_data_factory.sources.yfinance import YFINANCE_DEFAULT_TICKERS, YFINANCE_MARKET_CONTEXT_TICKERS, YFINANCE_OPTIONAL_FALLBACKS
from meta_data_factory.governance.market_calendar import yfinance_calendar_profile
from meta_data_factory.cli import build_parser


EXPECTED_YFINANCE_MARKET_CONTEXT = (
    "^IXIC",
    "^GSPC",
    "^VIX",
    "DX-Y.NYB",
    "TLT",
    "GC=F",
    "CL=F",
    "^RUT",
    "HYG",
    "LQD",
    "JPY=X",
    "CNH=X",
    "BTC-USD",
    "ETH-USD",
    "MSTR",
    "COIN",
    "BITO",
    "ARKK",
    "KWEB",
    "EEM",
    "XLF",
    "XLE",
)


def test_yfinance_default_pack_is_single_level_market_context():
    assert YFINANCE_MARKET_CONTEXT_TICKERS == EXPECTED_YFINANCE_MARKET_CONTEXT
    assert YFINANCE_DEFAULT_TICKERS == YFINANCE_MARKET_CONTEXT_TICKERS


def test_global_orchestrator_uses_default_yfinance_pack():
    parser = build_parser()
    args = parser.parse_args(["global-cross-exchange-e2e", "--symbol", "BTCUSDT", "--interval", "1h", "--start", "2024-01-01", "--end", "2024-01-02"])
    assert args.yfinance_tickers == list(YFINANCE_DEFAULT_TICKERS)


def test_yfinance_e2e_uses_default_pack_when_tickers_omitted():
    parser = build_parser()
    args = parser.parse_args(["yfinance-e2e", "--start", "2024-01-01", "--end", "2024-01-02"])
    assert args.tickers == list(YFINANCE_DEFAULT_TICKERS)


def test_yfinance_cnh_has_governed_cny_fallback():
    assert YFINANCE_OPTIONAL_FALLBACKS["CNH=X"] == ("CNY=X",)


def test_yfinance_calendar_profiles_cover_credit_fx_crypto_and_equity_proxy_tickers():
    assert yfinance_calendar_profile("HYG").timezone == "America/New_York"
    assert yfinance_calendar_profile("LQD").calendar.startswith("US market")
    assert yfinance_calendar_profile("MSTR").calendar.startswith("US market")
    assert yfinance_calendar_profile("KWEB").calendar.startswith("US market")
    fx = yfinance_calendar_profile("CNH=X")
    assert fx.calendar == "global FX calendar proxy"
    assert fx.typical_close_local == "17:00"
    crypto = yfinance_calendar_profile("BTC-USD")
    assert crypto.calendar == "24/7 crypto market calendar proxy"
    assert crypto.timezone == "UTC"


def test_yfinance_silver_global_merge_uses_default_pack_when_tickers_omitted():
    parser = build_parser()
    args = parser.parse_args(["yfinance-silver-global-merge", "--symbol", "BTCUSDT", "--interval", "1h", "--date-token", "2024-01"])
    assert args.tickers == list(YFINANCE_DEFAULT_TICKERS)
