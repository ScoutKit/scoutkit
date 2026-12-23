"""Reads the government's public list of contract notices: one large CSV, newest first."""

import codecs
import csv
import re
from datetime import UTC, datetime

URL = 'https://s3.amazonaws.com/falextracts/Contract%20Opportunities/datagov/ContractOpportunitiesFullCSV.csv'
# Named contact people are in the file too. They are never read into the page.
WANTED = {'title': 'Title', 'type': 'Type', 'noticeId': 'NoticeId', 'department': 'Department/Ind.Agency', 'postedOn': 'PostedDate', 'due': 'ResponseDeadLine', 'naics': 'NaicsCode', 'url': 'Link'}

codecs.register_error('old-encoding', lambda error: (error.object[error.start:error.end].decode('cp1252', 'replace'), error.end))


def notices(lines, since):
    """`lines` are bytes. Stops at the first notice posted before `since`."""
    csv.field_size_limit(10_000_000)
    rows = csv.DictReader((line.decode('utf-8', 'old-encoding') for line in lines), strict=False)
    if missing := set(WANTED.values()) - set(rows.fieldnames or []):
        raise SystemExit(f'The government changed its file: {sorted(missing)} missing.')
    found = []
    for row in rows:
        if not re.match(r'\d{4}-\d\d-\d\d', row['PostedDate'] or ''):
            continue
        if row['PostedDate'][:10] < since:
            break
        found.append({name: (row[column] or '').strip() for name, column in WANTED.items()} | {'postedOn': row['PostedDate'][:10]})
    return found


def days_left(due, now):
    try:
        when = datetime.fromisoformat(due)
    except ValueError:
        return None
    return int((when.replace(tzinfo=when.tzinfo or UTC) - now).total_seconds() // 86400)
