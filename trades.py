"""Which open notices belong to which trade, by the industry (NAICS) codes the agencies give them."""

import re

from reader import days_left

STAGE = {'Solicitation': '', 'Combined Synopsis/Solicitation': '', 'Presolicitation': 'Coming soon', 'Sources Sought': 'Looking for sellers'}
# Address, name, code beginnings, ready-made search on Apify if there is one.
TRADES = [
    ('construction', 'Construction', ('236', '237'), 'construction-government-contracts'),
    ('electrical', 'Electrical', ('23821',), None),
    ('hvac-plumbing', 'HVAC and plumbing', ('23822',), 'hvac-plumbing-government-contracts'),
    ('roofing', 'Roofing', ('23816',), None),
    ('janitorial', 'Janitorial', ('56172',), 'janitorial-government-contracts'),
    ('landscaping', 'Landscaping', ('56173',), 'landscaping-government-contracts'),
    ('facilities-maintenance', 'Facilities maintenance', ('56121',), 'facilities-maintenance-government-contracts'),
    ('pest-control', 'Pest control', ('56171',), None),
    ('waste', 'Waste and cleanup', ('562',), None),
    ('security-guards', 'Security guards', ('56161',), None),
    ('it-services', 'IT services', ('5415',), 'it-services-government-contracts'),
    ('engineering', 'Engineering and surveying', ('5413',), None),
    ('consulting', 'Consulting', ('5416',), None),
    ('training', 'Training', ('611',), None),
    ('healthcare-services', 'Healthcare services', ('621',), None),
    ('medical-supplies', 'Medical supplies', ('3391',), None),
    ('food', 'Food and catering', ('311', '4244', '7223'), None),
    ('furniture', 'Furniture', ('337',), None),
    ('equipment-repair', 'Equipment repair', ('8112', '8113'), None),
    ('vehicle-repair', 'Vehicle repair', ('8111',), None),
    ('trucking', 'Trucking', ('484',), None),
]
STATES = dict(item.replace('_', ' ').split(':') for item in """AL:Alabama AK:Alaska AZ:Arizona AR:Arkansas CA:California CO:Colorado CT:Connecticut DE:Delaware DC:Washington_DC FL:Florida GA:Georgia HI:Hawaii ID:Idaho IL:Illinois IN:Indiana IA:Iowa KS:Kansas
KY:Kentucky LA:Louisiana ME:Maine MD:Maryland MA:Massachusetts MI:Michigan MN:Minnesota MS:Mississippi MO:Missouri MT:Montana NE:Nebraska NV:Nevada NH:New_Hampshire NJ:New_Jersey NM:New_Mexico NY:New_York
NC:North_Carolina ND:North_Dakota OH:Ohio OK:Oklahoma OR:Oregon PA:Pennsylvania PR:Puerto_Rico RI:Rhode_Island SC:South_Carolina SD:South_Dakota TN:Tennessee TX:Texas UT:Utah VT:Vermont VA:Virginia WA:Washington
WV:West_Virginia WI:Wisconsin WY:Wyoming GU:Guam VI:US_Virgin_Islands""".split())
RESERVED = [('service-disabled', 'service-disabled veterans'), ('veteran', 'veterans'), ('8(a)', '8(a) firms'), ('hubzone', 'HUBZone firms'), ('women', 'women-owned firms'), ('indian', 'Native-owned firms'), ('small business', 'small business')]


def reserved(text):
    return next((label for word, label in RESERVED if word in text.lower()), '')


def listed(rows, nice, now):
    """Open notices for each trade, soonest deadline first, each title once."""
    found = {slug: [] for slug, *_ in TRADES}
    for row in rows:
        left = days_left(row['due'], now)
        if row['type'] not in STAGE or left is None or left < 1 or not row['url'].startswith('https://'):
            continue
        for slug, _, codes, _ in TRADES:
            if row['naics'].startswith(codes):
                found[slug].append({
                    # Agencies put a supply code in front of some titles.
                    'title': re.sub(r'^[A-Z0-9]{1,4}--', '', row['title']).strip(), 'agency': nice(row['department']), 'state': row['state'] if row['state'] in STATES else '',
                    'reserved': reserved(row['setAside']), 'stage': STAGE[row['type']], 'due': row['due'], 'left': left, 'url': row['url'],
                })
    for slug, items in found.items():
        unique = {(item['title'].lower(), item['state']): item for item in sorted(items, key=lambda item: -item['left'])}
        found[slug] = sorted(unique.values(), key=lambda item: item['left'])
    return found
