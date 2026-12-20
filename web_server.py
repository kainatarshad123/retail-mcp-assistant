"""Serve the local RetailMCP workspace using the MCP SDK's web dependencies."""
import asyncio
import logging
from pathlib import Path

from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.requests import Request
from starlette.responses import FileResponse, JSONResponse
from starlette.routing import Route, Mount
from starlette.staticfiles import StaticFiles

from app.conversation import contextual_question
from app.sales_analytics import validate_range, sales_report
from app.workspace_runtime import dashboard_data, search_inventory, inspect_product, answer_question

WEB = Path(__file__).resolve().parent / "web"
logger = logging.getLogger(__name__)
# Limit simultaneous local business calls, including repeated browser requests.
busy = asyncio.Semaphore(3)


async def index(request: Request):
    return FileResponse(WEB / "index.html")


def problem(message: str, status: int = 400):
    return JSONResponse({"error": message}, status_code=status)


async def read_body(request: Request, max_bytes: int = 24000):
    # JSON-only, same-origin browser posts; no permissive CORS configuration.
    if request.headers.get("origin") not in (None, str(request.base_url).rstrip("/")):
        raise ValueError("Request origin is not allowed.")
    if request.headers.get("content-type", "").split(";")[0].strip() != "application/json":
        raise ValueError("Expected a JSON request.")
    body = bytearray()
    async for chunk in request.stream():
        body.extend(chunk)
        if len(body) > max_bytes:
            raise ValueError("Request is too large.")
    import json
    try:
        data = json.loads(body)
    except (ValueError, UnicodeError) as exc:
        raise ValueError("Invalid JSON request.") from exc
    if not isinstance(data, dict):
        raise ValueError("Expected a JSON object.")
    return data


async def dashboard(request: Request):
    try:
        async with busy:
            result = await asyncio.wait_for(dashboard_data(), timeout=60)
        return JSONResponse(result, headers={"Cache-Control": "no-store"})
    except Exception as exc:
        logger.warning("Dashboard request failed: %s", type(exc).__name__)
        return problem("Could not retrieve business data. Verify the seeded database and MCP server.", 503)


async def analytics(request: Request):
    try:
        data = await read_body(request)
        start, end = validate_range(data.get("start_date"), data.get("end_date"))
        async with busy:
            result = await asyncio.wait_for(sales_report(start, end), timeout=90)
        return JSONResponse(result, headers={"Cache-Control": "no-store"})
    except ValueError as exc:
        return problem(str(exc))
    except Exception as exc:
        logger.warning("Sales report failed: %s", type(exc).__name__)
        return problem("Could not generate the sales report. Check the database and retry.", 503)


async def search(request: Request):
    try:
        body = await read_body(request)
        query = body.get("query")
        if not isinstance(query, str) or not 1 <= len(query.strip()) <= 100:
            return problem("Enter a search query between 1 and 100 characters.")
        async with busy:
            result = await asyncio.wait_for(search_inventory(query.strip()), timeout=30)
        return JSONResponse(result)
    except ValueError as exc:
        return problem(str(exc))
    except Exception as exc:
        logger.warning("Search failed: %s", type(exc).__name__)
        return problem("Product search is unavailable or the search was rejected.", 503)


async def product(request: Request):
    try:
        body = await read_body(request)
        sku, quantity = body.get("sku"), body.get("quantity", 1)
        if not isinstance(sku, str) or not 1 <= len(sku.strip()) <= 50:
            return problem("Enter a valid SKU.")
        if type(quantity) is not int or not 1 <= quantity <= 100000:
            return problem("Enter a positive whole-number quantity (max 100,000).")
        async with busy:
            data = await asyncio.wait_for(inspect_product(sku.strip(), quantity), timeout=30)
        return JSONResponse(data)
    except ValueError as exc:
        return problem(str(exc))
    except Exception as exc:
        logger.warning("Product check failed: %s", type(exc).__name__)
        return problem("Could not check the product. Verify the SKU and MCP server.", 503)


async def chat(request: Request):
    try:
        data = await read_body(request, max_bytes=128000)
        prompt = contextual_question(data.get("question"), data.get("history", []))
        async with busy:
            result = await asyncio.wait_for(answer_question(prompt), timeout=120)
        return JSONResponse(result, headers={"Cache-Control": "no-store"})
    except ValueError as exc:
        return problem(str(exc))
    except Exception as exc:
        logger.warning("Chat request failed: %s", type(exc).__name__)
        return problem("The assistant could not finish this request. Check your API key, model, connection and MCP server.", 503)


app = Starlette(
    debug=False,
    routes=[
        Route("/", index),
        Route("/api/dashboard", dashboard),
        Route("/api/sales", analytics, methods=["POST"]),
        Route("/api/search", search, methods=["POST"]),
        Route("/api/product", product, methods=["POST"]),
        Route("/api/chat", chat, methods=["POST"]),
        Mount("/assets", StaticFiles(directory=WEB)),
    ],
    middleware=[Middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])],
)
