# Architecture and maintenance

The browser interface in `code/static/` calls a JSON API served by `code/server.py`. `code/inventory.py` validates operations and stores lots, quantity movements, and shopping entries in temporary per-tab SQLite databases. `code/run.py` supplies command-line launch and optional browser opening.

Python 3.11+ standard-library modules provide HTTP, SQLite, JSON, CSV, and command-line support. There are no third-party runtime dependencies. The server listens on IPv4 loopback, with Host/Origin checks and a per-session write token. Each browser tab gets an independent session database; a tab-close request removes its database, and server shutdown removes remaining session files. This is a local application, not an authenticated multi-user network service.

Quantity conservation requires starting quantity = remaining + consumed + discarded. SQLite transactions protect balance updates. Backup import validates structure and relationships before replacing records. See [design](../docs/DESIGN.md) for the API and acceptance requirements.

From the repository root, application tests can be run with:

```sh
python -m unittest discover -s code/tests -v
```

`python code/dry_run.py` runs the isolated recorded scenario and writes artifacts. Read its code and the [verification record](../docs/VERIFICATION.md) before regenerating evidence. Runtime databases and Python caches are excluded from Git.

A future hosted deployment needs a persistent database strategy and a supported Python service environment; uploading the static interface alone does not provide the API or persistence.
