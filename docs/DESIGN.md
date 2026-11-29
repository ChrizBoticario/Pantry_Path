# System specification

PantryPath is a single-computer food inventory and partial-quantity ledger. Python 3.11+ serves a responsive HTML/CSS/JavaScript client and JSON API on IPv4 loopback. SQLite persists lots, movements and shopping entries. No external runtime packages, internet services, account or model are required. Code belongs in `code/`, Markdown in `docs/`, runtime state in `data/`, verification evidence in `artifacts/`.

## Traceability and acceptance baseline

| Feature | Problem/source | User path and independently expected result |
|---|---|---|
| F1 Lot management | P1/S1, P2/S2 | Add a named lot with quantity, g/mL/item unit, category, storage and optional explicitly typed date. Edit metadata with version checking; initial quantity/unit stay fixed for audit. Reject malformed/unknown/overlong fields. |
| F2 Partial accounting | P1/S1 | Add 1000 g; use 300 g; discard 200 g; exactly 500 g remains. Event records preserve amounts and reasons. Reject zero, negative, NaN, fractions of items and overdraw. Concurrent operations never create negative balance. |
| F3 Date visibility | P2/S2–S3 | Dashboard prioritizes dated stock; past use-by stock is flagged and excluded from use-next suggestions. Best-before is identified as quality; no date is guessed. Search/filter includes stocked and finished lots. |
| F4 Insights | P1/S1, P2/S3–S4 | Derive consumed/discarded/remaining totals separately per unit. Discard share = discarded / (consumed + discarded); undefined denominator displays no data. No mass/volume/item mixing or invented savings. |
| F5 Shopping | P2/S2/S4 | Add an entry, mark bought/unbought, remove it; saved state survives reload. Buying a checklist entry does not silently create stock. |
| F6 Ledger and CSV | P1/S1 | Show chronological quantity events and reasons. Download CSV; escape cells beginning spreadsheet formula operators. |
| F7 Backup/recovery | Reliability | Download versioned JSON; preview file counts; explicitly restore valid data atomically. Validate relationships, schema, amounts, IDs and quantity conservation. Malformed backups leave current data intact. |
| F8 Persistence/launch/demo | Reliability | Clean standard-library launch from any working directory; restart with same database preserves state. Demo uses a separate database and only seeds an empty one. No user-data reset endpoint. |
| F9 Usable local UI/security | Necessary engineering | Every F1–F7 action reachable from UI. Keyboard labels/focus, empty/error/success states, narrow layout; no required external assets. Host/Origin checks, random write token, bounded JSON, parameterized SQL, fixed asset map and CSP. |

## Architecture

```mermaid
flowchart LR
  UI[Browser UI] -->|same-origin JSON + write token| API[Loopback Python HTTP server]
  API --> V[Validation and inventory service]
  V -->|explicit write transactions| DB[(SQLite)]
  DB --> B[Validated JSON backup / CSV export]
```

State API: `GET /api/state`, `GET /api/backup`, `GET /api/export.csv`; writes: `POST /api/lots`, `PATCH /api/lots/{id}`, `POST /api/lots/{id}/movements`, `POST /api/shopping`, `PATCH/DELETE /api/shopping/{id}`, `POST /api/restore`. Browser obtains a random per-process write token from state; mutations require it and JSON content type. No cross-origin CORS permission. Same-machine access is trusted; this is not a network/multi-user authenticated service.

Quantities use integer thousandths of their selected unit. Decimal input is strictly parsed; `item` is whole counts. Initial lot amount equals remaining + all consumed + all discarded at all times. Movement writes use `BEGIN IMMEDIATE` and current balance checks. Metadata edits use optimistic version checks to avoid silent overwrite. Negative history and mixed unit conversion are disallowed. Finished lots remain available for audit.

Date types: `use_by`, `best_before`, `none`. A date requires a type and vice versa. Date-only values use the server's local civil date; show that date in the UI. Server defaults to operating-system local timezone; configure the operating system for the household. No guessed shelf life, recipe advice or food-safety prediction. Existing past events may be recorded even after a use-by date; that historical record is never a recommendation. Reminder badges work while the app is open; there are no background notifications.

Recovery accepts an application JSON schema, not SQL or arbitrary files. It validates the entire backup before a transaction replaces rows. A download before restoration is recommended in the UI. SQLite runtime must not be copied while a process is writing; use the JSON export. Demo and tests operate on separate paths.

Operating limits: one trusted computer, no authentication/network sharing, no automatic barcode/retailer feeds, no validated effectiveness claim. Proposed load check is 100 stock reads; record actual timings rather than assuming performance. Backup max 2 MiB and at most 5000 lots/20000 movements/5000 shopping rows. Every write checks both row counts and the actual encoded snapshot budget in the same transaction; changes exceeding either roll back, keeping exported backups restorable. JSON text escaping can make the byte limit bind before row limits. Start a new database with --db for a separate study. Successful restore rotates the write token under a serialized request lock so stale tabs cannot apply actions to reused lot IDs. CSV uses quoted fields and text prefixes for dangerous formula starts; re-saving in third-party spreadsheet tools may alter that protection.
