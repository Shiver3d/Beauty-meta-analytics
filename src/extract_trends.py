"""ETL script for Google Trends (Patch Notes) and AwesomeAPI USD/BRL exchange rates."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import pandas as pd
import requests
from pytrends.request import TrendReq

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
TRENDS_OUTPUT_FILE = DATA_DIR / "trends_patch_notes.csv"
FX_OUTPUT_FILE = DATA_DIR / "exchange_rates.csv"

KEYWORDS = [
    # Ativos Skincare
    "niacinamida",
    "retinol",
    "acido hialuronico",
    "protetor solar com cor",
    "vitamina c rosto",
    # Grupo L'Oréal
    "loreal",
    "cerave",
    "la roche posay",
    "garnier",
    "kerastase",
    # Concorrentes / Mercado BR
    "o boticario",
    "natura",
    "nivea",
    "eucerin",
    "principia",
]
TRENDS_GEO = "BR"
TRENDS_TIMEFRAME = "today 3-m"

AWESOME_API_URL = "https://economia.awesomeapi.com.br/json/daily/USD-BRL/90"
REQUEST_TIMEOUT_SEC = 20

TRENDS_COLUMNS = ["date", "keyword", "interest", "patch_status", "variation_pct"]
FX_COLUMNS = ["date", "currency_pair", "bid", "ask", "high", "low", "pct_change"]


def classify_patch_status(variation_pct: float) -> str:
    """Classify 14-day trend variation into gamer Patch Notes status."""
    if variation_pct >= 10.0:
        return "BUFF (Em alta)"
    if variation_pct <= -10.0:
        return "NERF (Em queda)"
    return "STABLE (Estável)"


def fetch_google_trends(
    keywords: list[str] | None = None,
    geo: str = TRENDS_GEO,
    timeframe: str = TRENDS_TIMEFRAME,
) -> pd.DataFrame:
    """Fetch Google Trends data (up to 15 keywords in batches of 5) and compute Patch Notes."""
    target_keywords = [kw.strip() for kw in (keywords or KEYWORDS) if kw.strip()][:15]
    if not target_keywords:
        target_keywords = KEYWORDS

    frames: list[pd.DataFrame] = []
    try:
        pytrends = TrendReq(hl="pt-BR", tz=180, timeout=(10, 25))
        for i in range(0, len(target_keywords), 5):
            batch = target_keywords[i : i + 5]
            pytrends.build_payload(
                kw_list=batch,
                cat=0,
                timeframe=timeframe,
                geo=geo,
            )
            df_batch = pytrends.interest_over_time()
            if df_batch is not None and not df_batch.empty:
                if "isPartial" in df_batch.columns:
                    df_batch = df_batch.drop(columns=["isPartial"])
                frames.append(df_batch)
    except Exception as exc:
        logger.warning("Failed to fetch Google Trends data: %s", exc)
        if not frames:
            return pd.DataFrame(columns=TRENDS_COLUMNS)

    if not frames:
        logger.warning("Google Trends returned an empty DataFrame.")
        return pd.DataFrame(columns=TRENDS_COLUMNS)

    df_wide = pd.concat(frames, axis=1)
    df_wide = df_wide.loc[:, ~df_wide.columns.duplicated()]

    df_wide = df_wide.sort_index()
    df_wide.index = pd.to_datetime(df_wide.index)

    max_date = df_wide.index.max()
    recent_start = max_date - pd.Timedelta(days=13)
    prev_start = max_date - pd.Timedelta(days=27)
    prev_end = max_date - pd.Timedelta(days=14)

    patch_metrics: dict[str, tuple[str, float]] = {}
    for kw in target_keywords:
        if kw not in df_wide.columns:
            continue
        series = pd.to_numeric(df_wide[kw], errors="coerce").fillna(0.0)
        recent_avg = float(series.loc[series.index >= recent_start].mean())
        prev_slice = series.loc[(series.index >= prev_start) & (series.index <= prev_end)]
        prev_avg = float(prev_slice.mean()) if not prev_slice.empty else 0.0

        if prev_avg > 0:
            variation_pct = ((recent_avg - prev_avg) / prev_avg) * 100.0
        elif recent_avg > 0:
            variation_pct = 100.0
        else:
            variation_pct = 0.0

        variation_pct = round(variation_pct, 2)
        patch_metrics[kw] = (classify_patch_status(variation_pct), variation_pct)

    # Convert to long (unpivoted) format for Power BI and Plotly
    df_reset = df_wide.reset_index().rename(columns={"date": "date"})
    if "index" in df_reset.columns and "date" not in df_reset.columns:
        df_reset = df_reset.rename(columns={"index": "date"})

    df_long = df_reset.melt(
        id_vars=["date"],
        value_vars=[kw for kw in target_keywords if kw in df_reset.columns],
        var_name="keyword",
        value_name="interest",
    )

    df_long["date"] = pd.to_datetime(df_long["date"]).dt.strftime("%Y-%m-%d")
    df_long["interest"] = pd.to_numeric(df_long["interest"], errors="coerce").fillna(0).astype(int)
    df_long["patch_status"] = df_long["keyword"].map(
        lambda kw: patch_metrics.get(kw, ("STABLE (Estável)", 0.0))[0]
    )
    df_long["variation_pct"] = df_long["keyword"].map(
        lambda kw: patch_metrics.get(kw, ("STABLE (Estável)", 0.0))[1]
    )

    df_long = df_long[TRENDS_COLUMNS].sort_values(by=["date", "keyword"]).reset_index(drop=True)
    return df_long


def fetch_exchange_rates() -> pd.DataFrame:
    """Fetch last 90 days of daily USD-BRL exchange rates from AwesomeAPI."""
    try:
        response = requests.get(AWESOME_API_URL, timeout=REQUEST_TIMEOUT_SEC)
        response.raise_for_status()
        payload: Any = response.json()
    except requests.exceptions.Timeout:
        logger.warning("Timeout while querying AwesomeAPI.")
        return pd.DataFrame(columns=FX_COLUMNS)
    except requests.exceptions.RequestException as exc:
        logger.warning("Request error from AwesomeAPI: %s", exc)
        return pd.DataFrame(columns=FX_COLUMNS)
    except ValueError as exc:
        logger.warning("Invalid JSON from AwesomeAPI: %s", exc)
        return pd.DataFrame(columns=FX_COLUMNS)

    if not isinstance(payload, list) or not payload:
        logger.warning("AwesomeAPI returned an empty response.")
        return pd.DataFrame(columns=FX_COLUMNS)

    rows: list[dict[str, Any]] = []
    for item in payload:
        ts = item.get("timestamp")
        if ts is None:
            continue
        try:
            date_str = pd.to_datetime(int(ts), unit="s", utc=True).tz_convert("America/Sao_Paulo").strftime("%Y-%m-%d")
            rows.append(
                {
                    "date": date_str,
                    "currency_pair": "USD-BRL",
                    "bid": round(float(item.get("bid", 0.0)), 4),
                    "ask": round(float(item.get("ask", 0.0)), 4),
                    "high": round(float(item.get("high", 0.0)), 4),
                    "low": round(float(item.get("low", 0.0)), 4),
                    "pct_change": round(float(item.get("pctChange", 0.0)), 2),
                }
            )
        except (TypeError, ValueError) as exc:
            logger.debug("Skipping malformed FX record: %s", exc)
            continue

    if not rows:
        return pd.DataFrame(columns=FX_COLUMNS)

    df_fx = pd.DataFrame(rows)
    df_fx = (
        df_fx.drop_duplicates(subset=["date"], keep="first")
        .sort_values(by="date", ascending=True)
        .reset_index(drop=True)
    )
    return df_fx[FX_COLUMNS]


def run_etl(
    keywords: list[str] | None = None,
    geo: str = TRENDS_GEO,
    timeframe: str = TRENDS_TIMEFRAME,
) -> tuple[Path, Path]:
    """Execute Google Trends and AwesomeAPI ETLs and save CSV outputs."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    logger.info("Fetching Google Trends data (%s, %s)...", geo, timeframe)
    df_trends = fetch_google_trends(keywords=keywords, geo=geo, timeframe=timeframe)
    df_trends.to_csv(TRENDS_OUTPUT_FILE, index=False, encoding="utf-8-sig")
    logger.info("Saved %d trend rows to %s", len(df_trends), TRENDS_OUTPUT_FILE)

    logger.info("Fetching USD-BRL exchange rates from AwesomeAPI...")
    df_fx = fetch_exchange_rates()
    df_fx.to_csv(FX_OUTPUT_FILE, index=False, encoding="utf-8-sig")
    logger.info("Saved %d exchange rate rows to %s", len(df_fx), FX_OUTPUT_FILE)

    return TRENDS_OUTPUT_FILE, FX_OUTPUT_FILE


if __name__ == "__main__":
    run_etl()
