"""Lightweight autonomous web server for Beauty Market Analytics."""

from __future__ import annotations

import logging
import sys
import threading
import webbrowser
from pathlib import Path
from typing import Any

import pandas as pd
import uvicorn
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse
from starlette.routing import Route

SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import extract_beauty  # noqa: E402
import extract_trends  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

BASE_DIR = SRC_DIR.parent
DATA_DIR = BASE_DIR / "data"
WEB_INDEX = SRC_DIR / "web" / "index.html"

PRODUCTS_CSV = DATA_DIR / "products_clean.csv"
TRENDS_CSV = DATA_DIR / "trends_patch_notes.csv"
FX_CSV = DATA_DIR / "exchange_rates.csv"

HOST = "127.0.0.1"
PORT = 8000


def ensure_datasets() -> None:
    """Auto-bootstrap missing CSV files without requiring terminal commands."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not PRODUCTS_CSV.exists():
        logger.info("products_clean.csv missing — running Open Beauty Facts ETL...")
        extract_beauty.run_etl()
    if not TRENDS_CSV.exists() or not FX_CSV.exists():
        logger.info("Trends or FX CSV missing — running Trends & AwesomeAPI ETL...")
        extract_trends.run_etl()


def read_csv_records(path: Path) -> list[dict[str, Any]]:
    """Read a CSV file safely into JSON-serializable records."""
    if not path.exists():
        return []
    df = pd.read_csv(path, encoding="utf-8-sig")
    df = df.fillna("")
    return df.to_dict(orient="records")


async def homepage(_request: Request) -> HTMLResponse:
    """Serve the Frutiger Aero + PSP XMB single-page dashboard."""
    if not WEB_INDEX.exists():
        return HTMLResponse("<h1>index.html not found</h1>", status_code=404)
    return HTMLResponse(WEB_INDEX.read_text(encoding="utf-8"))


async def get_data(_request: Request) -> JSONResponse:
    """Return all datasets for the frontend."""
    ensure_datasets()
    return JSONResponse(
        {
            "products": read_csv_records(PRODUCTS_CSV),
            "trends": read_csv_records(TRENDS_CSV),
            "exchange_rates": read_csv_records(FX_CSV),
        }
    )


async def sync_all(_request: Request) -> JSONResponse:
    """Run both ETLs with default parameters."""
    extract_beauty.run_etl()
    extract_trends.run_etl()
    return JSONResponse(
        {
            "status": "ok",
            "products": read_csv_records(PRODUCTS_CSV),
            "trends": read_csv_records(TRENDS_CSV),
            "exchange_rates": read_csv_records(FX_CSV),
        }
    )


async def sync_trends(request: Request) -> JSONResponse:
    """Run Google Trends + AwesomeAPI ETL with custom UI parameters."""
    body = await request.json()
    keywords = body.get("keywords") or None
    geo = body.get("geo", "BR")
    timeframe = body.get("timeframe", "today 3-m")
    extract_trends.run_etl(keywords=keywords, geo=geo, timeframe=timeframe)
    return JSONResponse(
        {
            "status": "ok",
            "trends": read_csv_records(TRENDS_CSV),
            "exchange_rates": read_csv_records(FX_CSV),
        }
    )


async def sync_beauty(request: Request) -> JSONResponse:
    """Run Open Beauty Facts ETL with custom search terms."""
    body = await request.json()
    terms = body.get("terms") or None
    page_size = int(body.get("page_size", 100))
    extract_beauty.run_etl(custom_terms=terms, page_size=page_size)
    return JSONResponse(
        {
            "status": "ok",
            "products": read_csv_records(PRODUCTS_CSV),
        }
    )


app = Starlette(
    routes=[
        Route("/", homepage, methods=["GET"]),
        Route("/api/data", get_data, methods=["GET"]),
        Route("/api/sync/all", sync_all, methods=["POST"]),
        Route("/api/sync/trends", sync_trends, methods=["POST"]),
        Route("/api/sync/beauty", sync_beauty, methods=["POST"]),
    ]
)


def open_browser_later() -> None:
    """Open the user's default browser shortly after server startup."""
    webbrowser.open(f"http://{HOST}:{PORT}")


if __name__ == "__main__":
    ensure_datasets()
    threading.Timer(1.2, open_browser_later).start()
    logger.info("Starting Beauty Analytics at http://%s:%d", HOST, PORT)
    uvicorn.run(app, host=HOST, port=PORT, log_level="info")
