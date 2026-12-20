from datetime import date
from typing import Literal, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    computed_field,
    field_validator,
    model_validator,
)


class SearchInput(BaseModel):
    """Validated product search parameters."""

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid"
    )

    query: str = Field(min_length=1, max_length=100)
    limit: int = Field(default=10, ge=1, le=50, strict=True)


class ProductLookupInput(BaseModel):
    """Validated product identifier."""

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid"
    )

    sku: str = Field(min_length=1, max_length=30)


class StockCheckInput(ProductLookupInput):
    """Validated stock availability request."""

    requested_quantity: int | None = Field(
        default=None,
        gt=0,
        strict=True
    )


class Product(BaseModel):
    """Structured product information."""

    sku: str
    name: str
    category: str
    price_minor: int = Field(ge=0)
    stock_quantity: int = Field(ge=0)
    reorder_threshold: int = Field(ge=0)
    currency: Literal["PKR"] = "PKR"

    @computed_field
    @property
    def price_pkr(self) -> str:
        return (
            f"{self.price_minor // 100}."
            f"{self.price_minor % 100:02d}"
        )


class ProductSearchResult(BaseModel):
    """Structured search results."""

    count: int
    products: list[Product]


class StockResult(BaseModel):
    """Structured stock availability result."""

    sku: str
    name: str
    available_quantity: int
    reorder_threshold: int

    status: Literal[
        "in_stock",
        "low_stock",
        "out_of_stock"
    ]

    requested_quantity: int | None = None
    can_fulfill: bool | None = None


class LowStockInput(BaseModel):
    """Validated low-stock search parameters."""

    limit: int = Field(default=50, ge=1, le=50, strict=True)


class LowStockResult(BaseModel):
    """Products requiring restocking."""

    total_count: int
    count: int
    products: list[Product]


class SalesRangeInput(BaseModel):
    """Validated sales reporting date range."""

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid"
    )

    start_date: str
    end_date: str

    @field_validator("start_date", "end_date")
    @classmethod
    def validate_date(cls, value: str) -> str:
        try:
            parsed = date.fromisoformat(value)

            if parsed.isoformat() != value:
                raise ValueError

        except ValueError:
            raise ValueError("Date must use YYYY-MM-DD format.")

        return value

    @model_validator(mode="after")
    def validate_range(self) -> Self:
        if self.start_date > self.end_date:
            raise ValueError(
                "Start date cannot be after end date."
            )

        return self


class SalesSummary(BaseModel):
    """Sales performance for a selected date range."""

    start_date: str
    end_date: str
    sales_count: int
    units_sold: int
    revenue_minor: int
    currency: Literal["PKR"] = "PKR"

    @computed_field
    @property
    def revenue_pkr(self) -> str:
        return (
            f"{self.revenue_minor // 100}."
            f"{self.revenue_minor % 100:02d}"
        )


class InventorySummary(BaseModel):
    """Overall inventory statistics."""

    product_count: int
    total_units: int
    low_stock_count: int
    out_of_stock_count: int
    inventory_value_minor: int
    currency: Literal["PKR"] = "PKR"

    @computed_field
    @property
    def inventory_value_pkr(self) -> str:
        return (
            f"{self.inventory_value_minor // 100}."
            f"{self.inventory_value_minor % 100:02d}"
        )
