
import logging
import sqlite3

from collections.abc import Callable
from typing import TypeVar

from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import ValidationError

from app import services
from app.schemas import (
    Product,
    ProductSearchResult,
    StockResult,
    LowStockResult,
    SalesSummary,
    InventorySummary,
)


# Initialize logging
logger = logging.getLogger(__name__)

T = TypeVar("T")


# Initialize MCP server
mcp = FastMCP(
    "RetailMCP Assistant",
    instructions=(
        "Provide accurate inventory and sales information "
        "using the available business tools. "
        "Do not invent product, stock or revenue figures. "
        "All monetary amounts use PKR. "
        "These tools are read-only."
    )
)


# Tool safety metadata
READ_ONLY = ToolAnnotations(
    readOnlyHint=True,
    destructiveHint=False,
    idempotentHint=True,
    openWorldHint=False,
)


def execute_service(
    service: Callable[..., T],
    *args,
    **kwargs
) -> T:
    """Execute a business service with safe error handling."""

    try:
        return service(*args, **kwargs)

    except ValidationError as error:
        messages = [
            item["msg"]
            for item in error.errors(
                include_url=False,
                include_context=False,
                include_input=False
            )
        ]

        raise ToolError(
            "Invalid input: " + "; ".join(messages)
        ) from None

    except services.ProductNotFoundError as error:
        raise ToolError(str(error)) from None

    except sqlite3.Error:
        logger.exception("Database operation failed.")

        raise ToolError(
            "The business database is currently unavailable."
        ) from None

    except Exception:
        logger.exception("Unexpected service failure.")

        raise ToolError(
            "An unexpected error occurred while processing the request."
        ) from None


@mcp.tool(annotations=READ_ONLY)
def search_products(
    query: str,
    limit: int = 10
) -> ProductSearchResult:
    """
    Search inventory products by name, SKU or category.

    Use this tool when the exact product identifier is unknown.
    Returns matching product prices and stock quantities.
    """
    return execute_service(
        services.search_products,
        query,
        limit
    )


@mcp.tool(annotations=READ_ONLY)
def get_product_details(sku: str) -> Product:
    """
    Retrieve complete information for a known product SKU.

    Returns the product name, category, price, available
    stock and restock threshold.
    """
    return execute_service(
        services.get_product_details,
        sku
    )


@mcp.tool(annotations=READ_ONLY)
def check_stock(
    sku: str,
    requested_quantity: int | None = None
) -> StockResult:
    """
    Check the stock availability of a product.

    Optionally provide a requested quantity to determine
    whether that quantity can be fulfilled.
    """
    return execute_service(
        services.check_stock,
        sku,
        requested_quantity
    )


@mcp.tool(annotations=READ_ONLY)
def get_low_stock_products(
    limit: int = 50
) -> LowStockResult:
    """
    Identify products requiring restocking.

    Includes products with stock quantities at or below
    their restock thresholds, including out-of-stock items.
    """
    return execute_service(
        services.get_low_stock_products,
        limit
    )


@mcp.tool(annotations=READ_ONLY)
def get_sales_summary(
    start_date: str,
    end_date: str
) -> SalesSummary:
    """
    Summarize recorded sales within an inclusive date range.

    Dates must use YYYY-MM-DD format.
    Returns sales record count, units sold and revenue in PKR.
    """
    return execute_service(
        services.get_sales_summary,
        start_date,
        end_date
    )


@mcp.tool(annotations=READ_ONLY)
def get_inventory_summary() -> InventorySummary:
    """
    Generate an overview of the current inventory.

    Returns product count, available units, low-stock count,
    out-of-stock count and total retail inventory value.
    """
    return execute_service(
        services.get_inventory_summary
    )


if __name__ == "__main__":
    mcp.run(transport="stdio")
