
import csv
from datetime import date
from pathlib import Path
from contextlib import closing

from app.database import (
    BASE_DIR,
    DATABASE_PATH,
    get_connection,
    initialize_database,
)


PRODUCTS_FILE = BASE_DIR / "data" / "products.csv"
SALES_FILE = BASE_DIR / "data" / "sales.csv"


def load_products() -> list[tuple]:
    """Read product records from the CSV file."""

    with PRODUCTS_FILE.open(
        "r", encoding="utf-8", newline=""
    ) as file:
        reader = csv.DictReader(file)

        return [
            (
                row["sku"].strip(),
                row["name"].strip(),
                row["category"].strip(),
                int(row["price_minor"]),
                int(row["stock_quantity"]),
                int(row["reorder_threshold"]),
            )
            for row in reader
        ]


def load_sales() -> list[tuple]:
    """Read and validate sales records from the CSV file."""

    with SALES_FILE.open(
        "r", encoding="utf-8", newline=""
    ) as file:
        reader = csv.DictReader(file)

        return [
            (
                row["sale_id"].strip(),
                row["product_sku"].strip(),
                date.fromisoformat(
                    row["sale_date"].strip()
                ).isoformat(),
                int(row["quantity"]),
                int(row["unit_price_minor"]),
            )
            for row in reader
        ]


def seed_database(
    db_path: Path = DATABASE_PATH
) -> None:
    """Populate the database with fictional business data."""

    products = load_products()
    sales = load_sales()

    initialize_database(db_path)

    with closing(
        get_connection(db_path, read_only=False)
    ) as connection:

        with connection:
            connection.executemany(
                """
                INSERT INTO products (
                    sku,
                    name,
                    category,
                    price_minor,
                    stock_quantity,
                    reorder_threshold
                )
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(sku) DO UPDATE SET
                    name = excluded.name,
                    category = excluded.category,
                    price_minor = excluded.price_minor,
                    stock_quantity = excluded.stock_quantity,
                    reorder_threshold = excluded.reorder_threshold
                """,
                products,
            )

            connection.executemany(
                """
                INSERT INTO sales (
                    sale_id,
                    product_sku,
                    sale_date,
                    quantity,
                    unit_price_minor
                )
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(sale_id) DO UPDATE SET
                    product_sku = excluded.product_sku,
                    sale_date = excluded.sale_date,
                    quantity = excluded.quantity,
                    unit_price_minor = excluded.unit_price_minor
                """,
                sales,
            )

    print("Database seeded successfully.")
    print(f"Product records processed: {len(products)}")
    print(f"Sales records processed: {len(sales)}")


if __name__ == "__main__":
    seed_database()
