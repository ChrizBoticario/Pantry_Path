# User guide

## Storage by edition

The Vercel edition keeps records in session storage for the current browser tab. Reloading that tab retains its pantry; closing it clears the pantry. Other tabs and devices have separate empty pantries. The local Python edition uses a temporary SQLite database for each browser-tab session. In either edition, export a JSON backup before closing if you need to keep a copy.

Run `python code/run.py --open` from the repository root with Python 3.11+. To explore sample records, use `--demo --open`; demo mode seeds a separate temporary browser session. Add `--port 8766` if the default port is occupied.

1. Add a food lot with its starting quantity, unit, category, storage location, and optional date label.
2. Record amounts consumed or discarded. The ledger preserves each event and updates the remaining balance.
3. Review dated stock and insights. Quantities remain separate by unit; grams, millilitres, and items are never combined.
4. Use the shopping checklist to track purchases. Marking an entry bought does not automatically add stock.
5. Export CSV for analysis or JSON for backup. Export a current backup before restoring another one; restoring replaces the current records.

Restoring a backup replaces records in the current tab's session only.

Finished lots remain for audit. Quantity history is append-only; recover a mistaken movement by restoring an earlier valid backup. Best-before dates describe quality, and use-by labels are treated separately. The app does not infer shelf life or guarantee food safety.

If local launch fails, check Python's version and select an unused port. Keep the terminal open while using the app. Stop it with Ctrl+C.
