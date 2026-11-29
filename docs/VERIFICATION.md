# Verification evidence

## Skill review and flaw corrections

The canonical skill is `Agent_Workspace/.agents/skills/research-gap-to-software`; `.claude/skills/research-gap-to-software` is a junction to that same folder. Its metadata passes the bundled skill-creator validator; all four linked local references resolve. Eight helper tests pass. An independent read-only evaluator exercised authorized-build, inaccessible-source/data and summarize-only scenarios. The helper is a structural gate, not a guarantee of research truth or complete feature coverage. Fresh-session picker discovery and other-host execution are untested.

The skill explicitly corrects inaccessible-source fabrication, duplicated corroboration, market-wide novelty overclaims, scores hiding fatal feasibility problems, unsupported trained-model claims, original-source bias, historic approval confusion, parallel writers, missing persistence, stale test evidence and software-test/field-effectiveness conflation. Real application review added restorable-export budgets, stale write generation invalidation, atomic snapshot/token binding, dependent form validation reset and visible confirmed-write/failed-refresh handling. See the skill's `references/failure-fixes.md`.

## Feature verification — before the dry run

Fresh command: `python -m unittest discover -s code/tests -v`: **20/20 PASS**, exit 0; raw output in [feature-tests.txt](../artifacts/feature-tests.txt). `node --check code/static/app.js`: PASS. Python compilation/import and real HTTP launch were exercised. Tests use temporary databases and real loopback HTTP servers. All nine declared features were checked through their appropriate public boundary; UI workflows were additionally operated through OpenCode Browser Plugin 2.0.4.

| Feature | Observed evidence | Result |
|---|---|---|
| F1 | Browser added 1000 g rice and edited its name; unit/category/date validation and version conflicts tested | PASS |
| F2 | Browser used 300 g and discarded 200 g, displayed 500 g; exact decimals, overdraw and concurrent writers tested | PASS |
| F3 | Search and storage/finished filters tested; use-by/best-before date boundaries tested; past-use-by alert rendered | PASS |
| F4 | Insights displayed 40% discard share; g/mL/item separated and undefined denominator handled | PASS |
| F5 | Browser added a shopping entry, checked/unchecked bought, then removed it; HTTP persistence tested | PASS |
| F6 | Browser reached ledger with reasons and CSV export control; HTTP verified CSV response/body and formula escaping | PASS |
| F7 | Browser rejected invalid file, previewed valid 7-lot fixture, restored it, then confirmed 500 g balance; malformed/oversized-state rollback and stale-token cases tested | PASS |
| F8 | Separate demo persisted through actual server restarts; tests reopened saved SQLite files; empty-start/default paths and --demo isolation checked | PASS |
| F9 | All six navigation views and forms reached; desktop and 390×844 viewport inspected; measured mobile scrollWidth=390 for innerWidth=390; visible focus, native Escape dismissal and Enter activation checked with trusted CDP key events; wrong Host/Origin/token, invalid JSON, fixed asset routes and size boundary tested | PASS |

Browser fault injection: one successful 1 g movement was followed by a simulated failed state refresh. The visible toast stated the save succeeded and warned against repeating it; dialog closed and manual refresh displayed 499 g. This intentional extra event is confined to the synthetic demo. The independent dry run uses fresh data and the original 500 g oracle. Injected fetch behavior was removed afterward.

No application console errors/warnings were observed in the final ordinary run. Unrelated Chrome-extension log messages were excluded. There was no framework overlay or blank page. [Browser QA evidence](../artifacts/browser-qa.json) records action groups and provenance; [mobile screenshot](../artifacts/mobile.jpg) shows the narrow layout. Full screen-reader testing, complete WCAG conformance and other browsers remain untested.

The browser plugin initially required explicit approvals and Chrome file-URL permission; the user granted the approvals and enabled the permission. A brief extension reconnect interrupted one upload; the same session recovered and the file-picker/restore flow then passed. The separate shell doctor could not access the browser-host pipe inside its sandbox; successful MCP page operations established the live connection used for verification. No alternative harness bypassed that boundary. During final cleanup the plugin retained a nonexistent preload-script ID and could not reset the fault-injection tab. That synthetic test tab was closed after opening/releasing a clean working-system review tab; finalization then returned `partial:false`. No injected scripts remain in the clean review tab.

## Dry run and original-problem validation

The single fresh-process scenario ran **after** the feature checkpoint (12:08:57 UTC), completed at **2026-11-23 20:09:08 Asia/Manila** (12:09:08 UTC), and passed, exit 0. Command: `python code/dry_run.py`. It launched an empty database from an unrelated working directory, created/edited stock, recorded partial use/discard, rejected overdraw, persisted shopping state, exported CSV/JSON, terminated/restarted the actual server process, rejected a malformed backup, restored a valid one and rejected stale-tab writes. It cleaned up its own temporary process/database and left the separate demonstration pantry available.

The independently specified oracle and observed result both equal **300 g used, 200 g discarded, 500 g remaining, 40% discard share**. Allocation error was 0 g. A defined three-state all-or-nothing accounting baseline has minimum L1 allocation error 1000 g for this same oracle; this is an explicit simplified baseline, not an execution or performance claim about FoodSaveShare/Grocy. The program addresses P1 by representing the missing partial-quantity state and conserving it through restart and recovery.

One hundred local state reads measured median **8.574 ms**, 95th percentile **27.506 ms**, max **34.167 ms**, on this environment and small synthetic fixture. These are observed API timings, not a pre-registered performance experiment or scalability result. [Raw scenario, timing and source hashes](../artifacts/dry-run.json), [backup](../artifacts/dry-run-backup.json), [CSV](../artifacts/dry-run-ledger.csv).

The evidence establishes software correctness for this bounded workflow. Household behavior change, waste reduction, commercial demand, user satisfaction and superiority to mature products remain unmeasured. No field effectiveness or competitor runtime result is asserted. Synthetic fixtures do not become empirical human-subject data.

## Skills and decision assistance

Used relevant guidance from skill-creator, skill-engineering (both local directories inspected), code-work, frontend-testing-debugging, opencode-browser-plugin, better-accessibility and detailed-reporter. `.claude/skills/detailed-reporter` points to the shared reporter; the new skill is shared by junction too. Additional installed skills were selected by task fit rather than invoked indiscriminately. Jev was not used: remaining checks were exact source, schema, runtime and browser assertions; open-ended research/implementation and independent review stayed with the main/review agents.
