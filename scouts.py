"""What a customer can add to a plan. A scout has a price only when it works today."""

GOALS = [('customers', 'New customers'), ('contracts', 'Contracts to win'), ('funding', 'Funding'), ('rivals', 'What rivals are doing'), ('risks', 'Risks')]
# Address, name, goal, what it brings, dollars a month (None: not ready yet).
SCOUTS = [
    ('permits', 'Permit Scout', 'customers', 'New building permits near you, for trades and suppliers.', None),
    ('openings', 'Opening Scout', 'customers', 'Businesses that just opened in your area.', None),
    ('bids', 'Bid Scout', 'contracts', 'Open federal contracts in your trade. State and city bids come next.', 49),
    ('prices', 'Price Scout', 'contracts', 'Who won work like yours, and for how much.', 20),
    ('grants', 'Grant Scout', 'funding', 'Grants your organization can apply for.', None),
    ('hiring', 'Hiring Scout', 'rivals', 'Jobs your rivals open and close, by team.', 20),
    ('brands', 'Brand Scout', 'risks', 'New trademarks that look like yours.', None),
    ('carriers', 'Carrier Scout', 'risks', 'Trucking companies that lose their insurance or authority.', None),
]
# Kinds of business outside the trade list: address, name, the trade whose contracts fit (if any), scouts picked at first.
KINDS = [
    ('software', 'Software', 'it-services', 'hiring bids'),
    ('shop', 'Shop or online store', '', 'hiring brands'),
    ('nonprofit', 'Nonprofit', '', 'grants'),
    ('agency', 'Marketing or consulting', 'consulting', 'hiring openings'),
    ('finance', 'Insurance or lending', '', 'openings'),
    ('freight', 'Freight and logistics', 'trucking', 'carriers bids'),
    ('other', 'Something else', '', 'hiring'),
]
TRADE_PICKS = 'bids prices'
