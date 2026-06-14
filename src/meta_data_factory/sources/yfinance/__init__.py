"""Yahoo Finance source adapter (Sprint 56.1)."""

from .adapter import (
    YFinanceError,
    YFinanceFetchResult,
    YFINANCE_DEFAULT_TICKERS,
    YFINANCE_MARKET_CONTEXT_TICKERS,
    YFINANCE_OPTIONAL_FALLBACKS,
    fetch_yfinance_ticker,
    fetch_many_yfinance_tickers,
)
from .bronze import (
    YFinanceBronzeError,
    YFinanceBronzeResult,
    raw_to_bronze_yfinance,
    run_yfinance_e2e,
    validate_yfinance_bronze,
)

__all__ = [
    "YFinanceError",
    "YFinanceFetchResult",
    "YFINANCE_DEFAULT_TICKERS",
    "YFINANCE_MARKET_CONTEXT_TICKERS",
    "YFINANCE_OPTIONAL_FALLBACKS",
    "fetch_yfinance_ticker",
    "fetch_many_yfinance_tickers",
    "YFinanceBronzeError",
    "YFinanceBronzeResult",
    "raw_to_bronze_yfinance",
    "run_yfinance_e2e",
    "validate_yfinance_bronze",
]
