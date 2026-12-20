# MCP tool reference

Use MCP Inspector or a local MCP client to discover the authoritative runtime schemas. These examples use the demonstration data; values will differ if the database is changed. All six tools are read-only. SQL is not exposed as a tool.

| Tool | Required arguments | Optional arguments | Result |
|---|---|---|---|
| search_products | query (string) | limit (1–50) | Matching product records and count |
| get_product_details | sku (string) | — | Product record |
| check_stock | sku (string) | requested_quantity (positive integer) | Stock quantity, status and fulfillment check |
| get_low_stock_products | — | limit (1–50) | Count and items at/below threshold |
| get_sales_summary | start_date, end_date (YYYY-MM-DD) | — | Record count, units sold and revenue |
| get_inventory_summary | — | — | Product count, units, low/out-of-stock counts and retail stock value |

## Example invocations

| Tool | Example arguments | Expected behavior for original fixtures |
|---|---|---|
| search_products | `{"query":"headphones"}` | Finds Headphones, P003 |
| get_product_details | `{"sku":"P003"}` | Price PKR 4,500; stock 15 |
| check_stock | `{"sku":"P002","requested_quantity":5}` | Stock 2; cannot fulfill 5 |
| get_low_stock_products | `{}` | P004=0; P002=2; P001=3; P007=5 |
| get_sales_summary | `{"start_date":"2026-12-01","end_date":"2026-12-17"}` | PKR 62,000; 25 units; 10 records |
| get_inventory_summary | `{}` | 8 products; 70 units; 4 low; 1 out; PKR 222,600 retail value |

## Validation and errors

- Unknown search: empty collection, not fabricated product.
- Unknown SKU P999: expected tool error.
- Negative requested quantity: rejected.
- Malformed or reversed dates: rejected.
- Empty valid sales period: zero revenue, records and units.
- SQL-like search string: interpreted as literal input, not executable SQL.
- No tool supports deletes, stock writes, orders or supplier schedules.

The limit on sales report dates in the browser (90 days) belongs to the analytics adapter, distinct from the inclusive date-range tool.

## Example multi-tool orchestration

The model receives a request to check five wireless mice. It calls `search_products` with wireless mouse, receives SKU P002, then calls `check_stock` with P002 and requested_quantity 5. The resulting quantity of 2 is insufficient. No state is changed. This scenario passed in the improved live agent benchmark.
