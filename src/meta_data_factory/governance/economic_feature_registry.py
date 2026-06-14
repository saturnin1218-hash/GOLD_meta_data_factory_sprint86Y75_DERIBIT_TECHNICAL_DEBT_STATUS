from __future__ import annotations

import json
import re
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Iterable

import pandas as pd
import yaml


TECHNICAL_COLUMNS = {
    "bar_open_time",
    "open_time",
    "close_time",
    "timestamp",
    "available_at",
    "published_at",
    "source_timestamp",
    "context_timestamp",
    "symbol",
    "interval",
    "currency",
    "source",
}

DEFAULT_PREFIX_RULES: list[dict[str, str]] = [
    {"prefix": "deribit", "source": "Deribit", "category": "Options Flow", "feature_type": "options_flow"},
    {"prefix": "dbnomics", "source": "DBnomics", "category": "Macro", "feature_type": "macro_factor"},
    {"prefix": "fred", "source": "FRED/ALFRED", "category": "Macro", "feature_type": "macro_series"},
    {"prefix": "alfred", "source": "FRED/ALFRED", "category": "Macro", "feature_type": "macro_vintage"},
    {"prefix": "macro", "source": "Macro", "category": "Macro", "feature_type": "macro_series"},
    {"prefix": "defillama", "source": "DefiLlama", "category": "Liquidity", "feature_type": "onchain_liquidity"},
    {"prefix": "dune", "source": "Dune", "category": "On-Chain", "feature_type": "onchain_flow"},
    {"prefix": "yfinance", "source": "YFinance", "category": "Traditional Markets", "feature_type": "market_context"},
    {"prefix": "yf", "source": "YFinance", "category": "Traditional Markets", "feature_type": "market_context"},
    {"prefix": "bybit", "source": "Bybit", "category": "Market Structure", "feature_type": "exchange_derivatives"},
    {"prefix": "okx", "source": "OKX", "category": "Market Structure", "feature_type": "exchange_derivatives"},
    {"prefix": "binance", "source": "Binance", "category": "Market Structure", "feature_type": "exchange_derivatives"},
    {"prefix": "feature", "source": "Global Silver", "category": "Cross Exchange", "feature_type": "engineered_feature"},
]

KEYWORD_RULES: list[dict[str, str]] = [
    {"pattern": "block_trade_ratio", "formula": "block_trade_volume / total_volume", "economic_interpretation": "Mesure la part relative des block trades, souvent associés à des intervenants institutionnels ou à des exécutions de taille.", "market_hypothesis": "Une hausse peut signaler une participation accrue d'acteurs sophistiqués avant un mouvement directionnel ou de volatilité.", "expected_direction": "context_dependent", "horizon": "1h-24h", "limitations": "Sensible aux événements isolés et à la qualité de classification des block trades."},
    {"pattern": "combo_trade_ratio", "formula": "combo_trade_count / total_trade_count", "economic_interpretation": "Mesure la part des stratégies options multi-jambes, indicateur de structuration et de sophistication du flux.", "market_hypothesis": "Une hausse peut signaler des repositionnements complexes sur volatilité, skew ou maturité.", "expected_direction": "context_dependent", "horizon": "4h-24h", "limitations": "Ne donne pas seule le sens directionnel du trade."},
    {"pattern": "buy_sell_imbalance", "formula": "(buy_volume - sell_volume) / (buy_volume + sell_volume)", "economic_interpretation": "Mesure le déséquilibre directionnel observé dans les transactions.", "market_hypothesis": "Un déséquilibre persistant peut précéder une pression directionnelle sur le sous-jacent.", "expected_direction": "signed", "horizon": "1h-4h", "limitations": "Peut être bruité par la microstructure et l'identification buyer/seller."},
    {"pattern": "iv_p90", "formula": "percentile_90(implied_volatility)", "economic_interpretation": "Mesure le niveau haut de la distribution de volatilité implicite observée.", "market_hypothesis": "Une hausse peut signaler stress, demande de protection ou anticipation d'un mouvement ample.", "expected_direction": "volatility_up", "horizon": "4h-24h", "limitations": "Le niveau d'IV peut rester élevé sans prédire le sens du BTC."},
    {"pattern": "premium_vs_mark_mean", "formula": "mean(trade_price - mark_price)", "economic_interpretation": "Mesure l'écart moyen entre prix traité et prix de référence/mark.", "market_hypothesis": "Un premium positif durable peut indiquer une demande agressive sur certaines options.", "expected_direction": "context_dependent", "horizon": "1h-24h", "limitations": "Dépend fortement des strikes, maturités et de la liquidité."},
    {"pattern": "funding", "formula": "exchange_reported_funding_rate", "economic_interpretation": "Mesure le coût de portage entre longs et shorts sur perpétuels.", "market_hypothesis": "Un funding extrême peut signaler crowded positioning et risque de squeeze ou mean reversion.", "expected_direction": "nonlinear", "horizon": "4h-24h", "limitations": "Un funding élevé peut persister en tendance forte."},
    {"pattern": "open_interest|oi", "formula": "exchange_reported_open_interest", "economic_interpretation": "Mesure l'encours de contrats ouverts sur dérivés.", "market_hypothesis": "Une hausse d'OI avec mouvement de prix peut confirmer l'arrivée de levier.", "expected_direction": "context_dependent", "horizon": "1h-24h", "limitations": "Ne distingue pas longs et shorts sans informations supplémentaires."},
    {"pattern": "stablecoin|tvl|liquidity|rrp|walcl|m2", "formula": "source_specific_liquidity_measure", "economic_interpretation": "Mesure une dimension de liquidité macro ou on-chain disponible pour les actifs risqués.", "market_hypothesis": "Une amélioration de la liquidité peut soutenir l'appétit pour le risque et les crypto-actifs.", "expected_direction": "bullish_when_liquidity_expands", "horizon": "24h-1m", "limitations": "Relations lentes, non linéaires et dépendantes du régime macro."},
    {"pattern": "cex_netflow|netflow|bridge", "formula": "inflows - outflows", "economic_interpretation": "Mesure les flux nets on-chain vers/depuis une infrastructure ou un exchange.", "market_hypothesis": "Des entrées nettes vers CEX peuvent signaler pression vendeuse potentielle; des sorties nettes peuvent signaler accumulation ou retrait de liquidité échangeable.", "expected_direction": "context_dependent", "horizon": "4h-7d", "limitations": "Dépend du mapping d'adresses et peut contenir des faux positifs."},
    {"pattern": "vix|dgs|fedfunds|hy|credit|yield|rate", "formula": "source_reported_macro_market_series", "economic_interpretation": "Mesure le contexte taux, stress ou crédit des marchés traditionnels.", "market_hypothesis": "Un stress financier ou une hausse de taux peut réduire l'appétit pour les actifs risqués.", "expected_direction": "risk_off_when_stress_up", "horizon": "24h-1m", "limitations": "Effets souvent retardés et dépendants du régime."},
]


@dataclass(frozen=True)
class EconomicFeatureDoc:
    feature_name: str
    source: str
    category: str
    feature_type: str
    description: str
    formula: str
    economic_interpretation: str
    market_hypothesis: str
    expected_direction: str
    horizon: str
    limitations: str
    documentation_status: str = "inferred"
    review_status: str = "needs_review"


@dataclass(frozen=True)
class EconomicRegistryResult:
    status: str
    feature_count: int
    documented_count: int
    undocumented_count: int
    coverage_pct: float
    output_dir: str
    files: dict[str, str]
    undocumented_sample: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _read_columns(dataset_path: str | Path | None, feature_names: Iterable[str] | None = None) -> list[str]:
    cols: list[str] = []
    if feature_names:
        cols.extend([str(c) for c in feature_names if str(c).strip()])
    if dataset_path:
        path = Path(dataset_path)
        if not path.exists():
            raise FileNotFoundError(f"Dataset introuvable: {path}")
        if path.suffix.lower() == ".parquet":
            cols.extend([str(c) for c in pd.read_parquet(path).columns])
        elif path.suffix.lower() in {".csv", ".txt"}:
            cols.extend([str(c) for c in pd.read_csv(path, nrows=1).columns])
        else:
            raise ValueError(f"Format dataset non supporté pour le registry économique: {path.suffix}")
    seen: set[str] = set()
    out: list[str] = []
    for c in cols:
        if c not in seen:
            seen.add(c)
            out.append(c)
    return out


def _load_seed(seed_path: str | Path | None) -> dict[str, dict[str, Any]]:
    if not seed_path:
        return {}
    path = Path(seed_path)
    if not path.exists():
        return {}
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    features = data.get("features", data if isinstance(data, dict) else {})
    return {str(k): dict(v or {}) for k, v in features.items()}


def _is_technical_column(name: str) -> bool:
    lower = name.lower()
    if lower in TECHNICAL_COLUMNS:
        return True
    if lower.endswith("_timestamp") or lower.endswith("_available_at") or lower.endswith("_published_at"):
        return True
    if lower.endswith("_source") or lower.endswith("_currency") or lower.endswith("_symbol"):
        return True
    return False


def _prefix_rule(name: str) -> dict[str, str]:
    lower = name.lower()
    for rule in DEFAULT_PREFIX_RULES:
        if lower == rule["prefix"] or lower.startswith(rule["prefix"] + "_"):
            return rule
    return {"source": "Unknown", "category": "Unclassified", "feature_type": "unknown"}


def _keyword_rule(name: str) -> dict[str, str]:
    lower = name.lower()
    for rule in KEYWORD_RULES:
        if re.search(rule["pattern"], lower):
            return rule
    return {}


def infer_doc(feature_name: str, seed: dict[str, dict[str, Any]] | None = None) -> EconomicFeatureDoc:
    seed = seed or {}
    exact = seed.get(feature_name, {})
    lower = feature_name.lower()
    pattern_override: dict[str, Any] = {}
    for key, value in seed.items():
        if key.startswith("pattern:") and re.search(key.split(":", 1)[1], lower):
            pattern_override.update(value or {})
    pref = _prefix_rule(feature_name)
    kw = _keyword_rule(feature_name)
    merged: dict[str, Any] = {**pref, **kw, **pattern_override, **exact}
    status = "manual" if exact or pattern_override else "inferred"
    review = "reviewed" if exact.get("review_status") == "reviewed" else "needs_review"
    pretty = feature_name.replace("_", " ")
    return EconomicFeatureDoc(
        feature_name=feature_name,
        source=str(merged.get("source", "Unknown")),
        category=str(merged.get("category", "Unclassified")),
        feature_type=str(merged.get("feature_type", merged.get("type", "unknown"))),
        description=str(merged.get("description", f"Documentation économique inférée pour {pretty}.")),
        formula=str(merged.get("formula", "source_specific_transformation")),
        economic_interpretation=str(merged.get("economic_interpretation", "Interprétation économique à valider manuellement.")),
        market_hypothesis=str(merged.get("market_hypothesis", "Hypothèse de marché à formaliser et tester par audit prédictif.")),
        expected_direction=str(merged.get("expected_direction", "unknown")),
        horizon=str(merged.get("horizon", "unknown")),
        limitations=str(merged.get("limitations", "Documentation générée automatiquement; validation métier requise avant Gold/ML.")),
        documentation_status=status,
        review_status=review,
    )


def build_economic_feature_registry(
    *,
    dataset_path: str | Path | None = None,
    feature_names: Iterable[str] | None = None,
    registry_seed_path: str | Path | None = "config/economic_feature_registry.yml",
    output_dir: str | Path = "reports/economic_feature_catalog",
    include_technical_columns: bool = False,
    fail_on_undocumented: bool = False,
) -> EconomicRegistryResult:
    columns = _read_columns(dataset_path, feature_names)
    if not include_technical_columns:
        columns = [c for c in columns if not _is_technical_column(c)]
    seed = _load_seed(registry_seed_path)
    docs = [infer_doc(c, seed=seed) for c in columns]
    df = pd.DataFrame([asdict(d) for d in docs])
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    csv_path = out / "economic_feature_catalog.csv"
    parquet_path = out / "economic_feature_catalog.parquet"
    md_path = out / "economic_feature_catalog.md"
    yaml_path = out / "economic_feature_registry.generated.yml"
    manifest_path = out / "economic_feature_catalog.manifest.json"

    if not df.empty:
        df.sort_values(["source", "category", "feature_name"], inplace=True)
    df.to_csv(csv_path, index=False)
    parquet_available = True
    parquet_error = None
    try:
        df.to_parquet(parquet_path, index=False)
    except Exception as exc:  # pragma: no cover - depends on optional parquet engine in local envs
        parquet_available = False
        parquet_error = f"{type(exc).__name__}: {exc}"
        parquet_path.write_text("Parquet export unavailable: " + parquet_error, encoding="utf-8")
    yaml_payload = {"version": "86X.1", "features": {row["feature_name"]: {k: v for k, v in row.items() if k != "feature_name"} for row in df.to_dict("records")}}
    yaml_path.write_text(yaml.safe_dump(yaml_payload, allow_unicode=True, sort_keys=True), encoding="utf-8")

    lines = ["# Economic Feature Catalog", "", "Sprint 86X.1 — documentation économique officielle des features.", ""]
    if df.empty:
        lines.append("Aucune feature détectée.")
    else:
        for source, sdf in df.groupby("source", sort=True):
            lines.extend([f"## {source}", ""])
            for _, row in sdf.iterrows():
                lines.extend([
                    f"### `{row['feature_name']}`",
                    "",
                    f"- Catégorie : {row['category']}",
                    f"- Type : {row['feature_type']}",
                    f"- Formule : `{row['formula']}`",
                    f"- Interprétation : {row['economic_interpretation']}",
                    f"- Hypothèse : {row['market_hypothesis']}",
                    f"- Direction attendue : {row['expected_direction']}",
                    f"- Horizon : {row['horizon']}",
                    f"- Limites : {row['limitations']}",
                    f"- Statut : {row['documentation_status']} / {row['review_status']}",
                    "",
                ])
    md_path.write_text("\n".join(lines), encoding="utf-8")

    undocumented = [d.feature_name for d in docs if d.review_status != "reviewed"]
    documented_count = len(docs) - len(undocumented)
    coverage = round((documented_count / len(docs) * 100.0), 2) if docs else 100.0
    status = "ok" if not (fail_on_undocumented and undocumented) else "error"
    result = EconomicRegistryResult(
        status=status,
        feature_count=len(docs),
        documented_count=documented_count,
        undocumented_count=len(undocumented),
        coverage_pct=coverage,
        output_dir=str(out),
        files={"csv": str(csv_path), "parquet": str(parquet_path), "markdown": str(md_path), "yaml": str(yaml_path), "manifest": str(manifest_path), "parquet_available": str(parquet_available), "parquet_error": str(parquet_error or "")},
        undocumented_sample=undocumented[:50],
    )
    manifest_path.write_text(json.dumps(result.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    return result
