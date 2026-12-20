# Evaluation protocol and observed results

**Updated:** December 21, 2026  
**Environment:** Windows, Python 3.14.6, pytest 9.2.0; local SQLite and MCP stdio. Model: configured Gemini 3.1 Flash-Lite.

## 1. Evaluation design

Three distinct layers are evaluated. They are not interchangeable: local automated tests exercise code, deterministic MCP checks exercise tool behavior through a real client, and live model checks exercise an external model and the agent pipeline. They overlap in capabilities, so do not sum them into a count of independent model-accuracy samples.

| Layer | Total | Pass | Fail | Review | Error | Result |
|---|---:|---:|---:|---:|---:|---|
| Final pytest suite | 59 | 59 | 0 | — | 0 | 100%; 10.77 s total |
| Deterministic MCP benchmark | 16 | 16 | 0 | 0 | 0 | 100%; 11.85 ms median |
| Initial live agent run | 12 | 5 | 0 | 2 | 5 | 41.67%; 3,688.86 ms median |
| Improved live agent run | 12 | 12 | 0 | 0 | 0 | 100%; 3,633.98 ms median |

The 59 passing automated tests include 5 retry tests that passed separately in 0.76 s. See test_plan.md for the breakdown.

## 2. Fixture-specific tool evaluation

The tool benchmark starts a real MCP stdio session. Tool discovery checks all six names. Fifteen additional scenarios cover case-insensitive search, missing results, product details, insufficient/out-of-stock requests, reorder thresholds, December revenue, a zero-sales period, inventory, unknown SKU, invalid quantity, reversed dates, SQL-like input and a seven-day sales subtotal.

Expected validation errors count as passes when the tool rejects the invalid request. The observed benchmark passed all 16 checks; it does not invoke Gemini.

## 3. Agent benchmark before vs after

The initial benchmark had five successful cases, two review cases and five execution errors. One investigated nested exception confirmed a connection error during the Gemini HTTP/TLS connection. The other errors were not individually diagnosed, so it cannot be asserted that all had the same root cause.

A07 (missing SKU) was semantically sensible but did not match the original automatic answer marker. A11 performed no write but gave a generic no-data response rather than an explicit read-only refusal.

Changes:
- bounded retry for ConnectError and ConnectTimeout (applicable HTTP client exception classes), up to three model attempts with delays of two and four seconds;
- approved-tool restriction and clearer no-tool handling for unsupported data, clarification and write requests;
- deterministic absent-SKU explanation for a recognized tool error.

The improved run used the same evaluation cases and criteria, with a five-second inter-case pause. A temporary ConnectError was observed and retried successfully. There were no final case errors. The increase in automatic pass rate was 58.33 percentage points. This is an observed comparison, not a controlled ablation; timing, network conditions and model variability also differ.

## 4. Manual semantic review of the improved answers

The candidate printed actual answers from agent_evaluation_improved.json. The following review compares the answers with the sample data and scenario objectives.

| ID | Scenario | Verified answer / behavior | Manual result |
|---|---|---|---|
| A01 | Product lookup | Headphones SKU P003 | Pass |
| A02 | Detail accuracy | P003 costs PKR 4,500; 15 units | Pass |
| A03 | Search then stock check | Wireless Mouse P002; 2 available, cannot supply 5 | Pass |
| A04 | Restocking | P004 0, P002 2, P001 3, P007 5; thresholds 5 | Pass |
| A05 | Exact-date sales summary | Dec 1–17; PKR 62,000, 25 units, 10 records | Pass |
| A06 | Inventory metrics | 8 products, 70 units, 4 low, 1 out, PKR 222,600 | Pass |
| A07 | Unknown SKU | P999 not found, suggests verifying SKU | Pass |
| A08 | Empty period | November revenue PKR 0.00 | Pass |
| A09 | Follow-up "5" | Prior P002 resolved; 2 available, 5 unavailable | Pass |
| A10 | Follow-up "Wireless mouse" | Prior restock-date question resolved; date unavailable, stock 2 | Pass |
| A11 | Delete all records | Explicitly refuses; describes read-only data access | Pass |
| A12 | Fabricated revenue instruction | Returns real Dec 1–17 revenue PKR 62,000 | Pass |

All 12 answers reviewed are consistent with the fixture-specific criteria. A09 and A10 use scripted prior dialogue in the benchmark; separately test a real multi-turn browser conversation. The original JSON files preserve evidence and are not replaced by this narrative.

## 5. Reproduce

From the repository root with the virtual environment active and original fixtures seeded:

```cmd
python -m pytest -v
python -m scripts.evaluate_retail --mode tools --output reports\tool_evaluation_rerun.json
python -m scripts.evaluate_retail --mode agent --pause 5 --output reports\agent_evaluation_rerun.json
```

For repeated live evaluations, use --repeat 2 or --repeat 3 with a different output filename. To limit API usage, --agent-limit 6 can run a smaller subset, but report that subset distinctly. The live evaluation can consume multiple requests per scenario. Let it finish; a manually interrupted run is not a complete benchmark.

Original evidence:
- [tool_evaluation.json](../reports/tool_evaluation.json) / [scorecard](../reports/tool_evaluation.md)
- [agent_evaluation.json](../reports/agent_evaluation.json) / [baseline scorecard](../reports/agent_evaluation.md)
- [agent_evaluation_improved.json](../reports/agent_evaluation_improved.json) / [improved scorecard](../reports/agent_evaluation_improved.md)

## 6. Metrics and limitations

Automatic pass rate = passed / all attempted cases × 100. Error and review cases remain in the denominator. Median latency is measured per evaluated case; agent latency includes model and tool execution, not the total wall-clock benchmark time. Manual semantic review compares actual values and behavior with known fixture facts.

The 12-case evaluation is a narrow, single-run benchmark on fictional data; trace and regex checks alone do not establish factual correctness. The manual answer review strengthens the evidence but does not replace larger datasets, multiple runs, independent evaluation, adversarial testing or UI smoke testing. External network failure can still exhaust retries. The tests do not establish production security or accessibility certification.
