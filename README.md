# PantryPath

![PantryPath food inventory illustration](Assets/PantryPath.png)

Know what remains. Make every ingredient count.

PantryPath is a food inventory and quantity ledger with a Python and SQLite local edition and a static web edition built with vanilla HTML, CSS, and JavaScript. Both editions let users record food lots, track partial consumption and discards, monitor remaining quantities and date labels, manage shopping entries, and export or restore records. The project responds to a specific limitation documented by Mastorakis et al. (2024): their system did not represent a product that was partly consumed and partly wasted. This is a limitation of that study’s system, not a claim that food-inventory apps generally lack quantity tracking; existing alternatives include Grocy and NoWaste.

PantryPath also keeps a traceable activity history, separates grams, millilitres, and item counts in its summaries, and distinguishes use-by safety dates from best-before quality dates. No account is required. The hosted Vercel edition keeps each tab's pantry in session storage, isolated from other tabs and cleared when that tab is closed. The local Python edition uses a separate temporary SQLite database per tab session. Download a backup before closing if you want to keep records.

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

## Deploy to Vercel

The repository includes a static build configured by `vercel.json`. Import this repository as a **new Pantry_Path Vercel project** with the repository root as its project root; the build script and output directory are already configured. No environment variables or database service are required. The hosted app stores records in the current browser tab and clears them when the tab closes. This project is separate from Web_Portfolio.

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

The local Python server binds to loopback and is intended for one computer. The hosted edition is static and keeps data in the current browser tab; it does not synchronize between devices. Dates are recorded labels, not food-safety predictions. Functional verification does not establish measured household waste reduction. The artwork illustrates the project's purpose rather than reproducing the exact interface.
