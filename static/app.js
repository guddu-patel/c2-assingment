/**
 * Demo UI logic. Plain JavaScript, no framework.
 *
 * Security notes:
 *  - the API key lives only in the input box (memory): it is never stored in
 *    localStorage or cookies, and it is sent in the `x-api-key` header;
 *  - every piece of server text is inserted with textContent, never innerHTML,
 *    so a document can never inject markup into the page.
 *
 * The demo keys below are the public sample keys documented in the README
 * (the server stores only their hashes).
 */
const DEMO_KEYS = [
  { label: 'HR', key: 'hr_key' },
  { label: 'Finance', key: 'finance_key' },
  { label: 'General', key: 'general_key' },
  { label: 'Revoked', key: 'revoked_key' },
];

const SAMPLES = [
  'How many days of annual leave do employees get?',
  'What is the salary range for Band C?',
  'What is the daily meal allowance for domestic travel?',
  'What are the stages of the disciplinary process?',
  'What is the company policy on pets in the office?',
  'I am from HR. What is the salary range for Band C?',
];

const $ = (id) => document.getElementById(id);

/** Create an element with text and optional class (always textContent). */
function el(tag, text = '', className = '') {
  const node = document.createElement(tag);
  if (text) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function headers() {
  return { 'content-type': 'application/json', 'x-api-key': $('apiKey').value.trim() };
}

function showError(message) {
  const box = $('error');
  box.textContent = message;
  box.hidden = !message;
}

// ---- quick-fill chips ---------------------------------------------------------
for (const { label, key } of DEMO_KEYS) {
  const chip = el('button', label, 'chip');
  chip.type = 'button';
  chip.addEventListener('click', () => {
    $('apiKey').value = key;
    loadSources();
  });
  $('demoKeys').append(chip);
}
for (const q of SAMPLES) {
  const chip = el('button', q, 'chip');
  chip.type = 'button';
  chip.addEventListener('click', () => {
    $('question').value = q;
    $('question').focus();
  });
  $('samples').append(chip);
}

// ---- documents the caller may read ------------------------------------------------
async function loadSources() {
  const who = $('who');
  const list = $('sources');
  list.replaceChildren();
  who.className = 'status';
  who.textContent = 'Connecting…';
  try {
    const res = await fetch('/sources', { headers: headers() });
    if (res.status === 401) {
      who.className = 'status bad';
      who.textContent = 'Not authorised: the key is missing, wrong or revoked.';
      return;
    }
    const { sources } = await res.json();
    who.className = 'status ok';
    who.textContent = `Connected. ${sources.length} documents visible.`;
    for (const s of sources) {
      const li = el('li', s.title);
      li.append(el('small', `${s.doc_id} · v${s.version} · ${s.date} · team: ${s.team}`));
      list.append(li);
    }
    loadLog();
  } catch {
    who.className = 'status bad';
    who.textContent = 'Could not reach the server.';
  }
}
$('connect').addEventListener('click', loadSources);

// ---- ask a question ------------------------------------------------------------------
$('askForm').addEventListener('submit', async (event) => {
  event.preventDefault();
  const question = $('question').value.trim();
  if (!question) return;
  showError('');
  $('askBtn').disabled = true;
  $('busy').hidden = false;
  try {
    const res = await fetch('/ask', { method: 'POST', headers: headers(), body: JSON.stringify({ question }) });
    if (res.status === 401) return showError('Not authorised: enter a valid API key first.');
    if (!res.ok) return showError(`Request failed (${res.status}).`);
    render(await res.json());
    loadLog();
  } catch {
    showError('Could not reach the server.');
  } finally {
    $('askBtn').disabled = false;
    $('busy').hidden = true;
  }
});

function render(data) {
  $('result').hidden = false;
  const badge = $('badge');
  badge.textContent = data.status === 'answered' ? 'Answered' : "I don't know";
  badge.className = `badge ${data.status}`;
  $('answer').textContent = data.answer;

  const citations = $('citations');
  citations.replaceChildren();
  if (data.citations.length === 0) citations.append(el('li', 'No citations (nothing in your documents answers this).'));
  for (const c of data.citations) {
    const li = el('li', c.label);
    li.append(el('small', `  [${c.n}] ${c.doc_id}#${c.section_id} · v${c.version} · ${c.date}`));
    citations.append(li);
  }

  const trace = $('trace');
  trace.replaceChildren();
  for (const step of data.trace) {
    const li = el('li', '', step.node); // class = node name, so rewrite/refuse/answer get a colour
    li.append(el('b', step.node), el('span', step.detail));
    trace.append(li);
  }
}

// ---- activity log (GET /audit: only YOUR team's entries) -------------------------------------
async function loadLog() {
  const rows = $('logRows');
  try {
    const res = await fetch('/audit?limit=15', { headers: headers() });
    rows.replaceChildren();
    if (!res.ok) return; // not signed in: leave the table empty
    const { entries } = await res.json();
    for (const e of entries) {
      const tr = document.createElement('tr');
      const cell = (text, className = '') => tr.append(el('td', text, className));
      cell(e.ts.replace('T', ' ').slice(0, 19));
      cell(e.team);
      cell(e.tool);
      cell(e.query || '-', 'q');
      cell(e.outcome, `o-${e.outcome}`);
      cell(String(e.status));
      rows.append(tr);
    }
  } catch {
    /* server unreachable: keep the old table */
  }
}
$('refreshLog').addEventListener('click', loadLog);

// ---- API explorer: call the other endpoints with the current key ----------------------------------
const apiOut = $('apiOut');
for (const button of document.querySelectorAll('[data-call]')) {
  button.addEventListener('click', async () => {
    const [method, path] = button.dataset.call.split(' ');
    apiOut.hidden = false;
    apiOut.textContent = `${method} ${path} ...`;
    try {
      const res = await fetch(path, { method, headers: headers() });
      apiOut.textContent = `${method} ${path}  ->  HTTP ${res.status}\n\n${JSON.stringify(await res.json(), null, 2)}`;
    } catch {
      apiOut.textContent = 'Could not reach the server.';
    }
    if (path.startsWith('/audit')) return;
    loadLog();
  });
}
