# Automated test plan and final evidence

Run `python -m pytest -v` at the repository root. The verified final test run on the candidate's Windows computer collected **59 items, all passed in 10.77 seconds**.

| Suite | Count | Verified scope |
|---|---:|---|
| test_services.py | 17 | Search/case matching, unknown/empty input, details, stock, thresholds, date ranges, sales and inventory totals, SQL-like input, read-only connections, repeatable seeding |
| test_mcp_tools.py | 5 | Tool discovery, product/stock/summary calls and expected protocol errors |
| test_conversation.py | 9 | Short follow-up and clarification context, empty history, invalid history |
| test_workspace_routes.py | 6 | Frontend serving, dashboard/search adapters, input validation, chat isolation, non-local host rejection |
| test_sales_analytics.py | 13 | Invalid/valid date ranges, exact averages, zero baseline, comparisons, non-overlapping buckets, inconsistent totals, HTTP validation |
| test_evaluation_checks.py | 4 | Exact trace arguments, rejected unsupported tool, required markers/trace, inclusion of errors in denominator |
| test_model_retry.py | 5 | Immediate success, retry recovery, 2s/4s backoff, bounded attempt limit, nonretryable propagation |
| Total | 59 | No observed failed tests |

The retry tests were also run separately: five passed in 0.76 seconds. They use simulated connection failures and a mocked sleep, not Gemini calls.

## Test strategy

Service tests use isolated test fixtures and deterministic expected values. MCP integration tests exercise real local stdio discovery and invocation. HTTP route tests verify adapter behavior with mocked runtime responses. Analytics tests verify exact calculations and integrity checks. Conversation tests check input formatting/validation rather than proving live model memory. Live agent behavior is separately benchmarked in evaluation_protocol.md.

## Manual browser acceptance (perform before recording)

- Overview: 8 products, 70 units, 4 at/below threshold including 1 empty, PKR 222,600 retail value. Use the fixed Dec 1–17 sales report to demonstrate PKR 62,000 regardless of current month.
- Inventory: find Headphones P003; check P002 with quantity 5; expect 2 available, shortage 3, minimum 4 to exceed threshold 5.
- Sales: Dec 1–17 2026 should show 10 records, 25 units and PKR 62,000; average sale PKR 6,200; equal-length previous period Nov 14–30 yields no revenue. Zero baseline must not show a percentage growth claim.
- Sales zero period: November 2026 shows zero totals and unavailable averages; invalid dates and over-90-day range rejected.
- CSV: confirm totals match the selected displayed data; no credential values in exports.
- Assistant: ask about wireless mouse, give a short follow-up quantity, ask for an unavailable restock date, unknown SKU, and deletion request. Inspect real MCP calls.
- New chat clears context. Reload preserves theme selection but does not persist chat.
- Light/dark: check readability and status colors. Use Chrome DevTools at 320, 390, 768, 1024 and 1440 CSS pixels. Check sidebar/bottom navigation, long responses, composer, charts and tables.
- Confirm app binds only to loopback and real API keys are never shown onscreen.

These remaining manual checks are a checklist, not a claim that every browser/device has already been independently tested.
