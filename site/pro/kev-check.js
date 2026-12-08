/* Free KEV exposure check. Matching runs on the visitor's device; the typed list is never sent anywhere.
   Data: ../data/kev.json (CISA KEV adds, last 90 days) and ../data/vendors.json (aliases), both written by the Vigil collector. */
(function (root) {
  'use strict';
  const DROP = new Set(['inc', 'corp', 'corporation', 'co', 'ltd', 'llc', 'limited', 'systems', 'networks', 'network',
    'technologies', 'technology', 'the', 'communications', 'wireless', 'software']);

  function norm(raw) {   // same idea as site/match.js and collector/vendors.py norm()
    const words = String(raw == null ? '' : raw).toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim().split(' ').filter(Boolean);
    const kept = words.filter((w) => !DROP.has(w));
    return (kept.length ? kept : words).join(' ');
  }

  function splitTerms(text) {
    const seen = new Set(), out = [];
    for (const raw of String(text || '').split(/[,\n;]+/)) {
      const t = raw.trim();
      if (t && norm(t).length >= 2 && !seen.has(norm(t))) { seen.add(norm(t)); out.push(t); }
    }
    return out.slice(0, 60);
  }

  function aliasIndex(vmap) {
    const m = new Map();
    for (const [key, v] of Object.entries((vmap && vmap.vendors) || {})) {
      for (const a of [v.label, ...(v.aliases || []), ...(v.cve_names || [])]) if (a) m.set(norm(a), key);
    }
    return m;
  }

  const hasWords = (hay, needle) => (' ' + hay + ' ').includes(' ' + needle + ' ');

  // -> [{term, key, hits:[item...]}], one per term, in the order typed
  function check(items, terms, vmap, days, now) {
    const since = new Date((now || Date.now()) - days * 86400000).toISOString().slice(0, 10);
    const recent = (items || []).filter((i) => i.added >= since);
    const alias = aliasIndex(vmap);
    return terms.map((term) => {
      const t = norm(term), key = alias.get(t) || null;
      const hits = recent.filter((i) => (key && i.key === key) || hasWords(norm(i.vendor + ' ' + i.product), t));
      return { term, key, hits };
    });
  }

  const api = { norm, splitTerms, check };
  if (typeof module === 'object' && module.exports) { module.exports = api; return; }
  root.KEVCHECK = api;

  // ---------- page ----------
  const COMMON = ['Fortinet', 'SonicWall', 'Microsoft', 'Cisco', 'Palo Alto Networks', 'WatchGuard', 'Sophos', 'Ivanti', 'Citrix',
    'VMware', 'Veeam', 'ConnectWise', 'N-able', 'Kaseya', 'Synology', 'Zyxel'];
  const $ = (id) => document.getElementById(id);
  const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
  let data = null, vmap = null;

  function chips() {
    const box = $('chips');
    const current = () => new Set(splitTerms($('vendors').value).map(norm));
    for (const name of COMMON) {
      const b = el('button', 'chip', name);
      b.type = 'button';
      b.setAttribute('aria-pressed', 'false');
      b.addEventListener('click', () => {
        const list = splitTerms($('vendors').value);
        const on = current().has(norm(name));
        const next = on ? list.filter((t) => norm(t) !== norm(name)) : list.concat(name);
        $('vendors').value = next.join(', ');
        sync();
      });
      box.appendChild(b);
    }
    function sync() { const c = current(); for (const b of box.children) b.setAttribute('aria-pressed', String(c.has(norm(b.textContent)))); }
    $('vendors').addEventListener('input', sync);
    return sync;
  }

  function render() {
    const terms = splitTerms($('vendors').value), days = Number($('days').value), out = $('results');
    out.textContent = '';
    $('cta').hidden = true;
    $('copy').hidden = !terms.length;
    if (!data) return;
    if (!terms.length) { out.appendChild(el('p', 'note', 'Type at least one vendor, or tap one of the names above.')); return; }
    const res = check(data.items, terms, vmap, days, Date.parse(data.generated));
    const hitVendors = res.filter((r) => r.hits.length), bugs = new Set(res.flatMap((r) => r.hits.map((h) => h.id)));
    out.appendChild(el('p', null, '')).id = 'summary';
    $('summary').textContent = hitVendors.length
      ? `${hitVendors.length} of the ${res.length} vendors you listed had ${bugs.size} actively exploited ${bugs.size === 1 ? 'bug' : 'bugs'} added to CISA KEV in the last ${days} days.`
      : `None of the ${res.length} vendors you listed had a bug added to CISA KEV in the last ${days} days.`;
    for (const r of hitVendors) {
      const box = el('div', 'vendor');
      box.appendChild(el('h3', null, `${r.term} · ${r.hits.length}`));
      for (const h of r.hits) {
        const row = el('div', 'hit');
        const title = el('b');
        const a = el('a', null, h.id); a.href = 'https://nvd.nist.gov/vuln/detail/' + encodeURIComponent(h.id); a.rel = 'noopener'; a.target = '_blank';
        title.append(a, ' ' + (h.name || `${h.vendor} ${h.product}`));
        const meta = el('div', 'meta');
        meta.appendChild(el('span', 'tag', 'KEV'));
        if (h.ransomware) meta.appendChild(el('span', 'tag r', 'Known ransomware use'));
        meta.append(`${h.vendor} ${h.product} · added ${h.added}` + (h.due ? ` · CISA fix-by date for US federal agencies ${h.due}` : ''));
        row.append(title, meta);
        box.appendChild(row);
      }
      out.appendChild(box);
    }
    const clean = res.filter((r) => !r.hits.length).map((r) => r.term);
    if (clean.length) out.appendChild(el('p', 'clean', `No KEV adds in this window for: ${clean.join(', ')}. (Check the spelling: the match uses CISA's vendor and product names.)`));
    $('cta').hidden = false;
  }

  function link() {
    const u = new URL(location.href);
    u.search = '';
    u.searchParams.set('v', splitTerms($('vendors').value).join(','));
    if ($('days').value !== '90') u.searchParams.set('d', $('days').value);
    return u.toString();
  }

  function start() {
    const sync = chips();
    const q = new URLSearchParams(location.search);
    if (q.get('v')) $('vendors').value = splitTerms(q.get('v')).join(', ');
    if (q.get('d') === '30') $('days').value = '30';
    sync();
    $('form').addEventListener('submit', (e) => { e.preventDefault(); render(); history.replaceState(null, '', link()); });
    $('days').addEventListener('change', render);
    $('copy').addEventListener('click', async () => {
      try { await navigator.clipboard.writeText(link()); $('copy').textContent = 'Link copied'; } catch (e) { prompt('Copy this link', link()); }
    });
    Promise.all([fetch('../data/kev.json').then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); }),
      fetch('../data/vendors.json').then((r) => (r.ok ? r.json() : { vendors: {} })).catch(() => ({ vendors: {} }))])
      .then(([k, v]) => {
        data = k; vmap = v;
        $('status').textContent = `${k.items.length} KEV adds in the last ${k.days} days · CISA catalog ${k.catalog || 'n/a'} · checked ${k.generated.replace('T', ' ').slice(0, 16)} UTC`;
        if (splitTerms($('vendors').value).length) render();
      })
      .catch(() => { $('status').textContent = 'The KEV list could not be loaded right now. Try again in a few minutes.'; });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})(typeof window !== 'undefined' ? window : globalThis);
