from pathlib import Path

import pandas as pd
import pytest

from meta_data_factory.sources.okx import fetch_okx_dataset, write_okx_bronze, normalize_okx_period
from meta_data_factory.normalization.okx_silver import merge_okx_to_silver, SAFE_OKX_SILVER_DATASETS


class _Resp:
    status_code = 200
    def __init__(self, payload):
        self._payload = payload
    def json(self):
        return self._payload


class _Session:
    def __init__(self):
        self.calls = []
    def get(self, url, params=None, timeout=None, headers=None):
        params = dict(params or {})
        self.calls.append((url, params))
        if url.endswith('/api/v5/market/history-mark-price-candles'):
            return _Resp({'code': '0', 'data': [
                ['1704067200000', '101', '102', '100', '101', '1'],
                ['1704070800000', '102', '103', '101', '103', '1'],
            ]})
        if url.endswith('/api/v5/market/history-index-candles'):
            return _Resp({'code': '0', 'data': [
                ['1704067200000', '100', '101', '99', '100', '1'],
                ['1704070800000', '101', '102', '100', '101', '1'],
            ]})
        if url.endswith('/api/v5/public/funding-rate-history'):
            return _Resp({'code': '0', 'data': [
                {'fundingTime': '1704067200000', 'fundingRate': '0.0001', 'realizedRate': '0.00009', 'instId': 'BTC-USDT-SWAP'},
            ]})
        if url.endswith('/api/v5/rubik/stat/contracts/open-interest-history'):
            return _Resp({'code': '0', 'data': [
                ['1704067200000', '1000', '10', '43000000'],
                ['1704070800000', '1100', '11', '44000000'],
            ]})
        raise AssertionError(url)


def test_sprint85d_okx_period_normalization():
    assert normalize_okx_period('1h') == '1H'
    assert normalize_okx_period('4h') == '4H'
    assert normalize_okx_period('1d') == '1D'


def test_sprint85d_okx_safe_silver_datasets():
    assert 'funding_rate_history' in SAFE_OKX_SILVER_DATASETS
    assert 'open_interest_history' in SAFE_OKX_SILVER_DATASETS


def test_sprint85d_okx_fetch_bronze_and_silver(tmp_path: Path):
    pytest.importorskip('pyarrow')
    session = _Session()
    raws = []
    for ds in ['funding_rate_history', 'open_interest_history', 'mark_price_history', 'index_price_history']:
        r = fetch_okx_dataset(
            ds,
            inst_id='BTC-USDT-SWAP',
            ccy='BTC',
            index_inst_id='BTC-USDT',
            start='2024-01-01',
            end='2024-01-02',
            period='1h',
            raw_root=tmp_path / 'raw',
            session=session,
            overwrite=True,
            mode='range',
        )
        raws.append(r.raw_path)
    assert any(call[1].get('bar') == '1H' for call in session.calls if 'candles' in call[0])
    write_okx_bronze(raws, bronze_root=tmp_path / 'bronze', overwrite=True)

    base_dir = tmp_path / 'silver' / 'BTCUSDT' / '1h' / '2024' / '01'
    base_dir.mkdir(parents=True)
    pd.DataFrame({'timestamp': pd.to_datetime(['2024-01-01T00:00:00Z','2024-01-01T01:00:00Z'])}).to_parquet(base_dir / 'silver_merged_BTCUSDT_1h_2024-01.parquet', index=False)

    result = merge_okx_to_silver(
        symbol='BTCUSDT',
        interval='1h',
        date_token='2024-01',
        base_silver_root=tmp_path / 'silver',
        okx_bronze_root=tmp_path / 'bronze',
        output_root=tmp_path / 'out',
        datasets=['funding_rate_history', 'open_interest_history', 'mark_price_history', 'index_price_history'],
        tolerance_intraday='2h',
        tolerance_daily='36h',
        overwrite=True,
    )
    assert result.qa_status == 'passed'
    out = pd.read_parquet(result.output_path)
    assert 'okx_funding_rate' in out.columns
    assert 'okx_open_interest' in out.columns
    assert 'okx_mark_index_basis' in out.columns
    assert 'okx_open_interest_delta' in out.columns


def test_sprint85d1_okx_to_binance_interval_mapping():
    from meta_data_factory.cli import _binance_interval_from_okx_period
    assert _binance_interval_from_okx_period('1h') == '1h'
    assert _binance_interval_from_okx_period('1H') == '1h'
    assert _binance_interval_from_okx_period('4h') == '4h'
    assert _binance_interval_from_okx_period('4H') == '4h'
    assert _binance_interval_from_okx_period('1d') == '1d'
    assert _binance_interval_from_okx_period('1D') == '1d'


def test_sprint85d2_okx_funding_uses_cursor_and_retention_diagnostic(tmp_path: Path):
    class EmptyFundingSession:
        def __init__(self):
            self.calls = []
        def get(self, url, params=None, timeout=None, headers=None):
            self.calls.append((url, dict(params or {})))
            return _Resp({'code': '0', 'data': []})

    session = EmptyFundingSession()
    r = fetch_okx_dataset(
        'funding_rate_history',
        inst_id='BTC-USDT-SWAP',
        ccy='BTC',
        index_inst_id='BTC-USDT',
        start='2024-01-01',
        end='2024-01-05',
        period='1h',
        raw_root=tmp_path / 'raw',
        session=session,
        overwrite=True,
        mode='range',
    )
    payload = __import__('json').loads(Path(r.raw_path).read_text(encoding='utf-8'))
    assert r.row_count == 0
    assert any('after' in params for _, params in session.calls)
    assert any('before' in params for _, params in session.calls)
    assert any(call.get('okx_code') == 'RETENTION_WINDOW' for call in payload.get('calls', []))


def test_sprint85d2_okx_funding_parses_in_window_data(tmp_path: Path):
    session = _Session()
    r = fetch_okx_dataset(
        'funding_rate_history',
        inst_id='BTC-USDT-SWAP',
        ccy='BTC',
        index_inst_id='BTC-USDT',
        start='2024-01-01',
        end='2024-01-02',
        period='1h',
        raw_root=tmp_path / 'raw',
        session=session,
        overwrite=True,
        mode='range',
    )
    assert r.row_count == 1
