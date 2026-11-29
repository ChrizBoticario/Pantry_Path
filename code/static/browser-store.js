'use strict';
// Static-host store: sessionStorage is scoped to a tab and is cleared when that tab closes.
// The Python local server remains the source of truth for localhost development.
(() => {
  const KEY = 'pantrypath-browser-session-v1';
  const LIMITS = { lots: 5000, movements: 20000, shopping: 5000, bytes: 2 * 1024 * 1024 };
  const UNITS = ['g', 'ml', 'item'];
  const CATEGORIES = ['Produce', 'Dairy', 'Meat & fish', 'Grains', 'Prepared', 'Other'];
  const LOCATIONS = ['Fridge', 'Freezer', 'Pantry'];
  const DATE_TYPES = ['none', 'use_by', 'best_before'];
  const empty = () => ({ schema_version: 1, lots: [], movements: [], shopping: [], nextIds: { lots: 1, movements: 1, shopping: 1 } });
  const clone = value => JSON.parse(JSON.stringify(value));
  let data = empty();
  let storageAvailable = true;
  let storageWarning = '';

  function load() {
    try {
      const saved = sessionStorage.getItem(KEY);
      if (saved) {
        try {
          const parsed = JSON.parse(saved);
          validateBackup(parsed);
          data = { ...parsed, nextIds: { lots: 1, movements: 1, shopping: 1 } };
          for (const collection of ['lots', 'movements', 'shopping']) {
            data.nextIds[collection] = Math.max(0, ...data[collection].map(row => row.id)) + 1;
          }
        } catch {
          sessionStorage.removeItem(KEY);
          storageWarning = 'The saved browser session was invalid, so PantryPath started with an empty tab.';
        }
      }
    } catch {
      storageAvailable = false;
      data = empty();
      storageWarning = 'Session storage is blocked. Pantry data will stay in this tab only and will be lost if you refresh.';
    }
  }

  function fail(message) { throw new Error(message); }
  function text(value, label, max, required = true) {
    if (typeof value !== 'string' || /[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]/.test(value)) fail(`${label} must be text without control characters`);
    const result = value.trim();
    if (result.length > max || (required && !result)) fail(`${label} must contain ${required ? '1' : '0'}–${max} characters`);
    return result;
  }
  function amount(value, unit) {
    if (!UNITS.includes(unit) || (typeof value !== 'string' && typeof value !== 'number')) fail('Choose g, mL or whole items and enter a valid quantity');
    const raw = String(value);
    if (raw.length > 32 || !/^(?:\d+\.?\d*|\.\d+)$/.test(raw)) fail('Invalid quantity');
    const parsed = Number(raw);
    if (!Number.isFinite(parsed) || parsed <= 0 || parsed > 1000000 || Math.round(parsed * 1000) !== parsed * 1000) fail('Quantity must be positive, at most 1,000,000, with up to 3 decimal places');
    if (unit === 'item' && !Number.isInteger(parsed)) fail('Items require whole counts; g/mL support 3 decimal places');
    return Math.round(parsed * 1000);
  }
  function metadata(input) {
    const name = text(input.name, 'Name', 80);
    const notes = text(input.notes ?? '', 'Notes', 500, false);
    const category = input.category;
    const location = input.location;
    const date_type = input.date_type ?? 'none';
    const date_value = input.date_value ?? '';
    if (!CATEGORIES.includes(category) || !LOCATIONS.includes(location) || !DATE_TYPES.includes(date_type)) fail('Invalid category, storage or date type');
    if (typeof date_value !== 'string' || (date_type === 'none' && date_value) || (date_type !== 'none' && !date_value)) fail('A date and its label type must be entered together');
    if (date_value) {
      let normalized;
      try { normalized = new Date(`${date_value}T00:00:00Z`).toISOString().slice(0, 10); } catch { normalized = ''; }
      if (!/^\d{4}-\d{2}-\d{2}$/.test(date_value) || normalized !== date_value) fail('Date must be a valid YYYY-MM-DD value');
    }
    return { name, category, location, date_type, date_value, notes };
  }
  function timestampValid(value) { return typeof value === 'string' && value.length <= 40 && /(?:Z|[+-]\d{2}:?\d{2})$/i.test(value) && Number.isFinite(Date.parse(value)); }
  function integer(value, label, min = 1, max = Number.MAX_SAFE_INTEGER) {
    if (!Number.isSafeInteger(value) || value < min || value > max) fail(`Invalid ${label}`);
    return value;
  }
  function validateBackup(backup) {
    if (!backup || backup.schema_version !== 1 || !Array.isArray(backup.lots) || !Array.isArray(backup.movements) || !Array.isArray(backup.shopping)) fail('Unsupported or invalid PantryPath backup.');
    if (backup.lots.length > LIMITS.lots || backup.movements.length > LIMITS.movements || backup.shopping.length > LIMITS.shopping || new TextEncoder().encode(JSON.stringify(backup)).length > LIMITS.bytes) fail('Backup exceeds the PantryPath storage limits.');
    const lots = new Map(); const moveIds = new Set(); const shopIds = new Set(); const totals = new Map();
    for (const row of backup.lots) {
      integer(row.id, 'lot ID');
      if (lots.has(row.id)) fail('Backup contains duplicate lot IDs.');
      metadata(row);
      if (!UNITS.includes(row.unit)) fail('Invalid backup unit');
      integer(row.initial, 'initial amount', 1, 1000000000); integer(row.remaining, 'remaining amount', 0, row.initial);
      if (row.unit === 'item' && (row.initial % 1000 || row.remaining % 1000)) fail('Items must have whole quantities');
      integer(row.version, 'version');
      if (!timestampValid(row.created_at)) fail('Invalid timestamp in backup');
      lots.set(row.id, row); totals.set(row.id, 0);
    }
    for (const row of backup.movements) {
      integer(row.id, 'movement ID'); integer(row.lot_id, 'lot ID');
      if (moveIds.has(row.id) || !lots.has(row.lot_id) || !['consumed', 'discarded'].includes(row.kind)) fail('Invalid movement relationship or duplicate ID');
      moveIds.add(row.id); integer(row.amount, 'movement amount', 1, 1000000000);
      if (lots.get(row.lot_id).unit === 'item' && row.amount % 1000) fail('Item movements must be whole quantities');
      text(row.reason, 'Reason', 100); if (!timestampValid(row.created_at)) fail('Invalid timestamp in backup');
      totals.set(row.lot_id, totals.get(row.lot_id) + row.amount);
    }
    for (const [id, row] of lots) if (row.initial !== row.remaining + totals.get(id)) fail('Backup violates quantity conservation');
    for (const row of backup.shopping) {
      integer(row.id, 'shopping ID'); if (shopIds.has(row.id)) fail('Backup contains duplicate shopping IDs.'); shopIds.add(row.id);
      text(row.name, 'Name', 80); text(row.note, 'Note', 150, false); integer(row.done, 'bought state', 0, 1);
    }
  }
  function persist(candidate) {
    if (!storageAvailable) { data = candidate; return; }
    if (new TextEncoder().encode(JSON.stringify(candidate)).length > LIMITS.bytes) fail('Pantry storage limit reached. Download a backup and start a fresh browser session');
    try {
      sessionStorage.setItem(KEY, JSON.stringify(candidate));
      data = candidate;
    } catch {
      fail('Browser session storage is full or unavailable. Download a backup or remove older records before retrying.');
    }
  }
  const now = () => new Date().toISOString();
  const display = units => units / 1000;
  function backup() {
    return { schema_version: 1, exported_at: now(), lots: [...data.lots].sort((a, b) => a.id - b.id), movements: [...data.movements].sort((a, b) => a.id - b.id), shopping: [...data.shopping].sort((a, b) => a.id - b.id) };
  }
  function snapshot() {
    const saved = backup(); const localDate = new Date(); const today = `${localDate.getFullYear()}-${String(localDate.getMonth() + 1).padStart(2, '0')}-${String(localDate.getDate()).padStart(2, '0')}`;
    const lots = saved.lots.map(row => ({ ...row, initial: display(row.initial), remaining: display(row.remaining) }));
    const lotById = new Map(lots.map(row => [row.id, row]));
    const stats = Object.fromEntries(UNITS.map(unit => [unit, { consumed: 0, discarded: 0, remaining: 0 }]));
    for (const row of saved.lots) stats[row.unit].remaining += row.remaining;
    const movements = [...saved.movements].sort((a, b) => b.id - a.id).map(row => {
      const lot = lotById.get(row.lot_id); stats[lot.unit][row.kind] += row.amount;
      return { ...row, name: lot.name, unit: lot.unit, quantity: display(row.amount) };
    });
    for (const values of Object.values(stats)) {
      const disposed = values.consumed + values.discarded;
      values.discard_share = disposed ? Math.round(values.discarded / disposed * 10000) / 100 : null;
      for (const key of ['consumed', 'discarded', 'remaining']) values[key] = display(values[key]);
    }
    const stocked = lots.filter(row => row.remaining > 0);
    const past_use_by_ids = stocked.filter(row => row.date_type === 'use_by' && row.date_value < today).map(row => row.id);
    const use_next_ids = stocked.filter(row => row.date_value && row.date_value >= today && !past_use_by_ids.includes(row.id)).sort((a, b) => a.date_value.localeCompare(b.date_value) || a.id - b.id).map(row => row.id);
    return { lots, movements, shopping: saved.shopping.map(row => ({ ...row, done: Boolean(row.done) })), stats, today, use_next_ids, past_use_by_ids, token: '', session: 'browser-tab', demo: false };
  }
  function mutate(action) { const candidate = clone(data); action(candidate); persist(candidate); }
  function findLot(id) { const row = data.lots.find(item => item.id === id); if (!row) fail('Record was not found; refresh to update the view'); return row; }
  function api(path, method = 'GET', payload = {}) {
    const matchLot = path.match(/^\/api\/lots\/(\d+)$/);
    const matchMove = path.match(/^\/api\/lots\/(\d+)\/movements$/);
    const matchShop = path.match(/^\/api\/shopping\/(\d+)$/);
    const id = matchLot || matchMove || matchShop ? Number((matchLot || matchMove || matchShop)[1]) : null;
    if (method === 'GET' && path === '/api/state') return snapshot();
    if (method === 'GET' && path === '/api/backup') return backup();
    if (method === 'POST' && path === '/api/lots') {
      const meta = metadata(payload); const initial = amount(payload.quantity, payload.unit);
      mutate(d => { if (d.lots.length >= LIMITS.lots) fail('Pantry storage limit reached. Download a backup and start a fresh browser session'); d.lots.push({ id: d.nextIds.lots++, ...meta, unit: payload.unit, initial, remaining: initial, version: 1, created_at: now() }); });
      return { ok: true };
    }
    if (method === 'PATCH' && matchLot) {
      mutate(d => { const row = d.lots.find(item => item.id === id); if (!row) fail('Record was not found; refresh to update the view'); if (row.version !== Number(payload.version)) fail('This lot changed in another view. Refresh and try again'); Object.assign(row, metadata({ ...row, ...payload }), { version: row.version + 1 }); });
      return { ok: true };
    }
    if (method === 'POST' && matchMove) {
      mutate(d => { const row = d.lots.find(item => item.id === id); if (!row) fail('Record was not found; refresh to update the view'); const qty = amount(payload.quantity, row.unit); const reason = text(payload.reason, 'Reason', 100); if (!['consumed', 'discarded'].includes(payload.kind)) fail('Choose consumed or discarded'); if (qty > row.remaining) fail('Quantity exceeds the remaining stock. Refresh if another view changed it'); if (d.movements.length >= LIMITS.movements) fail('Pantry activity limit reached. Download a backup and start a fresh browser session'); row.remaining -= qty; row.version++; d.movements.push({ id: d.nextIds.movements++, lot_id: id, kind: payload.kind, amount: qty, reason, created_at: now() }); });
      return { ok: true };
    }
    if (method === 'POST' && path === '/api/shopping') {
      const name = text(payload.name, 'Name', 80); const note = text(payload.note ?? '', 'Note', 150, false);
      mutate(d => { if (d.shopping.length >= LIMITS.shopping) fail('Shopping list limit reached. Download a backup and start a fresh browser session'); d.shopping.push({ id: d.nextIds.shopping++, name, note, done: 0 }); });
      return { ok: true };
    }
    if (method === 'PATCH' && matchShop) {
      if (typeof payload.done !== 'boolean') fail('Bought state must be true or false');
      mutate(d => { const row = d.shopping.find(item => item.id === id); if (!row) fail('Record was not found; refresh to update the view'); row.done = Number(payload.done); });
      return { ok: true };
    }
    if (method === 'DELETE' && matchShop) {
      mutate(d => { const index = d.shopping.findIndex(item => item.id === id); if (index < 0) fail('Record was not found; refresh to update the view'); d.shopping.splice(index, 1); });
      return { ok: true };
    }
    if (method === 'POST' && path === '/api/restore') {
      validateBackup(payload);
      const candidate = { ...clone(payload), nextIds: { lots: 1, movements: 1, shopping: 1 } };
      for (const collection of ['lots', 'movements', 'shopping']) candidate.nextIds[collection] = Math.max(0, ...candidate[collection].map(row => row.id)) + 1;
      persist(candidate); return { ok: true };
    }
    fail('The request could not be completed.');
  }
  function download(path) {
    if (path === '/api/backup') return new Blob([JSON.stringify(backup(), null, 2)], { type: 'application/json' });
    if (path === '/api/export.csv') {
      const quote = value => `"${String(value).replaceAll('"', '""')}"`;
      const cells = value => typeof value === 'string' && /^[\s]*[=+\-@＝＋－＠]/.test(value) ? `'${value}` : value;
      const rows = [['time_utc', 'lot_id', 'name', 'action', 'quantity', 'unit', 'reason'], ...[...data.movements].sort((a, b) => a.id - b.id).map(move => { const lot = data.lots.find(row => row.id === move.lot_id); return [move.created_at, move.lot_id, lot.name, move.kind, display(move.amount), lot.unit, move.reason].map(cells); })];
      return new Blob([rows.map(row => row.map(quote).join(',')).join('\r\n') + '\r\n'], { type: 'text/csv;charset=utf-8' });
    }
    fail('Could not prepare this download.');
  }
  load();
  window.PantryPathBrowserStore = { api: async (...args) => api(...args), download, storageAvailable, storageWarning };
})();
