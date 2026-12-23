import re
from datetime import UTC, datetime

import build
from odd import odd_ones
from reader import current, notices, state_of

NOW = datetime(2026, 12, 23, tzinfo=UTC)


def row(title, posted='2026-12-20', due='2027-01-05', **more):
    return {'title': title, 'postedOn': posted, 'due': due, 'type': 'Solicitation', 'department': 'DEPT OF DEFENSE', 'noticeId': title + posted, 'number': '', 'postedAt': posted, 'url': 'https://sam.gov/opp/1/view', 'naics': '', 'setAside': '', 'state': '', **more}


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
    names = ['NoticeId', 'Title', 'Sol#', 'Type', 'Department/Ind.Agency', 'PostedDate', 'ResponseDeadLine', 'NaicsCode', 'Link', 'PrimaryContactEmail', 'SetASide', 'PopState', 'PopZip', 'PopCountry']
    lines = [','.join(names).encode() + b'\n', b'1,"Two\n', b'lines \x96 one",,Solicitation,D,2026-12-20 10:00:00,,561720,https://sam.gov/1,a@b.c\n', b'2,Old,,Solicitation,D,2026-01-01,,,x,\n', b'3,After,,Solicitation,D,2026-12-20,,,x,\n']
    found = notices(lines, '2026-12-01')
    assert [item['title'] for item in found] == ['Two\nlines \u2013 one'] and 'a@b.c' not in str(found)


def test_trades_hold_open_notices_once_and_soonest_first():
    rows = [row('B', naics='561720', due='2027-01-20'), row('A', naics='561720'), row('A', naics='561720', posted='2026-12-19'), row('Closed', naics='561720', due='2026-12-01'), row('Bad link', naics='561720', url='javascript:x'), row('Z1DA--Roof', naics='238160', state='TX')]
    found = build.facts(rows, NOW)['trades']
    assert [job['title'] for job in found['janitorial']] == ['A', 'B'] and found['roofing'][0]['title'] == 'Roof' and found['roofing'][0]['state'] == 'TX'


def test_every_page_escapes_what_agencies_wrote():
    data = build.facts([row('Harp <img src=x>', naics='561720', setAside='8(a) Set-Aside')], NOW)
    hired = (3, [('<b>Sales', 2), ('A', 1)])
    for html in (build.home(data, hired), build.home(data, None), build.trade_page(data, 'janitorial', 'Janitorial', None), build.page(data)):
        assert '<img' not in html and '<b>Sales' not in html and not re.search(r'\{\{', html)
    assert 'for 8(a) firms only' in build.home(data, None)


def test_state_comes_from_the_zip_when_missing():
    empty = {'popState': '', 'popZip': '32504', 'popCountry': ''}
    assert state_of(empty) == 'FL' and state_of({**empty, 'popCountry': 'DEU'}) == ''


def test_the_newest_notice_decides_the_deadline_and_awards_close_it():
    moved = [row('Roof', number='W912-001', due='2027-02-01', posted='2026-12-21'), row('Roof', number='W912-001', due='2027-01-05', posted='2026-12-10')]
    assert [item['due'] for item in current(moved[::-1])] == ['2027-02-01']
    awarded = [row('Fence', number='W912-002', naics='561720', posted='2026-12-10'), row('Fence', number='W912-002', type='Award Notice', due='', posted='2026-12-21')]
    assert build.facts(awarded, NOW)['trades']['janitorial'] == []
