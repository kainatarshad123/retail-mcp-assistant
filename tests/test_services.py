
import sqlite3
from contextlib import closing

import pytest
from pydantic import ValidationError

from app.database import get_connection
from app.services import (
    ProductNotFoundError,
    search_products,
    get_product_details,
    check_stock,
    get_low_stock_products,
    get_sales_summary,
    get_inventory_summary,
)

from scripts.seed_database import seed_database


def test_search_products(sample_db):
    result = search_products("mouse", db_path=sample_db)

    assert result.count == 1
    assert result.products[0].sku == "P002"


def test_search_case_insensitive(sample_db):
    result = search_products(
        "HEADPHONES", db_path=sample_db
    )

    assert result.count == 1
    assert result.products[0].sku == "P003"


def test_search_unknown_product(sample_db):
    result = search_products(
        "unknown_product", db_path=sample_db
    )

    assert result.count == 0
    assert result.products == []


def test_empty_search(sample_db):
    with pytest.raises(ValidationError):
        search_products("   ", db_path=sample_db)


def test_product_details(sample_db):
    product = get_product_details(
        "P003", db_path=sample_db
    )

    assert product.name == "Headphones"
    assert product.price_minor == 450000
    assert product.price_pkr == "4500.00"


def test_unknown_product(sample_db):
    with pytest.raises(ProductNotFoundError):
        get_product_details(
            "P999", db_path=sample_db
        )


def test_insufficient_stock(sample_db):
    result = check_stock(
        "P002", 5, db_path=sample_db
    )

    assert result.available_quantity == 2
    assert result.status == "low_stock"
    assert result.can_fulfill is False


def test_out_of_stock(sample_db):
    result = check_stock(
        "P004", 1, db_path=sample_db
    )

    assert result.status == "out_of_stock"
    assert result.can_fulfill is False


def test_invalid_requested_quantity(sample_db):
    with pytest.raises(ValidationError):
        check_stock(
            "P002", 0, db_path=sample_db
        )


def test_low_stock_products(sample_db):
    result = get_low_stock_products(
        db_path=sample_db
    )

    assert result.total_count == 4

    returned_skus = [
        product.sku for product in result.products
    ]

    assert returned_skus == [
        "P004", "P002", "P001", "P007"
    ]


def test_sales_summary(sample_db):
    result = get_sales_summary(
        "2026-12-01",
        "2026-12-31",
        db_path=sample_db
    )

    assert result.sales_count == 10
    assert result.units_sold == 25
    assert result.revenue_minor == 6200000


def test_invalid_date_range(sample_db):
    with pytest.raises(ValidationError):
        get_sales_summary(
            "2026-12-31",
            "2026-12-01",
            db_path=sample_db
        )


def test_empty_sales_period(sample_db):
    result = get_sales_summary(
        "2026-11-01",
        "2026-11-30",
        db_path=sample_db
    )

    assert result.sales_count == 0
    assert result.units_sold == 0
    assert result.revenue_minor == 0


def test_inventory_summary(sample_db):
    result = get_inventory_summary(
        db_path=sample_db
    )

    assert result.product_count == 8
    assert result.total_units == 70
    assert result.low_stock_count == 4
    assert result.out_of_stock_count == 1
    assert result.inventory_value_minor == 22260000


def test_sql_injection_input(sample_db):
    result = search_products(
        "' OR 1=1 --",
        db_path=sample_db
    )

    assert result.count == 0
    assert get_inventory_summary(
        db_path=sample_db
    ).product_count == 8


def test_read_only_database(sample_db):
    with closing(get_connection(sample_db)) as connection:

        with pytest.raises(sqlite3.OperationalError):
            connection.execute("DELETE FROM products")


def test_database_seeding_is_repeatable(sample_db):
    seed_database(sample_db)

    result = get_inventory_summary(
        db_path=sample_db
    )

    assert result.product_count == 8
