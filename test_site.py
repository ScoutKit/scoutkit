import re
from datetime import UTC, datetime

import build
from awards import sold
from odd import odd_ones
from reader import current, notices, state_of

NOW = datetime(2026, 12, 23, tzinfo=UTC)


def row(title, posted='2026-12-20', due='2027-01-05', **more):
    return {'title': title, 'postedOn': posted, 'due': due, 'type': 'Solicitation', 'department': 'DEPT OF DEFENSE', 'noticeId': title + posted, 'number': '', 'postedAt': posted, 'url': 'https://sam.gov/opp/1/view', 'naics': '', 'setAside': '', 'state': '', 'office': '', 'winner': '', 'amount': '', 'awardedOn': '', **more}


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


def test_reader_skips_older_notices_and_joins_split_lines():
    names = ['NoticeId', 'Title', 'Sol#', 'Type', 'Department/Ind.Agency', 'PostedDate', 'ResponseDeadLine', 'NaicsCode', 'Link', 'PrimaryContactEmail', 'SetASide', 'PopState', 'PopZip', 'PopCountry', 'Sub-Tier', 'Awardee', 'Award$', 'AwardDate']
    lines = [','.join(names).encode() + b'\n', b'1,"Two\n', b'lines \x96 one",,Solicitation,D,2026-12-20 10:00:00,,561720,https://sam.gov/1,a@b.c\n', b'2,Old,,Solicitation,D,2026-01-01,,,x,\n', b'3,After,,Solicitation,D,2026-12-20,,,x,\n']
    found = notices(lines, '2026-12-01')
    assert [item['title'] for item in found] == ['Two\nlines \u2013 one', 'After'] and 'a@b.c' not in str(found)


def test_trades_hold_open_notices_once_and_soonest_first():
    rows = [row('B', naics='561720', due='2027-01-20'), row('A', naics='561720'), row('A', naics='561720', posted='2026-12-19'), row('Closed', naics='561720', due='2026-12-01'), row('Bad link', naics='561720', url='javascript:x'), row('Z1DA--Roof', naics='238160', state='TX')]
    found = build.facts(rows, NOW)['trades']
    assert [job['title'] for job in found['janitorial']] == ['A', 'B'] and found['roofing'][0]['title'] == 'Roof' and found['roofing'][0]['state'] == 'TX'


def test_every_page_escapes_what_agencies_wrote():
    data = build.facts([row('Harp <img src=x>', naics='561720', setAside='8(a) Set-Aside')], NOW)
    hired = (3, [('<b>Sales', 2), ('A', 1)])
    for html in build.pages(data, hired).values():
        assert '<img src=x' not in html and '<b>Sales' not in html and not re.search(r'\{\{', html)
    assert 'for 8(a) firms only' in build.pages(data, None)['contracts/janitorial/']


def test_state_comes_from_the_zip_when_missing():
    empty = {'popState': '', 'popZip': '32504', 'popCountry': ''}
    assert state_of(empty) == 'FL' and state_of({**empty, 'popCountry': 'DEU'}) == ''


def test_the_newest_notice_decides_the_deadline_and_awards_close_it():
    moved = [row('Roof', number='W912-001', due='2027-02-01', posted='2026-12-21'), row('Roof', number='W912-001', due='2027-01-05', posted='2026-12-10')]
    assert [item['due'] for item in current(moved[::-1])] == ['2027-02-01']
    awarded = [row('Fence', number='W912-002', naics='561720', posted='2026-12-10'), row('Fence', number='W912-002', type='Award Notice', due='', posted='2026-12-21')]
    assert build.facts(awarded, NOW)['trades']['janitorial'] == []


def test_prices_leave_out_placeholders_addresses_and_people():
    award = {'type': 'Award Notice', 'naics': '561720', 'awardedOn': '2026-12-01'}
    rows = [row('Snow', amount='18702.5', winner='ELEVEN BRAVO GROUP, LLC 333 MAIN ST', **award), row('Schedule', amount='475000', office='FEDERAL ACQUISITION SERVICE', **award), row('Desk', amount='49380', winner='SMITH JOHN 366 STATE ROUTE 46', **award)]
    found = sold(rows, build.nice, '2024-12-23', '2026-12-23')['janitorial']
    assert {(deal['title'], deal['winner']) for deal in found} == {('Snow', 'ELEVEN BRAVO GROUP, LLC'), ('Desk', '')}


def test_internal_links_lead_somewhere():
    rows = [row(f'Job {n}', naics='561720', state='TX') for n in range(4)]
    made = build.pages(build.facts(rows, NOW), None)
    links = {re.split('[#?]', target)[0] for html in made.values() for target in re.findall(r'href="/([^"]*)"', html) if not re.search(r'\.\w+$', target)}
    assert links <= set(made), links - set(made)


def test_home_page_shows_only_contracts_the_app_can_help_with():
    interior = {'department': 'INTERIOR, DEPARTMENT OF THE', 'naics': '561720', 'state': 'CO', 'setAside': 'Small Business Set Aside'}
    award = {**interior, 'type': 'Award Notice', 'awardedOn': '2026-12-10'}
    rows = [row('CLEAN THE LODGE AT EAGLE', **interior), row('Army floors', naics='561720'), row('Not open yet', **{**interior, 'type': 'Sources Sought'}), row('Small win', amount='49380', **award), row('Huge win', amount='9000000', **award)]
    html = build.home(build.facts(rows, NOW))
    assert '1 open right now. On 1 of them, only small firms' in html and 'Clean the Lodge at Eagle' in html and '$49,380' in html
    assert not any(word in html for word in ('Army floors', 'Not open yet', 'Huge win', '{{'))


def test_a_kit_disappears_before_its_job_closes_and_its_text_is_safe(tmp_path, monkeypatch):
    kit = {'slug': 'a', 'trade': 'Cleaning', 'title': '<b>Mop</b>', 'place': 'Reno', 'agency': 'VA', 'number': '1', 'url': 'javascript:x', 'facts': [], 'short': ['Hi'], 'musts': [['Ready?', 'Yes']], 'questions': 2}
    soon, later = (NOW + build.timedelta(days=days) for days in (1, 9))
    (tmp_path / 'kits.json').write_text(build.json.dumps([{**kit, 'due': soon.isoformat()}, {**kit, 'slug': 'b', 'due': later.isoformat()}]))
    monkeypatch.setattr(build, 'HERE', tmp_path)
    kits = build.open_kits(NOW)
    monkeypatch.undo()
    assert [found['slug'] for found in kits] == ['b']
    html = build.kit_page(kits[0])
    assert '<b>Mop' not in html and 'javascript:' not in html and '{{' not in html


def test_a_kit_is_offered_only_for_jobs_with_time_to_bid():
    name = 'a' * 32
    job = {'url': f'https://sam.gov/workspace/contract/opp/{name}/view', 'stage': '', 'left': 9}
    assert build.kit_path(job, {}) == f'/kits/new/?job={name}' and build.kit_path(job, {name: 'x'}) == '/kits/x/'
    assert not any(build.kit_path({**job, **other}, {}) for other in ({'left': 6}, {'stage': 'Looking for sellers'}, {'url': 'https://sam.gov/'}))


def test_the_payment_page_is_told_which_job_was_picked():
    assert build.pay('a' * 32) == 'https://buy.stripe.com/9B66oH4Aa5Dgexj52L3Ru00?client_reference_id=' + 'a' * 32
