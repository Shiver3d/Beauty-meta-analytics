"""ETL script for extracting and cleaning skincare products from Open Beauty Facts API."""

from __future__ import annotations

import logging
import re
import unicodedata
from pathlib import Path
from typing import Any

import pandas as pd
import requests

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_FILE = DATA_DIR / "products_clean.csv"

OPEN_BEAUTY_SEARCH_URL = "https://world.openbeautyfacts.org/cgi/search.pl"
REQUEST_TIMEOUT_SEC = 20
HEADERS = {
    "User-Agent": "BeautyMetaAnalytics/1.0 (data-engineering-project)",
}

# Search queries to gather products across Mass Market, Dermocosmetics, Professional, and Luxury
SEARCH_QUERIES = [
    {"search_terms": "skincare", "page_size": 100, "page": 1},
    {"search_terms": "serum", "page_size": 100, "page": 1},
    {"search_terms": "cream", "page_size": 100, "page": 1},
    {"search_terms": "cleanser", "page_size": 100, "page": 1},
    {"search_terms": "parfum", "page_size": 100, "page": 1},
    {"search_terms": "shampoo", "page_size": 100, "page": 1},
    {"search_terms": "loreal", "page_size": 100, "page": 1},
]

# Mapping of active ingredient columns to regex patterns (case-insensitive)
ACTIVES_PATTERNS: dict[str, str] = {
    "has_niacinamide": r"\bniacinamide\b",
    "has_retinol": r"\bretinol\b|\bretinyl\b|\bretinal\b",
    "has_hyaluronic": r"\bhyaluronic\b|\bhyaluronate\b",
    "has_vitamin_c": r"\bvitamin\s*c\b|\bascorbic\b|\bascorbyl\b",
    "has_salicylic": r"\bsalicylic\b",
    "has_glycolic": r"\bglycolic\b",
    "has_ceramide": r"\bceramide\b",
    "has_peptide": r"\bpeptide\b|\bpeptides\b|\bpalmitoyl\b",
}


def fetch_products(query_params: dict[str, Any]) -> list[dict[str, Any]]:
    """Fetch a page of products from the Open Beauty Facts search endpoint."""
    params = {
        "search_simple": 1,
        "action": "process",
        "json": 1,
        "fields": "code,product_name,brands,categories,ingredients_text,image_front_small_url,image_url,url",
        **query_params,
    }
    try:
        response = requests.get(
            OPEN_BEAUTY_SEARCH_URL,
            params=params,
            headers=HEADERS,
            timeout=REQUEST_TIMEOUT_SEC,
        )
        response.raise_for_status()
        payload = response.json()
    except requests.exceptions.Timeout:
        logger.warning(
            "Timeout while querying Open Beauty Facts (terms=%s, page=%s).",
            query_params.get("search_terms"),
            query_params.get("page"),
        )
        return []
    except requests.exceptions.RequestException as exc:
        logger.warning("Request error from Open Beauty Facts: %s", exc)
        return []
    except ValueError as exc:
        logger.warning("Invalid JSON from Open Beauty Facts: %s", exc)
        return []

    products = payload.get("products") if isinstance(payload, dict) else None
    if not isinstance(products, list) or not products:
        logger.info(
            "Empty product list returned for terms=%s.",
            query_params.get("search_terms"),
        )
        return []
    return products


def clean_text(value: Any) -> str:
    """Normalize whitespace and handle missing text fields."""
    if not isinstance(value, str):
        return ""
    return re.sub(r"\s+", " ", value).strip()


def normalize_key(text: str) -> str:
    """Normalize text for deduplication (lowercase, ASCII, alphanumeric only)."""
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", " ", ascii_text.lower()).strip()


def normalize_product_name(name: str, brand: str) -> str:
    """Strip brand prefix and size/volume tokens for near-duplicate name matching."""
    norm = normalize_key(name)
    brand_norm = normalize_key(brand)
    if brand_norm and norm.startswith(brand_norm + " "):
        norm = norm[len(brand_norm) + 1 :].strip()
    norm = re.sub(r"\b\d+\s*(ml|g|mg|oz|fl\s*oz|l)\b", "", norm).strip()
    return re.sub(r"\s+", " ", norm)


def transform_products(raw_products: list[dict[str, Any]]) -> pd.DataFrame:
    """Clean raw product records, deduplicate variants, and flag key active ingredients."""
    if not raw_products:
        return pd.DataFrame(
            columns=[
                "product_code",
                "product_name",
                "brands",
                "categories",
                "ingredients_text",
                "image_url",
                *ACTIVES_PATTERNS.keys(),
                "actives_count",
            ]
        )

    # Prefer records that already include an image URL when deduplicating
    ordered_raw = sorted(
        raw_products,
        key=lambda item: bool(item.get("image_front_small_url") or item.get("image_url")),
        reverse=True,
    )

    rows: list[dict[str, Any]] = []
    seen_codes: set[str] = set()
    seen_name_keys: set[tuple[str, str]] = set()
    seen_formula_keys: set[tuple[str, str]] = set()
    canonical_brands: dict[str, str] = {}

    for item in ordered_raw:
        product_name = clean_text(item.get("product_name"))
        ingredients_text = clean_text(item.get("ingredients_text"))
        raw_brands = clean_text(item.get("brands")) or "Unknown"
        primary_brand = raw_brands.split(",")[0].strip() or "Unknown"
        categories = clean_text(item.get("categories")) or "Skincare"
        product_code = clean_text(str(item.get("code") or ""))

        # Keep only products that have both a name and an ingredients list
        if not product_name or not ingredients_text:
            continue

        brand_key = re.sub(r"[^a-z0-9]", "", normalize_key(primary_brand))
        if brand_key not in canonical_brands:
            canonical_brands[brand_key] = primary_brand
        brand_display = canonical_brands[brand_key]

        if product_code and product_code in seen_codes:
            continue

        name_key = (brand_key, normalize_product_name(product_name, primary_brand))
        if name_key in seen_name_keys:
            continue

        ing_prefix = re.sub(r"[^a-z0-9]", "", normalize_key(ingredients_text))[:120]
        formula_key = (brand_key, ing_prefix)
        if brand_key != "unknown" and ing_prefix and formula_key in seen_formula_keys:
            continue

        if product_code:
            seen_codes.add(product_code)
        seen_name_keys.add(name_key)
        if ing_prefix:
            seen_formula_keys.add(formula_key)

        image_url = clean_text(item.get("image_front_small_url") or item.get("image_url") or "")

        row: dict[str, Any] = {
            "product_code": product_code,
            "product_name": product_name,
            "brands": brand_display,
            "categories": categories,
            "ingredients_text": ingredients_text,
            "image_url": image_url,
        }

        lower_ingredients = ingredients_text.lower()
        actives_count = 0
        for flag_col, pattern in ACTIVES_PATTERNS.items():
            matched = bool(re.search(pattern, lower_ingredients))
            row[flag_col] = matched
            if matched:
                actives_count += 1

        row["actives_count"] = actives_count
        rows.append(row)

    df = pd.DataFrame(rows)
    if not df.empty:
        df = df.sort_values(
            by=["actives_count", "product_name"],
            ascending=[False, True],
        ).reset_index(drop=True)
    return df


def run_etl(custom_terms: list[str] | None = None, page_size: int = 100) -> Path:
    """Execute the full Open Beauty Facts ETL pipeline and save CSV."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    queries = (
        [{"search_terms": term.strip(), "page_size": page_size, "page": 1} for term in custom_terms if term.strip()]
        if custom_terms
        else SEARCH_QUERIES
    )

    all_raw: list[dict[str, Any]] = []
    for query in queries:
        logger.info("Fetching Open Beauty Facts products for '%s'...", query["search_terms"])
        batch = fetch_products(query)
        logger.info("Fetched %d raw records.", len(batch))
        all_raw.extend(batch)

    df_clean = transform_products(all_raw)
    if df_clean.empty:
        logger.warning("No valid products extracted. Writing empty schema CSV.")

    df_clean.to_csv(OUTPUT_FILE, index=False, encoding="utf-8-sig")
    logger.info("Saved %d clean products to %s", len(df_clean), OUTPUT_FILE)
    return OUTPUT_FILE


if __name__ == "__main__":
    run_etl()
