from pathlib import Path

import pandas as pd
import pytest

from meta_data_factory.sources.bybit import BYBIT_DATASETS, fetch_bybit_dataset, write_bybit_bronze
from meta_data_factory.normalization.bybit_silver import merge_bybit_to_silver


class _Resp:
    status_code = 200
    def __init__(self, payload):
        self._payload = payload
    def json(self):
        return self._payload


class _Session:
    def __init__(self):
        self.calls = []
    def get(self, url, params=None, timeout=None):
        self.calls.append((url, dict(params or {})))
        if url.endswith('/v5/market/index-price-kline'):
            return _Resp({'retCode': 0, 'result': {'list': [
                ['1704067200000', '100', '101', '99', '100'],
                ['1704070800000', '101', '102', '100', '101'],
            ]}})
        if url.endswith('/v5/market/mark-price-kline'):
            return _Resp({'retCode': 0, 'result': {'list': [
                ['1704067200000', '101', '102', '100', '101'],
                ['1704070800000', '102', '103', '101', '103'],
            ]}})
        if url.endswith('/v5/market/open-interest'):
            return _Resp({'retCode': 0, 'result': {'list': [
                {'openInterest': '1000', 'timestamp': '1704067200000'},
                {'openInterest': '1100', 'timestamp': '1704070800000'},
            ], 'nextPageCursor': ''}})
        raise AssertionError(url)


def test_sprint85c_bybit_registry_has_index_price():
    assert 'index_price_kline' in BYBIT_DATASETS


def test_sprint85c_bybit_index_fetch_and_bronze(tmp_path: Path):
    pytest.importorskip('pyarrow')
    session = _Session()
    raw = fetch_bybit_dataset(
        'index_price_kline',
        symbol='BTCUSDT',
        start='2024-01-01',
        end='2024-01-02',
        raw_root=tmp_path / 'raw',
        session=session,
        overwrite=True,
    )
    assert raw.row_count == 2
    assert session.calls[0][0].endswith('/v5/market/index-price-kline')
    bronze = write_bybit_bronze([raw.raw_path], bronze_root=tmp_path / 'bronze', overwrite=True)[0]
    df = pd.read_parquet(bronze.output_path)
    assert {'open', 'high', 'low', 'close', 'source_timestamp', 'available_at'} <= set(df.columns)
    assert bronze.qa_status == 'passed'


def test_sprint85c_bybit_silver_basis_features(tmp_path: Path):
    pytest.importorskip('pyarrow')
    session = _Session()
    raws = []
    for ds in ['mark_price_kline', 'index_price_kline', 'open_interest_history']:
        r = fetch_bybit_dataset(ds, symbol='BTCUSDT', start='2024-01-01', end='2024-01-02', raw_root=tmp_path / 'raw', session=session, overwrite=True)
        raws.append(r.raw_path)
    write_bybit_bronze(raws, bronze_root=tmp_path / 'bronze', overwrite=True)

    base_dir = tmp_path / 'silver' / 'BTCUSDT' / '1h' / '2024' / '01'
    base_dir.mkdir(parents=True)
    base_path = base_dir / 'silver_merged_BTCUSDT_1h_2024-01.parquet'
    pd.DataFrame({'timestamp': pd.to_datetime(['2024-01-01T00:00:00Z','2024-01-01T01:00:00Z'])}).to_parquet(base_path, index=False)

    result = merge_bybit_to_silver(
        symbol='BTCUSDT',
        interval='1h',
        date_token='2024-01',
        binance_silver_root=tmp_path / 'silver',
        bybit_bronze_root=tmp_path / 'bronze',
        output_root=tmp_path / 'out',
        datasets=['mark_price_kline','index_price_kline','open_interest_history'],
        tolerance='2h',
        overwrite=True,
    )
    assert result.qa_status == 'passed'
    out = pd.read_parquet(result.output_path)
    assert 'bybit_index_price_close' in out.columns
    assert 'bybit_mark_index_basis' in out.columns
    assert 'bybit_mark_index_basis_pct' in out.columns
    assert 'bybit_open_interest_delta' in out.columns
