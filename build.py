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

from awards import money, sold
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
SMALL = 250_000
TIME = 17 # days: SAM.gov asks for at least 10 business days
FIRST_PAID = ('construction', 'electrical', 'janitorial', 'landscaping')
FIRST_LOOK = ('janitorial', 'electrical', 'landscaping', 'pest-control')
# The home page headline: "We help cleaners in Ohio win government contracts."
WHO = {'construction': 'builders', 'electrical': 'electricians', 'hvac-plumbing': 'plumbers and HVAC firms', 'roofing': 'roofers', 'janitorial': 'cleaners', 'landscaping': 'landscapers', 'facilities-maintenance': 'building maintenance firms',
       'pest-control': 'pest control firms', 'waste': 'waste haulers', 'security-guards': 'security firms', 'it-services': 'IT firms', 'engineering': 'engineers and surveyors', 'consulting': 'consultants', 'training': 'trainers',
       'healthcare-services': 'health care firms', 'medical-supplies': 'medical suppliers', 'food': 'food suppliers', 'furniture': 'furniture sellers', 'equipment-repair': 'equipment repairers', 'vehicle-repair': 'mechanics', 'trucking': 'truckers'}
PAY = 'https://buy.stripe.com/9B66oH4Aa5Dgexj52L3Ru00'  # the live Stripe payment link, $99 once
KIT_DAYS = 7  # a day to make the kit, and time left to use it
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
    ready = {notice(kit['url']): kit['slug'] for kit in open_kits(now)}
    for job in (job for jobs in trades.values() for job in jobs):
        job['kit'] = kit_path(job, ready)
    return {'day': date.fromisoformat(newest), 'posted': len(day), 'open': len(open_rows), 'buyers': Counter(nice(row['department']) for row in day).most_common(5), 'odd': odd_ones(open_rows), 'trades': trades, 'sold': sold(rows, nice, f'{now.year - 2}{now:-%m-%d}', f'{now:%Y-%m-%d}')}


def notice(url):
    found = re.search(r'/opp/([0-9a-f]{32})/', url or '')
    return found[1] if found else ''


def kit_path(job, ready):
    """Where to get a kit for this job: its own page when made already, or an order page. Empty when there is no time, or nothing to bid on yet."""
    name = notice(job['url'])
    if name in ready:
        return f'/kits/{ready[name]}/'
    return f'/kits/new/?job={name}' if name and not job['stage'] and job['left'] >= KIT_DAYS else ''


def pay(name):
    """The payment page, told which job it is for."""
    return f'{PAY}?client_reference_id={name}' if PAY else '#order'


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
    values = {'site': SITE, 'nav': (HERE / 'nav.html').read_text(), 'day': day, 'short': f"{data['day']:%b} {data['day'].day}", 'posted': f"{data['posted']:,}", 'open': f"{data['open']:,}", 'receipt': receipt, 'cards': cards, 'buyers': buyers, 'trades': trades, 'store': STORE, 'days': str(DAYS)}
    return fill(values, HERE / 'government.html')


def job_item(job):
    meta = ', '.join(filter(None, [job['stage'], job['agency'], job['state'], job['reserved'] and f"for {job['reserved']} only"]))
    return f"""<li data-state="{job['state']}"><a href="{link(job['url'])}"><span class="left{' soon' if job['left'] < 5 else ''}">{job['left']}<small>{'day' if job['left'] == 1 else 'days'} left</small></span><span><b>{escape(job['title'])}</b><span class="meta">{escape(meta)}</span></span></a>{f'<a class="kitlink" href="{job["kit"]}">Get the Bid Kit</a>' if job.get('kit') else ''}</li>"""


def deal_item(deal):
    return f"""<li><a href="{link(deal['url'])}"><b>{escape(deal['title'])}</b><strong>{money(deal['amount'])}</strong><span>{escape(won_by(deal))}</span></a></li>"""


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


def layout(title, description, path, body, here='', kind=''):
    nav = (HERE / 'nav.html').read_text()
    if here:
        nav = nav.replace(f'<a href="{here}">', f'<a href="{here}" aria-current="page">')
    return fill({'title': escape(title), 'description': escape(description), 'path': path, 'site': SITE, 'nav': nav, 'body': body, 'kind': kind}, HERE / 'base.html')


def team_bars(hired):
    return '<ul class="teams">' + ''.join(f'<li><span>{escape(team)}</span><i style="--n:{count / hired[1][0][1]:.3f}">{count}</i></li>' for team, count in hired[1]) + '</ul>' if hired else ''


def shopping(data):
    return ''.join(f"<li>{escape(row['find'])} <span>{row['daysLeft']} day{'s' * (row['daysLeft'] != 1)}</span></li>" for row in data['odd'][:7])


def trade_links(found):
    return ''.join(f'<li><a href="/contracts/{slug}/">{name} <b>{len(found[slug])}</b></a></li>' for slug, name, *_ in TRADES)


def won_by(deal):
    return ', '.join(filter(None, [deal['winner'], deal['agency'], STATES.get(deal['state']), f"{date.fromisoformat(deal['on']):%B %Y}"]))


def small_awards(data):
    """For each trade: the newest contracts a small firm could picture doing, under $250,000. The Defense Department is left out, as in the app."""
    return {slug: [{'title': calm(deal['title']), 'amount': deal['amount'], 'won': '. '.join(filter(None, [deal['agency'], STATES.get(deal['state'], ''), f"{date.fromisoformat(deal['on']):%B %Y}"])), 'on': deal['on'], 'url': deal['url']}
                   for deal in deals if deal['amount'] < SMALL and 'Defense' not in deal['agency']] for slug, deals in data['sold'].items()}


def open_kits(now):
    """Jobs with a Bid Kit that a buyer still has time for: two days or more, soonest first."""
    kits = json.loads((HERE / 'kits.json').read_text())
    return sorted((kit for kit in kits if datetime.fromisoformat(kit['due']) - now > timedelta(days=2)), key=lambda kit: kit['due'])


def kit_items(kits):
    items = ''.join(f"<li><a href=\"/kits/{kit['slug']}/\"><span>{escape(kit['trade'])}</span><b>{escape(kit['title'])}</b><span>{escape(kit['place'])}. Bids due {datetime.fromisoformat(kit['due']):%B} {datetime.fromisoformat(kit['due']).day}.</span></a></li>" for kit in kits)
    return items or '<li><p>Pick any open job and we make its kit.</p></li>'


def kit_page(kit):
    e = escape
    inside = ['A checklist of everything to send back', 'Every date, ready for your calendar', 'The lowest pay allowed, and a price builder that shows where you would lose money', 'Letters and forms, started for you', 'Messages to find a subcontractor, or to become one', 'Easy ways to lose money on this job']
    if kit['questions']:
        inside.insert(3, f"{kit['questions']} questions to ask the government about its paperwork" if kit['questions'] > 1 else 'A question to ask the government about its paperwork')
    yes_no = '<div class="yn"><button type="button" data-a="yes" aria-pressed="false">Yes</button><button type="button" data-a="no" aria-pressed="false">No</button></div>'
    body = fill({
        'title': e(kit['title']), 'where': e(f"{kit['place']}. {kit['agency']}, number {kit['number']}"), 'url': link(kit['url']), 'pay': pay(notice(kit['url'])), 'count': str(len(kit['musts'])),
        'facts': ''.join(f'<div><dt>{e(name)}</dt><dd>{e(value)}</dd></div>' for name, value in kit['facts']),
        'musts': ''.join(f'<li><div><h3>{e(ask)}</h3><p>{e(why)}</p></div>{yes_no}</li>' for ask, why in kit['musts']),
        'short': ''.join(f'<p>{e(line)}</p>' for line in kit['short']),
        'inside': ''.join(f'<li>{e(item)}</li>' for item in inside),
    }, HERE / 'kit.html')
    return layout(f"{kit['title']}: can you win it?", f"Check for free if your company can bid on this government job in {kit['place']}.", f"kits/{kit['slug']}/", body, '/kits/')


PLAIN = {name.upper() for name in STATES.values()} | set('TRIM LAKE WARM PARK ROOF WORK AREA SNOW TREE WITH FROM SITE ROAD CARE BASE FIRE DOOR WALL PUMP BOAT DOCK FOOD MEAT MILK FISH SEED FEED LAND TOWN CITY REAL GATE BATH HOSE TIRE TANK WELL LAWN MOVE NEW'.split())


WHOLE = {'NFH': 'NATIONAL FISH HATCHERY', 'NWR': 'National Wildlife Refuge', 'QTRS': 'QUARTERS'}


def calm(title):
    """Agencies shout some titles in capitals. Short words stay as they are, since many are abbreviations."""
    title = re.sub(r'^(?:\d{4,}\s+(?:[A-Z]{4}\s+)?|SERVICE - |- )|\s*\([A-Z]{2,6}\)|\s+\([^)]*$|[ -]+amended\.?$|\.$', '', title, flags=re.I if 'mended' in title.lower() else 0).strip(' -') or title
    title = re.sub(r'\b(?:NFH|NWR|QTRS)\b', lambda word: WHOLE[word[0]], title)
    if not title.isupper():
        return title
    return re.sub(r"[A-Z']{2,}", lambda word: word[0].lower() if word[0] in ('AND', 'FOR', 'THE', 'OF', 'IN', 'AT', 'TO', 'ON') else word[0].capitalize() if len(word[0]) > 4 or word[0] in PLAIN else word[0], title)


def biddable(job):
    """What the home page shows: open for bids, and not the Defense Department, which the app leaves out."""
    return not job['stage'] and 'Defense' not in job['agency']


def saved_for(job):
    return job['reserved'] and f"Only {'small firms' if job['reserved'] == 'small business' else job['reserved']} can bid"


def home_item(job):
    due = datetime.fromisoformat(job['due'])
    meta = '. '.join(filter(None, [job['agency'], STATES.get(job['state'], ''), saved_for(job)]))
    return f"""<li><a href="{link(job['url'])}"><b>{escape(calm(job['title']))}</b><span>{escape(meta)}</span><time>Due {due:%b} {due.day}</time></a></li>"""


def paid_item(deal):
    return f"""<li><a href="{link(deal['url'])}" target="_blank" rel="noopener"><strong>{money(deal['amount'])}</strong><b>{escape(deal['title'])}</b><span>{escape(deal['won'])}</span></a></li>"""


def home(data):
    trades = {slug: [job for job in jobs if biddable(job)] for slug, jobs in data['trades'].items()}
    every = {job['url']: job for jobs in trades.values() for job in jobs}.values()
    # One from each trade a small firm often starts in, with time for a newcomer to sign up on SAM.gov first.
    first = sorted(filter(None, [next((job for job in trades[slug] if job['left'] >= TIME and job['state'] and job['reserved'] in ('', 'small business')), None) for slug in FIRST_LOOK]), key=lambda job: job['due'])
    first += sorted((job for job in every if job['left'] >= 7 and job['state'] and job['reserved'] in ('', 'small business') and job not in first), key=lambda job: (job['left'] < TIME, not job['reserved'], job['due']))[:max(0, 4 - len(first))]
    awards = small_awards(data)
    month = f"{data['day'] - timedelta(days=30):%Y-%m-%d}"
    lately = {deal['url']: deal for deals in awards.values() for deal in deals if deal['on'] >= month}
    paid = sorted((awards[slug][0] for slug, *_ in TRADES if awards[slug] and awards[slug][0]['on'] >= month and slug in FIRST_PAID), key=lambda deal: deal['amount'])[:4]
    saved = sum(job['reserved'] == 'small business' for job in every)
    used = {job['state'] for job in every if job['state']}
    return fill({
        'site': SITE, 'description': 'Find a government contract that fits your work. We read it, write the bid with you, and check it before you send it.',
        'trades': ''.join(f'<option value="{slug}">{WHO[slug]}</option>' for slug, *_ in TRADES), 'states': ''.join(f'<option value="{code}">{name}</option>' for code, name in STATES.items() if code in used),
        'count': f'{len(every)} open right now. On {saved} of them, only small firms can bid.', 'paid': ''.join(map(paid_item, paid)), 'lately': str(len(lately)), 'next': home_item(first[-1]) if first else '', 'jobs': ''.join(home_item(job) for job in first), 'day': f"{data['day']:%B} {data['day'].day}",
    }, HERE / 'home.html')


def trade_page(data, slug, name, search):
    jobs, past = data['trades'][slug], data['sold'][slug]
    kept, soon = sum(bool(job['reserved']) for job in jobs), sum(job['left'] < 8 for job in jobs)
    summary = f'{len(jobs)} open right now. Only small businesses or other set groups can bid on {kept} of them. {soon} close within a week.' if jobs else 'Nothing open today. New notices arrive every working day.'
    lower = name if name.startswith(('IT', 'HVAC')) else name.lower()
    history = f'<section class="past" id="sold"><div class="in"><h2>What {lower} work sold for</h2><p>The latest awards agencies reported. Amounts are contract totals, and contracts differ in length and size.</p><ul class="deals">{"".join(map(deal_item, past[:10]))}</ul></div></section>' if past else ''
    body = fill({
        'heading': f'{name} government contracts', 'summary': summary, 'day': f"{data['day']:%B} {data['day'].day}", 'jobs': ''.join(map(job_item, jobs)), 'sold': history,
        'filter': f'<form class="pick"><label>Work in <select id="state" aria-label="State"><option value="">any state</option>{state_options(jobs)}</select></label></form>',
        'search': f'{STORE}/examples/{search}' if search else STORE, 'othersTitle': 'Other trades', 'others': ''.join(f'<li><a href="/contracts/{other}/">{label}</a></li>' for other, label, *_ in TRADES if other != slug),
    }, HERE / 'listing.html')
    return layout(f'{name} government contracts open now', f'{len(jobs)} {lower} contracts the US government has open right now, with deadlines, places, links and past prices. Free, updated every day.', f'contracts/{slug}/', body, '/contracts/')


def by_state(data):
    found = {code: [] for code in STATES}
    for slug, name, *_ in TRADES:
        for job in data['trades'][slug]:
            if job['state']:
                found[job['state']].append({**job, 'trade': name})
    return {code: sorted(jobs, key=lambda job: job['left']) for code, jobs in found.items()}


def state_path(code):
    return f"contracts/in-{STATES[code].lower().replace(' ', '-')}/"


def state_page(data, code, jobs, places):
    name = STATES[code]
    top = Counter(job['trade'] for job in jobs).most_common(3)
    summary = f'{len(jobs)} open right now, closing soonest first. ' + ('Most are in ' + ', '.join(trade if trade.startswith(('IT', 'HVAC')) else trade.lower() for trade, _ in top) + '.' if jobs else 'New notices arrive every working day.')
    body = fill({
        'heading': f'Government contracts in {name}', 'summary': summary, 'day': f"{data['day']:%B} {data['day'].day}", 'jobs': ''.join(job_item({**job, 'state': job['trade']}) for job in jobs), 'sold': '', 'filter': '', 'search': STORE,
        'othersTitle': 'Other states', 'others': ''.join(f'<li><a href="/{state_path(other)}">{STATES[other]}</a></li>' for other in places if other != code),
    }, HERE / 'listing.html')
    return layout(f'Government contracts open in {name}', f'{len(jobs)} federal contracts open in {name} right now for 21 trades, with deadlines and links. Free, updated every day.', state_path(code), body, '/contracts/')


def contracts_page(data, places):
    total = sum(map(len, data['trades'].values()))
    states = ''.join(f'<li><a href="/{state_path(code)}">{STATES[code]} <b>{len(jobs)}</b></a></li>' for code, jobs in places.items())
    body = f"""<div class="blue plain"><div class="top"><div class="in"><h1>{total:,} open government contracts</h1><p>Browse by what you do or where you work. Free, and updated every day.</p></div></div></div>
<main id="main" class="places"><div class="in"><section><h2>By trade</h2><div class="trades"><ul>{trade_links(data['trades'])}</ul></div></section><section><h2>By state</h2><p>Many notices don't say where the work is. Those are only in the lists by trade.</p><ul class="states">{states}</ul></section></div></main>"""
    return layout('Open government contracts by trade and state', f'{total:,} federal contracts open right now, by trade and by state, with deadlines and links. Free, updated every day.', 'contracts/', body, '/contracts/')


def pages(data, hired, kits=()):
    """Every page of the site by its address."""
    places = {code: jobs for code, jobs in by_state(data).items() if len(jobs) > 2}
    made = {'': home(data), 'contracts/': contracts_page(data, places), 'government/': page(data)}
    for slug, name, _, search in TRADES:
        made[f'contracts/{slug}/'] = trade_page(data, slug, name, search)
    for code, jobs in places.items():
        made[state_path(code)] = state_page(data, code, jobs, places)
    hire = f'<p style="margin:0 0 14px"><b>{HIRING[0]}, today:</b> {hired[0]} open jobs</p>{team_bars(hired)}' if hired else ''
    made['tools/'] = layout('ScoutKit scouts', 'What each scout looks for, and real examples of what it finds.', 'tools/', fill({'jobs': ''.join(map(job_item, data['trades'][FIRST][:4])), 'hire': hire, 'finds': shopping(data)}, HERE / 'tools.html'), '/tools/')
    made['pricing/'] = layout('ScoutKit pricing', 'A Bid Kit is $99 for one job. Browsing open contracts is free.', 'pricing/', (HERE / 'pricing.html').read_text(), '/pricing/')
    made['kits/'] = layout('Bid Kits for government jobs', 'Pick any open government job. We read the paperwork and send you a kit that tells you how to bid.', 'kits/', fill({'kits': kit_items(kits)}, HERE / 'kits.html'), '/kits/')
    made['kits/new/'] = layout('Get a Bid Kit', 'Order a Bid Kit for one government job.', 'kits/new/', fill({'pay': PAY}, HERE / 'order.html'), '/kits/')
    for kit in kits:
        made[f"kits/{kit['slug']}/"] = kit_page(kit)
    made['help/'] = layout('ScoutKit help', 'What a Bid Kit is, how to get one, and how refunds work.', 'help/', (HERE / 'help.html').read_text())
    made['policies/'] = layout('Refunds and privacy', 'What you get, how refunds work, and what ScoutKit keeps about you.', 'policies/', (HERE / 'policies.html').read_text())
    made['about/'] = layout('About ScoutKit', 'What ScoutKit is, where its information comes from, and what it leaves out.', 'about/', (HERE / 'about.html').read_text(), '/about/')
    return made


def main():
    now = datetime.now(UTC)
    data = facts(read(sys.argv[1] if len(sys.argv) > 1 else None, now.date()), now)
    total = sum(map(len, data['trades'].values()))
    if (now.date() - data['day']).days > STALE_DAYS or len(data['odd']) < 6 or total < 300 or len(data['trades'][FIRST]) < 5:
        raise SystemExit(f"Not built: newest notice is from {data['day']}, {len(data['odd'])} strange finds, {total} trade notices.")
    hired = hiring()
    out = HERE / 'out'
    shutil.copytree(HERE / 'static', out, dirs_exist_ok=True)
    made = pages(data, hired, open_kits(now))
    for path, html in made.items():
        (out / path).mkdir(parents=True, exist_ok=True)
        (out / path / 'index.html').write_text(html)
    (out / 'contracts.json').write_text(json.dumps({slug: [{**{name: value for name, value in job.items() if value and name != 'left'}, 'title': calm(job['title'])} for job in jobs] for slug, jobs in data['trades'].items()}, ensure_ascii=False, separators=(',', ':')))
    (out / 'prices.json').write_text(json.dumps({slug: deals[:4] for slug, deals in small_awards(data).items()}, ensure_ascii=False, separators=(',', ':')))
    (out / 'CNAME').write_text(SITE.removeprefix('https://') + '\n')
    (out / 'robots.txt').write_text(f'User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n')
    links = ''.join(f'<url><loc>{SITE}/{path}</loc><lastmod>{now:%Y-%m-%d}</lastmod></url>' for path in made)
    (out / 'sitemap.xml').write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{links}</urlset>\n')
    print(f"{data['day']}: {data['posted']} posted, {total} trade notices, {[row['find'] for row in data['odd']]}, hiring {hired}")


if __name__ == '__main__':
    main()
