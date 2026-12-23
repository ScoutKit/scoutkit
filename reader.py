"""Reads the government's public list of contract notices: one large CSV, newest first."""

import codecs
import csv
import re
from datetime import UTC, datetime

URL = 'https://s3.amazonaws.com/falextracts/Contract%20Opportunities/datagov/ContractOpportunitiesFullCSV.csv'
# Named contact people are in the file too. They are never read into the page.
WANTED = {'title': 'Title', 'type': 'Type', 'noticeId': 'NoticeId', 'number': 'Sol#', 'department': 'Department/Ind.Agency', 'postedOn': 'PostedDate', 'due': 'ResponseDeadLine', 'naics': 'NaicsCode', 'url': 'Link', 'setAside': 'SetASide', 'popState': 'PopState', 'popZip': 'PopZip', 'popCountry': 'PopCountry', 'office': 'Sub-Tier', 'winner': 'Awardee', 'amount': 'Award$', 'awardedOn': 'AwardDate'}
# First three digits of a ZIP code. Many notices give a ZIP but no state.
ZIPS = '''AL 350-369 AK 995-999 AZ 850-865 AR 716-729 CA 900-961 CO 800-816 CT 060-069 DE 197-199 DC 200-200 DC 202-205 FL 320-349 GA 300-319 GA 398-399 HI 967-968 ID 832-838 IL 600-629 IN 460-479 IA 500-528
KS 660-679 KY 400-427 LA 700-714 ME 039-049 MD 206-219 MA 010-027 MA 055-055 MI 480-499 MN 550-567 MS 386-397 MO 630-658 MT 590-599 NE 680-693 NV 889-898 NH 030-038 NJ 070-089 NM 870-884 NY 100-149 NY 005-005 NY 063-063
NC 270-289 ND 580-588 OH 430-459 OK 730-732 OK 734-749 OR 970-979 PA 150-196 PR 006-007 PR 009-009 RI 028-029 SC 290-299 SD 570-577 TN 370-385 TX 750-799 TX 733-733 TX 885-885 UT 840-847 VT 050-054 VT 056-059 VI 008-008 VA 201-201 VA 220-246 WA 980-994 WV 247-268 WI 530-549 WY 820-831 GU 969-969'''.split()
ZIPS = {f'{n:03}': state for state, span in zip(ZIPS[::2], ZIPS[1::2], strict=True) for n in range(int(span[:3]), int(span[4:]) + 1)}

SAYS_WHERE_IT_STANDS = {'Solicitation', 'Combined Synopsis/Solicitation', 'Presolicitation', 'Sources Sought', 'Award Notice'}

codecs.register_error('old-encoding', lambda error: (error.object[error.start:error.end].decode('cp1252', 'replace'), error.end))


def state_of(item):
    if item['popCountry'] not in ('', 'USA'):
        return ''
    return item['popState'] or (ZIPS.get(item['popZip'][:3], '') if re.match(r'\d{5}', item['popZip']) else '')


def notices(lines, since):
    """`lines` are bytes. Notices posted since a day, and all awards, however old."""
    csv.field_size_limit(10_000_000)
    rows = csv.DictReader((line.decode('utf-8', 'old-encoding') for line in lines), strict=False)
    if missing := set(WANTED.values()) - set(rows.fieldnames or []):
        raise SystemExit(f'The government changed its file: {sorted(missing)} missing.')
    found = []
    for row in rows:
        if not re.match(r'\d{4}-\d\d-\d\d', row['PostedDate'] or ''):
            continue
        if row['PostedDate'][:10] < since and row['Type'] != 'Award Notice':
            continue
        item = {name: (row[column] or '').strip() for name, column in WANTED.items()} | {'postedOn': row['PostedDate'][:10], 'postedAt': row['PostedDate'], 'awardedOn': (row['AwardDate'] or '')[:10]}
        found.append({**item, 'state': state_of(item)})
    return found


def current(rows):
    """The newest notice for each contract. Agencies post a new one for every change, and one more when it is awarded."""
    newest = {}
    for row in sorted(rows, key=lambda row: row['postedAt'], reverse=True):
        if row['type'] in SAYS_WHERE_IT_STANDS:
            number = row['number'].lower()
            newest.setdefault(number if re.search(r'\d{3}', number) else row['title'].lower(), row)
    return list(newest.values())


def days_left(due, now):
    try:
        when = datetime.fromisoformat(due)
    except ValueError:
        return None
    return int((when.replace(tzinfo=when.tzinfo or UTC) - now).total_seconds() // 86400)
