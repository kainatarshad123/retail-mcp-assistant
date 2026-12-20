# Security and reliability boundaries

RetailMCP is a local, read-only prototype using fictional data. It is not intended to be deployed publicly without additional controls.

| Risk | Implemented mitigation | Boundary |
|---|---|---|
| SQL injection / arbitrary queries | Parameterized SQL, literal search handling, predefined MCP tools | No generalized security audit |
| Unauthorized writes | Read-only business connections and six read-only tools | Offline seed script intentionally writes fixtures |
| Malformed tool parameters | Pydantic validation and typed arguments | Rejects tested invalid quantities, dates and search cases |
| Fabricated values | Tool-first instructions, actual structured results and bounded approved tool execution | Model may still misunderstand results |
| Unsupported requests | Clear absence-of-data and read-only responses | No promise of universal prompt-injection resistance |
| External connection errors | Up to three attempts for designated connection errors/timeouts; 2s/4s backoff | Retry can exhaust; no indefinite calls, no TLS bypass |
| Local browser requests | Loopback launch, trusted hosts, same-origin JSON posts, request bounds, timeouts and concurrency limit | Not identity authentication; do not expose across a network |
| Credential exposure | Private .env and server-side API calls; placeholder .env.example | Verify Git tracking and reports before publication |
| Context/data exposure | Recent bounded dialogue in memory, no persistent transcript database | Gemini receives relevant queries, history and tool results |
| Export formulas | Browser CSV escaping for formula-like text | Review exports before opening with spreadsheet software |

## Pre-publication checklist

- Ensure .env, .venv, generated SQLite database, caches and secret-bearing files are ignored and not already tracked.
- Keep only placeholder keys in .env.example.
- Inspect benchmark JSON/Markdown and demo recording for credentials and sensitive data. The supplied fixtures are fictional.
- Keep web_server bound to 127.0.0.1. Do not use 0.0.0.0 as a substitute for resolving a port conflict.
- Remove obsolete Streamlit UI files only after checking dependency references; retain the shared runtime.
- The external model can receive business information. Use only approved data; no claims of complete offline privacy when Gemini is enabled.
