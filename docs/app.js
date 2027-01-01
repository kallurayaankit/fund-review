'use strict';
const el = id => document.getElementById(id);
let selected = 'CORE', db;
const pct = bp => (bp / 100) + '%';
const label = {allocation:'Total allocation', exposure:'Largest holding', integrity:'Duplicate assets'};
const fallback = () => {
  db = null;
  el('engine').textContent = 'Precomputed SQLite results';
};
async function startSQL() {
  try {
    const SQL = await initSqlJs();
    db = new SQL.Database();
    db.run(lab.fixtures);
    for (const [code, data] of Object.entries(lab.funds)) {
      const actual = metrics(code);
      if (Object.keys(data.metrics).some(k => data.metrics[k] !== actual[k])) throw Error('Mismatch');
    }
    el('engine').textContent = 'SQLite running in this browser';
    render();
  } catch { fallback(); }
}
function metrics(code) {
  if (!db) return lab.funds[code].metrics;
  const statement = db.prepare(lab.sql);
  try { return statement.getAsObject([code]); }
  finally { statement.free(); }
}
function render(save = false) {
  const scope = el('rule').value;
  const m = metrics(selected);
  for (const button of el('choices').children)
    button.setAttribute('aria-pressed', button.textContent === selected);
  el('positions').innerHTML = lab.funds[selected].rows.map(([asset, bp]) =>
    '<div class="line">Asset '+asset+'<progress aria-label="Weight" max="10000" value="'+bp+'"></progress>'+pct(bp)+'</div>').join('');
  const checks = [
    ['allocation', pct(m.total_bp), m.off_total, Math.abs(10000-m.total_bp)+' bp '+(m.total_bp<10000?'below':'above')+' the 100% target.'],
    ['exposure', pct(m.largest_bp), m.concentrated, 'One row exceeds the 60% limit.'],
    ['integrity', m.duplicates, m.duplicates, 'Asset A occurs twice. Reconcile the rows before assessing exposure.']
  ].filter(([key]) => scope === 'all' || key === scope);
  const failures = checks.filter(c => c[2]);
  const decision = failures.length ? 'Escalate' : 'Pass';
  const tone = failures.length ? 'bad' : 'good';
  el('name').textContent = selected+' review';
  el('status').className = tone;
  el('status').textContent = decision;
  el('ring').style.setProperty('--weight', pct(m.total_bp));
  el('total').textContent = pct(m.total_bp);
  el('title').textContent = (checks.length-failures.length)+' of '+checks.length+' passed';
  el('explain').textContent = failures.length ? failures.map(c=>c[3]).join(' ') :
    scope === 'all' ? 'Weights total 100%, each row is within 60% and asset IDs are unique.' : 'The selected check passed. Other checks were excluded.';
  el('checks').innerHTML = checks.map(([key,value,fail]) =>
    '<div class="row">'+label[key]+'<b>'+value+'</b>'+(fail?'<span class="bad">Review':'<span class="good">Pass')+'</span></div>').join('');
  el('sql').textContent = 'Bound fund = '+selected+'\n'+lab.sql;
  if (save) {
    const item = document.createElement('div');
    item.className = 'row';
    item.innerHTML = '<time>'+new Date().toLocaleTimeString()+'</time>'+selected+' · '+(label[scope] || 'All checks')+'<b>'+checks.map(c=>c[1]).join(' / ')+'</b><span class="'+tone+'">'+decision+'</span>';
    el('log').prepend(item);
    if (el('log').childElementCount > 20) el('log').lastElementChild.remove();
    el('run').textContent = 'Recorded ✓  ·  Run again';
  } else el('run').textContent = 'Run review  →';
}
for (const code of Object.keys(lab.funds)) {
  const button = document.createElement('button');
  button.textContent = code;
  button.onclick = () => { selected = code; render(); };
  el('choices').append(button);
}
el('rule').onchange = () => render();
el('run').onclick = () => render(true);
el('clear').onclick = () => { el('log').replaceChildren(); render(); };
render();
