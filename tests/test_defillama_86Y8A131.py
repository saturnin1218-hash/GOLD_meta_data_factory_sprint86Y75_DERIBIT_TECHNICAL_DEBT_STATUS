from meta_data_factory.gold.defillama_gold_wiring import month_tokens_between


def test_month_tokens_h1():
    assert month_tokens_between("2024-01-01", "2024-07-01") == [
        "2024-01", "2024-02", "2024-03", "2024-04", "2024-05", "2024-06"
    ]


def test_month_tokens_single():
    assert month_tokens_between("2024-01-01", "2024-02-01") == ["2024-01"]
