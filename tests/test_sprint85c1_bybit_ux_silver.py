from pathlib import Path

import pandas as pd
import pytest

from meta_data_factory.cli import build_parser
from meta_data_factory.sources.bybit import fetch_bybit_dataset, normalize_bybit_interval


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
        return _Resp({'retCode': 0, 'result': {'list': [
            ['1704067200000', '1', '2', '0.5', '1.5'],
            ['1704070800000', '1.5', '2.5', '1.2', '2.0'],
        ]}})


def test_sprint85c1_interval_normalization_contract():
    assert normalize_bybit_interval('1h', dataset='mark_price_kline') == '60'
    assert normalize_bybit_interval('4h', dataset='index_price_kline') == '240'
    assert normalize_bybit_interval('1d', dataset='premium_index_kline') == 'D'
    assert normalize_bybit_interval('1h', dataset='open_interest_history') == '1h'
    assert normalize_bybit_interval('60', dataset='open_interest_history') == '1h'


def test_sprint85c1_fetch_accepts_human_1h_for_kline(tmp_path: Path):
    session = _Session()
    raw = fetch_bybit_dataset(
        'mark_price_kline',
        symbol='BTCUSDT',
        start='2024-01-01',
        end='2024-01-02',
        interval='1h',
        raw_root=tmp_path / 'raw',
        session=session,
        overwrite=True,
    )
    assert raw.row_count == 2
    assert session.calls[0][1]['interval'] == '60'


def test_sprint85c1_bybit_e2e_accepts_silver_args():
    parser = build_parser()
    args = parser.parse_args([
        'bybit-e2e', '--symbol', 'BTCUSDT', '--start', '2024-01-01', '--end', '2024-01-02',
        '--interval', '1h', '--silver-root', 'data_silver', '--output-root', 'data_silver_bybit',
        '--datasets', 'funding_history', 'mark_price_kline'
    ])
    assert args.command == 'bybit-e2e'
    assert args.silver_root == 'data_silver'
    assert args.output_root == 'data_silver_bybit'
    assert args.interval == '1h'
