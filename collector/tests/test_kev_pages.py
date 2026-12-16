import os, sys, json, tempfile, unittest
from datetime import datetime, timezone
import xml.dom.minidom as minidom

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.dirname(HERE))
import kev_pages  # noqa: E402

KEV = {'generated': '2026-12-14T07:00:00Z', 'days': 90, 'catalog': '2026.12.12', 'items': [
    {'id': 'CVE-2026-1', 'vendor': 'Fortinet', 'product': 'FortiOS', 'name': 'Fortinet FortiOS <script>x</script>', 'key': 'fortinet', 'added': '2026-12-10', 'due': '2026-12-31', 'ransomware': True},
    {'id': 'CVE-2026-2', 'vendor': 'Palo Alto Networks', 'product': 'PAN-OS', 'name': 'PAN-OS bug', 'key': 'paloalto', 'added': '2026-12-01', 'due': '2026-12-22', 'ransomware': False},
    {'id': 'CVE-2026-3', 'vendor': 'Acme', 'product': 'Widget', 'name': 'Acme bug', 'key': None, 'added': '2026-11-20', 'due': None, 'ransomware': False}]}


class TestKevPages(unittest.TestCase):
    def site(self, kev):
        d = tempfile.mkdtemp()
        os.makedirs(os.path.join(d, 'data')); os.makedirs(os.path.join(d, 'pro'))
        if kev is not None:
            json.dump(kev, open(os.path.join(d, 'data', 'kev.json'), 'w'))
        return d, kev_pages.build(d, datetime(2026, 12, 14, tzinfo=timezone.utc))

    def page(self, d, slug):
        return open(os.path.join(d, 'pro', 'kev', f'{slug}.html'), encoding='utf-8').read()

    def test_counts_match_cisa_vendor_names(self):
        d, counts = self.site(KEV)
        c = {s: n for s, _, n in counts}
        self.assertEqual((c['fortinet'], c['palo-alto-networks'], c['cisco']), (1, 1, 0))
        self.assertEqual(len(counts), len(kev_pages.PAGES))

    def test_rows_escaped_and_tagged(self):
        d, _ = self.site(KEV)
        p = self.page(d, 'fortinet')
        self.assertIn('&lt;script&gt;', p); self.assertNotIn('<script>x', p)
        self.assertIn('ransomware</span>', p)
        self.assertIn('kev-check.html?v=fortinet&amp;d=90', p)
        self.assertIn('1 Fortinet KEV addition in 90 days', p)

    def test_empty_vendor_says_so(self):
        d, _ = self.site(KEV)
        p = self.page(d, 'cisco')
        self.assertIn('No Cisco KEV additions in the last 90 days', p)
        self.assertIn('content="noindex"', p)
        self.assertNotIn('noindex', self.page(d, 'fortinet'))

    def test_missing_kev_still_writes_pages(self):
        d, counts = self.site(None)
        self.assertIn('could not be loaded', self.page(d, 'fortinet'))
        self.assertTrue(all(n == 0 for _, _, n in counts))

    def test_sitemap_valid_and_complete(self):
        d, _ = self.site(KEV)
        doc = minidom.parse(os.path.join(d, 'pro', 'sitemap.xml'))
        locs = [n.firstChild.data for n in doc.getElementsByTagName('loc')]
        self.assertIn(kev_pages.BASE + 'kev-check.html', locs)
        self.assertIn(kev_pages.BASE + 'kev/fortinet.html', locs)
        self.assertEqual(len(locs), len(set(locs)))
        self.assertNotIn(kev_pages.BASE + 'kev/cisco.html', locs)
        self.assertEqual(len(locs), len(kev_pages.STATIC) + 1 + 2)


if __name__ == '__main__':
    unittest.main()
