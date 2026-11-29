# PantryPath

![PantryPath food inventory illustration](Assets/PantryPath.png)

Know what remains. Make every ingredient count.

PantryPath is a local food inventory and quantity ledger built with Python, SQLite, and vanilla HTML, CSS, and JavaScript. It lets users record food lots, track partial consumption and discards, monitor remaining quantities and date labels, manage shopping entries, and export or restore records. The project responds to a specific limitation documented by Mastorakis et al. (2024): their system did not represent a product that was partly consumed and partly wasted. This is a limitation of that study’s system, not a claim that food-inventory apps generally lack quantity tracking; existing alternatives include Grocy and NoWaste.

PantryPath also keeps a traceable activity history, separates grams, millilitres, and item counts in its summaries, and distinguishes use-by safety dates from best-before quality dates. It runs locally without requiring an account. Each browser tab gets a separate temporary pantry; closing the tab clears that session, and a new visit starts empty. Download a backup before closing if you want to keep records.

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
- https://www.mdpi.com/2071-1050/16/7/2800

## Contents

- `code/`: Python server, inventory service, browser interface, and tests.
- `Documentations/`: user and developer documentation.
- `docs/`: original research, design, standards, and verification records.
- `Assets/`: repository artwork.
- `artifacts/`: historical verification outputs and synthetic fixtures.
- `data/`: reserved for local development artifacts; the running app creates temporary session databases outside the repository and removes them when a session closes.

The app binds to loopback and is intended for one computer. Dates are recorded labels, not food-safety predictions. Functional verification does not establish measured household waste reduction. The artwork illustrates the project's purpose rather than reproducing the exact interface.
