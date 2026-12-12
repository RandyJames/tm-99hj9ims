#!/usr/bin/env python3
"""Build the MHS Basketball media site from the soccer template + Arbiter data.

Usage: python3 build.py [OUTDIR]   -> writes OUTDIR (default site/): index.html, gv/ gjv/ bv/ bjv/, cal/*.ics
Data:  arbiter.txt (schedule rows, refreshed by arbiter.py), extra.json (videos/photos/results overrides)
"""
import json, re, os, sys, datetime as dt
from urllib.parse import quote
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
SLUG = 'k3bq7w2x'
BASE = f'https://randyjames.github.io/tm-99hj9ims/{SLUG}/'
SEASON = '2026–27'
ET = ZoneInfo('America/New_York')
NOW = dt.datetime.now(ET)
import hashlib
# "Updated" date + DTSTAMP only move when the data actually changes, so a no-change daily run is a no-op commit
_h = hashlib.sha256(b''.join(open(os.path.join(HERE, f), 'rb').read() for f in ('arbiter.txt', 'extra.json', 'build.py', 'template.html')
                             if os.path.exists(os.path.join(HERE, f)))).hexdigest()
_sp = os.path.join(HERE, 'state.json')
_st = json.load(open(_sp)) if os.path.exists(_sp) else {}
if _st.get('hash') != _h:
    _st = {'hash': _h, 'date': NOW.strftime('%b %-d, %Y'), 'stamp': dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ')}
    json.dump(_st, open(_sp, 'w'), indent=1)
SYNCED = os.environ.get('SYNCED') or _st['date']
STAMP = _st['stamp']

TEAMDEF = [
    dict(key='gv', name='Girls Varsity', short='GV', color='#FF2D95', tint='#FFF1E8', arb=4439255,
         maxpreps='https://www.maxpreps.com/ma/maynard/maynard-tigers/basketball/girls/schedule/'),
    dict(key='gjv', name='Girls Junior Varsity', short='GJV', color='#F48FB1', tint='#FFF8E1', arb=4439254,
         maxpreps='https://www.maxpreps.com/ma/maynard/maynard-tigers/basketball/girls/jv/schedule/'),
    dict(key='bv', name='Boys Varsity', short='BV', color='#2979FF', tint='#F1F1F1', arb=4532453,
         maxpreps='https://www.maxpreps.com/ma/maynard/maynard-tigers/basketball/schedule/'),
    dict(key='bjv', name='Boys Junior Varsity', short='BJV', color='#7FB3FF', tint='#F5F5F5', arb=4532469,
         maxpreps='https://www.maxpreps.com/ma/maynard/maynard-tigers/basketball/jv/schedule/'),
]

SHORT = {
    'Concord-Carlisle High School': 'Concord-Carlisle', 'Nashoba Regional': 'Nashoba',
    'Lunenburg Middle High School': 'Lunenburg', 'Hudson High School': 'Hudson',
    'Hopedale Jr/Sr High School': 'Hopedale', 'Clinton Public Schools': 'Clinton',
    'Lincoln-Sudbury Regional High School': 'Lincoln-Sudbury',
    'Advanced Math & Science Academy Charter': 'AMSA', 'Waltham High School': 'Waltham',
    'Sutton High School': 'Sutton', 'Keefe Technical High School': 'Keefe Tech',
    'Narragansett Regional': 'Narragansett',
}
SITE = {
    'Maynard High School': None, 'Concord Carlisle High School': 'Concord-Carlisle HS',
    'Hudson High School': 'Hudson HS', 'Millis High School': 'Millis HS', 'Clinton High School': 'Clinton HS',
    'Littleton High School': 'Littleton HS', 'Lunenburg Middle High School': 'Lunenburg MHS',
    'Lincoln-Sudbury Regional High School (Sudbury)': 'Lincoln-Sudbury HS', 'Quabbin': 'Quabbin Regional HS',
    'Tyngsborough HS': 'Tyngsborough HS', 'Acton-Boxborough Regional High School': 'Acton-Boxborough HS',
    'Waltham HS': 'Waltham HS', 'Nashoba Regional HS': 'Nashoba Regional HS', 'Keefe Tech HS': 'Keefe Tech',
    'Hopedale High School': 'Hopedale HS', 'Clark University': 'Clark University', 'Not Listed': '',
}
SUB = {'Gym Draper 13 Dutcher Street Hopedale': 'Draper Gym', 'HHS GYM - MAIN COURT': 'Main Court',
       'Hudson High School Gym': 'Gym', 'Clinton High School Gymnasium': 'Gymnasium'}


def clean_opp(o):
    o = re.sub(r'\s*-\s*JV\s*(1|2|I|II)?$', '', o).strip()
    return SHORT.get(o, o)


def load():
    teams = {}
    cur = None
    for line in open(os.path.join(HERE, 'arbiter.txt')):
        line = line.rstrip('\n')
        if not line: continue
        if line.startswith('#'):
            cur = line[1:]; teams[cur] = []; continue
        f = line.split('|') + ['']
        d, t, ha, opp, site, sub, res, ty, opid, gid = f[:10]
        teams[cur].append(dict(d=d, t=t, ha='H' if ha == 'vs' else 'A', opp=opp, site=site, sub=sub, res=res, ty=ty, opid=opid, gid=gid))
    return teams


def main():
    raw = load()
    recs = {}
    extra = json.load(open(os.path.join(HERE, 'extra.json'))) if os.path.exists(os.path.join(HERE, 'extra.json')) else {}
    TEAMS, OPPS, ICS = [], {}, {}
    for td in TEAMDEF:
        k = td['key']; ex = extra.get(k, {})
        games = []
        for g in raw[k]:
            tourn = g['ty'] == 'T'
            opp = 'Tournament — opponent TBA' if tourn else clean_opp(g['opp'])
            site = SITE.get(g['site'], g['site'])
            if g['site'] == 'Maynard High School':
                fld = 'MHS Gym'
            elif site:
                sub = SUB.get(g['sub'], g['sub'])
                fld = f"{site} — {sub}" if sub else site
            else:
                fld = ''
            note = {'S': 'Scrimmage', 'N': 'Non-league', 'T': 'Tournament (if qualified)'}.get(g['ty'], '')
            key = f"{g['d']}|{opp}"
            r = ex.get('results', {}).get(key, g['res'])
            rc = recs.get(g['opid'], {})
            orr = rc.get('lg', '') if g['ty'] == 'L' else ''
            if orr in ('0-0', ''): orr = ''
            games.append(dict(d=g['d'], opp=opp, ha=g['ha'], t=g['t'], r=r, v=ex.get('vids', {}).get(key, []), n=note, fld=fld, **{'or': orr}, _opid=g['opid'], _ty=g['ty'], _gid=g['gid'], _site=g['site'], _sub=g['sub']))
        w = l = t_ = 0
        for g in games:
            if g['n'] == 'Scrimmage' or not g['r']: continue
            c = g['r'][0]
            if g['r'] in ('TBD', 'Canceled') or g['r'].startswith('PPD'): continue
            if c == 'W': w += 1
            elif c == 'L': l += 1
            elif c == 'T': t_ += 1
        # opponents (league only)
        opps = {}
        for g in games:
            if g['_ty'] != 'L': continue
            o = opps.setdefault(g['opp'], dict(name=g['opp'], arb=f"https://www.arbiterlive.com/Teams/Schedule/{g['_opid']}",
                                              lg=recs.get(g['_opid'], {}).get('lg', '0-0'), all=recs.get(g['_opid'], {}).get('all', '0-0'),
                                              meets=[], foot=ex.get('foot', {}).get(g['opp'], [])))
            o['meets'].append(dict(d=g['d'], ha=g['ha'], t=g['t'], r=g['r'], v=g['v']))
        OPPS[k] = list(opps.values())
        ICS[k] = [dict(g) for g in games]
        for g in games:
            for x in ('_opid', '_ty', '_gid', '_site', '_sub'): g.pop(x)
        TEAMS.append(dict(key=k, name=td['name'], short=td['short'], color=td['color'], tint=td['tint'],
                          photos=ex.get('photos', []), thumbs=ex.get('thumbs', []), media=ex.get('media'), feature=ex.get('feature'),
                          maxpreps=td['maxpreps'], rec=[w, l, t_], games=games))

    tpl = open(os.path.join(HERE, 'template.html')).read()
    tpl = re.sub(r'const TEAMS = \[.*?\];\n', lambda m: 'const TEAMS = ' + json.dumps(TEAMS, ensure_ascii=False) + ';\n', tpl, count=1, flags=re.S)
    tpl = re.sub(r'const OPPS = \{.*?\};\n', lambda m: 'const OPPS = ' + json.dumps(OPPS, ensure_ascii=False) + ';\n', tpl, count=1, flags=re.S)
    tpl = re.sub(r"const OPP_SYNCED = '.*?';", f"const OPP_SYNCED = '{SYNCED}';", tpl)
    rep = [
        ('<meta property="og:site_name" content="Maynard Tigers Soccer">', '<meta property="og:site_name" content="Maynard Tigers Basketball">'),
        ('content="Maynard Tigers soccer action photo"', 'content="Maynard Tigers basketball"'),
        ('<title>MHS Soccer Media 2026</title>', f'<title>MHS Basketball Media {SEASON}</title>'),
        ('<meta name="description" content="Maynard High School soccer — Fall 2026 photos, full-game video and highlight clips.">',
         f'<meta name="description" content="Maynard High School basketball — Winter {SEASON} schedules, scores, photos and game video.">'),
        ('.hero::after{content:"⚽️"', '.hero::after{content:"🏀"'),
        ('<h1>Maynard High School <span>Soccer</span> 2026</h1>', f'<h1>Maynard High School <span>Basketball</span> {SEASON}</h1>'),
        ('\n    <p>Photos · full-game video · highlight clips. Links are unlisted — share with friends &amp; family, just not the opposing coaches. 🐯</p>', ''),
        ('https://www.maxpreps.com/ma/maynard/maynard-tigers/soccer/girls/schedule/">MaxPreps</a>', 'https://www.maxpreps.com/ma/maynard/maynard-tigers/basketball/schedule/">MaxPreps</a>'),
        ("function fldClass(g){ if(g.fld==='Alumni Field') return 'alumni'; if(g.fld==='Fowler') return 'fowler'; return 'away'; }",
         "function fldClass(g){ if(g.fld==='MHS Gym') return 'alumni'; return 'away'; }"),
        ('<b>Home fields:</b> <span class="fld alumni">Alumni Field</span> <span class="fld fowler">Fowler</span> <span class="fld away">@ away</span> <span>— matching colors on the same row means both teams play in the same place.</span>',
         '<b>Home gym:</b> <span class="fld alumni">MHS Gym</span> <span class="fld away">@ away</span> <span>— JV and Varsity usually play back-to-back in the same gym.</span>'),
        ('<span class="t">${t.rec[2]} T</span>', "${t.rec[2]?`<span class=\"t\">${t.rec[2]} T</span>`:''}"),
        ('title="Win-loss-tie from countable games only.', 'title="Win-loss from countable games only.'),
        ("opponent's <b>league</b> record (W-L-T)", "opponent's <b>league</b> record (W-L)"),
        ('No 2026 footage found online yet.', f'No {SEASON} footage found online yet.'),
        ('times from Arbiter/MaxPreps', 'times from Arbiter'),
        ("<span class=\"btn ghost\">📸 No photos yet — album link coming when I get to a game</span>", "<span class=\"btn ghost\">📸 No photos yet — album link coming when I get to a game</span>"),
    ]
    for a, b in rep:
        assert a in tpl, a[:80]
        tpl = tpl.replace(a, b)
    tpl = re.sub(r'<span id="upd">[^<]*</span>', f'<span id="upd">{SYNCED}</span>', tpl)
    tpl = tpl.replace('https://randyjames.github.io/tm-99hj9ims/99hj9ims/', BASE)

    # no standings anywhere (team records, opponent records) -- scores only
    tpl = re.sub(r'\n      <span class="rec" title="[^\n]*', '', tpl, count=1)
    tpl = tpl.replace("sub:`${t.rec[0]}-${t.rec[1]}${t.rec[2]?'-'+t.rec[2]:''}`", "sub:(n=>n+' video'+(n===1?'':'s'))(t.games.reduce((a,g)=>a+g.v.length,0))")
    tpl = re.sub(r"function orTag\(g\)\{[^\n]*\}", "function orTag(g){ return ''; }", tpl, count=1)
    tpl = tpl.replace('\n      <div><span class="lgrec">${o.lg}<small>league</small></span> <span class="ovr">· ${o.all} overall</span></div>', '')
    tpl = re.sub(r'League opponents · records from <a [^>]*>Arbiter Live</a> as of \$\{OPP_SYNCED\}', 'League opponents · schedule from Arbiter Live', tpl)
    tpl = tpl.replace("Big number = opponent's <b>league</b> record (W-L). Soonest opponent first.", "Soonest opponent first.")
    for bad in ('class="rec"', 'lgrec">${o.lg}', 't.rec[0]', 'Big number'):
        assert bad not in tpl.split('<script>')[-1] or bad=='class="rec"' and 'class="rec" title' not in tpl, bad
    tpl = tpl.replace('SCRIMMAGE · not in record', 'SCRIMMAGE')
    # drop the 'Share this page' block (URL + QR), keep the source/updated note
    tpl = re.sub(r'<div class="foot">\s*<div>\s*<b>Share this page</b><br>\s*<a [^>]*>[^<]*</a>\s*(<small>.*?</small>)\s*</div>\s*<img [^>]*alt="QR code for this page">\s*</div>',
                 lambda m: '<div class="foot" style="grid-template-columns:1fr"><div>' + m.group(1) + '</div></div>', tpl, flags=re.S)
    assert 'Share this page' not in tpl
    # calendar subscribe links
    def gcal(name): return 'https://calendar.google.com/calendar/r?cid=' + quote(f'webcal://{BASE.split("://")[1]}cal/{name}.ics', safe='')
    links = ' · '.join(f'<a href="{gcal(k)}" target="_blank" rel="noopener">{n}</a>' for k, n in
                       [('all', 'All teams')] + [(t['key'], t['name'].replace('Junior Varsity', 'JV')) for t in TEAMS])
    cal = (f'<div class="calsub"><b>📅 Add to Google Calendar:</b> {links}'
           f'<small>Updates automatically when Arbiter changes. Apple/Outlook: subscribe to <a href="webcal://{BASE.split("://")[1]}cal/all.ics">webcal://…/cal/all.ics</a></small></div>')
    css = ('.calsub{margin:0 0 12px;font-size:14px;background:var(--paper);border:1px solid var(--line);border-radius:12px;padding:10px 14px}'
           '.calsub a{font-weight:600}.calsub small{display:block;color:var(--mute);margin-top:4px;font-size:12px}\n</style>')
    tpl = tpl.replace('\n</style>', '\n' + css, 1)
    a = '<p class="ask">'
    i = tpl.index(a); j = tpl.index('</p>', i) + 4
    tpl = tpl[:j] + '\n  ' + cal + tpl[j:]
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'site')
    pages = [('', None)] + [(t['key'] + '/', t) for t in TEAMS]
    for p, t in pages:
        s = tpl
        url = BASE + p
        if t:
            title = f"🏀 MHS {t['name']} {SEASON}"
            desc = f"Maynard {t['name']} basketball — schedule, scores, game video and photos."
        else:
            title = f"🏀 MHS Basketball {SEASON}"
            desc = "Schedules, scores, photos and game video — Varsity &amp; JV, boys &amp; girls."
        s = re.sub(r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{url}">', s)
        s = re.sub(r'<meta property="og:url" content="[^"]*">', f'<meta property="og:url" content="{url}">', s)
        s = re.sub(r'<meta (property|name)="(og|twitter):title" content="[^"]*">', lambda m: f'<meta {m.group(1)}="{m.group(2)}:title" content="{title}">', s)
        s = re.sub(r'<meta (property|name)="(og|twitter):description" content="[^"]*">', lambda m: f'<meta {m.group(1)}="{m.group(2)}:description" content="{desc}">', s)
        s = re.sub(r'<meta (property|name)="(og|twitter):image" content="[^"]*">', lambda m: f'<meta {m.group(1)}="{m.group(2)}:image" content="{BASE}og.jpg">', s)
        if t:
            s = s.replace("renderOpps();\nconst h = location.hash", f"renderOpps();\nselect('{t['key']}');\nconst h = location.hash")
        os.makedirs(os.path.join(out, p), exist_ok=True)
        open(os.path.join(out, p, 'index.html'), 'w').write(s)
    write_ics(out, TEAMS, ICS)
    print([(t['key'], len(t['games']), len(OPPS[t['key']])) for t in TEAMS])


def esc(v):
    return str(v).replace('\\', '\\\\').replace(';', '\\;').replace(',', '\\,').replace('\n', '\\n')


def fold(line):
    b = line.encode('utf-8'); out = []
    while len(b) > 74:
        cut = 74
        while (b[cut] & 0xC0) == 0x80: cut -= 1
        out.append(b[:cut].decode()); b = b[cut:]
    out.append(b.decode())
    return '\r\n '.join(out)


VTZ = '''BEGIN:VTIMEZONE
TZID:America/New_York
BEGIN:DAYLIGHT
TZOFFSETFROM:-0500
TZOFFSETTO:-0400
TZNAME:EDT
DTSTART:19700308T020000
RRULE:FREQ=YEARLY;BYMONTH=3;BYDAY=2SU
END:DAYLIGHT
BEGIN:STANDARD
TZOFFSETFROM:-0400
TZOFFSETTO:-0500
TZNAME:EST
DTSTART:19701101T020000
RRULE:FREQ=YEARLY;BYMONTH=11;BYDAY=1SU
END:STANDARD
END:VTIMEZONE'''


def events(t, games):
    stamp = STAMP
    url = BASE + t['key'] + '/'
    for g in games:
        if g['r'] == 'Canceled' or (g['r'] or '').startswith('PPD'):
            continue
        uid = f"{g['_gid'] or g['d'] + '-' + re.sub(r'\W', '', g['opp'])}-{t['key']}@mhs-basketball"
        summ = f"🏀 {t['short']} {'vs' if g['ha'] == 'H' else '@'} {g['opp']}"
        if g['n'] == 'Scrimmage': summ += ' (scrimmage)'
        if g['r'] and g['r'][0] in 'WL' and re.match(r'[WL] \d', g['r']): summ += f" — {g['r']}"
        if g['_site'] == 'Maynard High School':
            loc = 'Maynard High School — MHS Gym, 1 Tiger Drive, Maynard, MA 01754'
        else:
            loc = ' — '.join(x for x in (g['_site'], g['_sub']) if x and x != 'Not Listed')
        desc = [t['name'] + (' · ' + g['n'] if g['n'] else ''), 'Schedule, scores & video: ' + url]
        desc += [f"{v['l']}: {v['u']}" for v in g['v']]
        lines = ['BEGIN:VEVENT', f'UID:{uid}', f'DTSTAMP:{stamp}']
        m = re.match(r'(\d{1,2}):(\d{2}) ([AP]M)', g['t'] or '')
        day = dt.date.fromisoformat(g['d'])
        if m:
            h = int(m.group(1)) % 12 + (12 if m.group(3) == 'PM' else 0)
            st = dt.datetime(day.year, day.month, day.day, h, int(m.group(2)))
            en = st + dt.timedelta(minutes=90)
            lines += [f"DTSTART;TZID=America/New_York:{st:%Y%m%dT%H%M%S}", f"DTEND;TZID=America/New_York:{en:%Y%m%dT%H%M%S}"]
        else:
            lines += [f"DTSTART;VALUE=DATE:{day:%Y%m%d}", f"DTEND;VALUE=DATE:{day + dt.timedelta(days=1):%Y%m%d}"]
            summ += ' (time TBA)'
        lines += [f'SUMMARY:{esc(summ)}', f'LOCATION:{esc(loc)}', f"DESCRIPTION:{esc(chr(10).join(desc))}", f'URL:{url}', 'END:VEVENT']
        yield from lines


def write_ics(out, TEAMS, ICS):
    os.makedirs(os.path.join(out, 'cal'), exist_ok=True)
    sets = [('all', 'MHS Basketball (all teams)', TEAMS)] + [(t['key'], f"MHS {t['name']} Basketball", [t]) for t in TEAMS]
    for name, title, ts in sets:
        L = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Maynard Tigers//MHS Basketball Media//EN', 'CALSCALE:GREGORIAN',
             'METHOD:PUBLISH', f'X-WR-CALNAME:{esc(title)}', 'X-WR-TIMEZONE:America/New_York',
             'REFRESH-INTERVAL;VALUE=DURATION:PT6H', 'X-PUBLISHED-TTL:PT6H'] + VTZ.split('\n')
        for t in ts:
            L += list(events(t, ICS[t['key']]))
        L.append('END:VCALENDAR')
        with open(os.path.join(out, 'cal', name + '.ics'), 'w', newline='') as f:
            f.write('\r\n'.join(fold(x) for x in L) + '\r\n')


if __name__ == '__main__':
    main()
