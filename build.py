"""Builds the ScoutKit website into out/: the home page and "What is the government buying today?".

    python build.py                      reads the government's public file (about 80 MB)
    python build.py path/to/file.csv     reads a copy
"""
import json
import os
import re
import shutil
import sys
from collections import Counter
from datetime import UTC, date, datetime, timedelta
from html import escape
from pathlib import Path

from odd import odd_ones
from reader import URL, current, days_left, notices
from trades import STATES, TRADES, listed

HERE = Path(__file__).resolve().parent
SITE = os.environ.get('SITE_URL', 'https://scoutkit.tools')
DAYS = 30
STALE_DAYS = 6  # longer than any holiday weekend
STORE = 'https://apify.com/scoutkit/sam-gov-bid-matching'
STAGE = {'Solicitation': 'Taking bids', 'Combined Synopsis/Solicitation': 'Taking bids', 'Presolicitation': 'Coming soon', 'Sources Sought': 'Looking for sellers'}
FIRST = 'janitorial'
HIRING = ('Ramp', 'https://api.ashbyhq.com/posting-api/job-board/ramp')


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
    open_rows, latest = [], current(rows)
    for row in latest:
        left = days_left(row['due'], now)
        if row['type'] in STAGE and left is not None and left >= 0:
            open_rows.append({**row, 'daysLeft': left})
    newest = max(row['postedOn'][:10] for row in rows)
    day = [row for row in rows if row['postedOn'][:10] == newest]
    trades = listed(latest, nice, now)
    return {'day': date.fromisoformat(newest), 'posted': len(day), 'open': len(open_rows), 'buyers': Counter(nice(row['department']) for row in day).most_common(5), 'odd': odd_ones(open_rows), 'trades': trades}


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
    most = sorted(((len(data['trades'][slug]), name, slug) for slug, name, *_ in TRADES), reverse=True)[:6]
    trades = ''.join(f'<li><a href="/contracts/{slug}/"><b>{count}</b> {name}</a></li>' for count, name, slug in most)
    values = {'site': SITE, 'day': day, 'short': f"{data['day']:%b} {data['day'].day}", 'posted': f"{data['posted']:,}", 'open': f"{data['open']:,}", 'receipt': receipt, 'cards': cards, 'buyers': buyers, 'trades': trades, 'store': STORE, 'days': str(DAYS)}
    return fill(values, HERE / 'government.html')


def job_item(job):
    meta = ', '.join(filter(None, [job['stage'], job['agency'], job['state'], job['reserved'] and f"for {job['reserved']} only"]))
    return f"""<li data-state="{job['state']}"><a href="{link(job['url'])}"><span class="left{' soon' if job['left'] < 5 else ''}">{job['left']}<small>{'day' if job['left'] == 1 else 'days'} left</small></span><span><b>{escape(job['title'])}</b><span class="meta">{escape(meta)}</span></span></a></li>"""


def state_options(jobs):
    have = {job['state'] for job in jobs}
    return ''.join(f'<option value="{code}">{name}</option>' for code, name in STATES.items() if code in have)


def hiring():
    """Open jobs by team at one well-known company, or None if its board can't be read."""
    import httpx
    try:
        jobs = httpx.get(HIRING[1], timeout=30).raise_for_status().json()['jobs']
        teams = Counter(job['department'] for job in jobs if job.get('department')).most_common(7)
    except (httpx.HTTPError, ValueError, KeyError):
        return None
    return (len(jobs), teams) if len(teams) > 2 else None


def home(data, hired):
    found, first = data['trades'], data['trades'][FIRST]
    title, teams = 'See who your competitors are hiring', ''
    if hired:
        title = f'{HIRING[0]} has {hired[0]} open jobs. {hired[1][0][1]} are in {hired[1][0][0].lower()}.'
        teams = '<ul class="teams">' + ''.join(f'<li><span>{escape(team)}</span><i style="--n:{count / hired[1][0][1]:.3f}">{count}</i></li>' for team, count in hired[1]) + '</ul>'
    return fill({
        'site': SITE, 'first': FIRST, 'total': f'{sum(map(len, found.values())):,}', 'firstCount': f'Janitorial: {len(first)} open', 'firstJobs': ''.join(map(job_item, first[:6])),
        'tradeOptions': ''.join(f'<option value="{slug}"{" selected" if slug == FIRST else ""}>{name}</option>' for slug, name, *_ in TRADES if found[slug]),
        'stateOptions': state_options([job for jobs in found.values() for job in jobs]),
        'trades': ''.join(f'<li><a href="/contracts/{slug}/">{name} <b>{len(found[slug])}</b></a></li>' for slug, name, *_ in TRADES),
        'hireTitle': escape(title), 'hireTeams': teams, 'finds': ''.join(f"<li>{escape(row['find'])} <span>{row['daysLeft']} day{'s' * (row['daysLeft'] != 1)}</span></li>" for row in data['odd'][:7]),
    }, HERE / 'home.html')


def trade_page(data, slug, name, search):
    jobs = data['trades'][slug]
    kept, soon = sum(bool(job['reserved']) for job in jobs), sum(job['left'] < 8 for job in jobs)
    summary = f'{len(jobs)} open right now. Only small businesses or other set groups can bid on {kept} of them. {soon} close within a week.' if jobs else 'Nothing open today. New notices arrive every working day.'
    lower = name if name.startswith(('IT', 'HVAC')) else name.lower()
    return fill({
        'site': SITE, 'slug': slug, 'name': name, 'lower': lower, 'count': str(len(jobs)), 'summary': summary, 'day': f"{data['day']:%B} {data['day'].day}", 'stateOptions': state_options(jobs), 'jobs': ''.join(map(job_item, jobs)),
        'search': f'{STORE}/examples/{search}' if search else STORE, 'others': ''.join(f'<li><a href="/contracts/{other}/">{label}</a></li>' for other, label, *_ in TRADES if other != slug),
    }, HERE / 'trade.html')


def main():
    now = datetime.now(UTC)
    data = facts(read(sys.argv[1] if len(sys.argv) > 1 else None, now.date()), now)
    total = sum(map(len, data['trades'].values()))
    if (now.date() - data['day']).days > STALE_DAYS or len(data['odd']) < 6 or total < 300 or len(data['trades'][FIRST]) < 5:
        raise SystemExit(f"Not built: newest notice is from {data['day']}, {len(data['odd'])} strange finds, {total} trade notices.")
    hired = hiring()
    out = HERE / 'out'
    shutil.copytree(HERE / 'static', out, dirs_exist_ok=True)
    (out / 'government/index.html').write_text(page(data))
    (out / 'index.html').write_text(home(data, hired))
    (out / 'contracts.json').write_text(json.dumps({slug: [{name: value for name, value in job.items() if value and name != 'left'} for job in jobs] for slug, jobs in data['trades'].items()}, ensure_ascii=False, separators=(',', ':')))
    for slug, name, _, search in TRADES:
        (out / 'contracts' / slug).mkdir(parents=True, exist_ok=True)
        (out / 'contracts' / slug / 'index.html').write_text(trade_page(data, slug, name, search))
    (out / 'CNAME').write_text(SITE.removeprefix('https://') + '\n')
    (out / 'robots.txt').write_text(f'User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n')
    pages = ''.join(f'<url><loc>{SITE}/{path}</loc><lastmod>{now:%Y-%m-%d}</lastmod></url>' for path in ('', 'government/', *(f'contracts/{slug}/' for slug, *_ in TRADES)))
    (out / 'sitemap.xml').write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{pages}</urlset>\n')
    print(f"{data['day']}: {data['posted']} posted, {total} trade notices, {[row['find'] for row in data['odd']]}, hiring {hired}")


if __name__ == '__main__':
    main()
