# Relevant guidance and environment registry

Access/review date 2026-11-23. These are selected applicable references, not a formal compliance certification. Recheck only entries implicated by the next task.

| Reference / owner | Version/status | Application | Verification |
|---|---|---|---|
| [SQLite transactions](https://www.sqlite.org/lang_transaction.html), SQLite | Current official reference, accessed 2026-11-23 | Serialized stock writes, atomic restore, foreign-key relations | Concurrent overdraw, failed restore, restart tests |
| [Python sqlite3](https://docs.python.org/3.11/library/sqlite3.html), Python | Runtime Python 3.11.5 / SQLite 3.42.0; stdlib | Parameterized SQL, connection lifecycle | Integration tests; Windows connection cleanup |
| [OWASP CSRF guidance](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html) | Living guidance | Custom random token, Origin/Host allowlist, JSON-only mutations | Wrong/missing token, foreign Origin/Host tests |
| [OWASP CSV injection](https://owasp.org/www-community/attacks/CSV_Injection) | Living guidance | Prefix dangerous spreadsheet cells in exported CSV | Formula-name export regression |
| [WCAG 2.2](https://www.w3.org/TR/WCAG22/), W3C Recommendation | 2.2 | Visible labels, semantic buttons, focus, reflow and status feedback | Sample keyboard/responsive browser checks; full conformance untested |
| [FSA student food-safety guide](https://www.gov.uk/government/publications/student-guide-to-food-safety-and-hygiene/student-guide-to-food-safety-and-hygiene), section Understanding use-by and best before dates; [Food Standards Scotland](https://www.foodstandards.gov.scot/consumer-advice/food-labels/use-by-and-best-before-dates) | FSA updated 8 July 2026; current Scottish owner guidance | Separate safety/quality labels; exclude past use-by from use-next | Date-boundary integration test |

Runtime Python 3.11.5 and Node 24.18.1 were observed; Node is used only for JavaScript syntax checking. The application has zero third-party runtime dependencies. The historical linked FSA HTML route redirected, the PDF route returned 404 on a fresh root-agent fetch, and an older GOV.UK best-before route was inaccessible; both currently accessible owner sources above were read as fallbacks. Domain guidance is implemented conservatively and is not a substitute for package instructions or household storage practice. Python's connection context manager commits/rolls back but does not close the connection; initialization explicitly uses contextlib.closing, verified by Windows cleanup/restart tests.
