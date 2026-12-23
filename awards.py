"""What similar work was sold for, from the award notices in the same public file."""

import re

from trades import TRADES

LEGAL = r"(?:L\.?L\.?C|INC(?:ORPORATED)?|CORP(?:ORATION)?|COMPANY|CO|LTD|LIMITED|L\.?L\.?P|LP|PLLC|GMBH|JV|JOINT VENTURE)"
NAME = re.compile(rf"^(.{{2,70}}?\b{LEGAL}\b\.?(?:,? {LEGAL}\b\.?)*)", re.I)


def company(text):
    """Only the company name. The file runs it together with a street address, and some winners are people."""
    found = NAME.match(text)
    return found[1].strip(' ,') if found else ''


def sold(rows, nice, since, today):
    """Recent awards for each trade, newest first."""
    found = {slug: {} for slug, *_ in TRADES}
    for row in rows:
        # The General Services Administration's seller list uses round placeholder amounts, not prices of jobs.
        if row['type'] != 'Award Notice' or row['office'] == 'FEDERAL ACQUISITION SERVICE' or not since <= row['awardedOn'] <= today:
            continue
        amount = re.sub(r'[^\d.]', '', row['amount'])
        if not re.fullmatch(r'\d+(\.\d+)?', amount) or float(amount) < 1000 or not row['url'].startswith('https://'):
            continue
        for slug, _, codes, _ in TRADES:
            if row['naics'].startswith(codes):
                key = (row['number'] or row['title'], amount)
                found[slug].setdefault(key, {'title': re.sub(r'^[A-Z0-9]{1,4}--', '', row['title']).strip(), 'amount': float(amount), 'winner': company(row['winner']), 'agency': nice(row['department']), 'on': row['awardedOn'], 'state': row['state'], 'url': row['url']})
    return {slug: sorted(items.values(), key=lambda item: item['on'], reverse=True) for slug, items in found.items()}


def money(amount):
    return f'${amount / 1e6:,.1f} million' if amount >= 999_500 else f'${amount:,.0f}'
