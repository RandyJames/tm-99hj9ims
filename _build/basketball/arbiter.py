#!/usr/bin/env python3
"""Pull the four MHS basketball schedules from Arbiter Live and rewrite arbiter.txt.

Row format: date|time|vs/@|opponent|site|subsite|result|type(S/N/L/T)|opponent team id|arbiter game id
Opponent team ids come from each game's detail page and are cached in opids.json.
If Arbiter can't be reached or returns no games for a team, the old rows are kept.
"""
import json, os, re, sys, time
import requests
from bs4 import BeautifulSoup

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = 'https://www.arbiterlive.com'
ENTITY = 14145  # Maynard Public Schools
TEAMS = {'gv': 4439255, 'gjv': 4439254, 'bv': 4532453, 'bjv': 4532469}
MON = {'Aug': '2026-08', 'Sep': '2026-09', 'Oct': '2026-10', 'Nov': '2026-11', 'Dec': '2026-12',
       'Jan': '2027-01', 'Feb': '2027-02', 'Mar': '2027-03', 'Apr': '2027-04'}
S = requests.Session()
S.headers['User-Agent'] = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'


def txt(el):
    return re.sub(r'\s+', ' ', el.get_text(' ')).strip()


def get(url):
    for i in range(3):
        try:
            r = S.get(url, timeout=30)
            if r.ok:
                return r.text
        except requests.RequestException:
            pass
        time.sleep(3)
    return None


def old_rows():
    rows, cur = {}, None
    p = os.path.join(HERE, 'arbiter.txt')
    if os.path.exists(p):
        for line in open(p):
            line = line.rstrip('\n')
            if line.startswith('#'):
                cur = line[1:]; rows[cur] = []
            elif line and cur:
                rows[cur].append(line)
    return rows


def main():
    cache_p = os.path.join(HERE, 'opids.json')
    opids = json.load(open(cache_p)) if os.path.exists(cache_p) else {}
    old = old_rows()
    out = {}
    for key, tid in TEAMS.items():
        html = get(f'{BASE}/Teams/Schedule/{tid}')
        trs = BeautifulSoup(html, 'html.parser').select('tr[data-gameid]') if html else []
        if not trs:
            print(f'{key}: no games from Arbiter, keeping previous rows', file=sys.stderr)
            out[key] = old.get(key, [])
            continue
        rows = []
        for tr in trs:
            gid = tr['data-gameid']
            tds = tr.find_all('td', recursive=False)
            m = re.match(r'^\w+ (\w+) (\d+) (.*)$', txt(tds[0]))
            d = MON[m.group(1)] + '-' + m.group(2).zfill(2)
            tm = m.group(3)
            ha = txt(tds[1])
            opp = txt(tds[2])
            sub = ' '.join(s.get_text(' ', strip=True) for s in tds[3].find_all(True) if not s.find(True) and s.get_text(strip=True))
            site = txt(tds[3])
            if sub and site.endswith(sub):
                site = site[: -len(sub)].strip()
            res = txt(tds[4]) if len(tds) > 4 else ''
            ty = ''
            for td in tds[5:]:
                t = txt(td)
                if t and t != 'Normal':
                    ty = t
            if ty not in ('S', 'N', 'L', 'T'):
                ty = ty[:1]
            if gid not in opids and opp != '@ TBA':
                page = get(f'{BASE}/Teams/Game/{gid}/{ENTITY}/{tid}/93')
                ids = []
                if page:
                    for a in BeautifulSoup(page, 'html.parser').select('a[href]'):
                        mm = re.search(r'/Teams/Schedule/(\d+)', a['href'])
                        if mm and mm.group(1) != str(tid) and mm.group(1) not in ids:
                            ids.append(mm.group(1))
                opids[gid] = ids[0] if ids else ''
                time.sleep(0.5)
            rows.append('|'.join([d, tm, ha, opp, site, sub, res, ty, opids.get(gid, ''), gid]))
        out[key] = rows
        print(f'{key}: {len(rows)} games', file=sys.stderr)
    with open(os.path.join(HERE, 'arbiter.txt'), 'w') as f:
        for key in TEAMS:
            f.write('#' + key + '\n' + ''.join(r + '\n' for r in out[key]))
    json.dump(opids, open(cache_p, 'w'), indent=0, sort_keys=True)


if __name__ == '__main__':
    main()
