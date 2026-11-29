'use strict';
const $ = (selector, parent = document) => parent.querySelector(selector);
const $$ = (selector, parent = document) => [...parent.querySelectorAll(selector)];
const emptyState = () => ({ lots: [], shopping: [], movements: [], stats: {}, use_next_ids: [], past_use_by_ids: [], today: '', token: '' });
let state = emptyState();
let sessionId = '';
try { sessionId = sessionStorage.getItem('pantrypath-session') || ''; } catch { /* Private browsing may disable session storage. */ }
let backupCandidate = null;
let toastTimer;
const titles = { overview: 'Overview', inventory: 'My inventory', shopping: 'Shopping list', insights: 'Insights', activity: 'Activity ledger', settings: 'Data & backup' };
const unitName = unit => ({ g: 'g', ml: 'mL', item: 'items' })[unit] || 'N/A';
const number = value => (Number.isFinite(Number(value)) ? Number(value) : 0).toLocaleString(undefined, { maximumFractionDigits: 3 });
const useBrowserStore = () => window.PantryPathBrowserStore && (location.hostname !== '127.0.0.1' && location.hostname !== 'localhost' || new URLSearchParams(location.search).get('storage') === 'browser');
function node(tag, attrs = {}, ...children) {
  const result = document.createElement(tag);
  for (const [name, value] of Object.entries(attrs)) {
    if (name === 'class') result.className = value;
    else if (name.startsWith('on')) result.addEventListener(name.slice(2), value);
    else result.setAttribute(name, value);
  }
  for (const child of children) result.append(child instanceof Node ? child : document.createTextNode(String(child)));
  return result;
}
function notify(message) {
  clearTimeout(toastTimer);
  $('#toast').textContent = message;
  $('#toast').hidden = false;
  toastTimer = setTimeout(() => { $('#toast').hidden = true; }, 6500);
}
async function api(path, method = 'GET', data) {
  if (useBrowserStore()) {
    return window.PantryPathBrowserStore.api(path, method, data);
  }
  const options = { method, headers: sessionId ? { 'X-Pantry-Session': sessionId } : {} };
  if (method !== 'GET') {
    options.headers = { ...options.headers, 'Content-Type': 'application/json', 'X-Pantry-Token': state?.token || '' };
    options.body = JSON.stringify(data ?? {});
  }
  let response;
  try { response = await fetch(path, options); }
  catch { throw new Error(method === 'GET' ? 'Cannot reach your pantry. Check that the local server is running, then refresh.' : 'The request outcome is unknown. Refresh before trying again to avoid a duplicate record. Check that the local server is running.'); }
  const payload = await response.json();
  if (!response.ok) throw new Error(payload.error || 'The request could not be completed.');
  return payload;
}
async function refresh() {
  state = await api('/api/state');
  sessionId = state.session;
  try { sessionStorage.setItem('pantrypath-session', sessionId); } catch { /* The current page still works without session storage. */ }
  render();
}
async function downloadData(path, filename) {
  try {
    let blob;
    if (useBrowserStore()) {
      blob = window.PantryPathBrowserStore.download(path);
    } else {
      const response = await fetch(path, { headers: sessionId ? { 'X-Pantry-Session': sessionId } : {} });
      if (!response.ok) throw new Error('Could not download this pantry file. Refresh and try again.');
      blob = await response.blob();
    }
    const url = URL.createObjectURL(blob);
    const link = node('a', { href: url, download: filename });
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  } catch (error) { notify(error.message); }
}
const reduceMotion = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
let viewGeneration = 0;
async function view(name) {
  if (!titles[name]) return;
  const generation = ++viewGeneration;
  const previous = $('[data-panel]:not([hidden])');
  const next = $(`[data-panel="${name}"]`);
  if (previous !== next && previous && !reduceMotion()) {
    await previous.animate([{ opacity: 1, transform: 'translateY(0)' }, { opacity: 0, transform: 'translateY(-6px)' }], { duration: 120 }).finished.catch(() => {});
  }
  if (generation !== viewGeneration) return;
  for (const panel of $$('[data-panel]')) panel.hidden = panel !== next;
  if (previous !== next && !reduceMotion()) next.animate([{ opacity: 0, transform: 'translateY(8px)' }, { opacity: 1, transform: 'translateY(0)' }], { duration: 200, easing: 'ease-out' });
  for (const button of $$('[data-view]')) {
    button.classList.toggle('active', button.dataset.view === name);
    if (button.dataset.view === name) button.setAttribute('aria-current', 'page');
    else button.removeAttribute('aria-current');
  }
  $('#breadcrumb').textContent = `Your pantry / ${titles[name]}`;
  $('#main').focus({ preventScroll: true });
  window.scrollTo(0, 0);
}
function dateStatus(lot) {
  if (!lot.date_value) return { label: 'No date entered', tone: 'neutral' };
  const delta = Math.round((Date.parse(lot.date_value) - Date.parse(state.today)) / 86400000);
  if (lot.date_type === 'use_by' && delta < 0) return { label: 'Past use-by · do not consume', tone: 'warning' };
  const prefix = lot.date_type === 'use_by' ? 'Use-by' : 'Best-before';
  const suffix = delta === 0 ? 'today' : delta === 1 ? 'tomorrow' : delta < 0 ? `${Math.abs(delta)}d ago · quality date` : `in ${delta}d`;
  return { label: `${prefix} ${suffix}`, tone: delta <= 3 ? 'soon' : 'neutral' };
}
function foodCard(lot, compact = false) {
  const status = dateStatus(lot);
  const card = node('article', { class: `food-card ${compact ? 'compact' : ''}` });
  card.append(node('div', { class: 'food-card-top' }, node('span', { class: `food-symbol cat-${lot.category === 'Produce' ? 'produce' : lot.category === 'Dairy' ? 'dairy' : 'other'}`, 'aria-hidden': 'true' }, lot.name.slice(0, 1).toUpperCase()), node('span', { class: `tag ${status.tone}` }, status.label)));
  card.append(node('p', { class: 'eyebrow food-location' }, `${lot.location} / ${lot.category}`), node('h3', {}, lot.name));
  card.append(node('p', { class: 'quantity' }, number(lot.remaining), node('span', {}, ` ${unitName(lot.unit)} left`)));
  if (!compact) {
    card.append(node('p', { class: 'section-caption' }, `Originally ${number(lot.initial)} ${unitName(lot.unit)}${lot.date_value ? ` · ${lot.date_value}` : ''}`));
    if (lot.notes) card.append(node('p', { class: 'food-notes' }, lot.notes));
  }
  const actions = node('div', { class: 'card-actions' });
  if (Number(lot.remaining) > 0) actions.append(node('button', { class: 'text-button', onclick: () => openMove(lot) }, 'Record a portion ↗'));
  else actions.append(node('span', { class: 'tag' }, 'Finished'));
  actions.append(node('button', { class: 'subtle-button', 'aria-label': `Edit ${lot.name}`, onclick: () => openLot(lot) }, 'Edit'));
  card.append(actions);
  return card;
}
function renderInventory() {
  if (!state) return;
  const query = $('#search').value.toLowerCase().trim();
  const location = $('#storage-filter').value;
  const stock = $('#stock-filter').value;
  const lots = state.lots.filter(lot => (!query || `${lot.name} ${lot.category} ${lot.notes}`.toLowerCase().includes(query)) && (!location || lot.location === location) && (stock === 'all' || (stock === 'stocked' ? Number(lot.remaining) > 0 : Number(lot.remaining) === 0)));
  $('#inventory-count').textContent = `${lots.length} ${lots.length === 1 ? 'lot' : 'lots'} shown`;
  $('#inventory-list').replaceChildren(...(lots.length ? lots.map(lot => foodCard(lot)) : [node('p', { class: 'empty' }, 'No food matches this view. Add food or change the filters.')]));
}
function renderShopping() {
  $('#shopping-list').replaceChildren(...(state.shopping.length ? state.shopping.map(row => {
    const checkbox = node('input', { type: 'checkbox', 'aria-label': `Mark ${row.name} bought` });
    checkbox.checked = row.done;
    checkbox.addEventListener('change', async () => {
      checkbox.disabled = true;
      try { await api(`/api/shopping/${row.id}`, 'PATCH', { done: checkbox.checked }); await refresh(); }
      catch (error) { checkbox.checked = row.done; checkbox.disabled = false; notify(error.message); }
    });
    return node('div', { class: `shopping-row ${row.done ? 'done' : ''}` }, checkbox, node('div', {}, node('strong', {}, row.name), node('p', {}, row.note || 'No note')), node('button', { class: 'subtle-button', 'aria-label': `Remove ${row.name}`, onclick: async () => {
      try { await api(`/api/shopping/${row.id}`, 'DELETE'); await refresh(); notify('Shopping entry removed.'); }
      catch (error) { notify(error.message); }
    } }, 'Remove'));
  }) : [node('p', { class: 'empty' }, 'Your list is clear. Add what you need for your next shop.')]));
}
function render() {
  const active = state.lots.filter(lot => Number(lot.remaining) > 0);
  const soon = active.filter(lot => lot.date_value && lot.date_value >= state.today && (Date.parse(lot.date_value) - Date.parse(state.today)) / 86400000 <= 3).length;
  const summaries = [[active.length, 'Lots in your pantry', 'YOUR STOCK'], [soon, 'Dates in the next 3 days', 'ON YOUR RADAR'], [state.shopping.filter(row => !row.done).length, 'Items on your shopping list', 'NEXT SHOP'], [state.movements.length, 'Portions recorded', 'YOUR ACTIVITY']];
  const populated = summaries.filter(([value]) => value > 0);
  $('#summary').hidden = !populated.length;
  $('#summary').replaceChildren(...populated.map(([value, label, eyebrow]) => node('article', { class: 'summary-card' }, node('p', { class: 'eyebrow' }, eyebrow), node('strong', {}, value), node('p', {}, label))));
  const useNext = state.use_next_ids.slice(0, 4).map(id => state.lots.find(lot => lot.id === id));
  $('#use-next').replaceChildren(...(useNext.length ? useNext.map(lot => foodCard(lot, true)) : [node('p', { class: 'empty' }, 'A clear start. Add food with its label date to see it here.')]));
  const alert = $('#safety-alert');
  alert.hidden = !state.past_use_by_ids.length;
  alert.replaceChildren(node('strong', {}, `${state.past_use_by_ids.length} ${state.past_use_by_ids.length === 1 ? 'lot is' : 'lots are'} past the use-by date. `), 'Do not consume. Open inventory to record disposal or correct an incorrectly entered label.');
  renderInventory(); renderShopping();
  const statistics = Object.entries(state.stats).filter(([, values]) => values.consumed > 0 || values.discarded > 0 || values.remaining > 0);
  $('#insight-grid').replaceChildren(...(statistics.length ? statistics.map(([unit, values]) => {
    const share = values.discard_share;
    const meter = node('meter', { min: '0', max: '100', value: String(share ?? 0), 'aria-label': `Discard share for ${unitName(unit)}` });
    return node('article', { class: 'insight-card' }, node('p', { class: 'eyebrow' }, unitName(unit) === 'items' ? 'WHOLE ITEM COUNTS' : unit === 'g' ? 'MASS / GRAMS' : 'VOLUME / MILLILITRES'), node('h2', {}, share === null ? 'No activity yet' : `${share}% discarded`), meter, ...[['Used', values.consumed], ['Discarded', values.discarded], ['Remaining', values.remaining]].map(([label, value]) => node('div', { class: 'stat-row' }, node('span', {}, label), node('strong', {}, `${number(value)} ${unitName(unit)}`))));
  }) : [node('p', { class: 'empty' }, 'No activity yet. Used: 0 · Discarded: 0 · Remaining: 0 · Discard share: N/A.')]));
  $('#ledger-body').replaceChildren(...state.movements.map(move => node('tr', {}, node('td', {}, new Date(move.created_at).toLocaleString()), node('td', {}, move.name), node('td', {}, node('span', { class: `tag ${move.kind === 'discarded' ? 'soon' : ''}` }, move.kind === 'consumed' ? 'Used' : 'Discarded')), node('td', {}, `${number(move.quantity)} ${unitName(move.unit)}`), node('td', {}, move.reason))));
  $('#ledger-empty').hidden = state.movements.length > 0;
  $('.table-wrap').hidden = !state.movements.length;
  $('#server-date').textContent = `Date used for reminders: ${state.today || 'N/A'} (this computer's local calendar).`;
}
function syncDate() {
  const none = $('#lot-date-type').value === 'none';
  $('#lot-date').disabled = none;
  $('#lot-date').required = !none;
  if (none) $('#lot-date').value = '';
}
function openLot(lot = null) {
  const form = $('#lot-form'); form.reset();
  $('.form-error', form).textContent = '';
  $('#lot-title').textContent = lot ? 'Edit food details' : 'Add food';
  for (const [key, value] of Object.entries(lot || {})) if (form.elements[key] && key !== 'quantity') form.elements[key].value = value;
  form.elements.id.value = lot?.id || '';
  form.elements.version.value = lot?.version || '';
  form.elements.quantity.value = lot?.initial || '';
  form.elements.quantity.disabled = !!lot;
  form.elements.unit.disabled = !!lot;
  form.elements.quantity.step = form.elements.unit.value === 'item' ? '1' : '0.001';
  form.elements.quantity.min = form.elements.unit.value === 'item' ? '1' : '0.001';
  $('#lot-edit-note').hidden = !lot;
  syncDate();
  $('#lot-dialog').showModal();
}
function openMove(lot) {
  const form = $('#move-form'); form.reset();
  form.elements.id.value = lot.id;
  $('.form-error', form).textContent = '';
  $('#move-title').textContent = lot.name;
  $('#move-balance').textContent = `${number(lot.remaining)} ${unitName(lot.unit)} remaining. ${dateStatus(lot).label}.`;
  form.elements.quantity.max = lot.remaining;
  form.elements.quantity.step = lot.unit === 'item' ? '1' : '0.001';
  form.elements.quantity.min = lot.unit === 'item' ? '1' : '0.001';
  // Historical use may be logged; past use-by is not suggested as a current action.
  form.elements.kind.value = state.past_use_by_ids.includes(lot.id) ? 'discarded' : 'consumed';
  $('#move-dialog').showModal();
}
async function saveForm(form, action, success, dialog) {
  const button = $('button[type="submit"]', form);
  button.disabled = true;
  let saved = false;
  try {
    await action();
    saved = true;
    if (dialog) await closeDialog($(dialog)); else form.reset();
    await refresh(); notify(success);
  } catch (error) {
    const localError = $('.form-error', form);
    if (saved) notify(`Saved successfully, but the view could not refresh. Do not repeat the action. ${error.message}`);
    else if (localError) localError.textContent = error.message; else notify(error.message);
  } finally { button.disabled = false; }
}
$$('[data-view]').forEach(button => button.addEventListener('click', () => view(button.dataset.view)));
$$('[data-go]').forEach(button => button.addEventListener('click', () => view(button.dataset.go)));
$$('[data-add-lot]').forEach(button => button.addEventListener('click', () => openLot()));
async function closeDialog(dialog) {
  if (!dialog.open || dialog.dataset.closing) return;
  dialog.dataset.closing = 'true';
  if (!reduceMotion()) await dialog.animate([{ opacity: 1, transform: 'translateY(0)' }, { opacity: 0, transform: 'translateY(6px)' }], { duration: 140 }).finished.catch(() => {});
  dialog.close();
  delete dialog.dataset.closing;
}
$$('[data-close]').forEach(button => button.addEventListener('click', () => closeDialog($(`#${button.dataset.close}`))));
$$('dialog').forEach(dialog => dialog.addEventListener('cancel', event => { event.preventDefault(); closeDialog(dialog); }));
$('#refresh').addEventListener('click', () => refresh().then(() => notify('Pantry refreshed.')).catch(error => notify(error.message)));
$$('[data-download]').forEach(button => button.addEventListener('click', () => {
  const csv = button.dataset.download === 'csv';
  downloadData(csv ? '/api/export.csv' : '/api/backup', csv ? 'pantrypath-ledger.csv' : 'pantrypath-backup.json');
}));
$('#search').addEventListener('input', renderInventory);
$('#storage-filter').addEventListener('change', renderInventory);
$('#stock-filter').addEventListener('change', renderInventory);
$('#lot-date-type').addEventListener('change', syncDate);
$('#lot-unit').addEventListener('change', () => {
  $('#lot-quantity').step = $('#lot-unit').value === 'item' ? '1' : '0.001';
  $('#lot-quantity').min = $('#lot-unit').value === 'item' ? '1' : '0.001';
});
$('#lot-form').addEventListener('submit', event => {
  event.preventDefault(); const form = event.currentTarget;
  const data = Object.fromEntries(new FormData(form));
  const id = data.id; delete data.id;
  if (id) data.version = Number(data.version); else delete data.version;
  data.date_value = $('#lot-date').value;
  saveForm(form, () => api(id ? `/api/lots/${id}` : '/api/lots', id ? 'PATCH' : 'POST', data), 'Food details saved.', '#lot-dialog');
});
$('#move-form').addEventListener('submit', event => {
  event.preventDefault(); const form = event.currentTarget;
  const data = Object.fromEntries(new FormData(form)); const id = data.id; delete data.id;
  saveForm(form, () => api(`/api/lots/${id}/movements`, 'POST', data), 'Portion recorded. Your balance is up to date.', '#move-dialog');
});
$('#shopping-form').addEventListener('submit', event => {
  event.preventDefault(); const form = event.currentTarget;
  saveForm(form, () => api('/api/shopping', 'POST', Object.fromEntries(new FormData(form))), 'Added to your shopping list.');
});
$('#restore-file').addEventListener('change', async event => {
  backupCandidate = null; $('#restore-button').disabled = true;
  const file = event.target.files[0];
  if (!file) { $('#restore-preview').textContent = 'No file selected.'; return; }
  try {
    if (file.size > 2 * 1024 * 1024) throw new Error('Backup must be smaller than 2 MB.');
    const data = JSON.parse(await file.text());
    if (data.schema_version !== 1 || !Array.isArray(data.lots) || !Array.isArray(data.movements) || !Array.isArray(data.shopping)) throw new Error('This is not a supported PantryPath backup.');
    backupCandidate = data;
    $('#restore-preview').textContent = `${data.lots.length} lots, ${data.movements.length} movements, ${data.shopping.length} shopping entries. Full validation runs before replacing data.`;
    $('#restore-button').disabled = false;
  } catch (error) { $('#restore-preview').textContent = error.message; }
});
$('#restore-button').addEventListener('click', async () => {
  if (!backupCandidate) return;
  $('#restore-button').disabled = true;
  try {
    await api('/api/restore', 'POST', backupCandidate); backupCandidate = null;
    $('#restore-file').value = ''; $('#restore-preview').textContent = 'Backup restored.';
    await refresh(); notify('Pantry restored from backup.');
  } catch (error) { $('#restore-button').disabled = false; notify(error.message); }
});
function setSidebar(collapsed, moveFocus = true) {
  document.body.classList.toggle('sidebar-collapsed', collapsed);
  const sidebar = $('#pantry-sidebar');
  sidebar.inert = collapsed;
  sidebar.setAttribute('aria-hidden', String(collapsed));
  const toggle = $('.topbar [data-sidebar-toggle]');
  toggle.setAttribute('aria-expanded', String(!collapsed));
  toggle.setAttribute('aria-label', collapsed ? 'Show sidebar' : 'Hide sidebar');
  if (collapsed && moveFocus) toggle.focus();
}
const mobileSidebar = matchMedia('(max-width: 800px)');
setSidebar(mobileSidebar.matches, false);
mobileSidebar.addEventListener('change', event => setSidebar(event.matches, false));
document.body.addEventListener('click', event => {
  if (event.target === document.body && mobileSidebar.matches && !document.body.classList.contains('sidebar-collapsed')) setSidebar(true);
});
$('.topbar [data-sidebar-toggle]').addEventListener('click', () => setSidebar(!document.body.classList.contains('sidebar-collapsed')));
function applyTheme(theme, persist = false) {
  const dark = theme === 'dark';
  document.documentElement.dataset.theme = dark ? 'dark' : 'light';
  const toggle = $('#theme-toggle');
  toggle.querySelector('.theme-icon-sun').hidden = dark;
  toggle.querySelector('.theme-icon-moon').hidden = !dark;
  toggle.setAttribute('aria-pressed', String(dark));
  toggle.setAttribute('aria-label', `Theme, ${dark ? 'dark' : 'light'} mode active. Switch to ${dark ? 'light' : 'dark'} mode`);
  if (persist) {
    try { sessionStorage.setItem('pantrypath-theme', dark ? 'dark' : 'light'); }
    catch { notify('Theme changed for this page, but this browser blocked saving the preference.'); }
  }
}
applyTheme(document.documentElement.dataset.theme || 'light');
function transitionTheme(theme) {
  const root = document.documentElement;
  const update = () => {
    // Theme token changes recolor many descendants; suppress their individual paints and crossfade one page snapshot instead.
    root.classList.add('theme-switching');
    applyTheme(theme, true);
  };
  const clearSwitchState = () => root.classList.remove('theme-switching');
  if (typeof document.startViewTransition === 'function' && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
    try {
      const transition = document.startViewTransition(update);
      transition.finished.then(clearSwitchState, clearSwitchState);
      return;
    } catch { /* Use the no-motion fallback if a browser cannot start a snapshot transition. */ }
  }
  update();
  requestAnimationFrame(() => requestAnimationFrame(clearSwitchState));
}
$('#theme-toggle').addEventListener('click', () => {
  transitionTheme(document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark');
});
render();
if (useBrowserStore() && window.PantryPathBrowserStore.storageWarning) notify(window.PantryPathBrowserStore.storageWarning);
refresh().catch(error => notify(error.message));
window.addEventListener('pagehide', event => {
  if (useBrowserStore() || !sessionId || event.persisted) return;
  const headers = { 'Content-Type': 'application/json', 'X-Pantry-Session': sessionId, 'X-Pantry-Token': state.token };
  // The server delays deletion briefly so a page reload can resume the same tab session.
  fetch('/api/session/close', { method: 'POST', headers, body: '{}', keepalive: true }).catch(() => {});
});
