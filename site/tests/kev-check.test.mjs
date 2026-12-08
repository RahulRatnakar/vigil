import test from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { readFileSync } from 'node:fs';
const require = createRequire(import.meta.url);
const K = require('../pro/kev-check.js');
const vmap = JSON.parse(readFileSync(new URL('../../collector/vendors.json', import.meta.url)));
const NOW = Date.parse('2026-12-08T00:00:00Z');
const items = [
  { id: 'CVE-1', vendor: 'Fortinet', product: 'FortiOS', key: 'fortinet', added: '2026-12-01' },
  { id: 'CVE-2', vendor: 'ConnectWise', product: 'ScreenConnect', key: null, added: '2026-10-20' },
  { id: 'CVE-3', vendor: 'N-able', product: 'MailAssure', key: null, added: '2026-11-23' },
  { id: 'CVE-4', vendor: 'Microsoft', product: 'Windows', key: 'microsoft', added: '2026-08-01' },
];
const hits = (terms, days = 90) => K.check(items, terms, vmap, days, NOW).map((r) => r.hits.map((h) => h.id));

test('alias maps to vendor key', () => assert.deepEqual(hits(['FortiGate']), [['CVE-1']]));
test('free-text vendor and product match', () => assert.deepEqual(hits(['connectwise', 'ScreenConnect', 'n-able']), [['CVE-2'], ['CVE-2'], ['CVE-3']]));
test('window filters by date CISA added it', () => {
  assert.deepEqual(hits(['ConnectWise'], 30), [[]]);
  assert.deepEqual(hits(['Microsoft'], 90), [[]]);
});
test('partial words do not match', () => assert.deepEqual(hits(['forti', 'connect']), [[], []]));
test('splitTerms dedupes and trims', () => assert.deepEqual(K.splitTerms(' Fortinet,fortinet\nVeeam;; ,x'), ['Fortinet', 'Veeam']));
