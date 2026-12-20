
from pathlib import Path
from contextlib import closing

from app.database import DATABASE_PATH, get_connection
from app.schemas import (
    SearchInput,
    ProductLookupInput,
    StockCheckInput,
    Product,
    ProductSearchResult,
    StockResult,
)

from app.schemas import (
    LowStockInput,
    LowStockResult,
    SalesRangeInput,
    SalesSummary,
    InventorySummary,
)

class ProductNotFoundError(ValueError):
    """Raised when a requested product does not exist."""


def search_products(
    query: str,
    limit: int = 10,
    db_path: Path = DATABASE_PATH
) -> ProductSearchResult:
    """Search inventory by product name, SKU or category."""

    validated = SearchInput(
        query=query,
        limit=limit
    )

    # Treat SQL wildcard characters as literal input
    escaped = (
        validated.query.lower()
        .replace("!", "!!")
        .replace("%", "!%")
        .replace("_", "!_")
    )

    pattern = f"%{escaped}%"

    with closing(get_connection(db_path)) as connection:
        rows = connection.execute(
            """
            SELECT *
            FROM products
            WHERE LOWER(name) LIKE ? ESCAPE '!'
               OR LOWER(sku) LIKE ? ESCAPE '!'
               OR LOWER(category) LIKE ? ESCAPE '!'
            ORDER BY sku
            LIMIT ?
            """,
            (
                pattern,
                pattern,
                pattern,
                validated.limit
            )
        ).fetchall()

    products = [
        Product.model_validate(dict(row))
        for row in rows
    ]

    return ProductSearchResult(
        count=len(products),
        products=products
    )


def get_product_details(
    sku: str,
    db_path: Path = DATABASE_PATH
) -> Product:
    """Retrieve a product using its unique SKU."""

    validated = ProductLookupInput(sku=sku)

    with closing(get_connection(db_path)) as connection:
        row = connection.execute(
            """
            SELECT *
            FROM products
            WHERE sku = ?
            """,
            (validated.sku.upper(),)
        ).fetchone()

    if row is None:
        raise ProductNotFoundError(
            f"Product with SKU '{validated.sku}' was not found."
        )

    return Product.model_validate(dict(row))


def check_stock(
    sku: str,
    requested_quantity: int | None = None,
    db_path: Path = DATABASE_PATH
) -> StockResult:
    """Check product availability and stock status."""

    validated = StockCheckInput(
        sku=sku,
        requested_quantity=requested_quantity
    )

    product = get_product_details(
        validated.sku,
        db_path
    )

    if product.stock_quantity == 0:
        status = "out_of_stock"

    elif product.stock_quantity <= product.reorder_threshold:
        status = "low_stock"

    else:
        status = "in_stock"

    can_fulfill = None

    if validated.requested_quantity is not None:
        can_fulfill = (
            product.stock_quantity
            >= validated.requested_quantity
        )

    return StockResult(
        sku=product.sku,
        name=product.name,
        available_quantity=product.stock_quantity,
        reorder_threshold=product.reorder_threshold,
        status=status,
        requested_quantity=validated.requested_quantity,
        can_fulfill=can_fulfill
    )


def get_low_stock_products(
    limit: int = 50,
    db_path: Path = DATABASE_PATH
) -> LowStockResult:
    """Return products at or below their restock threshold."""

    validated = LowStockInput(limit=limit)

    with closing(get_connection(db_path)) as connection:

        total_count = connection.execute(
            """
            SELECT COUNT(*)
            FROM products
            WHERE stock_quantity <= reorder_threshold
            """
        ).fetchone()[0]

        rows = connection.execute(
            """
            SELECT *
            FROM products
            WHERE stock_quantity <= reorder_threshold
            ORDER BY stock_quantity ASC, sku ASC
            LIMIT ?
            """,
            (validated.limit,)
        ).fetchall()

    products = [
        Product.model_validate(dict(row))
        for row in rows
    ]

    return LowStockResult(
        total_count=total_count,
        count=len(products),
        products=products
    )


def get_sales_summary(
    start_date: str,
    end_date: str,
    db_path: Path = DATABASE_PATH
) -> SalesSummary:
    """Calculate sales totals for an inclusive date range."""

    validated = SalesRangeInput(
        start_date=start_date,
        end_date=end_date
    )

    with closing(get_connection(db_path)) as connection:
        row = connection.execute(
            """
            SELECT
                COUNT(*) AS sales_count,
                COALESCE(SUM(quantity), 0) AS units_sold,
                COALESCE(
                    SUM(quantity * unit_price_minor), 0
                ) AS revenue_minor
            FROM sales
            WHERE sale_date BETWEEN ? AND ?
            """,
            (
                validated.start_date,
                validated.end_date
            )
        ).fetchone()

    return SalesSummary(
        start_date=validated.start_date,
        end_date=validated.end_date,
        sales_count=row["sales_count"],
        units_sold=row["units_sold"],
        revenue_minor=row["revenue_minor"]
    )


def get_inventory_summary(
    db_path: Path = DATABASE_PATH
) -> InventorySummary:
    """Calculate aggregate inventory statistics."""

    with closing(get_connection(db_path)) as connection:
        row = connection.execute(
            """
            SELECT
                COUNT(*) AS product_count,

                COALESCE(
                    SUM(stock_quantity), 0
                ) AS total_units,

                COALESCE(SUM(
                    CASE
                        WHEN stock_quantity <= reorder_threshold
                        THEN 1 ELSE 0
                    END
                ), 0) AS low_stock_count,

                COALESCE(SUM(
                    CASE
                        WHEN stock_quantity = 0
                        THEN 1 ELSE 0
                    END
                ), 0) AS out_of_stock_count,

                COALESCE(SUM(
                    stock_quantity * price_minor
                ), 0) AS inventory_value_minor

            FROM products
            """
        ).fetchone()

    return InventorySummary.model_validate(dict(row))
