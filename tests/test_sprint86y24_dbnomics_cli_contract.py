from meta_data_factory.sources.dbnomics import _parse_series_spec, _safe_slug


def test_dbnomics_series_contract():
    assert _parse_series_spec('FRED/DGS10/DGS10') == ('FRED', 'DGS10', 'DGS10')
    assert _safe_slug('FRED/DGS10/DGS10') == 'FRED__DGS10__DGS10'
