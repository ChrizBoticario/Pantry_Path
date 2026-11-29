# PantryPath

![PantryPath food inventory illustration](Assets/PantryPath.png)

Know what remains. Make every ingredient count.

PantryPath is a local food inventory and quantity ledger built with Python, SQLite, and vanilla HTML/CSS/JavaScript. Record partial consumption and discards, view remaining stock and date labels, manage shopping entries, and export or restore your records. Each browser tab gets a separate temporary pantry. Closing the tab clears that session; a new visit starts with empty data. Download a backup before closing if you need to keep records.

## Start locally

Requires Python 3.11+ and a modern browser. No package installation, API keys, or external services are required.

```sh
python code/run.py --open
```

For synthetic sample stock in a separate browser session:

```sh
python code/run.py --demo --open
```

The default address is `http://127.0.0.1:8765`. If occupied, add `--port 8766`. Stop with Ctrl+C. On Windows you can also double-click `code/Start-PantryPath.cmd`.

## Documentation

- [User guide](Documentations/USER_GUIDE.md)
- [Architecture and maintenance](Documentations/ARCHITECTURE.md)
- [Research, design, and verification index](Documentations/README.md)

## Contents

- `code/`: Python server, inventory service, browser interface, and tests.
- `Documentations/`: user and developer documentation.
- `docs/`: original research, design, standards, and verification records.
- `Assets/`: repository artwork.
- `artifacts/`: historical verification outputs and synthetic fixtures.
- `data/`: reserved for local development artifacts; the running app creates temporary session databases outside the repository and removes them when a session closes.

The app binds to loopback and is intended for one computer. Dates are recorded labels, not food-safety predictions. Functional verification does not establish measured household waste reduction. The artwork illustrates the project's purpose rather than reproducing the exact interface.
