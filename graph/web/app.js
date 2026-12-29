import { Tree } from '/graph.js';

const $ = id => document.getElementById(id);
const esc = s => String(s ?? '').replace(/[&<>"]/g,
  c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

let SCHEMA = null, TREE = null, tree = null, LINE = null;

const prefersDark = () => matchMedia('(prefers-color-scheme: dark)').matches;
const isDark = () => (document.documentElement.dataset.theme || (prefersDark() ? 'dark' : 'light')) === 'dark';
function syncTheme() { $('theme').textContent = isDark() ? 'Light' : 'Dark'; }
$('theme').addEventListener('click', () => {
  document.documentElement.dataset.theme = isDark() ? 'light' : 'dark';
  syncTheme();
});
syncTheme();

function theme() {
  const cs = getComputedStyle(document.documentElement);
  const v = n => cs.getPropertyValue(n).trim();
  return { ink: v('--ink'), mute: v('--mute'), faint: v('--faint'),
           accent: v('--accent'), warn: v('--warn') };
}

async function boot() {
  SCHEMA = await (await fetch('/api/schema')).json();
  fillForm();
  tree = new Tree($('graph'));
  tree.onZoom = zoom => { $('zoom-reset').textContent = `${Math.round(zoom * 100)}%`; };
  $('zoom-in').addEventListener('click', () => tree.setZoom(tree.zoom * 1.25));
  $('zoom-out').addEventListener('click', () => tree.setZoom(tree.zoom / 1.25));
  $('zoom-reset').addEventListener('click', () => tree.setZoom(1));
  const stage = $('graph-stage');
  const fullscreen = $('fullscreen');
  if (!document.fullscreenEnabled || !stage.requestFullscreen) fullscreen.hidden = true;
  fullscreen.addEventListener('click', async () => {
    try {
      if (document.fullscreenElement === stage) await document.exitFullscreen();
      else await stage.requestFullscreen();
    } catch (err) {
      $('reqstatus').textContent = 'Fullscreen is unavailable in this browser.';
    }
  });
  document.addEventListener('fullscreenchange', () => {
    const active = document.fullscreenElement === stage;
    fullscreen.textContent = active ? 'Exit fullscreen' : 'Fullscreen';
    fullscreen.setAttribute('aria-label', active ? 'Exit fullscreen' : 'Enter fullscreen');
    fullscreen.setAttribute('aria-pressed', String(active));
    tree.resize();
  });
  tree.onPick = pick;
  tree.onHover = showHover;
  const layerControls = $('layer-controls');
  if (layerControls) {
    layerControls.querySelectorAll('input[data-axis]').forEach(cb => {
      cb.addEventListener('change', () => {
        if (cb.checked) tree.hiddenAxes.delete(cb.dataset.axis);
        else tree.hiddenAxes.add(cb.dataset.axis);
        if (tree.focus && !tree.isNodeVisible(tree.nodes.get(tree.focus))) tree.focus = null;
      });
    });
    const compact = $('compact-branches');
    if (compact) {
      compact.addEventListener('change', () => {
        tree.compact = compact.checked;
        if (tree.focus && !tree.isNodeVisible(tree.nodes.get(tree.focus))) tree.focus = null;
      });
    }
  }
  await refresh();
  buildLegend();        // needs TREE, so it must follow the first load
  let last = performance.now();
  const frame = now => {
    const dt = Math.min(0.05, (now - last) / 1000);
    last = now;
    tree.animate(dt);
    tree.draw(theme());
    requestAnimationFrame(frame);
  };
  requestAnimationFrame(frame);
}

function fillForm() {
  const byDisc = {};
  for (const l of SCHEMA.lines) (byDisc[l.discipline] ||= []).push(l);
  $('line').innerHTML = Object.entries(byDisc).map(([d, ls]) =>
    `<optgroup label="${esc(SCHEMA.disciplines[d])}">` +
    ls.map(l => `<option value="${l.key}">${esc(l.name)}</option>`).join('') +
    '</optgroup>').join('');
}

async function refresh() {
  TREE = await (await fetch('/api/tree')).json();
  tree.setData(TREE, performance.now() / 1000);
  drawCounters();
  drawLog();
}

function drawCounters() {
  const c = TREE.counters;
  const rows = [
    [c.answered, 'lines with output and a funder'],
    [c.gaps, 'gaps — funded, nothing produced'],
    [c.unfunded, 'lines with no funder on record'],
    [c.dark, 'lines with neither'],
    [c.patents, 'patents, with named developers'],
    [c.publications, 'publications'],
    [c.people, 'named scientists'],
    [c.units, 'stations, centres & KVKs'],
    [c.affiliations_orgs ?? c.affiliations, 'partner institutions evidenced'],
    [c.funding_programmes, 'funding programmes mapped'],
    [c.enterprises, 'commercial enterprises named'],
    [c.departments, 'government & allied bodies'],
  ].filter(([v]) => v !== undefined && v !== null);
  $('counters').innerHTML = rows.map(([v, l]) =>
    `<div><span class="v">${esc(v)}</span><span class="l">${esc(l)}</span></div>`).join('');
}

function drawLog() {
  const rs = (TREE.requests || []).slice().reverse();
  if (!rs.length) { $('loglist').innerHTML = '<p class="muted">Nothing asked yet.</p>'; return; }
  $('loglist').innerHTML = rs.map(r => `
    <div class="row">
      <span class="pill ${esc(r.outcome)}">${esc(r.outcome)}</span>
      <div>${esc(r.question)}</div>
      <div class="path">${esc((r.labels || []).join(' › '))}</div>
    </div>`).join('');
}

/* --- panel ------------------------------------------------------------- */
function showSectorOrGroup(node, leaf) {
  if (leaf && !leaf.line && leaf.item) {
    const it = leaf.item;
    $('branch').innerHTML = `<div class="label">Ecosystem record</div>
      <h2>${esc(it.label)}</h2>
      <p class="where">${esc(leaf.kind_label || leaf.sector || '')}</p>
      <div class="prov">
        ${it.who ? `<div class="ax">${esc(it.who)}</div>` : ''}
        ${it.detail ? `<div class="ax">${esc(it.detail)}</div>` : ''}
        ${it.source ? `<a href="${esc(it.source)}" target="_blank" rel="noopener">${esc(it.source)}</a>` : ''}
      </div>`;
    return;
  }
  if (node && node.kind === 'sector') {
    const children = (TREE.nodes || []).filter(n => n.parent === node.key);
    let html = `<div class="label">Ecosystem sector</div>
      <h2>${esc(node.label)}</h2>
      <p class="where">${children.length} grouped stream(s) on this axis.</p>`;
    if (children.length) {
      html += '<div class="sub">Groups</div>';
      html += children.map(ch => `
        <div class="prov">
          <div class="nm">${esc(ch.label)}</div>
          ${ch.directory_url ? `<a href="${esc(ch.directory_url)}">Open in institutional directory →</a>` : ''}
        </div>`).join('');
    }
    $('branch').innerHTML = html;
    return;
  }
  if (node && node.kind === 'group') {
    if (node.ekind === 'institution_group' || node.layer === 'affiliations') {
      const tiers = node.tier_counts || {};
      const tierHtml = ['Documented', 'Indexed', 'Listed', 'Lead']
        .filter(t => tiers[t])
        .map(t => `<span class="tier-tag ${t}">${t}: ${esc(tiers[t])}</span>`)
        .join('');
      const countries = (node.countries || []).slice(0, 14).join(', ');
      const extraCountries = (node.countries || []).length > 14
        ? ` (+${node.countries.length - 14} more)` : '';
      let html = `<div class="label">Institutional network</div>
        <h2>${esc(node.org_type || node.label)}</h2>
        <p class="where">${esc(node.count)} organizations in this group</p>
        ${tierHtml ? `<div class="tier-row">${tierHtml}</div>` : ''}
        ${countries ? `<p class="ruleline"><b>Countries (${node.countries.length}):</b> ${esc(countries + extraCountries)}</p>` : ''}
        ${node.directory_url ? `<p class="ruleline"><a href="${esc(node.directory_url)}">Open full ${esc(node.org_type || '')} list in directory →</a></p>` : ''}`;
      const samples = node.sample_orgs || [];
      if (samples.length) {
        html += '<div class="sub">Representative organizations</div>';
        html += samples.map(o => `
          <div class="prov">
            <div class="nm"><a href="/affiliations.html?q=${encodeURIComponent(o.name)}">${esc(o.name)}</a></div>
            <div class="ax">${esc(o.best_status)} · ${esc(o.claims_count)} ${o.claims_count === 1 ? 'record' : 'records'}</div>
          </div>`).join('');
      }
      $('branch').innerHTML = html;
      return;
    }
    const groupLeaves = Object.values(TREE.leaves || {}).filter(l => l.key && l.key.startsWith(node.key + '\u203a'));
    let html = `<div class="label">Ecosystem group</div>
      <h2>${esc(node.label)}</h2>
      <p class="where">${esc(node.count ?? groupLeaves.length)} item(s)</p>`;
    if (groupLeaves.length) {
      html += '<div class="sub">Records</div>';
      html += groupLeaves.slice(0, 15).map(l => {
        const it = l.item || {};
        return `<div class="prov">
          <div class="nm">${esc(it.label || l.key)}</div>
          ${it.who ? `<div class="ax">${esc(it.who)}</div>` : ''}
          ${it.detail ? `<div class="ax">${esc(it.detail)}</div>` : ''}
          ${it.source ? `<a href="${esc(it.source)}" target="_blank" rel="noopener">${esc(it.source)}</a>` : ''}
        </div>`;
      }).join('');
      if (groupLeaves.length > 15) {
        html += `<p class="ruleline">· … ${groupLeaves.length - 15} more</p>`;
      }
    }
    $('branch').innerHTML = html;
  }
}

async function pick(key) {
  const leaf = TREE.leaves[key];
  const node = (TREE.nodes || []).find(n => n.key === key);
  if ((node && (node.kind === 'sector' || node.kind === 'group')) || (leaf && !leaf.line)) {
    showSectorOrGroup(node, leaf);
    return;
  }
  const lineKey = leaf ? leaf.line
    : (node && node.depth >= 2 ? key.split('\u203a')[1] : null);
  if (!lineKey) {
    $('branch').innerHTML = `<div class="label">Branch</div>
      <h2>${esc(node ? node.label : key)}</h2>
      <p class="where">A discipline. Click a research line beneath it.</p>`;
    return;
  }
  await showLine(lineKey, leaf);
}

function demandLine(d) {
  const bits = [];
  const np = ((d.items && d.items.funded_project) || []).length;
  if (np) bits.push(np + ' sanctioned project(s)');
  if (d.programmes.length) {
    bits.push(d.programmes.map(p => p.name.split('\u2014')[0].trim()).join(', '));
  }
  return bits.length ? bits.join(' · ') : 'no sanctioned programme or project on record';
}

async function showLine(lineKey, leaf) {
  LINE = await (await fetch('/api/line/' + encodeURIComponent(lineKey))).json();
  const d = LINE;
  if (d.error) return;
  const total = Object.values(d.counts).reduce((a, b) => a + b, 0);
  const resp = d.outcome === 'gap'
    ? 'report that a programme pays for this and nothing has been produced'
    : d.outcome === 'dark'
      ? 'report that nothing here touches this line, funded or not'
      : `return ${total} artifact(s) and ${d.people.length} named scientist(s)`;

  let html = `<div class="label">Research line</div>
    <h2>${esc(d.name)}</h2>
    <p class="where">${esc(d.discipline_label)}
      <span class="pill ${esc(d.outcome)}">${esc(d.outcome)}</span></p>
    <div class="code"><span class="k">condition</span>  question is about "${esc(d.name)}"
<span class="k">response</span>   ${esc(resp)}
<span class="k">supply</span>     ${esc(Object.entries(d.counts).filter(([, v]) => v)
      .map(([k, v]) => v + ' ' + SCHEMA.kinds[k].toLowerCase()).join(', ') || 'nothing on record')}
<span class="k">demand</span>     ${esc(demandLine(d))}</div>`;

  if (leaf && leaf.item) {
    const it = leaf.item;
    html += `<div class="sub">Selected — ${esc(leaf.kind_label)}</div>
      <div class="prov"><div class="nm">${esc(it.label)}</div>
      ${it.who ? `<div class="ax">${esc(it.who)}</div>` : ''}
      ${it.detail ? `<div class="ax">${esc(it.detail)}</div>` : ''}
      <a href="${esc(it.source)}" target="_blank" rel="noopener">${esc(it.source)}</a></div>`;
  }

  if (d.people.length) {
    html += '<div class="sub">Who works on it</div>';
    html += d.people.slice(0, 8).map(p => `
      <div class="prov"><div class="nm">${esc(p.name)}</div>
        <div class="ax">${p.on_line} output(s) on this line · ${p.patents} patent(s) in all</div>
      </div>`).join('');
  }

  const projects = (d.items && d.items.funded_project) || [];
  html += '<div class="sub">Who pays for it</div>';
  if (d.programmes.length) {
    html += d.programmes.map(p => `
      <div class="prov"><div class="nm">${esc(p.name)}</div>
        <div class="ax">${esc(p.scale)}</div>
        <p class="ruleline">${p.status === 'verified' ? '✓' : '⚠'} ${esc(p.status)}</p>
      </div>`).join('');
  }
  if (projects.length) {
    html += `<p class="ruleline"><b>${projects.length} sanctioned project(s)</b>
      from the university's own published lists</p>`;
    html += projects.slice(0, 6).map(p => `
      <div class="prov"><div class="nm">${esc(p.label)}</div>
        <div class="ax">${esc(p.detail || '')}</div>
        ${p.who ? `<div class="ax">PI / funder: ${esc(p.who)}</div>` : ''}
      </div>`).join('');
    if (projects.length > 6) {
      html += `<p class="ruleline">· … ${projects.length - 6} more</p>`;
    }
  }
  if (!d.programmes.length && !projects.length) {
    html += `<p class="muted">No sanctioned programme or project on record names
      this line.</p>`;
  }
  if (d.unfunded_note) html += `<p class="dead">${esc(d.unfunded_note)}</p>`;

  const kinds = Object.entries(d.items).filter(([, v]) => v.length);
  if (kinds.length) {
    html += '<div class="sub">On the record</div>';
    for (const [k, items] of kinds) {
      html += `<p class="ruleline"><b>${esc(SCHEMA.kinds[k])}</b> — ${items.length}</p>`;
      html += items.slice(0, 4).map(i =>
        `<p class="ruleline">· ${esc(i.label.slice(0, 92))}${i.who ? ' — ' + esc(i.who) : ''}</p>`).join('');
      if (items.length > 4) html += `<p class="ruleline">· … ${items.length - 4} more</p>`;
    }
  }

  const ic = d.institutional_connections;
  if (ic) {
    const icItems = (ic.items || []).map(item => `
      <div class="prov">
        <div class="nm"><a href="${esc(item.directory_url)}">${esc(item.name)}</a></div>
        <div class="ax">${esc(item.type)} · ${esc(item.best_status)} · lifecycle: ${esc(item.lifecycle_status || 'unknown')}</div>
        ${(item.relationships || []).length ? `<div class="ax">Roles: ${esc(item.relationships.join(', '))}</div>` : ''}
        ${(item.sub_units || []).length ? `<div class="ax">Sub-units: ${esc(item.sub_units.join(', '))}</div>` : ''}
        ${(item.instruments || []).length ? `<div class="ax">Instruments: ${esc(item.instruments.slice(0, 2).join('; '))}</div>` : ''}
      </div>`).join('');
    html += `<details class="inst-conn-box">
      <summary>Institutional connections (${esc(ic.total || 0)})</summary>
      ${ic.directory_url ? `<a class="inst-conn-dir" href="${esc(ic.directory_url)}">Open matching organizations in directory →</a>` : ''}
      ${icItems || '<p class="muted">No institutional connections linked to this research line yet.</p>'}
    </details>`;
  }
  $('branch').innerHTML = html;
}

/* --- asking ------------------------------------------------------------- */
async function ask(question) {
  $('reqstatus').textContent = 'walking the tree…';
  const r = await (await fetch('/api/ask', {
    method: 'POST', headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ question }),
  })).json();
  await refresh();
  if (r.outcome === 'unparsed') {
    $('reqstatus').textContent = r.note;
    $('branch').innerHTML = `<div class="label">Research line</div>
      <h2>No match</h2><p class="where">${esc(r.note)}</p>`;
    return;
  }
  tree.focus = r.key.join('\u203a');
  await showLine(r.line, null);
  $('reqstatus').textContent = `${r.outcome} — ${r.labels.join(' › ')}`;
}

$('send').addEventListener('click', () => {
  const q = $('question').value.trim();
  if (q) ask(q);
});
$('question').addEventListener('keydown', e => {
  if (e.key === 'Enter') { e.preventDefault(); $('send').click(); }
});
$('goline').addEventListener('click', () => {
  tree.focus = null;
  showLine($('line').value, null);
});
document.querySelectorAll('.eg').forEach(b =>
  b.addEventListener('click', () => {
    $('question').value = b.textContent;
    ask(b.textContent);
  }));

/* --- legend and hover readout ------------------------------------------- */
const GLYPH_ORDER = ['patent', 'publication', 'technology', 'startup', 'staff',
                     'station', 'funded_project', 'funding_programme',
                     'enterprise', 'department', 'institution_group'];
const GLYPH_SVG = {
  dot:      '<circle cx="7" cy="7" r="3.4"/>',
  hex:      '<path d="M10.6 5 L10.6 9 L7 11 L3.4 9 L3.4 5 L7 3 Z"/>',
  bar:      '<rect x="2" y="5.4" width="10" height="3.2"/>',
  square:   '<rect x="3.6" y="3.6" width="6.8" height="6.8"/>',
  triangle: '<path d="M7 2.8 L11 10.2 L3 10.2 Z"/>',
  diamond:  '<path d="M7 2.4 L11 7 L7 11.6 L3 7 Z"/>',
  star:     '<path d="M7 2 L8.3 5.6 L12 5.9 L9.1 8.2 L10.1 11.8 L7 9.7 L3.9 11.8 L4.9 8.2 L2 5.9 L5.7 5.6 Z"/>',
  cross:    '<path d="M5.9 2.3h2.2v3.6h3.6v2.2H8.1v3.6H5.9V8.1H2.3V5.9h3.6z"/>',
  ring:     '<circle cx="7" cy="7" r="3.6" fill="none" stroke-width="2"/>',
};
const SHAPE_OF = {
  patent: ['square', 'ink'], publication: ['dot', 'mute'],
  technology: ['triangle', 'ink'], startup: ['star', 'accent'],
  staff: ['cross', 'accent'], station: ['diamond', 'ink'],
  funded_project: ['ring', 'warn'],
  funding_programme: ['ring', 'accent'],
  enterprise: ['hex', 'mute'],
  department: ['bar', 'ink'],
  institution_group: ['hex', 'accent'],
};

function buildLegend() {
  const present = new Set((TREE.nodes || []).map(n => n.ekind).filter(Boolean));
  const items = GLYPH_ORDER.filter(k => present.has(k)).map(k => {
    const [shape, tone] = SHAPE_OF[k];
    const col = `var(--${tone === 'ink' ? 'ink' : tone})`;
    return `<button class="lg tog" data-kind="${k}"><svg width="14" height="14"
      viewBox="0 0 14 14" fill="${col}" stroke="${col}">${GLYPH_SVG[shape]}</svg>${
      esc(SCHEMA.kinds[k] || k)}</button>`;
  }).join('');
  const outcomes = `<span class="lgsep"></span>` +
    `<span class="lg"><i class="sw answered"></i>line: output + funder</span>` +
    `<span class="lg"><i class="sw none"></i>no funder on record</span>` +
    `<span class="lg"><i class="sw gap"></i>gap / dark</span>`;
  $('legend').innerHTML = items + outcomes +
    '<span class="lgsep"></span><span class="lg hintlg">click a shape to hide it</span>';
  $('legend').querySelectorAll('.tog').forEach(b =>
    b.addEventListener('click', () => {
      const k = b.dataset.kind;
      if (tree.hidden.has(k)) { tree.hidden.delete(k); b.classList.remove('off'); }
      else { tree.hidden.add(k); b.classList.add('off'); }
    }));
}

let hoverHideTimer = null;
function showHover(key, x, y, node) {
  const el = $('tip');
  if (!key || !node) { el.style.opacity = '0'; return; }
  const kindName = node.kind === 'item' ? (SCHEMA.kinds[node.ekind] || 'item')
    : node.kind === 'kind' ? 'branch'
    : node.kind === 'sector' ? 'ecosystem sector'
    : node.kind === 'group' ? (node.org_type ? 'institutional group' : 'group')
    : node.kind === 'line' ? 'research line'
    : node.kind === 'discipline' ? 'discipline' : node.kind;
  const bits = [];
  if (node.who) bits.push(esc(node.who));
  if (node.detail) bits.push(esc(node.detail));
  if (node.outcome) bits.push(esc(node.outcome));
  if (node.total != null) bits.push(node.total + ' items');
  else if (node.count != null) bits.push(node.count + (node.org_type ? ' organizations' : ' items'));
  el.innerHTML = `<b>${esc(node.label)}</b><span class="k">${esc(kindName)}</span>` +
    (bits.length ? `<span class="d">${bits.join(' · ')}</span>` : '');
  const wrap = $('graph').getBoundingClientRect();
  el.style.left = Math.min(x + 14, wrap.width - 260) + 'px';
  el.style.top = Math.max(6, y - 10) + 'px';
  el.style.opacity = '1';
  clearTimeout(hoverHideTimer);
  hoverHideTimer = setTimeout(() => { el.style.opacity = '0'; }, 2600);
}

boot();
