"""Quantity-conserving local inventory. Python standard library only."""
import csv
import io
import json
import sqlite3
from contextlib import closing, contextmanager
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path


CATEGORIES = ("Produce", "Dairy", "Meat & fish", "Grains", "Prepared", "Other")
LOCATIONS = ("Fridge", "Freezer", "Pantry")
UNITS = ("g", "ml", "item")
DATE_TYPES = ("none", "use_by", "best_before")
LOT_KEYS = ("id", "name", "unit", "category", "location", "initial", "remaining", "date_type", "date_value", "notes", "version", "created_at")
MOVE_KEYS = ("id", "lot_id", "kind", "amount", "reason", "created_at")
SHOP_KEYS = ("id", "name", "note", "done")
MAX_BACKUP_BYTES = 2 * 1024 * 1024
MAX_COUNTS = {"lots": 5000, "movements": 20000, "shopping": 5000}


class Invalid(ValueError):
    pass


class Conflict(Invalid):
    pass


class Missing(Invalid):
    pass


def now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def text(value, name, limit, required=True):
    if not isinstance(value, str) or any(ord(c) < 32 and c not in "\n\t" for c in value):
        raise Invalid(f"{name} must be text without control characters")
    value = value.strip()
    if len(value) > limit or (required and not value):
        raise Invalid(f"{name} must contain {'1' if required else '0'}–{limit} characters")
    return value


def integer(value, name, low=1, high=2**53 - 1):
    if type(value) is not int or not low <= value <= high:
        raise Invalid(f"Invalid {name}")
    return value


def fields(data, allowed, required=()):
    if not isinstance(data, dict) or set(data) - set(allowed) or set(required) - set(data):
        raise Invalid("Missing or unknown fields")


def quantity(value, unit):
    if unit not in UNITS or isinstance(value, bool) or not isinstance(value, (str, int, float)):
        raise Invalid("Choose g, mL or whole items and enter a valid quantity")
    raw = str(value)
    # Decimal exponents are bounded before arithmetic to avoid giant allocations.
    if len(raw) > 32:
        raise Invalid("Quantity is too long")
    try:
        amount = Decimal(raw)
        if not amount.is_finite() or amount <= 0 or amount > 1000000 or amount.as_tuple().exponent < -3:
            raise Invalid("Quantity must be positive, at most 1,000,000, with up to 3 decimal places")
        scaled = amount * 1000
        if scaled != scaled.to_integral_value() or (unit == "item" and amount != amount.to_integral_value()):
            raise Invalid("Items require whole counts; g/mL support 3 decimal places")
        return int(scaled)
    except (InvalidOperation, OverflowError):
        raise Invalid("Invalid quantity") from None


def display(amount):
    return format(Decimal(amount) / 1000, "f").rstrip("0").rstrip(".") if amount % 1000 else str(amount // 1000)


def metadata(data):
    name = text(data.get("name"), "Name", 80)
    notes = text(data.get("notes", ""), "Notes", 500, False)
    category, location = data.get("category"), data.get("location")
    kind, value = data.get("date_type", "none"), data.get("date_value", "")
    if category not in CATEGORIES or location not in LOCATIONS or kind not in DATE_TYPES:
        raise Invalid("Invalid category, storage or date type")
    if not isinstance(value, str) or (kind == "none" and value) or (kind != "none" and not value):
        raise Invalid("A date and its label type must be entered together")
    if value:
        try:
            if date.fromisoformat(value).isoformat() != value:
                raise ValueError()
        except ValueError:
            raise Invalid("Date must be a valid YYYY-MM-DD value") from None
    return dict(name=name, category=category, location=location, date_type=kind, date_value=value, notes=notes)


def timestamp(value):
    try:
        if not isinstance(value, str) or len(value) > 40 or datetime.fromisoformat(value).tzinfo is None:
            raise ValueError()
    except ValueError:
        raise Invalid("Invalid timestamp in backup") from None


class Inventory:
    def __init__(self, path):
        self.path = Path(path).resolve()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.path)) as db:
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version not in (0, 1):
                raise Invalid("Unsupported database version; use a compatible application")
            db.execute("PRAGMA journal_mode=WAL")
            db.executescript("""
                CREATE TABLE IF NOT EXISTS lots(
                    id INTEGER PRIMARY KEY, name TEXT NOT NULL, unit TEXT NOT NULL,
                    category TEXT NOT NULL, location TEXT NOT NULL,
                    initial INTEGER NOT NULL CHECK(initial>0),
                    remaining INTEGER NOT NULL CHECK(remaining>=0 AND remaining<=initial),
                    date_type TEXT NOT NULL, date_value TEXT NOT NULL, notes TEXT NOT NULL,
                    version INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS movements(
                    id INTEGER PRIMARY KEY, lot_id INTEGER NOT NULL REFERENCES lots(id),
                    kind TEXT NOT NULL CHECK(kind IN ('consumed','discarded')),
                    amount INTEGER NOT NULL CHECK(amount>0), reason TEXT NOT NULL, created_at TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS shopping(
                    id INTEGER PRIMARY KEY, name TEXT NOT NULL, note TEXT NOT NULL,
                    done INTEGER NOT NULL DEFAULT 0 CHECK(done IN (0,1)));
                PRAGMA user_version=1;
            """)

    @contextmanager
    def db(self, write=False):
        db = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        try:
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield db
            if write:
                self.check_capacity(db)
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    @staticmethod
    def row(db, table, row_id):
        integer(row_id, "record ID")
        # table is selected only by internal callers, never by API data.
        result = db.execute(f"SELECT * FROM {table} WHERE id=?", (row_id,)).fetchone()
        if result is None:
            raise Missing("Record was not found; reload to refresh")
        return dict(result)

    def add_lot(self, data):
        fields(data, ("name", "quantity", "unit", "category", "location", "date_type", "date_value", "notes"), ("name", "quantity", "unit", "category", "location"))
        meta = metadata(data)
        amount = quantity(data["quantity"], data["unit"])
        with self.db(True) as db:
            cur = db.execute("INSERT INTO lots(name,unit,category,location,initial,remaining,date_type,date_value,notes,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
                             (meta["name"], data["unit"], meta["category"], meta["location"], amount, amount, meta["date_type"], meta["date_value"], meta["notes"], now()))
            return self.row(db, "lots", cur.lastrowid)

    def edit_lot(self, row_id, data):
        fields(data, ("version", "name", "category", "location", "date_type", "date_value", "notes"), ("version",))
        version = integer(data["version"], "version")
        with self.db(True) as db:
            old = self.row(db, "lots", row_id)
            if old["version"] != version:
                raise Conflict("This lot changed in another view. Reload and try again")
            meta = metadata({**old, **data})
            db.execute("UPDATE lots SET name=?,category=?,location=?,date_type=?,date_value=?,notes=?,version=version+1 WHERE id=?",
                       (meta["name"], meta["category"], meta["location"], meta["date_type"], meta["date_value"], meta["notes"], row_id))
            return self.row(db, "lots", row_id)

    def move(self, row_id, data):
        fields(data, ("kind", "quantity", "reason"), ("kind", "quantity", "reason"))
        if data["kind"] not in ("consumed", "discarded"):
            raise Invalid("Choose consumed or discarded")
        reason = text(data["reason"], "Reason", 100)
        with self.db(True) as db:
            lot = self.row(db, "lots", row_id)
            amount = quantity(data["quantity"], lot["unit"])
            if amount > lot["remaining"]:
                raise Conflict("Quantity exceeds the remaining stock. Reload if another view changed it")
            db.execute("UPDATE lots SET remaining=remaining-?,version=version+1 WHERE id=?", (amount, row_id))
            db.execute("INSERT INTO movements(lot_id,kind,amount,reason,created_at) VALUES(?,?,?,?,?)", (row_id, data["kind"], amount, reason, now()))
            return self.row(db, "lots", row_id)

    def add_shopping(self, data):
        fields(data, ("name", "note"), ("name",))
        name = text(data["name"], "Name", 80)
        note = text(data.get("note", ""), "Note", 150, False)
        with self.db(True) as db:
            cur = db.execute("INSERT INTO shopping(name,note) VALUES(?,?)", (name, note))
            return self.row(db, "shopping", cur.lastrowid)

    def edit_shopping(self, row_id, data):
        fields(data, ("done",), ("done",))
        if type(data["done"]) is not bool:
            raise Invalid("Bought state must be true or false")
        with self.db(True) as db:
            self.row(db, "shopping", row_id)
            db.execute("UPDATE shopping SET done=? WHERE id=?", (int(data["done"]), row_id))

    def delete_shopping(self, row_id):
        with self.db(True) as db:
            self.row(db, "shopping", row_id)
            db.execute("DELETE FROM shopping WHERE id=?", (row_id,))

    @staticmethod
    def snapshot(db):
        return dict(schema_version=1, exported_at=now(), **{
            table: [dict(row) for row in db.execute(f"SELECT * FROM {table} ORDER BY id")]
            for table in ("lots", "movements", "shopping")})

    def check_capacity(self, db):
        snapshot = self.snapshot(db)
        if any(len(snapshot[table]) > maximum for table, maximum in MAX_COUNTS.items()) or len(json.dumps(snapshot, allow_nan=False).encode("utf-8")) > MAX_BACKUP_BYTES:
            raise Invalid("Pantry storage limit reached. This change was rolled back to keep backups restorable. Export a backup and start a separate pantry with --db")

    def backup(self):
        with self.db() as db:
            return self.snapshot(db)

    def restore(self, data):
        fields(data, ("schema_version", "exported_at", "lots", "movements", "shopping"), ("schema_version", "lots", "movements", "shopping"))
        if type(data["schema_version"]) is not int or data["schema_version"] != 1:
            raise Invalid("Unsupported backup version")
        for table, maximum in (("lots", 5000), ("movements", 20000), ("shopping", 5000)):
            if not isinstance(data[table], list) or len(data[table]) > maximum:
                raise Invalid("Backup collection is invalid or too large")
        lots, ids, totals = {}, set(), {}
        for row in data["lots"]:
            fields(row, LOT_KEYS, LOT_KEYS)
            row_id = integer(row["id"], "lot ID")
            if row_id in lots:
                raise Invalid("Duplicate lot ID")
            metadata(row)
            if row["unit"] not in UNITS:
                raise Invalid("Invalid backup unit")
            integer(row["initial"], "initial amount", 1, 1000000000)
            integer(row["remaining"], "remaining amount", 0, row["initial"])
            if row["unit"] == "item" and (row["initial"] % 1000 or row["remaining"] % 1000):
                raise Invalid("Items must have whole quantities")
            integer(row["version"], "version")
            timestamp(row["created_at"])
            lots[row_id], totals[row_id] = row, 0
        for row in data["movements"]:
            fields(row, MOVE_KEYS, MOVE_KEYS)
            row_id = integer(row["id"], "movement ID")
            lot_id = integer(row["lot_id"], "movement lot ID")
            if row_id in ids or lot_id not in lots or row["kind"] not in ("consumed", "discarded"):
                raise Invalid("Invalid movement relationship or duplicate ID")
            ids.add(row_id)
            integer(row["amount"], "movement amount", 1, 1000000000)
            if lots[lot_id]["unit"] == "item" and row["amount"] % 1000:
                raise Invalid("Item movements must be whole quantities")
            text(row["reason"], "Reason", 100)
            timestamp(row["created_at"])
            totals[lot_id] += row["amount"]
        for row_id, row in lots.items():
            if row["initial"] != row["remaining"] + totals[row_id]:
                raise Invalid("Backup violates quantity conservation")
        ids = set()
        for row in data["shopping"]:
            fields(row, SHOP_KEYS, SHOP_KEYS)
            row_id = integer(row["id"], "shopping ID")
            if row_id in ids:
                raise Invalid("Duplicate shopping ID")
            ids.add(row_id)
            text(row["name"], "Name", 80)
            text(row["note"], "Note", 150, False)
            integer(row["done"], "bought state", 0, 1)
        with self.db(True) as db:
            for table in ("movements", "lots", "shopping"):
                db.execute(f"DELETE FROM {table}")
            for table, keys in (("lots", LOT_KEYS), ("movements", MOVE_KEYS), ("shopping", SHOP_KEYS)):
                marks = ",".join("?" for _ in keys)
                db.executemany(f"INSERT INTO {table} ({','.join(keys)}) VALUES ({marks})", ([row[k] for k in keys] for row in data[table]))

    def state(self):
        backup = self.backup()
        lots, moves, shopping = backup["lots"], backup["movements"], backup["shopping"]
        today = date.today().isoformat()
        stats = {unit: dict(consumed=0, discarded=0, remaining=0) for unit in UNITS}
        lotmap = {lot["id"]: lot for lot in lots}
        for lot in lots:
            stats[lot["unit"]]["remaining"] += lot["remaining"]
        for move in moves:
            lot = lotmap[move["lot_id"]]
            stats[lot["unit"]][move["kind"]] += move["amount"]
            move.update(name=lot["name"], unit=lot["unit"], quantity=display(move.pop("amount")))
        for values in stats.values():
            disposed = values["consumed"] + values["discarded"]
            values["discard_share"] = round(values["discarded"] / disposed * 100, 2) if disposed else None
            for key in ("consumed", "discarded", "remaining"):
                values[key] = display(values[key])
        stocked = [lot for lot in lots if lot["remaining"] > 0]
        unsafe = [lot["id"] for lot in stocked if lot["date_type"] == "use_by" and lot["date_value"] < today]
        soon = sorted([lot for lot in stocked if lot["date_value"] and lot["id"] not in unsafe], key=lambda lot: (lot["date_value"], lot["id"]))
        for lot in lots:
            lot["initial"], lot["remaining"] = display(lot["initial"]), display(lot["remaining"])
        for row in shopping:
            row["done"] = bool(row["done"])
        return dict(lots=lots, movements=list(reversed(moves)), shopping=shopping,
                    stats=stats, today=today, use_next_ids=[lot["id"] for lot in soon], past_use_by_ids=unsafe)

    def csv(self):
        stream = io.StringIO(newline="")
        writer = csv.writer(stream, quoting=csv.QUOTE_ALL)
        writer.writerow(("time_utc", "lot_id", "name", "action", "quantity", "unit", "reason"))
        for move in reversed(self.state()["movements"]):
            row = [move[k] for k in ("created_at", "lot_id", "name", "kind", "quantity", "unit", "reason")]
            writer.writerow(["'" + value if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@", "＝", "＋", "－", "＠")) else value for value in row])
        return stream.getvalue()

    def seed_demo(self):
        # Serial startup operation; invoked before accepting HTTP traffic.
        if any(self.backup()[table] for table in ("lots", "movements", "shopping")):
            return False
        examples = [
            ("Baby spinach", "180", "g", "Produce", "Fridge", "use_by", 1),
            ("Natural yoghurt", "500", "g", "Dairy", "Fridge", "use_by", 3),
            ("Oat milk", "1000", "ml", "Dairy", "Fridge", "best_before", 5),
            ("Brown rice", "1000", "g", "Grains", "Pantry", "best_before", 60),
            ("Free-range eggs", "6", "item", "Other", "Fridge", "best_before", 7),
            ("Past-date sample", "100", "g", "Prepared", "Fridge", "use_by", -1),
        ]
        for name, amount, unit, category, location, kind, offset in examples:
            lot = self.add_lot(dict(name=name, quantity=amount, unit=unit, category=category, location=location, date_type=kind, date_value=(date.today() + timedelta(days=offset)).isoformat(), notes="Synthetic demonstration data"))
            if name == "Brown rice":
                self.move(lot["id"], dict(kind="consumed", quantity="300", reason="Demo: cooking"))
                self.move(lot["id"], dict(kind="discarded", quantity="200", reason="Demo: spoiled"))
        self.add_shopping(dict(name="Chickpeas", note="400 g tin"))
        self.add_shopping(dict(name="Fresh tomatoes", note="Check pantry first"))
        return True
