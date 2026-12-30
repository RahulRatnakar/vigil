"""Static per-vendor KEV pages for search: site/pro/kev/<slug>.html plus an index, rebuilt every collect run
from site/data/kev.json (CISA KEV adds in the last 90 days). Also rewrites site/pro/sitemap.xml with them.
Public data only. Never fails the run: a missing or broken kev.json gives pages that say the list is unavailable."""
import html, json, os, sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, '..', 'site')
BASE = 'https://rahulratnakar.github.io/vigil/pro/'

# slug, display name, CISA vendorProject names (lower case), Vigil vendor key for the checker prefill (or None)
PAGES = [
    ('fortinet', 'Fortinet', ['fortinet'], 'fortinet'),
    ('cisco', 'Cisco', ['cisco'], 'cisco'),
    ('citrix', 'Citrix', ['citrix'], None),
    ('palo-alto-networks', 'Palo Alto Networks', ['palo alto networks'], 'paloalto'),
    ('sonicwall', 'SonicWall', ['sonicwall'], 'sonicwall'),
    ('ubiquiti', 'Ubiquiti', ['ubiquiti'], 'ubiquiti'),
    ('microsoft', 'Microsoft', ['microsoft'], 'microsoft'),
    ('vmware', 'VMware', ['vmware', 'broadcom'], 'vmware'),
    ('ivanti', 'Ivanti', ['ivanti'], None),
    ('connectwise', 'ConnectWise', ['connectwise'], None),
    ('n-able', 'N-able', ['n-able', 'solarwinds n-able'], None),
    ('mikrotik', 'MikroTik', ['mikrotik'], 'mikrotik'),
    ('synology', 'Synology', ['synology'], 'synology'),
    ('watchguard', 'WatchGuard', ['watchguard'], 'watchguard'),
    ('sophos', 'Sophos', ['sophos'], 'sophos'),
    ('qnap', 'QNAP', ['qnap'], 'qnap'),
    ('barracuda', 'Barracuda', ['barracuda networks', 'barracuda'], None),
    ('check-point', 'Check Point', ['check point'], None),
    ('f5', 'F5', ['f5'], None),
    ('acronis', 'Acronis', ['acronis'], None),
    ('hpe', 'HPE', ['hewlett packard enterprise (hpe)', 'hpe', 'hewlett packard enterprise'], 'hpe'),
    # 2026-12-30: vendors MSPs run that had KEV adds in the last 90 days but no page
    ('mitel', 'Mitel', ['mitel'], None),
    ('veeam', 'Veeam', ['veeam'], None),
    ('apple', 'Apple', ['apple'], None),
    ('google', 'Google', ['google'], None),
    ('adobe', 'Adobe', ['adobe'], None),
    ('zyxel', 'Zyxel', ['zyxel'], None),
    ('beyondtrust', 'BeyondTrust', ['beyondtrust'], None),
    ('atlassian', 'Atlassian', ['atlassian'], None),
    ('ahsay', 'Ahsay', ['ahsay'], None),
]
STATIC = ['', 'kev-alerts.html', 'kev-check.html', 'setup.html', 'terms.html', 'privacy.html', 'refund.html']

e = lambda s: html.escape(str(s or ''), quote=True)


def load(path):
    try:
        with open(path, encoding='utf-8') as f:
            d = json.load(f)
        return d if isinstance(d, dict) and isinstance(d.get('items'), list) else None
    except (OSError, ValueError):
        return None


def rows_for(kev, names):
    return [i for i in kev['items'] if str(i.get('vendor', '')).strip().lower() in names] if kev else []


def head(title, desc, path, index=True):
    robots = '' if index else '\n<meta name="robots" content="noindex">'
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{BASE}{path}">{robots}
<link rel="stylesheet" href="../style.css">
<style>
.kev{{width:100%;border-collapse:collapse;background:var(--panel);border:1px solid var(--line);border-radius:12px;overflow:hidden;font-size:.95rem}}
.kev th,.kev td{{text-align:left;padding:10px 12px;border-top:1px solid var(--line);vertical-align:top}}
.kev thead th{{border-top:0;background:#eef3f7}}
.kev td:nth-child(1),.kev td:nth-child(4),.kev td:nth-child(5){{white-space:nowrap}}
.tablewrap{{overflow-x:auto;-webkit-overflow-scrolling:touch}}
.tag{{display:inline-block;font-size:.75rem;font-weight:600;padding:1px 6px;border-radius:6px;background:#fde2e2;color:#9b1c1c}}
.vlist{{columns:2;max-width:560px;padding-left:18px}}
article p{{max-width:720px}}
</style>
</head>
<body>
<header>
  <a class="logo" href="../index.html">VIGIL<span>PRO</span></a>
  <nav><a href="../kev-check.html">Free KEV check</a><a href="../index.html#msp">For MSPs</a><a href="../index.html#pricing">Pricing</a></nav>
</header>
<main>
<article>
'''


FOOT = '''</article>
</main>
<footer>
  <p><a href="../index.html">Vigil Pro</a><a href="../terms.html">Terms of Service</a><a href="../privacy.html">Privacy Policy</a><a href="mailto:vigilpro.support@gmail.com">Contact: vigilpro.support@gmail.com</a></p>
  <p>Vigil Pro is run by Rahul Ratnakar, an individual seller based in India. Not affiliated with CISA or any vendor named here.</p>
</footer>
</body>
</html>
'''


def table(rows):
    out = ['<div class="tablewrap"><table class="kev"><thead><tr><th>CVE</th><th>Product</th><th>What it is</th><th>Added to KEV</th><th>CISA due date</th></tr></thead><tbody>']
    for r in rows:
        cve = e(r['id'])
        tag = ' <span class="tag">ransomware</span>' if r.get('ransomware') else ''
        out.append(f'<tr><td><a href="https://nvd.nist.gov/vuln/detail/{cve}" rel="nofollow">{cve}</a>{tag}</td><td>{e(r.get("product"))}</td>'
                   f'<td>{e(r.get("name"))}</td><td>{e(r.get("added"))}</td><td>{e(r.get("due") or "")}</td></tr>')
    out.append('</tbody></table></div>')
    return '\n'.join(out)


def vendor_page(slug, name, rows, kev, key):
    days = kev.get('days', 90) if kev else 90
    n = len(rows)
    title = f'{name} actively exploited vulnerabilities (CISA KEV), last {days} days · Vigil Pro'
    if kev is None:
        desc = f'{name} vulnerabilities on CISA\'s Known Exploited Vulnerabilities list. The list is being refreshed; check back shortly.'
    elif n:
        desc = f'{n} {name} vulnerabilit{"y" if n == 1 else "ies"} added to CISA\'s Known Exploited Vulnerabilities (KEV) list in the last {days} days, newest first, with CISA due dates. Rebuilt every 15 minutes.'
    else:
        desc = f'No {name} vulnerabilities were added to CISA\'s Known Exploited Vulnerabilities (KEV) list in the last {days} days. Rebuilt every 15 minutes from CISA\'s public feed.'
    check = f'../kev-check.html?v={key}&amp;d=90' if key else '../kev-check.html'
    # a page with no rows is thin content for search: keep it for visitors, keep it out of the index
    body = [head(title, desc, f'kev/{slug}.html', index=n > 0),
            f'  <div class="hero">\n    <h1>{e(name)} vulnerabilities being exploited right now</h1>',
            f'    <p>Every {e(name)} entry that CISA added to its Known Exploited Vulnerabilities (KEV) catalog in the last {days} days, newest first. '
            'KEV only lists bugs with reliable evidence of exploitation in the wild, so each row here is a "patch this now" item for anyone running that product.</p>\n  </div>',
            '  <section>']
    if kev is None:
        body.append('    <p>The KEV list could not be loaded on this refresh. It is rebuilt every 15 minutes; please check back shortly, or see CISA\'s catalog directly.</p>')
    elif n:
        body.append(f'    <h2>{n} {e(name)} KEV addition{"" if n == 1 else "s"} in {days} days</h2>')
        body.append(table(rows))
    else:
        body.append(f'    <h2>No {e(name)} KEV additions in the last {days} days</h2>\n    <p>Quiet periods end without warning. Older {e(name)} entries stay on CISA\'s full catalog.</p>')
    gen = e(str((kev or {}).get('generated', '')).replace('T', ' ')[:16])
    body.append(f'    <p class="note">Rebuilt every 15 minutes from CISA\'s public KEV feed{f" (catalog version {e(kev.get("catalog"))})" if kev and kev.get("catalog") else ""}. Last rebuilt {gen or "unknown"} UTC. '
                'A row means the product has an exploited bug; it does not mean your version is affected. Check the vendor advisory for fixed versions. '
                '"Ransomware" marks entries CISA lists as known to be used in ransomware campaigns.</p>\n  </section>')
    body.append(f'''  <section>
    <h2>Check all your vendors at once</h2>
    <p>The free <a href="{check}">KEV exposure check</a> takes the list of vendors you run, or your clients run, and shows every KEV addition for them in the last 30 or 90 days. No signup; the list stays in your browser.</p>
    <a class="btn" href="{check}">Run the free check</a>
  </section>
  <section>
    <h2>Get told the day it happens</h2>
    <p>Vigil Pro watches KEV, the CVE List and vendor feeds every 15 minutes and posts one alert to your Slack, Microsoft Teams, Discord or Telegram when an advisory hits a vendor on your list. On the MSP plan each client gets its own vendor list and channel.</p>
    <a class="btn" href="../index.html#pricing">See plans: 14-day free trial</a><a class="btn ghost" href="index.html">Other vendors</a>
  </section>
''')
    body.append(FOOT)
    return '\n'.join(body)


def index_page(kev, counts):
    days = kev.get('days', 90) if kev else 90
    title = f'Actively exploited vulnerabilities by vendor (CISA KEV), last {days} days · Vigil Pro'
    desc = f'CISA Known Exploited Vulnerabilities added in the last {days} days for Fortinet, Cisco, Citrix, Palo Alto, SonicWall, Microsoft and other vendors IT teams and MSPs run. Rebuilt every 15 minutes.'
    items = '\n'.join(f'      <li><a href="{s}.html">{e(n)}</a> ({c})</li>' for s, n, c in sorted(counts, key=lambda x: (-x[2], x[1])))
    total = len(kev['items']) if kev else None
    lead = f'CISA added {total} entries to KEV in the last {days} days across all vendors.' if total is not None else 'The KEV list is being refreshed.'
    return '\n'.join([head(title, desc, 'kev/'),
                      f'  <div class="hero">\n    <h1>Actively exploited vulnerabilities by vendor</h1>\n    <p>{lead} Pick a vendor to see its entries, newest first. Counts are KEV additions in the last {days} days.</p>\n  </div>',
                      f'  <section>\n    <ul class="vlist">\n{items}\n    </ul>\n    <p>Not listed? The <a href="../kev-check.html">free KEV exposure check</a> matches any vendor or product name.</p>\n  </section>',
                      FOOT])


def sitemap(slugs, lastmod):
    urls = [f'  <url><loc>{BASE}{p}</loc></url>' for p in STATIC]
    urls += [f'  <url><loc>{BASE}kev/</loc><lastmod>{lastmod}</lastmod></url>']
    urls += [f'  <url><loc>{BASE}kev/{s}.html</loc><lastmod>{lastmod}</lastmod></url>' for s in slugs]
    return '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + '\n'.join(urls) + '\n</urlset>\n'


def build(site=SITE, now=None):
    now = now or datetime.now(timezone.utc)
    kev = load(os.path.join(site, 'data', 'kev.json'))
    out = os.path.join(site, 'pro', 'kev')
    os.makedirs(out, exist_ok=True)
    counts = []
    for slug, name, names, key in PAGES:
        rows = rows_for(kev, set(names))
        counts.append((slug, name, len(rows)))
        with open(os.path.join(out, f'{slug}.html'), 'w', encoding='utf-8') as f:
            f.write(vendor_page(slug, name, rows, kev, key))
    with open(os.path.join(out, 'index.html'), 'w', encoding='utf-8') as f:
        f.write(index_page(kev, counts))
    lastmod = str((kev or {}).get('generated') or now.isoformat())[:10]
    with open(os.path.join(site, 'pro', 'sitemap.xml'), 'w', encoding='utf-8') as f:
        f.write(sitemap([s for s, _, c in counts if c], lastmod))
    return counts


if __name__ == '__main__':
    try:
        for slug, _, c in build():
            print(f'kev/{slug}.html: {c}')
    except Exception as ex:          # never break the deploy over the SEO pages
        print(f'kev_pages skipped: {type(ex).__name__}: {ex}')
    sys.exit(0)
