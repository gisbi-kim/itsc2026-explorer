"""Build the IEEE ITSC 2026 paper explorer from the anonymous public programme."""
from __future__ import annotations

import argparse
import html
import json
import re
import time
import unicodedata
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests
from bs4 import BeautifulSoup

EVENT = 'https://events.infovaya.com/event?id=179'
PROGRAM = EVENT + '&actionMenu=sessions'
TRACKS = {'Regular': 'Oral', 'Invited': 'Invited oral', 'Late Breaking': 'Poster', 'PreRecorded': 'On demand'}
EXPECTED = {'Oral': 543, 'Invited oral': 159, 'Poster': 42, 'On demand': 131}
DAYS = ('2026-09-16', '2026-09-17', '2026-09-18', '2026-09-19')


def clean(text):
    return ' '.join(unicodedata.normalize('NFC', html.unescape(text or '')).split())


def post(url, data=None):
    for retry in range(5):
        try:
            r = requests.post(url, data=data, timeout=(12, 45))
            r.raise_for_status()
            return r
        except requests.RequestException:
            if retry == 4:
                raise
            time.sleep(2 ** (retry + 1))


def list_sessions():
    sessions = []
    for day in DAYS:
        page = post(PROGRAM, {'doFilter': '1', 'dateLimit': day})
        soup = BeautifulSoup(page.content.decode('utf8'), 'html.parser')
        if soup.select_one('option[selected]')['value'] != day:
            raise ValueError(f'Programme filter did not select {day}')
        for group in soup.select('#public-sessions .panel-group'):
            track = group.select_one('h2').get_text(strip=True).split('|')[1].strip()
            if track not in TRACKS:
                continue
            for a in group.select('a[data-sessionid]'):
                _, room, code = [v.strip() for v in clean(a.p.get_text()).split('|')]
                sessions.append(dict(sid=a['data-sessionid'], date=day, type=TRACKS[track],
                                     room=room, code=code, session=clean(a.h5.get_text())))
    if not len({s['sid'] for s in sessions}) == len(sessions) == 149:
        raise ValueError('Programme listing changed')
    return sessions


def fetch_session(session):
    # Same read-only request as clicking a session in the public programme.
    sid = session['sid']
    payload = post(EVENT + '&actionMenu=calendarList&sessionId=' + sid).json()
    if (str(payload['id']) != sid or clean(payload['scheduleCode']) != session['code']
            or payload['startDateTime'].split()[0] != session['date']):
        raise ValueError(f'Unexpected data for session {sid}')
    rows = []
    for p in payload['presentations']:
        if p['isActivity']:
            continue
        # Only allowlisted, public scheduling and bibliographic metadata.
        authors = [clean(a) for a in clean(p['users']).split('•') if a.strip()]
        row = dict(id=str(p['id']), title=clean(p['title']), authors=authors,
                   session=session['session'], code=session['code'], type=session['type'],
                   date=session['date'], time=clean(p['schedule']).replace(' - ', '–'),
                   room=session['room'], url=PROGRAM)
        rows.append(row)
    return rows


def collect(cache=None):
    if cache:
        cache.mkdir(exist_ok=True, parents=True)
    listing = cache / 'listing.json' if cache else None
    if listing and listing.exists():
        sessions = json.loads(listing.read_text(encoding='utf8'))
    else:
        sessions = list_sessions()
        if listing:
            listing.write_text(json.dumps(sessions, ensure_ascii=False), encoding='utf8')

    def get_rows(s):
        path = cache / (s['sid'] + '.json') if cache else None
        if path and path.exists():
            return json.loads(path.read_text(encoding='utf8'))
        rows = fetch_session(s)
        if path:
            path.write_text(json.dumps(rows, ensure_ascii=False), encoding='utf8')
        return rows

    with ThreadPoolExecutor(max_workers=3) as pool:
        return [p for result in pool.map(get_rows, sessions) for p in result]


# IEEE Intelligent Transportation Systems Society, Q4 2026 Newsletter,
# "2026 ITSC Highlights", Conference Awards section. Require a unique matching
# presentation for each prize. Avoid inferring awards from other sources.
PRIZES = {
    'From GPU to Microcontroller: Online Ridge Regression for Edge-Deployable Traffic Prediction':
        'Best Paper · 1st Prize',
    'CASTANET: Causality-Aware Spatio-Temporal Adversarial Network Using Traffic Incident Effects':
        'Best Paper · 2nd Prize',
    'Jerk-Constrained Speed Profile Generation for Autonomous Racing':
        'Best Student Paper · 1st Prize',
    'Towards Trustworthy and Explainable AI for Perception Models: From Concept to Prototype Vehicle Deployment':
        'Best Student Paper · 2nd Prize',
}


def title_key(title):
    return ''.join(c for c in title.casefold() if c.isalnum())


def prepare(rows):
    for paper in rows:
        # Restore missing spaces in repeated, numbered track names.
        session = re.sub(r'(Traffic|Racetrack|Systems)([1-5])$', r'\1 \2', paper['session'])
        paper['session'] = session.replace('ResponsiveTransportation', 'Responsive Transportation')
    for title, prize in PRIZES.items():
        matches = [r for r in rows if title_key(r['title']) == title_key(title)]
        if len(matches) != 1:
            raise ValueError(f'Expected one award match for {title!r}, found {len(matches)}')
        matches[0]['award'] = prize
    return rows


def validate(rows):
    if Counter(r['type'] for r in rows) != EXPECTED:
        raise ValueError('The programme has changed. Check the source and update expected totals.')
    if len({r['id'] for r in rows}) != len(rows):
        raise ValueError('A presentation identifier occurs more than once')
    if len({title_key(r['title']) for r in rows}) != len(rows):
        raise ValueError('Unexpected duplicate title')
    if len({r['code'] for r in rows}) != 149:
        raise ValueError('Unexpected session count')
    awards = {title_key(r['title']): r['award'] for r in rows if r.get('award')}
    if awards != {title_key(t): prize for t, prize in PRIZES.items()}:
        raise ValueError('Award annotation mismatch')
    required = {'id', 'title', 'authors', 'date', 'time', 'session', 'code', 'room', 'type', 'url'}
    for r in rows:
        if set(r) - {'award'} != required or r['url'] != PROGRAM:
            raise ValueError(f'Unexpected fields or link in presentation {r["id"]}')
        if not all(r.values()) or not all(r['authors']) or not r['id'].isdigit():
            raise ValueError(f'Incomplete metadata for presentation {r["id"]}')
        if r['date'] not in DAYS or not re.fullmatch(r'\d\d:\d\d(?:–\d\d:\d\d)?', r['time']):
            raise ValueError(f'Unexpected date or time for presentation {r["id"]}')
        if re.search(r'@|\.pdf\b|https?://|<[^>]+>|\ufffd', str({k:v for k,v in r.items() if k != 'url'}), re.I):
            raise ValueError(f'Check unexpected characters or URL in presentation {r["id"]}')


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('--cache', type=Path, help='Optional directory outside the site for public metadata only')
    args.add_argument('--check', action='store_true', help='Validate the existing data.json offline')
    args.add_argument('--output', type=Path, default=Path(__file__).with_name('data.json'))
    opts = args.parse_args()
    if opts.cache and opts.cache.resolve().is_relative_to(Path(__file__).resolve().parent):
        args.error('Choose a cache path outside the site directory')
    if opts.check:
        rows = json.loads(opts.output.read_text(encoding='utf8'))
    else:
        rows = prepare(collect(opts.cache))
    validate(rows)
    if not opts.check:
        opts.output.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + '\n',
                               encoding='utf8', newline='\n')
    print(len(rows), 'entries,', len({r['code'] for r in rows}), 'sessions')
    print(dict(Counter(r['type'] for r in rows)))
    print(sum(bool(r.get('award')) for r in rows), 'award recipients')


if __name__ == '__main__':
    main()
