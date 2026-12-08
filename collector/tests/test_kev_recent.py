import os, sys, unittest
from datetime import timedelta

HERE = os.path.dirname(__file__)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
from test_collect import NOW, VMAP, Fetcher, base_routes  # noqa: E402
from vigil_collect import run  # noqa: E402

day = lambda n: (NOW - timedelta(days=n)).date().isoformat()


def feed(*rows):
    return {'catalogVersion': '2026.11.13', 'dateReleased': '2026-11-13T15:00:00.000Z',
            'vulnerabilities': [{'cveID': c, 'vendorProject': v, 'product': p, 'vulnerabilityName': f'{v} {p} bug', 'dateAdded': d,
                                 'dueDate': d, 'knownRansomwareCampaignUse': r} for c, v, p, d, r in rows]}


class TestKevRecent(unittest.TestCase):
    def go(self, routes, fail=()):
        extras = {}
        run(NOW, {}, Fetcher(routes, fail), VMAP, sleep=lambda s: None, extras=extras)
        return extras

    def test_keeps_last_90_days_newest_first(self):
        k = self.go(base_routes(known_exploited=feed(
            ('CVE-2026-1', 'Fortinet', 'FortiOS', day(1), 'Known'),
            ('CVE-2026-2', 'Acme Widgets', 'Widget', day(89), 'Unknown'),
            ('CVE-2020-3', 'Fortinet', 'FortiOS', day(91), 'Unknown'))))['kev']
        self.assertEqual([i['id'] for i in k['items']], ['CVE-2026-1', 'CVE-2026-2'])
        self.assertEqual(k['catalog'], '2026.11.13')
        self.assertEqual(k['days'], 90)

    def test_keeps_cisa_names_and_maps_vendor_key(self):
        i = self.go(base_routes(known_exploited=feed(('CVE-2026-1', 'Fortinet', 'FortiOS', day(2), 'Known'))))['kev']['items'][0]
        self.assertEqual((i['vendor'], i['product'], i['key'], i['ransomware'], i['added']), ('Fortinet', 'FortiOS', 'fortinet', True, day(2)))

    def test_unknown_vendor_still_listed(self):
        i = self.go(base_routes(known_exploited=feed(('CVE-2026-2', 'Acme Widgets', 'Widget', day(3), 'Unknown'))))['kev']['items'][0]
        self.assertIsNone(i['key'])
        self.assertFalse(i['ransomware'])

    def test_kev_failure_writes_nothing(self):
        self.assertNotIn('kev', self.go(base_routes(), fail=('known_exploited',)))

    def test_run_without_extras_unchanged(self):
        out = run(NOW, {}, Fetcher(base_routes(known_exploited=feed(('CVE-2026-1', 'Fortinet', 'FortiOS', day(1), 'Known')))), VMAP, sleep=lambda s: None)
        self.assertEqual(set(out), {'generated', 'last_run', 'sources', 'advisories'})


if __name__ == '__main__':
    unittest.main()
