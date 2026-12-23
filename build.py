"""Builds the ScoutKit website into out/: the home page and "What is the government buying today?".

    python build.py                      reads the government's public file (about 80 MB)
    python build.py path/to/file.csv     reads a copy
"""
import os
import re
import shutil
import sys
from collections import Counter
from datetime import UTC, date, datetime, timedelta
from html import escape
from pathlib import Path

from odd import odd_ones
from reader import URL, days_left, notices

HERE = Path(__file__).resolve().parent
SITE = os.environ.get('SITE_URL', 'https://scoutkit.tools')
DAYS = 30
STALE_DAYS = 6  # longer than any holiday weekend
STORE = 'https://apify.com/scoutkit/sam-gov-bid-matching'
STAGE = {'Solicitation': 'Taking bids', 'Combined Synopsis/Solicitation': 'Taking bids', 'Presolicitation': 'Coming soon', 'Sources Sought': 'Looking for sellers'}
# Trade, the industry code its notices carry, and its public search.
TRADES = [
    ('Construction', '236', 'construction'), ('IT services', '5415', 'it-services'), ('HVAC and plumbing', '23822', 'hvac-plumbing'),
    ('Facilities maintenance', '56121', 'facilities-maintenance'), ('Janitorial', '56172', 'janitorial'), ('Landscaping', '56173', 'landscaping'),
]


def read(path, today):
    since = (today - timedelta(days=DAYS)).isoformat()
    if path:
        with open(path, 'rb') as file:
            return notices(file, since)
    import httpx

    def lines(answer):
        rest = b''
        for chunk in answer.iter_bytes(1 << 20):
            *whole, rest = (rest + chunk).split(b'\n')
            yield from (line + b'\n' for line in whole)
        yield rest

    with httpx.stream('GET', URL, timeout=60) as answer:
        answer.raise_for_status()
        return notices(lines(answer), since)


def closes(days):
    return 'closes today' if days == 0 else 'closes tomorrow' if days == 1 else f'closes in {days} days'


def nice(name):
    """DEPT OF DEFENSE -> Dept of Defense; "INTERIOR, DEPARTMENT OF THE" -> Department of the Interior."""
    name = re.sub(r'^(.+), (DEPARTMENT OF(?: THE)?|DEPT OF(?: THE)?)$', r'\2 \1', name or 'US government')
    return re.sub(r'\b(Of|The|And|For)\b', lambda word: word.group(0).lower(), name.title()).replace('Dept ', 'Department ') if name.isupper() else name


def facts(rows, now):
    """Everything the page shows, as plain values."""
    open_rows = []
    for row in rows:
        left = days_left(row['due'], now)
        if row['type'] in STAGE and left is not None and left >= 0:
            open_rows.append({**row, 'daysLeft': left})
    newest = max(row['postedOn'][:10] for row in rows)
    day = [row for row in rows if row['postedOn'][:10] == newest]
    trades = [(name, sum(row['naics'].startswith(code) for row in open_rows), f'{STORE}/examples/{search}-government-contracts') for name, code, search in TRADES]
    return {'day': date.fromisoformat(newest), 'posted': len(day), 'open': len(open_rows), 'buyers': Counter(nice(row['department']) for row in day).most_common(5), 'odd': odd_ones(open_rows), 'trades': sorted(trades, key=lambda trade: -trade[1])}


def link(url):
    return escape(url if (url or '').startswith('https://') else 'https://sam.gov/', quote=True)


def fill(values, template):
    return re.sub(r'\{\{(\w+)\}\}', lambda name: values[name.group(1)], template.read_text())


def page(data):
    odd, top = data['odd'], data['buyers'][0][1]
    day = f"{data['day']:%A, %B} {data['day'].day}"
    receipt = ''.join(f"<li><a href='#find-{place}'>{escape(row['find'])}</a><span>{closes(row['daysLeft'])}</span></li>" for place, row in enumerate(odd[:7]))
    cards = ''.join(f"""<article id="find-{place}"><p class="kind">{row['kind']}</p><h3>{escape(row['find'])}</h3><p class="title">{escape(row['title'])}</p><p>{escape(nice(row['department']))}</p>
<p class="when">{STAGE[row['type']]}, {closes(row['daysLeft'])}</p><p class="do"><a href="{link(row['url'])}" rel="noopener">See the notice</a><button type="button" data-i="{place}">Share</button></p></article>""" for place, row in enumerate(odd))
    buyers = ''.join(f'<li><span>{escape(name)}</span><b>{count:,}</b><i style="width:{100 * count / top:.1f}%"></i></li>' for name, count in data['buyers'])
    trades = ''.join(f'<li><a href="{link(url)}"><b>{count}</b> {name}</a></li>' for name, count, url in data['trades'] if count)
    values = {'site': SITE, 'day': day, 'short': f"{data['day']:%b} {data['day'].day}", 'posted': f"{data['posted']:,}", 'open': f"{data['open']:,}", 'receipt': receipt, 'cards': cards, 'buyers': buyers, 'trades': trades, 'store': STORE, 'days': str(DAYS)}
    return fill(values, HERE / 'government.html')


def home_finds(odd):
    return ''.join(f"<li><b>{row['daysLeft']}<i>days left</i></b><div><span>{escape(row['find'])}</span><small>{escape(row['title'])}</small></div></li>" for row in odd[:3])


def main():
    now = datetime.now(UTC)
    data = facts(read(sys.argv[1] if len(sys.argv) > 1 else None, now.date()), now)
    if (now.date() - data['day']).days > STALE_DAYS or len(data['odd']) < 6:
        raise SystemExit(f"Not built: newest notice is from {data['day']}, {len(data['odd'])} strange finds.")
    out = HERE / 'out'
    shutil.copytree(HERE / 'static', out, dirs_exist_ok=True)
    (out / 'government/index.html').write_text(page(data))
    (out / 'index.html').write_text(fill({'site': SITE, 'finds': home_finds(data['odd'])}, HERE / 'home.html'))
    (out / 'CNAME').write_text(SITE.removeprefix('https://') + '\n')
    (out / 'robots.txt').write_text(f'User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n')
    pages = ''.join(f'<url><loc>{SITE}/{path}</loc></url>' for path in ('', 'government/'))
    (out / 'sitemap.xml').write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{pages}</urlset>\n')
    print(f"{data['day']}: {data['posted']} posted, {data['open']} open, finds:")
    for row in data['odd']:
        print('  ', row['kind'], '|', row['title'][:80], '|', row['daysLeft'])
    print(data['buyers'], [(name, count) for name, count, _ in data['trades']])


if __name__ == '__main__':
    main()
