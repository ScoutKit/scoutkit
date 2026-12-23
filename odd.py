"""Finds the strange purchases. Plain word rules, so it costs nothing to run every night."""

import re

# Only phrases that rarely mean something else: "seal", "drum" and "eagle" are nearly always machine parts or place names.
# The strangest come first on each shelf.
FINDS = {
    'Animals': ['bulldog', r'falcon(?:er|ry)', r'horses? and mules?', r'monkeys?', r'llamas?', r'donkeys?', r'taxiderm\w*', 'rabbit fur', r'(?:pig|hog) traps?', r'ferrets?', 'guano', r'bat (?:study|exclusion|mitigation|camera)', r'bee ?hives?', r'beekeep\w*',
                r'bear lockers?', r'geese', r'goats?', r'prairie dogs?', r'insect taxonom\w*', r'cattle dip', 'bison', 'dog food', 'canines', 'cattle feed', r'horse trailers?', 'rodent abatement'],
    'Music': [r'harps?', r'bagpipes?', r'bugles?', r'pianos?', r'tubas?', r'trombones?', r'trumpets?', r'violins?', r'guitars?', r'saxophones?', 'organist', 'choir', r'band instruments?'],
    'Food': ['sushi', 'ice cream', r'do(?:ugh)?nuts?', r'birthday cakes?', 'popcorn', 'hot sauce', 'pizza', 'chocolate', 'mozzarella', 'peanut butter', 'breakfast skillet', 'catfish', 'coffee machine'],
    'Fun': [r'mascots?', r'magicians?', 'karaoke', r'santa claus', r'bounce houses?', r'hot air balloons?', 'bowling alley', 'yoga', r'pyrotechnic\w*', 'fireworks', r'costumes?', r'trophy|trophies', r'golf carts?', r'snowmobiles?', r'playgrounds?'],
    'Ceremony': [r'sabers|swords', 'catholic priest', 'rabbi', r"chaplain'?s kit", r'time capsules?', r'statues?', r'wreaths?', 'medals'],
    'Space': ['moon base', r'asteroid\w*', r'meteorites?', r'mars (?:rover|sample)'],
    'Odd jobs': [r'dinosaurs?', r'fossils?', r'shipwrecks?', r'igloos?', r'dog sleds?', 'lighthouse', r'wigs?', r'haircuts?', 'barber services', r'vault toilets?'],
}
PATTERNS = {kind: [re.compile(rf"(?<![\w-])(?:{words})(?!\w)", re.I) for words in ranked] for kind, ranked in FINDS.items()}
# Places, ships, units and hospital supplies that share a name with something strange.
NOT_ODD = re.compile(r'national cemetery|dam\b|river\b|squadron|uscgc|drug eluting|stretcher|stryker|brand name|bowling green|lease|solid waste|\bnsn\b|aircraft|burial|sole source', re.I)
PER_KIND = 3
# Better names for finds that read badly on their own.
NAMES = {'bat exclusion': 'Bat-proofing', 'bat mitigation': 'Bat-proofing', 'pyrotechnic': 'Pyrotechnics'}


def odd_ones(rows, limit=12):
    """The strangest from every shelf, each kind of thing once, the newest notice for it."""
    fresh = [row for row in sorted(rows, key=lambda row: row['postedOn'], reverse=True) if not NOT_ODD.search(row['title'] or '')]
    shelves, used = [], set()
    for kind, ranked in PATTERNS.items():
        shelf = []
        for pattern in ranked:
            row = next((row for row in fresh if row['noticeId'] not in used and pattern.search(row['title'] or '')), None)
            if row and len(shelf) < PER_KIND:
                used.add(row['noticeId'])
                word = pattern.search(row['title']).group(0).lower()
                shelf.append({**row, 'kind': kind, 'find': NAMES.get(word, 'Insect experts' if word.startswith('insect') else word[0].upper() + word[1:])})
        shelves.append(shelf)
    return [shelf[place] for place in range(PER_KIND) for shelf in shelves if len(shelf) > place][:limit]
