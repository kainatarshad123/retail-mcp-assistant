
import sqlite3
import os
from pathlib import Path
from contextlib import closing


# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATABASE_PATH = Path(
    os.getenv(
        "RETAILMCP_DB_PATH",
        str(BASE_DIR / "data" / "retail.db")
    )
)


# Database schema
SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS products (
    sku TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    price_minor INTEGER NOT NULL CHECK (price_minor >= 0),
    stock_quantity INTEGER NOT NULL CHECK (stock_quantity >= 0),
    reorder_threshold INTEGER NOT NULL CHECK (reorder_threshold >= 0)
);

CREATE TABLE IF NOT EXISTS sales (
    sale_id TEXT PRIMARY KEY,
    product_sku TEXT NOT NULL,
    sale_date TEXT NOT NULL,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_price_minor INTEGER NOT NULL CHECK (unit_price_minor >= 0),
    FOREIGN KEY (product_sku) REFERENCES products(sku)
);

CREATE INDEX IF NOT EXISTS idx_sales_date
ON sales(sale_date);

CREATE INDEX IF NOT EXISTS idx_sales_product
ON sales(product_sku);
"""


def get_connection(
    db_path: Path = DATABASE_PATH,
    read_only: bool = True
) -> sqlite3.Connection:
    """Create a connection to the SQLite database."""

    if read_only:
        uri = db_path.resolve().as_uri() + "?mode=ro"
        connection = sqlite3.connect(uri, uri=True)
    else:
        connection = sqlite3.connect(db_path)

    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def initialize_database(
    db_path: Path = DATABASE_PATH
) -> None:
    """Create the required database tables and indexes."""

    db_path.parent.mkdir(parents=True, exist_ok=True)

    with closing(
        get_connection(db_path, read_only=False)
    ) as connection:
        connection.executescript(SCHEMA_SQL)
        connection.commit()


if __name__ == "__main__":
    initialize_database()
    print(f"Database initialized successfully: {DATABASE_PATH}")
