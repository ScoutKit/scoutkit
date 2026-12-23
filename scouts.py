"""What a customer can add to a plan. A scout has a price only when it works today."""

# Address (also its mark in marks.py), name, what it brings, who it suits (biz, me), dollars a month (None: not ready yet).
SCOUTS = [
    ('bids', 'Contracts', 'Work you can win from governments.', 'biz', 49),
    ('prices', 'Prices', 'What similar work sold for, and who won it.', 'biz', 20),
    ('hiring', 'Rivals', 'Where your competitors are hiring and growing.', 'biz', 20),
    ('trends', 'Trends', 'What people everywhere are looking up.', 'biz me', None),
    ('jobs', 'Jobs', 'New jobs that fit you, the day they open.', 'me', None),
    ('investing', 'Investing', 'What companies tell the regulator, in plain words.', 'biz me', None),
    ('grants', 'Funding', 'Grants you can apply for.', 'biz me', None),
    ('news', 'News', 'Headlines on the topics you follow.', 'biz me', None),
    ('rules', 'Rules', 'New government rules, while you can still comment.', 'biz me', None),
    ('recalls', 'Safety', 'Food, medicine and products being pulled.', 'me', None),
    ('research', 'Research', 'New studies on your topics.', 'biz me', None),
    ('permits', 'Building', 'Building jobs that just got approved.', 'biz', None),
]
