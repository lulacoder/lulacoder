"""Generate the animated SVGs for the lulacoder profile README.

Writes hero.svg, card-*.svg, stack.svg and rally.svg into dist/.
Standard library only. Needs GITHUB_TOKEN for the GitHub API.
"""
import base64
import datetime as dt
import json
import math
import os
import urllib.request
from html import escape

USER = 'lulacoder'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, 'assets')
OUT = os.path.join(ROOT, 'dist')
ADDIS = dt.timezone(dt.timedelta(hours=3))

# Theme tokens from leule.dev (dark).
CANVAS, PANEL, SURFACE, LINE = '#09090b', '#0e0e11', '#17171b', '#28282e'
INK, MUTED, FAINT, ACCENT = '#fafafa', '#a3a3ad', '#85858f', '#f05a70'
LIVE, BALL = '#34d399', '#d9f24a'
RAMP = ['#1a1a1f', '#4c1d28', '#85283d', '#c53b55', '#f05a70']
MONO = "'Geist Mono', ui-monospace, SFMono-Regular, Menlo, monospace"
SANS = "'Geist', ui-sans-serif, system-ui, -apple-system, sans-serif"
DISPLAY = "'Bricolage Grotesque', 'Geist', ui-sans-serif, system-ui, sans-serif"

PROJECTS = [
    dict(slug='fixmyaddis', name='FixMyAddis', host='fixmyaddis.com', role='Core backend + web',
         lines=['Residents report city problems and follow', 'them until they are actually fixed.'],
         stack=['NestJS', 'Prisma', 'BullMQ', 'Meilisearch']),
    dict(slug='jora', name='Jora Events', host='jora.events', role='Core frontend',
         lines=['Event discovery and ticketing for Addis,', 'paid with Chapa mobile wallets.'],
         stack=['React Router', 'Laravel', 'Redis']),
    dict(slug='visit-oromia', name='Visit Oromia', host='visitoromia.org', role='Redesign + CMS',
         lines=['A tourism site for exploring Oromia,', 'rebuilt on a headless CMS.'],
         stack=['Next.js', 'Strapi']),
    dict(slug='tripways', name='Tripways Hotels', host='tripwayshotel.site', role='Full-stack, solo',
         lines=['Bookings, staff tools and Chapa payments;', 'web and mobile share one Convex backend.'],
         stack=['Convex', 'Clerk', 'Expo']),
]

STACK = [('typescript', 'TypeScript'), ('nextdotjs', 'Next.js'), ('react', 'React Native'), ('expo', 'Expo'),
         ('tailwindcss', 'Tailwind'), ('convex', 'Convex'), ('nestjs', 'NestJS'), ('effect', 'Effect'),
         ('postgresql', 'PostgreSQL'), ('prisma', 'Prisma'), ('redis', 'Redis'), ('cloudflare', 'Cloudflare')]


# ------------------------------------------------------------------ data
def api(url, body=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None, headers={
        'Authorization': f"Bearer {os.environ['GITHUB_TOKEN']}",
        'Accept': 'application/vnd.github+json',
        'User-Agent': 'profile-readme-generator',
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def fetch_calendar():
    q = '''query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
      totalContributions weeks{contributionDays{date contributionCount contributionLevel}}}}}}'''
    data = api('https://api.github.com/graphql', {'query': q, 'variables': {'login': USER}})
    return data['data']['user']['contributionsCollection']['contributionCalendar']


def fetch_commits(n=3):
    url = (f'https://api.github.com/search/commits?q=author:{USER}+merge:false'
           f'+-repo:{USER}/{USER}&sort=author-date&order=desc&per_page={n}')
    out = []
    for it in api(url)['items']:
        when = dt.datetime.fromisoformat(it['commit']['author']['date'])
        out.append((it['sha'][:7], it['commit']['message'].split('\n')[0], when))
    return out


def fetch_avatar():
    try:
        with urllib.request.urlopen(f'https://github.com/{USER}.png?size=280', timeout=30) as r:
            return r.read(), r.headers.get_content_type()
    except Exception:
        return open(os.path.join(ASSETS, 'img', 'avatar.jpg'), 'rb').read(), 'image/jpeg'


LEVEL = {'NONE': 0, 'FIRST_QUARTILE': 1, 'SECOND_QUARTILE': 2, 'THIRD_QUARTILE': 3, 'FOURTH_QUARTILE': 4}


def shape(cal):
    days = []
    for wi, wk in enumerate(cal['weeks']):
        for d in wk['contributionDays']:
            date = dt.date.fromisoformat(d['date'])
            days.append(dict(w=wi, d=(date.weekday() + 1) % 7, n=d['contributionCount'],
                             lv=LEVEL[d['contributionLevel']], date=date))
    longest = run = 0
    for x in days:
        run = run + 1 if x['n'] else 0
        longest = max(longest, run)
    current = 0
    for i, x in enumerate(reversed(days)):
        if x['n']:
            current += 1
        elif i:  # today may still be empty
            break
    return dict(days=days, weeks=cal['weeks'], nw=len(cal['weeks']), total=cal['totalContributions'],
                longest=longest, current=current, active=sum(1 for x in days if x['n']))


# ------------------------------------------------------------------ svg helpers
def b64(raw, mime):
    return f'data:{mime};base64,' + base64.b64encode(raw).decode()


def asset(*p):
    return open(os.path.join(ASSETS, *p), 'rb').read()


FONT_FILES = {'Geist': 'geist.woff2', 'Geist Mono': 'geist-mono.woff2', 'Bricolage Grotesque': 'bricolage.woff2'}


def fonts(*families):
    return ''.join(
        f"@font-face{{font-family:'{f}';src:url({b64(asset('fonts', FONT_FILES[f]), 'font/woff2')}) format('woff2');"
        f"font-weight:100 900;font-display:block}}" for f in families)


def svg(w, h, css, body, families=('Geist Mono',), title=''):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img">'
            f'<title>{escape(title)}</title><style>{fonts(*families)}{css}'
            '@media (prefers-reduced-motion:reduce){*{animation:none!important}.ball,.sh{display:none}}</style>'
            f'{body}</svg>')


def ago(when, now):
    s = (now - when).total_seconds()
    for unit, secs in (('y', 31536000), ('mo', 2592000), ('w', 604800), ('d', 86400), ('h', 3600), ('m', 60)):
        if s >= secs:
            return f'{int(s // secs)}{unit}'
    return 'now'


def clip(text, n):
    return text if len(text) <= n else text[:n - 1].rstrip() + '…'


# ------------------------------------------------------------------ hero
def hero(stats, commits, avatar, now):
    W, H = 720, 330
    X = 268
    css = f'''
.eb{{font:600 11px {MONO};fill:{ACCENT};letter-spacing:.08em}}
.nm{{font:800 50px {DISPLAY};fill:{INK};letter-spacing:-.035em}}
.tg{{font:400 15.5px {SANS};fill:{MUTED}}}
.cm{{font:500 11.5px {MONO};fill:{MUTED}}}.sha{{fill:{ACCENT}}}.rp{{fill:{FAINT}}}
.chip{{font:500 11px {MONO};fill:{INK}}}.cap{{font:500 9.5px {MONO};fill:{FAINT};letter-spacing:.04em}}
.in{{animation:in .6s cubic-bezier(.23,1,.32,1) both}}
@keyframes in{{from{{opacity:0;transform:translateY(8px)}}to{{opacity:1;transform:none}}}}
.pulse{{animation:pulse 2s ease-in-out infinite}}@keyframes pulse{{50%{{opacity:.3}}}}
.scan{{animation:scan 5s ease-in-out infinite}}
@keyframes scan{{0%{{transform:translateY(0);opacity:0}}10%{{opacity:.9}}90%{{opacity:.9}}100%{{transform:translateY(212px);opacity:0}}}}
'''
    b = [f'''<defs>
<filter id="duo" color-interpolation-filters="sRGB"><feColorMatrix type="saturate" values="0"/>
<feComponentTransfer><feFuncR type="table" tableValues="0.98 0.95 0.55 0.06 0.035"/>
<feFuncG type="table" tableValues="0.62 0.55 0.25 0.04 0.035"/><feFuncB type="table" tableValues="0.68 0.6 0.3 0.05 0.043"/></feComponentTransfer></filter>
<clipPath id="av"><rect x="28" y="28" width="212" height="212" rx="14"/></clipPath>
<pattern id="dots" width="14" height="14" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".8" fill="#fff" fill-opacity=".06"/></pattern>
<linearGradient id="sc" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{ACCENT}" stop-opacity="0"/><stop offset="1" stop-color="{ACCENT}" stop-opacity=".5"/></linearGradient>
</defs>''',
         f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="16" fill="{CANVAS}" stroke="{LINE}"/>',
         f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="16" fill="url(#dots)"/>',
         f'<g clip-path="url(#av)"><rect x="28" y="28" width="212" height="212" fill="{CANVAS}"/>'
         f'<image href="{b64(*avatar)}" x="10" y="18" width="248" height="248" filter="url(#duo)" preserveAspectRatio="xMidYMid slice"/>'
         f'<rect class="scan" x="28" y="10" width="212" height="18" fill="url(#sc)"/></g>',
         f'<rect x="28.5" y="28.5" width="211" height="211" rx="14" fill="none" stroke="{LINE}"/>',
         f'<text x="28" y="262" class="cap">FIG. 1 — THE ENGINEER, IN PENCIL</text>',
         f'<text x="{X}" y="52" class="eb in">RELEASE v{now:%Y.%m.%d}</text>',
         f'<rect x="{X+148}" y="40" width="48" height="17" rx="8.5" fill="{LIVE}22" stroke="{LIVE}66"/>'
         f'<text x="{X+172}" y="52" text-anchor="middle" style="font:600 9.5px {MONO};fill:{LIVE}">latest</text>',
         f'<text x="{X-2}" y="102" class="nm in" style="animation-delay:.1s">Leul Tesfaye</text>',
         f'<text x="{X}" y="132" class="tg in" style="animation-delay:.2s">I build <tspan fill="{ACCENT}">full-stack products</tspan>, from the database</text>',
         f'<text x="{X}" y="153" class="tg in" style="animation-delay:.25s">to the deploy. Full-stack @ Jirtuu Software Labs.</text>']
    by = 172
    b += [f'<rect x="{X}" y="{by}" width="{W-X-28}" height="88" rx="10" fill="{PANEL}" stroke="{LINE}"/>',
          f'<text x="{X+14}" y="{by+19}" class="cap">$ git log --author=leul -3</text>',
          f'<circle class="pulse" cx="{W-46}" cy="{by+15}" r="3" fill="{ACCENT}"/>'
          f'<text x="{W-54}" y="{by+19}" text-anchor="end" class="cap">LIVE</text>']
    for i, (sha, msg, when) in enumerate(commits[:3]):
        y, delay = by + 41 + i*18, .45 + i*.15
        b.append(f'<text x="{X+14}" y="{y}" class="cm in" style="animation-delay:{delay:.2f}s">'
                 f'<tspan class="sha">{sha}</tspan>  {escape(clip(msg, 44))}</text>'
                 f'<text x="{W-42}" y="{y}" text-anchor="end" class="cm rp in" style="animation-delay:{delay:.2f}s">{ago(when, now)}</text>')
    streak = (f"{stats['current']}-day streak" if stats['current'] > 1 else f"{stats['longest']}-day best streak")
    chips = [('🔥', ACCENT, streak), ('◆', ACCENT, f"{stats['total']:,} contributions"),
             ('▲', ACCENT, '7 projects live'), ('●', LIVE, 'Open to opportunities')]
    cx, cy = 28, 288
    for i, (ic, col, t) in enumerate(chips):
        w = 26 + len(t)*6.7
        b.append(f'<g class="in" style="animation-delay:{.8+i*.08:.2f}s"><rect x="{cx}" y="{cy-15}" width="{w:.0f}" height="24" rx="12" fill="{SURFACE}" stroke="{LINE}"/>'
                 f'<text x="{cx+11}" y="{cy+1}" class="chip"><tspan fill="{col}">{ic}</tspan> {t}</text></g>')
        cx += w + 8
    return svg(W, H, css, ''.join(b), ('Geist', 'Geist Mono', 'Bricolage Grotesque'),
               'Leul Tesfaye: I build full-stack products, from the database to the deploy.')


# ------------------------------------------------------------------ project cards
def card(p, i):
    W, H, iw, ih = 360, 362, 336, 189
    css = f'''
.kb{{transform-box:fill-box;transform-origin:50% 40%;animation:kb 16s ease-in-out infinite alternate}}
@keyframes kb{{from{{transform:scale(1)}}to{{transform:scale(1.09)}}}}
.pulse{{animation:pulse 2s ease-in-out infinite}}@keyframes pulse{{50%{{opacity:.3}}}}
.ix{{font:600 11px {MONO};fill:{ACCENT}}}.ro{{font:500 10.5px {MONO};fill:{FAINT}}}
.nm{{font:700 22px {DISPLAY};fill:{INK};letter-spacing:-.02em}}.ds{{font:400 12.5px {SANS};fill:{MUTED}}}
.st{{font:500 10px {MONO};fill:{INK}}}.url{{font:500 10px {MONO};fill:{MUTED}}}
'''
    shot = b64(asset('img', p['slug'] + '.jpg'), 'image/jpeg')
    b = [f'<defs><clipPath id="sh"><rect x="12" y="36" width="{iw}" height="{ih}"/></clipPath>'
         f'<linearGradient id="fd" x1="0" y1="0" x2="0" y2="1"><stop offset=".6" stop-color="{PANEL}" stop-opacity="0"/>'
         f'<stop offset="1" stop-color="{PANEL}" stop-opacity=".9"/></linearGradient></defs>',
         f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="14" fill="{PANEL}" stroke="{LINE}"/>',
         f'<rect x="12" y="12" width="{iw}" height="{ih+24}" rx="9" fill="{SURFACE}"/>',
         ''.join(f'<circle cx="{25+k*11}" cy="24" r="3.2" fill="#3f3f46"/>' for k in range(3)),
         f'<rect x="70" y="16" width="200" height="16" rx="8" fill="{CANVAS}"/>'
         f'<text x="170" y="27.5" text-anchor="middle" class="url">{p["host"]}</text>',
         f'<circle class="pulse" cx="{W-56}" cy="24" r="3" fill="{LIVE}"/>'
         f'<text x="{W-22}" y="27.5" text-anchor="end" style="font:600 9.5px {MONO};fill:{LIVE}">LIVE</text>',
         f'<g clip-path="url(#sh)"><image class="kb" href="{shot}" x="12" y="36" width="{iw}" height="{ih}" preserveAspectRatio="xMidYMid slice"/>'
         f'<rect x="12" y="36" width="{iw}" height="{ih}" fill="url(#fd)"/></g>']
    ty = 36 + ih + 30
    b += [f'<text x="16" y="{ty-1}" class="ix">0{i+1}</text><text x="{W-16}" y="{ty-1}" text-anchor="end" class="ro">{p["role"]}</text>',
          f'<text x="15" y="{ty+24}" class="nm">{escape(p["name"])} <tspan style="font:500 15px {MONO};fill:{FAINT}">↗</tspan></text>']
    b += [f'<text x="16" y="{ty+44+k*16}" class="ds">{escape(ln)}</text>' for k, ln in enumerate(p['lines'])]
    x = 16
    for t in p['stack']:
        w = 14 + len(t)*6.1
        b.append(f'<rect x="{x:.0f}" y="{H-30}" width="{w:.0f}" height="18" rx="5" fill="{SURFACE}" stroke="{LINE}"/>'
                 f'<text x="{x+7:.0f}" y="{H-17.5}" class="st">{t}</text>')
        x += w + 5
    return svg(W, H, css, ''.join(b), ('Geist', 'Geist Mono', 'Bricolage Grotesque'), f"{p['name']}: {' '.join(p['lines'])}")


# ------------------------------------------------------------------ stack
def stack():
    W, H, ph, gap = 720, 132, 30, 8
    css = f'''
.k{{font:600 10.5px {MONO};fill:{ACCENT};letter-spacing:.12em}}.c{{font:500 11px {MONO};fill:{FAINT}}}
.lb{{font:500 12px {MONO};fill:{INK}}}
.in{{animation:in .5s cubic-bezier(.23,1,.32,1) both}}
@keyframes in{{from{{opacity:0;transform:translateY(6px)}}to{{opacity:1;transform:none}}}}
'''
    rows = [STACK[:6], STACK[6:]]
    widths = lambda r: [40 + len(lbl)*7.3 for _, lbl in r]
    b = [f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="14" fill="{CANVAS}" stroke="{LINE}"/>',
         f'<text x="24" y="30" class="k">DAILY DRIVERS</text>',
         f'<text x="{W-24}" y="30" text-anchor="end" class="c">interface → api → data → platform</text>']
    n = 0
    for r, row in enumerate(rows):
        ws = widths(row)
        x = (W - (sum(ws) + gap*(len(ws)-1))) / 2
        y = 48 + r*(ph + 10)
        for (icon, label), w in zip(row, ws):
            ic = b64(asset('icons', icon + '.svg'), 'image/svg+xml')
            b.append(f'<g class="in" style="animation-delay:{n*.05:.2f}s"><rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{ph}" rx="8" fill="{SURFACE}" stroke="{LINE}"/>'
                     f'<image href="{ic}" x="{x+11:.1f}" y="{y+8}" width="14" height="14"/>'
                     f'<text x="{x+31:.1f}" y="{y+19.5}" class="lb">{label}</text></g>')
            x += w + gap
            n += 1
    return svg(W, H, css, ''.join(b), ('Geist Mono',), 'Daily drivers: ' + ', '.join(l for _, l in STACK))


# ------------------------------------------------------------------ rally
def rally(stats):
    days, weeks, NW = stats['days'], stats['weeks'], stats['nw']
    CELL, GAP = 10, 3
    STEP = CELL + GAP
    W = 720
    GX = (W - NW*STEP) / 2 + 12
    GY = 58
    H = GY + 7*STEP + 52
    hop = 0.16
    T = NW*hop + 2.0
    lands = []
    for w in range(NW):
        best = max((x for x in days if x['w'] == w), key=lambda x: x['n'])
        lands.append((GX + w*STEP + CELL/2, GY + (best['d'] if best['n'] else 3)*STEP + CELL/2))
    kf, sk = [], []
    for i in range(NW - 1):
        (x0, y0), (x1, y1) = lands[i], lands[i+1]
        for j in range(8):
            t = j/8
            pct = (i + t)*hop/T*100
            x, yl = x0 + (x1-x0)*t, y0 + (y1-y0)*t
            kf.append(f'{pct:.3f}%{{transform:translate({x:.1f}px,{yl - 104*t*(1-t):.1f}px)}}')
            sk.append(f'{pct:.3f}%{{transform:translate({x:.1f}px,{yl+3:.1f}px) scale({1-2.2*t*(1-t):.2f})}}')
    xe, ye = lands[-1]
    end = (NW-1)*hop/T*100
    kf.append(f'{end:.3f}%,100%{{transform:translate({xe:.1f}px,{ye:.1f}px)}}')
    sk.append(f'{end:.3f}%,100%{{transform:translate({xe:.1f}px,{ye+3:.1f}px)}}')
    css = f'''
.lbl{{font:500 9px {MONO};fill:{FAINT}}}.t{{font:500 11px {MONO};fill:{MUTED}}}.tb{{fill:{INK};font-weight:600}}
.k{{font:600 10.5px {MONO};fill:{ACCENT};letter-spacing:.12em}}
.ball{{animation:ball {T}s linear infinite}}@keyframes ball{{{''.join(kf)}}}
.sh{{animation:sh {T}s linear infinite}}@keyframes sh{{{''.join(sk)}}}
.on{{animation:lit {T}s linear infinite backwards}}
@keyframes lit{{0%{{opacity:0}}1%{{opacity:1}}{(T-1.2)/T*100:.1f}%{{opacity:1}}{(T-.4)/T*100:.1f}%{{opacity:0}}100%{{opacity:0}}}}
.hit{{opacity:0;transform-box:fill-box;transform-origin:center;animation:hit {T}s ease-out infinite}}
@keyframes hit{{0%{{opacity:.9;transform:scale(.6)}}4%{{opacity:0;transform:scale(2.6)}}100%{{opacity:0}}}}
'''
    b = [f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="14" fill="{CANVAS}" stroke="{LINE}"/>',
         f'<text x="24" y="30" class="k">RALLY · LAST 12 MONTHS</text>',
         f'<text x="{W-24}" y="30" text-anchor="end" class="lbl" style="font-size:10px">game · set · ship</text>']
    last = None
    for w, wk in enumerate(weeks):
        d0 = dt.date.fromisoformat(wk['contributionDays'][0]['date'])
        if d0.month != last and d0.day <= 7 and w < NW - 1:
            b.append(f'<text x="{GX + w*STEP:.1f}" y="{GY-8}" class="lbl">{d0:%b}</text>')
            last = d0.month
    for d, n in ((1, 'Mon'), (3, 'Wed'), (5, 'Fri')):
        b.append(f'<text x="{GX-8:.1f}" y="{GY + d*STEP + 8}" class="lbl" text-anchor="end">{n}</text>')
    for x in days:
        px, py = GX + x['w']*STEP, GY + x['d']*STEP
        b.append(f'<rect x="{px:.1f}" y="{py}" width="{CELL}" height="{CELL}" rx="2" fill="{RAMP[x["lv"]]}" opacity="{1 if not x["lv"] else .22}"/>')
        if x['lv']:
            b.append(f'<rect class="on" style="animation-delay:{x["w"]*hop:.2f}s" x="{px:.1f}" y="{py}" width="{CELL}" height="{CELL}" rx="2" fill="{RAMP[x["lv"]]}"/>')
    netx = GX + (NW//2)*STEP - GAP/2
    b.append(f'<line x1="{netx:.1f}" y1="{GY-3}" x2="{netx:.1f}" y2="{GY+7*STEP+2}" stroke="{FAINT}" stroke-dasharray="2 2"/>'
             f'<circle cx="{netx:.1f}" cy="{GY-3}" r="1.6" fill="{FAINT}"/>')
    for w, (x, y) in enumerate(lands):
        b.append(f'<circle class="hit" style="animation-delay:{w*hop:.2f}s" cx="{x:.1f}" cy="{y:.1f}" r="5" fill="none" stroke="{BALL}" stroke-width="1.2"/>')
    b.append('<ellipse class="sh" cx="0" cy="0" rx="4" ry="1.6" fill="#000" opacity=".55"/>')
    b.append(f'<g class="ball"><circle r="4.2" fill="{BALL}"/><path d="M-3.4,-2.2 Q0,0 -3.4,2.2 M3.4,-2.2 Q0,0 3.4,2.2" stroke="#fff" stroke-width=".7" fill="none" opacity=".8"/></g>')
    ty = GY + 7*STEP + 30
    b.append(f'<text x="{GX:.1f}" y="{ty}" class="t"><tspan fill="{ACCENT}">●</tspan> <tspan class="tb">{stats["total"]:,} shots</tspan>'
             f'<tspan dx="10">· {stats["active"]} days on court · longest rally {stats["longest"]} days</tspan></text>')
    return svg(W, H, css, ''.join(b), ('Geist Mono',),
               f"Contribution graph as a tennis rally: {stats['total']} contributions in the last year")


def main():
    now = dt.datetime.now(ADDIS)
    stats = shape(fetch_calendar())
    os.makedirs(OUT, exist_ok=True)
    files = {'hero.svg': hero(stats, fetch_commits(), fetch_avatar(), now),
             'stack.svg': stack(), 'rally.svg': rally(stats)}
    for i, p in enumerate(PROJECTS):
        files[f"card-{p['slug']}.svg"] = card(p, i)
    for name, body in files.items():
        with open(os.path.join(OUT, name), 'w') as f:
            f.write(body)
        print(f'{name:24} {len(body)/1024:7.1f} KB')


if __name__ == '__main__':
    main()
