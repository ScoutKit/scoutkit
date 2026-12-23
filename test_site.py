import re
from datetime import UTC, datetime

import build
from odd import odd_ones
from reader import notices


def row(title, posted='2026-12-20', due='2027-01-05', **more):
    return {'title': title, 'postedOn': posted, 'due': due, 'type': 'Solicitation', 'department': 'DEPT OF DEFENSE', 'noticeId': title + posted, 'url': 'https://sam.gov/opp/1/view', 'naics': '', **more}


def test_parts_and_places_are_not_strange():
    dull = ['53--SEAL,RUBBER', 'Snake River Canyon National Cemetery', 'TELESCOPE, ELBOW', 'Santa Rosa Dam Elevator', 'WINCH, DRUM', 'Lease space in Bowling Green', '47--HOSE ASSEMBLY,CATAPULT']
    assert odd_ones([row(title) for title in dull]) == []


def test_strangest_first_and_no_repeats():
    found = odd_ones([row('Horse Trailers'), row('USMC HARP'), row('Marine Bulldog Mascot'), row('Bulldog Mascot', posted='2026-12-01'), row('PIANO TUNING')])
    assert found[0]['title'] == 'Marine Bulldog Mascot' and found[0]['find'] == 'Bulldog' and [item['title'] for item in found if item['kind'] == 'Music'] == ['USMC HARP', 'PIANO TUNING']


def test_titles_and_links_from_the_file_cannot_change_the_page():
    rows = [row('Bulldog <script>alert(1)</script>', url='javascript:alert(1)')]
    html = build.page(build.facts(rows, datetime(2026, 12, 23, tzinfo=UTC)))
    assert '<script>alert' not in html and 'javascript:' not in html and not re.search(r'\{\{', html)


def test_closed_notices_are_left_out():
    assert build.facts([row('Bulldog', due='2026-12-01')], datetime(2026, 12, 23, tzinfo=UTC))['odd'] == []


def test_reader_stops_at_older_notices_and_joins_split_lines():
    names = ['NoticeId', 'Title', 'Type', 'Department/Ind.Agency', 'PostedDate', 'ResponseDeadLine', 'NaicsCode', 'Link', 'PrimaryContactEmail']
    lines = [','.join(names).encode() + b'\n', b'1,"Two\n', b'lines \x96 one",Solicitation,D,2026-12-20 10:00:00,,561720,https://sam.gov/1,a@b.c\n', b'2,Old,Solicitation,D,2026-01-01,,,x,\n', b'3,After,Solicitation,D,2026-12-20,,,x,\n']
    found = notices(lines, '2026-12-01')
    assert [item['title'] for item in found] == ['Two\nlines \u2013 one'] and 'a@b.c' not in str(found)


def test_trades_count_open_notices_by_industry_code():
    rows = [row('Clean', naics='561720'), row('Clean 2', naics='561720', due='2026-12-01')]
    assert dict((name, count) for name, count, _ in build.facts(rows, datetime(2026, 12, 23, tzinfo=UTC))['trades'])['Janitorial'] == 1


def test_home_page_escapes_titles():
    assert '<img' not in build.home_finds([{'daysLeft': 3, 'find': 'Harp', 'title': '<img src=x>'}])
