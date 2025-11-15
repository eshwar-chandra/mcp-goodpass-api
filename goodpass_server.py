from __future__ import annotations

import os
import re
import logging
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import httpx
from contextlib import asynccontextmanager
from dotenv import load_dotenv

from mcp.server.fastmcp import FastMCP, Context
from mcp.server.session import ServerSession

# ---------- Logging (stderr only; never print to stdout) ----------
logging.basicConfig(level=logging.INFO)
log = logging.getLogger("mcp-goodpass-api")

# Load .env
load_dotenv()

# ---------- Config ----------
API_BASE = os.getenv("GOODPASS_BASE_URL", "https://partner-api.goodpass.club/v1")
API_KEY = os.getenv("GOODPASS_API_KEY")
if not API_KEY:
    raise RuntimeError("Set GOODPASS_API_KEY in your environment (.env).")

HEADERS = {"Authorization": f"Bearer {API_KEY}"}
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

# ---------- Lifespan with shared Async HTTP client ----------
@dataclass
class AppCtx:
    client: httpx.AsyncClient

@asynccontextmanager
async def lifespan(server: FastMCP):
    transport = httpx.AsyncHTTPTransport(retries=2)  # retry on connect/timeout
    async with httpx.AsyncClient(base_url=API_BASE, headers=HEADERS, timeout=30.0, transport=transport) as client:
        yield AppCtx(client=client)

mcp = FastMCP("mcp-goodpass-api", lifespan=lifespan)

# ---------- Helpers ----------
async def _get(ctx: Context[ServerSession, AppCtx], path: str, params: Dict[str, Any] | None = None) -> Any:
    r = await ctx.request_context.lifespan_context.client.get(path, params=params)
    if r.status_code >= 400:
        raise RuntimeError(f"GET {path} -> {r.status_code}: {r.text}")
    return r.json()

async def _post(ctx: Context[ServerSession, AppCtx], path: str, payload: Dict[str, Any]) -> Any:
    r = await ctx.request_context.lifespan_context.client.post(path, json=payload)
    if r.status_code >= 400:
        raise RuntimeError(f"POST {path} -> {r.status_code}: {r.text}")
    return r.json()

def _join(values: Optional[List[str]]) -> Optional[str]:
    return ",".join(values) if values else None

# ---------- Tools ----------
@mcp.tool()
async def find_products(
    ctx: Context[ServerSession, AppCtx],
    page: int = 1,
    limit: int = 10,
    categories: Optional[List[str]] = None,
    themes: Optional[List[str]] = None,
    destination: str = "",
    search: str = "",
    minPrice: Optional[float] = None,
    maxPrice: Optional[float] = None,
    productType: str = "",
    currency: str = ""
) -> dict | list:
    """Search products with filters.

    Mirrors:
    GET /products?page=&limit=&categories=&themes=&destination=&search=&minPrice=&maxPrice=&productType=&currency=
    """
    params = {
        "page": page,
        "limit": limit,
        "categories": _join(categories),
        "themes": _join(themes),
        "destination": destination or None,
        "search": search or None,
        "minPrice": minPrice,
        "maxPrice": maxPrice,
        "productType": productType or None,
        "currency": currency or None,
    }
    params = {k: v for k, v in params.items() if v not in (None, "")}
    return await _get(ctx, "/products", params)

@mcp.tool()
async def retrieve_product(ctx: Context[ServerSession, AppCtx], id: str) -> dict:
    """Retrieve a single product by ID. GET /products/{id}"""
    return await _get(ctx, f"/products/{id}")

@mcp.tool()
async def get_available_dates(ctx: Context[ServerSession, AppCtx], id: str) -> dict | list:
    """List available dates for a product. GET /products/{id}/available-dates"""
    return await _get(ctx, f"/products/{id}/available-dates")

@mcp.tool()
async def get_prices_for_date(ctx: Context[ServerSession, AppCtx], id: str, date: str) -> dict | list:
    """Get pricing for a product on a specific date (YYYY-MM-DD). GET /products/{id}/prices?date=..."""
    if not DATE_RE.match(date):
        raise ValueError("date must be YYYY-MM-DD (e.g., 2025-09-19)")
    return await _get(ctx, f"/products/{id}/prices", {"date": date})

@mcp.tool()
async def create_temp_order(
    ctx: Context[ServerSession, AppCtx],
    productId: str,
    date: str,
    ticketSelections: Dict[str, int],
    usercode: str
) -> dict:
    """Create a temporary order. POST /orders/temp"""
    if not DATE_RE.match(date):
        raise ValueError("date must be YYYY-MM-DD")
    payload = {"productId": productId, "date": date, "ticketSelections": ticketSelections, "usercode": usercode}
    return await _post(ctx, "/orders/temp", payload)

@mcp.tool()
async def get_order_forms(ctx: Context[ServerSession, AppCtx], orderId: str) -> dict | list:
    """Retrieve required form fields for an order. GET /orders/{orderId}/forms"""
    return await _get(ctx, f"/orders/{orderId}/forms")

if __name__ == "__main__":
    # Run over stdio so Claude Desktop / Inspector can talk to it
    mcp.run(transport="stdio")