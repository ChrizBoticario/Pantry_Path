# PantryPath

A local inventory and quantity ledger built from the documented partial-use/partial-waste limitation in FoodSaveShare. Modification owner: root agent for this build; reviewers were read-only. Current phase: completed and verified on 2026-11-23; 20 application tests, 8 skill-helper tests and the single fresh-process dry run passed. See [RESEARCH.md](RESEARCH.md), [DESIGN.md](DESIGN.md), [STANDARDS.md](STANDARDS.md) and [VERIFICATION.md](VERIFICATION.md).

## Run

Requires Python 3.11+ and a modern browser. No pip/npm install, service key, account or internet connection is needed.

From any terminal:

```powershell
python "C:\Users\CHRIZ BOTICARIO\Agent_Workspace\Projects\PantryPath\code\run.py" --open
```

Or double-click `code/Start-PantryPath.cmd`. This launches the empty personal database at `data/pantry.sqlite3`. For synthetic sample stock use `python code/run.py --demo --open`; that uses `data/demo.sqlite3`. Stop with Ctrl+C in the terminal. Custom `--port` and `--db` are supported. Database paths are resolved explicitly; default paths do not depend on the current working directory. Browser: `http://127.0.0.1:8765` by default.

The demo seeds only an empty database. It does not reset existing records. To preserve history, lots finish at zero instead of being deleted. Incorrect metadata can be edited. Quantity history is append-only; restore an earlier valid backup to recover a mistaken event. Export a current backup before restoring another one.

## Verify and resume

```powershell
python -m unittest discover -s "C:\Users\CHRIZ BOTICARIO\Agent_Workspace\Projects\PantryPath\code\tests" -v
```

Tests use isolated temporary databases. Read the four linked documents and acceptance/evidence before edits. Maintain one modifying agent. After changes rerun affected checks and refresh source hashes. Full academic documents/slides remain optional user-requested work.

For the reproducible isolated scenario after feature checks: `python code/dry_run.py`. It writes results to `artifacts/`, starts/terminates only its own local server processes and does not touch the personal/demo databases. See `docs/acceptance.json` for feature-verification time and exact tested source hashes. No required feature remains blocked. Fresh host skill discovery, other browsers and real household impact remain outside the demonstrated envelope.
