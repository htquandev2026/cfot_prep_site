"""Builds the static marketing site for the CFOT Prep app.

Questions, concept cards and the reference sheet are read straight from the app
(../cfot_prep/assets/data), so the site always matches what ships. Only
questions from the app's FREE set are published, never paid content.

    python build.py                          # writes ./public
    python -m http.server -d public 8001     # preview at http://localhost:8001

No dependencies except Pillow (icons and the share image).
"""
import html
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
APP = ROOT.parent / 'cfot_prep'
DATA = APP / 'assets' / 'data'
OUT = ROOT / 'public'

# ----------------------------------------------------------------- settings
DOMAIN = 'https://cfotprep.com'
BRAND = 'CFOT Prep'
CONTACT = 'htquandev2026@gmail.com'
# App Store listing (live since 2026-12-18)
APP_STORE = 'https://apps.apple.com/us/app/cfot-prep-fiber-optic-exam/id6840890342'
APP_STORE_ID = '6840890342'
PRICE = '$39.99'
SITE_UPDATED = '2026-12-18'
GSC_VERIFY = None
# Cloudflare Web Analytics token for this domain (each domain has its own).
# None = no beacon on any page.
CF_ANALYTICS_TOKEN = 'e8d92f30d9124537ae4bfd3afbe3cec9'
FREE_COUNT = 100           # must match freeQuestionIds(count:) in the app
N_MATH = 20

# Same keys as `Domain` in lib/data/models/question.dart.
DOMAINS = [
    dict(key='Fiber Theory', short='Fiber theory', slug='fiber-theory',
         intro='How light travels in glass: core and cladding, total internal reflection, singlemode vs '
               'multimode, wavelengths, attenuation, dispersion and bandwidth.'),
    dict(key='Cables & Components', short='Cables & components', slug='cables-components',
         intro='Tight-buffered and loose-tube cable, jackets and ratings, the 12-fiber color code, '
               'strength members, enclosures, patch panels and passive components.'),
    dict(key='Connectors & Termination', short='Connectors & termination', slug='connectors-termination',
         intro='SC, LC, ST, MPO and APC vs UPC, epoxy/polish, prepolished splice-on connectors, '
               'end-face inspection and cleaning, and typical connector loss.'),
    dict(key='Splicing', short='Splicing', slug='splicing',
         intro='Fusion and mechanical splicing, stripping, cleaving, splice loss and why the splicer\'s '
               'estimate is not a measurement, protection sleeves and splice trays.'),
    dict(key='Testing & Troubleshooting', short='Testing & troubleshooting', slug='testing-troubleshooting',
         intro='The largest topic: visual fault locators, light source and power meter loss testing, '
               'reference methods, OTDR traces, events, dead zones and finding faults.'),
    dict(key='Installation & Safety', short='Installation & safety', slug='installation-safety',
         intro='Eye safety, fiber scraps, chemicals, pulling tension and bend radius, aerial, underground '
               'and premises installation, documentation and fire codes.'),
    dict(key='Loss Budget & dB Math', short='Loss budget & dB math', slug='loss-budget-db-math',
         intro='dB and dBm, the 3 dB rule, loss budgets, power budgets and margin, splitters and PON, '
               'and working a budget backwards for maximum length or connector count.'),
    dict(key='Networks & Applications', short='Networks & applications', slug='networks-applications',
         intro='FTTH and PON, Ethernet over fiber, data centers, wavelength-division multiplexing, '
               'and how link design follows from the application.'),
]

DB_MATH = [
    dict(id='3db', title='The 3 dB rule',
         q='A source puts 2 mW into a link. How much power is left after 3 dB, 6 dB and 10 dB of loss?',
         formula='−3 dB = ½ power · −6 dB = ¼ · −10 dB = 1/10',
         steps=['3 dB: 2 mW × ½ = 1 mW', '6 dB: 2 mW × ¼ = 0.5 mW', '10 dB: 2 mW × 1/10 = 0.2 mW'],
         ans='1 mW, 0.5 mW, 0.2 mW',
         trap='dB is a ratio on a log scale. 6 dB is not "twice as much loss as 3 dB" in power; it is half of a half.'),
    dict(id='budget', title='Optical loss budget',
         q='A 5 km singlemode link at 1310 nm has 2 mated connector pairs and 4 fusion splices. '
           'Use 0.35 dB/km, 0.75 dB per connector pair and 0.3 dB per splice. What is the loss budget?',
         formula='Total = fiber (km × dB/km) + connector pairs × loss + splices × loss',
         steps=['Fiber: 5 × 0.35 = 1.75 dB', 'Connectors: 2 × 0.75 = 1.50 dB', 'Splices: 4 × 0.3 = 1.20 dB',
                '1.75 + 1.50 + 1.20 = 4.45 dB'],
         ans='4.45 dB',
         trap='Count mated connector PAIRS, not individual connectors. Two connectors on each end of a patch is still one pair per joint.'),
    dict(id='margin', title='Power budget and link margin',
         q='The transmitter outputs −3 dBm and the receiver sensitivity is −28 dBm. The link loss is 4.45 dB. What is the margin?',
         formula='Power budget = Tx power − Rx sensitivity; Margin = power budget − link loss',
         steps=['Power budget: −3 − (−28) = 25 dB', 'Margin: 25 − 4.45 = 20.55 dB'],
         ans='20.55 dB of margin',
         trap='Subtracting a negative dBm adds. −3 − (−28) is 25, not −31.'),
    dict(id='meter', title='Loss from a power meter reading',
         q='After setting the reference, the meter read −10.0 dBm. Through the link it reads −14.2 dBm. What is the loss?',
         formula='Loss (dB) = reference (dBm) − measured (dBm)',
         steps=['−10.0 − (−14.2) = 4.2 dB'],
         ans='4.2 dB',
         trap='dBm − dBm gives dB. The answer is a loss in dB, not a power in dBm.'),
    dict(id='maxconn', title='Reverse: maximum connector pairs',
         q='A multimode link has a 5.0 dB budget and 1.2 km of fiber at 3.0 dB/km. Connector pairs are 0.75 dB each. '
           'How many connector pairs can you add?',
         formula='Pairs = (budget − fixed losses) ÷ loss per pair, rounded DOWN',
         steps=['Fiber: 1.2 × 3.0 = 3.6 dB', 'Left: 5.0 − 3.6 = 1.4 dB', '1.4 ÷ 0.75 = 1.87 → 1 pair'],
         ans='1 connector pair',
         trap='Always round down. Rounding 1.87 up to 2 puts the link over budget.'),
    dict(id='maxlen', title='Reverse: maximum link length',
         q='A 10 dB budget must cover 2 connector pairs (0.75 dB) and 4 splices (0.3 dB). Fiber loss is 0.4 dB/km. How long can the link be?',
         formula='Length = (budget − connectors − splices) ÷ dB/km',
         steps=['Connectors: 2 × 0.75 = 1.5 dB', 'Splices: 4 × 0.3 = 1.2 dB', 'Left for fiber: 10 − 1.5 − 1.2 = 7.3 dB',
                '7.3 ÷ 0.4 = 18.25 km'],
         ans='about 18.2 km',
         trap=None),
    dict(id='splitter', title='Splitter loss',
         q='What is the ideal loss of a 1×32 PON splitter?',
         formula='Each 1×2 split ≈ 3 dB; 1×N = log₂(N) splits (or 10 × log₁₀ N)',
         steps=['32 = 2⁵, so 5 splits', '5 × 3 dB ≈ 15 dB (10 × log₁₀ 32 = 15.05 dB)',
                'Real splitters add excess loss: about 17 to 18 dB'],
         ans='about 15 dB ideal, 17–18 dB real',
         trap='Splitter loss grows with the log of the split count. A 1×32 is not 32 times worse than a 1×2.'),
    dict(id='pon', title='Will the ONT light up?',
         q='An OLT launches +3 dBm. The path has a 1×32 splitter (17.5 dB), 20 km of fiber at 0.3 dB/km and 2 connector pairs (0.75 dB). '
           'The ONT needs at least −28 dBm. Does it work?',
         formula='Received = launch − total loss; compare with sensitivity',
         steps=['Fiber: 20 × 0.3 = 6.0 dB', 'Total: 17.5 + 6.0 + 1.5 = 25.0 dB', 'Received: +3 − 25 = −22 dBm',
                '−22 dBm is stronger than −28 dBm → 6 dB margin'],
         ans='Yes, with 6 dB of margin',
         trap='−22 dBm is MORE light than −28 dBm. Less negative means more power.'),
    dict(id='attenuator', title='Sizing an attenuator',
         q='A short link delivers −1 dBm, but the receiver overloads above −3 dBm and works down to −20 dBm. What attenuator do you need?',
         formula='Attenuation needed ≥ received − max input',
         steps=['−1 − (−3) = 2 dB minimum', 'A 5 dB attenuator lands the signal at −6 dBm, safely inside the range'],
         ans='at least 2 dB; a 5 dB pad is a good choice',
         trap='Too much light is a real fault on short singlemode links. More power is not always better.'),
    dict(id='dbm-mw', title='dBm ↔ mW',
         q='Convert −13 dBm and +7 dBm to milliwatts.',
         formula='mW = 10^(dBm ÷ 10)',
         steps=['−13 dBm: 10^(−1.3) = 0.05 mW (−10 dB = 1/10, −3 dB more = ½ → 0.05)',
                '+7 dBm: 10^(0.7) = 5 mW (+10 dB = ×10, −3 dB = ½ → 5)'],
         ans='0.05 mW; 5 mW',
         trap='Never add two dBm values. You can add dB to dBm, or subtract dBm from dBm to get dB.'),
]

OTDR = [
    dict(id='gainer', title='The "gainer": average both directions',
         q='Shooting A→B, a splice shows a 0.08 dB GAIN. Shooting B→A, the same splice shows a 0.24 dB loss. What is the real splice loss?',
         formula='Splice loss = (loss A→B + loss B→A) ÷ 2',
         steps=['A→B as a loss: −0.08 dB', '(−0.08 + 0.24) ÷ 2 = 0.08 dB'],
         ans='0.08 dB',
         trap='A gainer is not a gain. It happens when the fiber after the splice backscatters more light (different fiber). One direction lies; the average is the truth.'),
    dict(id='distance', title='Distance from the round trip',
         q='An OTDR pulse echo returns after 50 µs. The group index is 1.468. How far away is the event?',
         formula='Distance = (c × t) ÷ (2 × n)',
         steps=['c × t = 300,000,000 m/s × 0.000050 s = 15,000 m', '15,000 ÷ (2 × 1.468) = 5,109 m'],
         ans='about 5.11 km',
         trap='Forgetting the ÷ 2 doubles the distance: the light goes out AND back.'),
    dict(id='slope', title='Slope = attenuation',
         q='Cursor A at 2.0 km reads −10.20 dB, cursor B at 7.0 km reads −11.95 dB on a clean stretch of fiber. What is the attenuation?',
         formula='dB/km = Δ dB ÷ Δ km',
         steps=['Δ dB: 11.95 − 10.20 = 1.75 dB', 'Δ km: 7.0 − 2.0 = 5.0 km', '1.75 ÷ 5.0 = 0.35 dB/km'],
         ans='0.35 dB/km',
         trap='Place both cursors on straight backscatter, never across an event.'),
    dict(id='bend', title='Bend or splice? Compare 1310 and 1550',
         q='An event shows 0.10 dB at 1310 nm and 0.60 dB at 1550 nm. Splice or bend?',
         formula='Bends lose much more at longer wavelengths; splices are about the same at both',
         steps=['0.60 dB at 1550 is six times the 1310 loss', 'Loss that grows with wavelength = macrobend'],
         ans='A bend (or stress point)',
         trap=None),
    dict(id='reflective', title='Reflective or not?',
         q='One event has a spike then a step down; another is only a step down. Which is the connector?',
         formula='Connector / mechanical splice / break = reflective (spike); fusion splice / bend = non-reflective (step only)',
         steps=['A spike means light bounced back from a glass–air gap', 'Fusion splices have no gap, so no spike'],
         ans='The spike is the connector; the plain step is a fusion splice or bend',
         trap=None),
    dict(id='ghost', title='Ghosts on the trace',
         q='A reflective event appears past the end of the fiber, at exactly twice the distance of a strong connector. Real or ghost?',
         formula='Ghost = echo of a strong reflection; appears at a multiple of that distance with no loss after it',
         steps=['It sits at 2× a strong reflection', 'There is no loss step after it and it is past the fiber end'],
         ans='A ghost. Clean/replace the reflective connector or use a launch cable',
         trap=None),
]

FAQ_HOME = [
    ('Is this the official FOA exam?',
     'No. CFOT Prep is an independent study aid and is not affiliated with or endorsed by the Fiber Optic '
     'Association. Every question is an original practice question written to the published CFOT topics.'),
    ('What does the CFOT exam cover?',
     'Fiber theory, cables and components, connectors and termination, splicing, testing and troubleshooting, '
     'installation and safety, loss budgets and dB math, and network applications. The app covers all eight.'),
    ('How much does it cost?',
     f'Free to start: 100 questions, three math problem types, every concept card and the reference sheet. '
     f'Unlock everything once for {PRICE}. No subscription.'),
    ('I am taking a 3-day CFOT class. Will this help?',
     'Yes. Use it the week before class to learn the vocabulary and the week after to drill dB math and OTDR '
     'traces, which is where most people lose points.'),
    ('Does it work offline?',
     'Yes. Everything is inside the app, so you can study in the truck, the hotel or the job site.'),
    ('What phones does it run on?', 'iPhone and iPad. An Android version is planned.'),
    ('What does the app do with my data?',
     'Nothing leaves your device. No accounts, no ads and no tracking. See the privacy policy.'),
]

# ------------------------------------------------------------- data loading


def load(name):
    return json.loads((DATA / name).read_text(encoding='utf-8'))


QUESTIONS = load('question_bank.json')
CARDS = load('concept_cards.json')
REFERENCE = load('reference.json')
DOM_BY_KEY = {d['key']: d for d in DOMAINS}
for d in DOMAINS:
    d['count'] = sum(1 for q in QUESTIONS if q['domain'] == d['key'])
    d['weight'] = round(d['count'] / len(QUESTIONS) * 100)
MAX_W = max(d['weight'] for d in DOMAINS)
TOTAL_Q = len(QUESTIONS)
N_CARDS = len(CARDS)


def qnum(q):
    return int(q['id'].split('-')[1])


def apportion(sizes, total):
    """Largest-remainder split, same as `apportion` in study_logic.dart."""
    s = sum(sizes.values())
    exact = {k: v * total / s for k, v in sizes.items()}
    out = {k: int(x) for k, x in exact.items()}
    left = total - sum(out.values())
    for k in sorted(sizes, key=lambda k: -(exact[k] - out[k]))[:left]:
        out[k] += 1
    return out


_by = {}
for q in QUESTIONS:
    _by.setdefault(q['domain'], []).append(q)
_quota = apportion({k: len(v) for k, v in _by.items()}, FREE_COUNT)
FREE = {k: sorted(v, key=qnum)[:_quota[k]] for k, v in _by.items()}

# Hand out free questions so no question appears on two pages.
PER_DOMAIN_PAGE = 6
DOMAIN_QS = {d['key']: FREE[d['key']][:PER_DOMAIN_PAGE] for d in DOMAINS}
_rest = {d['key']: FREE[d['key']][PER_DOMAIN_PAGE:] for d in DOMAINS}


def take_mixed(n):
    out = []
    while len(out) < n and any(_rest.values()):
        for d in DOMAINS:
            if _rest[d['key']] and len(out) < n:
                out.append(_rest[d['key']].pop(0))
    return out


EXAM_QS = take_mixed(8)
TEST_QS = take_mixed(20)

# ------------------------------------------------------------------ helpers
e = html.escape


def url(path):
    return f'{DOMAIN}/{path}'


def fmt(n):
    return f'{n:,}'


APPLE_SVG = ('<svg viewBox="0 0 24 24" aria-hidden="true" fill="currentColor"><path d="M16.37 12.6c-.02-2.2 '
             '1.8-3.26 1.88-3.31-1.03-1.5-2.62-1.7-3.19-1.73-1.36-.14-2.65.8-3.34.8-.69 0-1.75-.78-2.88-.76-1.48.02'
             '-2.85.86-3.61 2.19-1.540 2.67-.39 6.62 1.11 8.79.73 1.06 1.6 2.25 2.75 2.2 1.1-.04 1.52-.71 2.85-.71 '
             '1.33 0 1.71.71 2.88.69 1.19-.02 1.940-1.08 2.66-2.15.84-1.23 1.19-2.42 1.21-2.48-.03-.01-2.32-.89-2.34'
             '-3.53zM14.18 6.13c.61-.74 1.02-1.76.91-2.78-.88.04-1.94.59-2.57 1.32-.56.65-1.06 1.69-.93 2.69.98.08 '
             '1.98-.5 2.59-1.23z"/></svg>')


def store_button(light=False):
    cls = 'btn btn-light' if light else 'btn btn-primary'
    if APP_STORE:
        return f'<a class="{cls}" href="{APP_STORE}">{APPLE_SVG}Download on the App Store</a>'
    return f'<span class="{cls}" aria-disabled="true">{APPLE_SVG}Coming soon to the App Store</span>'


NAV = [
    ('cfot-exam/', 'CFOT exam'),
    ('fiber-optic-loss-budget/', 'Loss budget & dB'),
    ('otdr-trace-reading/', 'OTDR traces'),
    ('fiber-optic-formula-sheet/', 'Formula sheet'),
    ('cfot-practice-test/', 'Free practice test'),
]


def header(path):
    links = ''.join(
        f'<a href="/{p}"{" aria-current=\"page\"" if p == path else ""}>{e(t)}</a>' for p, t in NAV)
    return (f'<a class="skip" href="#main">Skip to content</a>'
            f'<header class="top"><div class="wrap">'
            f'<a class="brand" href="/"><img src="/icon-192.png" alt="" width="34" height="34">{BRAND}</a>'
            f'<nav class="nav" aria-label="Main">{links}</nav></div></header>')


def footer():
    topics = ''.join(f'<li><a href="/cfot-exam/{d["slug"]}/">{e(d["short"])}</a></li>' for d in DOMAINS)
    return f'''<footer><div class="wrap">
<div class="foot-grid">
  <div><h4>{BRAND}</h4><ul>
    <li><a href="/">Home</a></li>
    <li><a href="/cfot-exam/">CFOT exam guide</a></li>
    <li><a href="/cfot-practice-test/">Free practice test</a></li>
    <li><a href="/fiber-optic-loss-budget/">Loss budget & dB math</a></li>
    <li><a href="/otdr-trace-reading/">OTDR trace reading</a></li>
    <li><a href="/fiber-optic-formula-sheet/">Formula sheet</a></li>
  </ul></div>
  <div><h4>Topics</h4><ul>{topics}</ul></div>
  <div><h4>Help</h4><ul>
    <li><a href="/support/">Support</a></li>
    <li><a href="/privacy/">Privacy policy</a></li>
    <li><a href="mailto:{CONTACT}">{CONTACT}</a></li>
  </ul></div>
</div>
<p class="disclaimer">{BRAND} is an independent study aid. It is not affiliated with, endorsed by or sponsored
by The Fiber Optic Association, Inc. (FOA). CFOT is a certification of the FOA. All questions are original
practice questions. Exam rules and fees are set by the FOA and your training school; confirm them before you
test. © 2026 {BRAND}</p>
</div></footer>'''


def jsonld(obj):
    return f'<script type="application/ld+json">{json.dumps(obj, ensure_ascii=False)}</script>'


def breadcrumbs(crumbs):
    items = [('Home', '')] + crumbs
    vis = ''.join(
        f'<li>{"<a href=\"/" + p + "\">" + e(n) + "</a>" if i < len(items) - 1 else e(n)}</li>'
        for i, (n, p) in enumerate(items))
    data = {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': url(p)} for i, (n, p) in enumerate(items)]}
    return f'<nav class="crumbs" aria-label="Breadcrumb"><ol>{vis}</ol></nav>', jsonld(data)


def analytics():
    """Cloudflare Web Analytics beacon, placed right before </body>."""
    if not CF_ANALYTICS_TOKEN:
        return ''
    return ('<script type="module" src="https://static.cloudflareinsights.com/beacon.min.js" '
            f"data-cf-beacon='{json.dumps({'token': CF_ANALYTICS_TOKEN})}'></script>\n")


PAGES = []


def page(path, title, desc, body, *, ld=(), quiz=False, priority='0.7', index=True):
    canon = url(path)
    verify = f'<meta name="google-site-verification" content="{GSC_VERIFY}">' if GSC_VERIFY else ''
    robots = '' if index else '<meta name="robots" content="noindex">'
    banner = f'<meta name="apple-itunes-app" content="app-id={APP_STORE_ID}">\n' if APP_STORE else ''
    out = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
{banner}<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{canon}">
{robots}{verify}
<meta property="og:type" content="website">
<meta property="og:site_name" content="{BRAND}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{canon}">
<meta property="og:image" content="{DOMAIN}/og.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#C2410C">
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" href="/icon-192.png" type="image/png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="stylesheet" href="/style.css">
{''.join(ld)}
</head>
<body>
{header(path)}
<main id="main">
{body}
</main>
{footer()}
{'<script src="/quiz.js" defer></script>' if quiz else ''}
{analytics()}</body>
</html>
'''
    dest = OUT / path / 'index.html' if not path.endswith('.html') else OUT / path
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(out, encoding='utf-8')
    if index:
        PAGES.append((path, priority))


def question_html(q, n, show_domain=True):
    meta = DOM_BY_KEY[q['domain']]['short'] if show_domain else ''
    meta += f'{" · " if meta else ""}{q["difficulty"].capitalize()}'
    opts = ''.join(f'<li><button type="button">{e(o)}</button></li>' for o in q['options'])
    letter = 'ABCD'[q['answer_index']]
    return (f'<div class="q" data-answer="{q["answer_index"]}">'
            f'<p class="q-meta">{e(meta)}</p>'
            f'<p class="q-text">{n}. {e(q["question"])}</p>'
            f'<ol class="opts">{opts}</ol>'
            f'<details class="why"><summary>Show answer</summary>'
            f'<p><span class="verdict"></span><strong>Answer: {letter}. {e(q["options"][q["answer_index"]])}</strong></p>'
            f'<p>{e(q["explanation"])}</p></details></div>')


def quiz_block(qs, heading, show_domain=True):
    items = ''.join(question_html(q, i + 1, show_domain) for i, q in enumerate(qs))
    return (f'<div class="quiz-head"><h2>{e(heading)}</h2><span class="score">{len(qs)} questions</span></div>'
            f'<p class="muted small">Tap an answer to check it. Each question comes with an explanation.</p>'
            f'{items}')


def card_html(c):
    paras, items = [], []

    def flush():
        if items:
            paras.append('<ul>' + ''.join(f'<li>{e(x)}</li>' for x in items) + '</ul>')
            items.clear()
    for line in c['body']:
        if line.startswith('- '):
            items.append(line[2:])
        else:
            flush()
            paras.append(f'<p>{e(line)}</p>')
    flush()
    return (f'<article class="concept" id="{e(c["id"])}"><h3>{e(c["title"])}</h3>{"".join(paras)}'
            f'<p class="take">Key takeaway: {e(c["takeaway"])}</p></article>')


def app_band(title='Practice the whole CFOT exam on your phone', text=None):
    text = text or (f'{fmt(TOTAL_Q)} original questions, {N_MATH} step-by-step dB math and OTDR trace problems, '
                    f'a timed 100-question exam simulator and a daily study plan. Free to start, works offline.')
    return (f'<section class="band"><h2>{e(title)}</h2><p>{e(text)}</p>'
            f'<div class="cta-row">{store_button(light=True)}'
            f'<a class="btn btn-outline-light" href="/cfot-practice-test/">Try the free practice test</a>'
            f'</div></section>')


def weights_list():
    rows = ''.join(
        f'<li><div class="row"><span><a href="/cfot-exam/{d["slug"]}/">{e(d["short"])}</a></span><b>{d["weight"]}%</b></div>'
        f'<div class="bar"><i style="width:{d["weight"] / MAX_W * 100:.0f}%"></i></div></li>'
        for d in sorted(DOMAINS, key=lambda d: -d['count']))
    return f'<ul class="weights">{rows}</ul>'


def faq_html(items):
    body = ''.join(f'<details><summary>{e(q)}</summary><p>{e(a)}</p></details>' for q, a in items)
    data = {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
        {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in items]}
    return f'<div class="faq">{body}</div>', jsonld(data)


def examples_html(items):
    out = ''
    for m in items:
        steps = ''.join(f'<li>{e(s)}</li>' for s in m['steps'])
        trap = f'<p class="callout warn"><strong>Trap:</strong> {e(m["trap"])}</p>' if m['trap'] else ''
        out += (f'<article class="example" id="{m["id"]}"><h3>{e(m["title"])}</h3><p>{e(m["q"])}</p>'
                f'<code class="formula">{e(m["formula"])}</code><ol>{steps}</ol>'
                f'<p>Answer: <span class="ans">{e(m["ans"])}</span></p>{trap}</article>')
    return out


def toc_html(items):
    return '<ul class="toc">' + ''.join(f'<li><a href="#{m["id"]}">{e(m["title"])}</a></li>' for m in items) + '</ul>'


APP_LD = {
    '@context': 'https://schema.org', '@type': 'MobileApplication',
    'name': BRAND, 'operatingSystem': 'iOS', 'applicationCategory': 'EducationalApplication',
    'description': 'Exam prep for the CFOT (Certified Fiber Optic Technician) written exam.',
    'url': DOMAIN + '/', 'offers': {'@type': 'Offer', 'price': '0', 'priceCurrency': 'USD'},
    **({'downloadUrl': APP_STORE} if APP_STORE else {}),
}
SITE_LD = {'@context': 'https://schema.org', '@type': 'WebSite', 'name': BRAND, 'url': DOMAIN + '/'}
ORG_LD = {'@context': 'https://schema.org', '@type': 'Organization', 'name': BRAND, 'url': DOMAIN + '/',
          'logo': DOMAIN + '/icon-512.png', 'email': CONTACT}

# OTDR schematic: launch dead zone, fiber, fusion splice, connector, fiber end.
TRACE_SVG = '''<figure class="trace"><svg viewBox="0 0 640 270" role="img" aria-label="Schematic OTDR trace with labeled events">
<g stroke="#26302A" stroke-width="1">
<line x1="40" y1="20" x2="40" y2="240"/><line x1="40" y1="240" x2="620" y2="240"/>
<line x1="40" y1="80" x2="620" y2="80" stroke-dasharray="3 5"/><line x1="40" y1="160" x2="620" y2="160" stroke-dasharray="3 5"/>
</g>
<polyline fill="none" stroke="#F59E0B" stroke-width="2.5" stroke-linejoin="round" points="
40,240 46,28 56,62 70,66 210,86 212,96 350,114 352,44 358,122 500,140 502,34 510,226 520,232 530,224 540,234 550,228 560,236 575,229 590,235 605,230 620,236"/>
<g fill="#9FB8AC" font-size="13" font-family="system-ui, sans-serif">
<text x="52" y="18">Launch / dead zone</text>
<text x="100" y="58">Backscatter slope = dB/km</text>
<text x="190" y="120">Fusion splice</text><text x="190" y="136">(step, no spike)</text>
<text x="255" y="34">Connector</text><text x="255" y="50">(spike + step)</text>
<text x="470" y="24">Fiber end</text>
<text x="525" y="214">Noise</text>
<text x="520" y="262">Distance →</text>
<text x="8" y="140" transform="rotate(-90 14 140)">Power (dB)</text>
</g></svg>
<figcaption>Schematic trace, not to scale. Reflective events (connectors, mechanical splices, the fiber end) show a spike; fusion splices and bends show only a step down.</figcaption></figure>'''

# -------------------------------------------------------------------- pages


def build_home():
    sample = DOMAIN_QS['Loss Budget & dB Math'][0]
    ok = sample['answer_index']
    phone_opts = ''.join(f'<div class="op{" ok" if i == ok else ""}">{e(o)}</div>'
                         for i, o in enumerate(sample['options']))
    feats = [
        ('📝', f'{fmt(TOTAL_Q)} practice questions', 'Original questions across all eight CFOT topics, each with an explanation. Missed questions come back on a spaced-review schedule.'),
        ('🧮', 'dB math, step by step', 'Loss budgets, power budgets, margin, splitters, PON and dBm ↔ mW, with new numbers every time and feedback on the exact wrong turn.'),
        ('📈', 'OTDR trace reader', 'Gainers, ghosts, bends, breaks, splitters and dead zones on generated traces, so you learn to read the screen, not memorize one picture.'),
        ('⏱️', 'Exam simulator', '100 questions weighted across the topics, a 90-minute timer, 70% to pass and a topic-by-topic report.'),
        ('📖', f'{N_CARDS} concept cards', 'Short lessons for every topic, each followed by a three-question check.'),
        ('🗓️', 'A plan for today', 'Due reviews, new questions paced to your exam date and a daily math problem. Readiness score and study calendar.'),
    ]
    feat_html = ''.join(f'<div class="card"><span class="ico" aria-hidden="true">{i}</span><h3>{e(t)}</h3><p>{e(x)}</p></div>'
                        for i, t, x in feats)
    faq, faq_ld = faq_html(FAQ_HOME)
    body = f'''
<section class="hero"><div class="wrap">
  <div>
    <h1>Pass the CFOT exam. Master the dB math.</h1>
    <p class="lead">Study for the Certified Fiber Optic Technician written exam with {fmt(TOTAL_Q)} original
    practice questions, a step-by-step loss budget trainer and an OTDR trace reader.</p>
    <div class="cta-row">{store_button(light=True)}
      <a class="btn btn-outline-light" href="/cfot-practice-test/">Free practice test</a></div>
    <p class="small">Free to start · {PRICE} one-time, no subscription · Works offline</p>
  </div>
  <div class="phone" aria-hidden="true"><div class="screen">
    <span class="tag">Loss budget & dB math</span>
    <div class="qq">{e(sample["question"])}</div>
    {phone_opts}
    <div class="ex"><b>Correct.</b> {e(sample["explanation"][:110])}…</div>
  </div></div>
</div></section>

<div class="wrap">
  <div class="stats">
    <div class="stat"><b>{fmt(TOTAL_Q)}</b><span>practice questions</span></div>
    <div class="stat"><b>{N_MATH}</b><span>dB & OTDR problem types</span></div>
    <div class="stat"><b>{N_CARDS}</b><span>concept cards</span></div>
    <div class="stat"><b>100</b><span>question simulator</span></div>
  </div>

  <h2>Why people fail CFOT</h2>
  <div class="grid-2">
    <div class="card"><h3>dB is a log scale</h3><p>Thinking of dB as "a bit of loss" instead of a ratio leads to wrong
    loss budgets, wrong margins and wrong attenuator choices.</p>
    <p><a class="more" href="/fiber-optic-loss-budget/">{len(DB_MATH)} worked dB examples →</a></p></div>
    <div class="card"><h3>OTDR traces lie a little</h3><p>Gainers, ghosts and dead zones trip up new techs. Knowing when
    to shoot both directions and average is half the battle.</p>
    <p><a class="more" href="/otdr-trace-reading/">How to read an OTDR trace →</a></p></div>
  </div>

  <h2>Everything you need to pass</h2>
  <div class="grid">{feat_html}</div>

  <h2>Every CFOT topic</h2>
  <div class="grid-2">
    <div class="card"><p class="muted">Share of practice questions by topic.</p>{weights_list()}</div>
    <div class="card"><h3>Simple pricing</h3>
      <p><strong>Free:</strong> 100 questions, 3 math problem types (3 dB rule, loss budget, OTDR gainer),
      all {N_CARDS} concept cards and the reference sheet.</p>
      <p><strong>Full unlock, {PRICE} once:</strong> all {fmt(TOTAL_Q)} questions, every math and OTDR problem,
      unlimited exam simulators and the readiness score. No subscription.</p>
      <p><a class="more" href="/cfot-exam/">Read the CFOT exam guide →</a></p></div>
  </div>

  <h2>Questions</h2>
  {faq}
  {app_band()}
</div>'''
    page('', 'CFOT Exam Prep: Practice Test, dB Math & OTDR',
         f'Pass the FOA CFOT exam. {fmt(TOTAL_Q)} original practice questions, step-by-step loss budget and dB math, '
         f'an OTDR trace reader and a timed exam simulator. Free to start.',
         body, ld=[jsonld(SITE_LD), jsonld(ORG_LD), jsonld(APP_LD), faq_ld], priority='1.0')


def build_exam():
    path = 'cfot-exam/'
    crumbs, crumb_ld = breadcrumbs([('CFOT exam', path)])
    domains = ''.join(
        f'<a class="card" href="/cfot-exam/{d["slug"]}/"><h3>{e(d["short"])}</h3>'
        f'<p class="muted">{e(d["intro"])}</p><span class="more">Practice questions & key concepts →</span></a>'
        for d in DOMAINS)
    body = f'''
<section class="hero page-hero"><div class="wrap">
  {crumbs}
  <h1>CFOT exam guide and practice questions</h1>
  <p class="lead">What the Certified Fiber Optic Technician exam covers, how people get certified, how to prepare,
  and free practice questions with explanations.</p>
  <div class="cta-row">{store_button(light=True)}<a class="btn btn-outline-light" href="#sample">Start the sample questions</a></div>
</div></section>
<div class="wrap">
  <div class="grid-2" style="margin-top:32px">
    <div class="card"><h2 style="margin-top:0">Exam format</h2>
      <ul>
        <li>About 100 questions: multiple choice, true/false and matching.</li>
        <li>70% to pass.</li>
        <li>Roughly 1.5 to 2 hours, taken online or with a proctor.</li>
        <li>CFOT is the base certification; the specialist certifications (CFOS) build on it.</li>
      </ul>
      <p class="small muted">The FOA and your school set the official rules and fees, and they change. Confirm them
      before you test.</p></div>
    <div class="card"><h2 style="margin-top:0">Two ways to get certified</h2>
      <p><strong>FOA-approved school:</strong> a short course, mostly hands-on, with the written exam at the end.</p>
      <p><strong>Direct certification:</strong> for technicians with field experience who take the exam without a
      course.</p>
      <p class="small muted">Either way, the written exam tests the same body of knowledge.</p></div>
  </div>

  <div class="prose">
    <h2>How to prepare</h2><ol>
      <li>Learn the vocabulary first: core, cladding, singlemode, multimode, APC/UPC, backscatter, dead zone.</li>
      <li>Make dB math automatic: the 3 dB rule, dBm vs dB, loss budgets and margins.
        See the <a href="/fiber-optic-loss-budget/">worked examples</a>.</li>
      <li>Learn to read an OTDR trace: reflective vs non-reflective events, gainers, ghosts and why you average both
        directions. See the <a href="/otdr-trace-reading/">OTDR guide</a>.</li>
      <li>Know safety: eye safety, fiber scraps, chemicals and bend radius.</li>
      <li>Take a full timed practice exam a few days before the real one, then review every miss.</li>
    </ol>
  </div>

  <h2>The eight topics</h2>
  <div class="grid">{domains}</div>

  <section id="sample" class="narrow">
  {quiz_block(EXAM_QS, "Free CFOT sample questions")}
  </section>
  <p>More questions for every topic are on the topic pages above, and there is a
  <a href="/cfot-practice-test/">{len(TEST_QS)}-question practice test</a>.</p>
  {app_band(f"All {fmt(TOTAL_Q)} CFOT questions in the app")}
</div>'''
    page(path, 'CFOT Exam Guide: Format, Topics & Practice Questions',
         'How the FOA CFOT (Certified Fiber Optic Technician) exam works: format, the eight topics, school vs '
         'direct certification, how to prepare, and free practice questions with answers.',
         body, ld=[crumb_ld], quiz=True, priority='0.9')


def build_domain(d):
    path = f'cfot-exam/{d["slug"]}/'
    crumbs, crumb_ld = breadcrumbs([('CFOT exam', 'cfot-exam/'), (d['short'], path)])
    cards = [c for c in CARDS if c['domain'] == d['key']]
    toc = ''.join(f'<li><a href="#{e(c["id"])}">{e(c["title"])}</a></li>' for c in cards)
    siblings = ''.join(f'<li><a href="/cfot-exam/{x["slug"]}/">{e(x["short"])}</a></li>'
                       for x in DOMAINS if x is not d)
    extra = ''
    if d['key'] == 'Loss Budget & dB Math':
        extra = '<p>Worked examples: <a href="/fiber-optic-loss-budget/">loss budget and dB math, step by step</a>.</p>'
    elif d['key'] == 'Testing & Troubleshooting':
        extra = '<p>Worked examples: <a href="/otdr-trace-reading/">how to read an OTDR trace</a>.</p>'
    body = f'''
<section class="hero page-hero"><div class="wrap">
  {crumbs}
  <h1>{e(d["short"])} practice questions for CFOT</h1>
  <p class="lead">{e(d["intro"])}</p>
</div></section>
<div class="wrap">
  <section class="narrow">
  {quiz_block(DOMAIN_QS[d["key"]], f"{len(DOMAIN_QS[d['key']])} free {d['short'].lower()} questions", show_domain=False)}
  <p class="callout"><strong>Want more?</strong> The app has {fmt(d["count"])} {e(d["short"].lower())} questions,
  with missed questions brought back for review until you get them right.</p>
  {extra}
  </section>
  <section class="narrow">
  <h2>Key concepts</h2>
  <p class="muted">The same short lessons as the app's concept cards for this topic.</p>
  <ul class="toc">{toc}</ul>
  {''.join(card_html(c) for c in cards)}
  </section>
  <div class="prose">
  <h2>Other CFOT topics</h2><ul>{siblings}</ul>
  <p>Back to the <a href="/cfot-exam/">CFOT exam guide</a> · <a href="/fiber-optic-formula-sheet/">Formula sheet</a></p>
  </div>
  {app_band()}
</div>'''
    page(path, f'{d["short"].title().replace("&", "and").replace("Db ", "dB ")} Questions: CFOT Practice',
         f'Free CFOT practice questions on {d["short"].lower()} with explanations, plus the key concepts you need '
         f'for the FOA Certified Fiber Optic Technician exam.',
         body, ld=[crumb_ld], quiz=True, priority='0.8')


def build_db():
    path = 'fiber-optic-loss-budget/'
    crumbs, crumb_ld = breadcrumbs([('Loss budget & dB math', path)])
    body = f'''
<section class="hero page-hero"><div class="wrap">
  {crumbs}
  <h1>Fiber optic loss budget and dB math, step by step</h1>
  <p class="lead">{len(DB_MATH)} worked examples for the CFOT exam and the field: the 3 dB rule, loss and power
  budgets, margin, power meter readings, splitters, PON and dBm ↔ mW.</p>
</div></section>
<div class="wrap narrow">
  <div class="callout teal"><p><strong>The rules that solve most problems:</strong> losses in series add in dB ·
  dBm − dBm = dB · dBm − dB = dBm · 3 dB is half the power · never add two dBm values.</p></div>
  {toc_html(DB_MATH)}
  {examples_html(DB_MATH)}
  <h2>Typical values to use when a question does not give them</h2>
  <div class="table-scroll"><table><thead><tr><th>Element</th><th>Typical loss</th></tr></thead><tbody>
  <tr><td>Mated connector pair</td><td>0.75 dB (TIA-568 maximum); 0.3–0.5 dB typical in practice</td></tr>
  <tr><td>Fusion splice</td><td>0.3 dB (TIA maximum); often under 0.1 dB in practice</td></tr>
  <tr><td>Singlemode fiber</td><td>about 0.35 dB/km at 1310 nm, 0.25 dB/km at 1550 nm (outside plant)</td></tr>
  <tr><td>Multimode fiber</td><td>about 3.0–3.5 dB/km at 850 nm, 1.0–1.5 dB/km at 1300 nm</td></tr>
  <tr><td>1×2 splitter</td><td>about 3.5 dB (3 dB ideal plus excess loss)</td></tr>
  </tbody></table></div>
  <p class="small muted">On the exam, always use the values the question gives. More in the
  <a href="/fiber-optic-formula-sheet/">formula sheet</a>.</p>
  {app_band("Practice loss budgets with new numbers every time", "The app's math trainer checks each step, explains the exact wrong turn and never runs out of problems. The 3 dB rule and loss budget are free.")}
</div>'''
    page(path, 'Fiber Optic Loss Budget & dB Math: Worked Examples',
         'How to calculate a fiber optic loss budget, power budget and link margin, with worked examples for dB, '
         'dBm, splitters, PON and attenuators. Built for the CFOT exam.',
         body, ld=[crumb_ld], priority='0.9')


def build_otdr():
    path = 'otdr-trace-reading/'
    crumbs, crumb_ld = breadcrumbs([('OTDR trace reading', path)])
    body = f'''
<section class="hero page-hero"><div class="wrap">
  {crumbs}
  <h1>How to read an OTDR trace</h1>
  <p class="lead">What every bump on the trace means, how to measure attenuation and distance, and how to spot
  gainers, ghosts and bends, with worked examples for the CFOT exam.</p>
</div></section>
<div class="wrap narrow">
  <h2>Anatomy of a trace</h2>
  {TRACE_SVG}
  <div class="prose"><ul>
    <li><strong>Backscatter slope:</strong> the straight sloped line. Its steepness is the fiber attenuation in dB/km.</li>
    <li><strong>Non-reflective event:</strong> a step down with no spike. Fusion splices and bends.</li>
    <li><strong>Reflective event:</strong> a spike, then a step. Connectors, mechanical splices, cracks.</li>
    <li><strong>Fiber end:</strong> a large spike, then the trace drops into noise.</li>
    <li><strong>Dead zone:</strong> after a big reflection the OTDR is blinded for a short distance. A launch cable
      moves the first connector past it; a receive cable lets you measure the last connector.</li>
  </ul></div>
  <h2>Worked examples</h2>
  {toc_html(OTDR)}
  {examples_html(OTDR)}
  {app_band("Read OTDR traces on your phone", "The app's trace reader generates new traces with gainers, ghosts, bends, breaks, splitters and dead zones, and checks your reading step by step. The gainer problem is free.")}
</div>'''
    page(path, 'How to Read an OTDR Trace: Events, Gainers & Ghosts',
         'Learn to read an OTDR trace: backscatter slope, reflective and non-reflective events, dead zones, '
         'gainers, ghosts, bends and distance. Worked examples for the CFOT exam.',
         body, ld=[crumb_ld], priority='0.9')


def build_sheet():
    path = 'fiber-optic-formula-sheet/'
    crumbs, crumb_ld = breadcrumbs([('Formula sheet', path)])
    toc = ''.join(f'<li><a href="#{e(s["id"])}">{e(s["title"])}</a></li>' for s in REFERENCE)
    secs = ''
    for s in REFERENCE:
        rows = ''.join(f'<tr><td>{e(a)}</td><td>{e(b)}</td></tr>' for a, b in s['rows'])
        note = f'<p class="callout">{e(s["note"])}</p>' if s.get('note') else ''
        secs += (f'<h2 id="{e(s["id"])}">{e(s["title"])}</h2>'
                 f'<div class="table-scroll"><table><tbody>{rows}</tbody></table></div>{note}')
    body = f'''
<section class="hero page-hero"><div class="wrap">
  {crumbs}
  <h1>Fiber optic formula & reference sheet</h1>
  <p class="lead">dB rules, dBm ↔ mW, loss and power budgets, attenuation, the fiber color code, connectors,
  reflectance, OTDR and installation numbers. Same sheet as the one in the app.</p>
</div></section>
<div class="wrap narrow sheet">
  <ul class="toc" style="margin-top:28px">{toc}</ul>
  {secs}
  <p>See the formulas in action: <a href="/fiber-optic-loss-budget/">loss budget examples</a> ·
  <a href="/otdr-trace-reading/">OTDR trace examples</a>.</p>
  {app_band("Searchable reference sheet, free in the app")}
</div>'''
    page(path, 'Fiber Optic Formula Sheet: dB, Loss Budget, Color Code',
         'Fiber optic reference sheet for the CFOT exam: dB and dBm, loss and power budgets, attenuation by '
         'wavelength, the 12-fiber color code, connector loss, reflectance and OTDR basics.',
         body, ld=[crumb_ld], priority='0.9')


def build_test():
    path = 'cfot-practice-test/'
    crumbs, crumb_ld = breadcrumbs([('Free practice test', path)])
    body = f'''
<section class="hero page-hero"><div class="wrap">
  {crumbs}
  <h1>Free CFOT practice test</h1>
  <p class="lead">{len(TEST_QS)} questions across all eight CFOT topics. Tap an answer to see if you are right and why.</p>
</div></section>
<div class="wrap">
  <section class="narrow">{quiz_block(TEST_QS, "Practice test")}</section>
  <div class="prose"><h2>Keep practicing by topic</h2></div>
  <div class="card">{weights_list()}</div>
  {app_band("Take a full 100-question timed exam", "The app's simulator builds a 100-question exam across all eight topics with a 90-minute timer and a topic-by-topic report.")}
</div>'''
    page(path, 'Free CFOT Practice Test with Answers (Fiber Optic)',
         f'Take a free {len(TEST_QS)}-question CFOT practice test with answers and explanations, covering fiber theory, '
         f'splicing, connectors, testing, OTDR, safety and loss budgets.',
         body, ld=[crumb_ld], quiz=True, priority='0.9')


def build_privacy():
    body = f'''
<section class="hero page-hero"><div class="wrap"><h1>Privacy policy</h1>
<p class="lead">{BRAND} · Effective 18 December 2026</p></div></section>
<div class="wrap prose">
<h2>The short version</h2>
<p>{BRAND} does not collect, store or share any personal information. There are no accounts, no ads, no
third-party analytics and no tracking. Everything you do in the app stays on your device.</p>
<h2>What stays on your device</h2>
<ul><li>Your answers, missed questions, bookmarks, exam simulator results and study streak.</li>
<li>Your settings, such as your goal and exam date.</li>
<li>A usage log (for example, which math step you got wrong) that the app uses to plan your study. It is stored
locally and never sent anywhere.</li></ul>
<p>Deleting the app, or using Settings → Reset progress, deletes this data. We cannot see it or recover it.</p>
<h2>Purchases</h2>
<p>Purchases are handled by Apple (App Store) or Google (Google Play). We never receive your name, email or
payment details. The store only tells the app that a purchase was completed.</p>
<h2>This website</h2>
<p>This website uses Cloudflare Web Analytics, a privacy-first, cookieless service, to count visits in
aggregate. It does not use cookies, advertising trackers, or track you across sites. Our hosting provider may keep standard
server logs (such as IP address and browser type) for security, for a limited time.</p>
<h2>Children</h2>
<p>The app is made for adults preparing for a professional exam and is not directed at children.</p>
<h2>Changes</h2>
<p>If this policy changes, we will update this page and the date above.</p>
<h2>Contact</h2>
<p>Questions about privacy: <a href="mailto:{CONTACT}">{CONTACT}</a></p>
</div>'''
    page('privacy/', f'Privacy Policy | {BRAND}', f'Privacy policy for {BRAND}. No accounts, no ads, no tracking.',
         body, priority='0.3')


def build_support():
    faq, faq_ld = faq_html([
        ('How do I restore my purchase on a new phone?',
         'Install the app with the same Apple ID, open Settings and tap Restore purchases. Your unlock comes back '
         'for free. Study progress is stored only on the old device and does not transfer.'),
        ('How do I start over?',
         'Settings → Reset progress. This clears answers, history and streaks on this device. Your purchase is not affected.'),
        ('How do I get a refund?',
         'Purchases are processed by Apple, so refunds are requested at reportaproblem.apple.com.'),
        ('I think a question or answer is wrong.',
         f'Please email {CONTACT} with the question ID (for example CFOT-0123) shown in the app. We review every report.'),
    ])
    body = f'''
<section class="hero page-hero"><div class="wrap"><h1>Support</h1>
<p class="lead">Questions about the app, your purchase or a practice question? We are happy to help.</p></div></section>
<div class="wrap narrow">
<div class="card" style="margin-top:28px"><h2 style="margin-top:0">Contact us</h2>
<p>Email <a href="mailto:{CONTACT}">{CONTACT}</a>. We usually reply within two business days.
If it is about a question, include the question ID shown in the app.</p></div>
<h2>Common questions</h2>
{faq}
</div>'''
    page('support/', f'Support | {BRAND}', f'Help with {BRAND}: restoring purchases, resetting progress and '
         'reporting a question.', body, ld=[faq_ld], priority='0.3')


def build_404():
    body = '''
<section class="hero page-hero"><div class="wrap"><h1>Page not found</h1>
<p class="lead">That page does not exist. Try one of these instead.</p></div></section>
<div class="wrap prose"><ul>
<li><a href="/">Home</a></li>
<li><a href="/cfot-practice-test/">Free CFOT practice test</a></li>
<li><a href="/cfot-exam/">CFOT exam guide</a></li>
<li><a href="/fiber-optic-loss-budget/">Loss budget & dB math</a></li>
<li><a href="/otdr-trace-reading/">OTDR trace reading</a></li></ul></div>'''
    page('404.html', f'Page not found | {BRAND}', 'Page not found.', body, index=False)


# ------------------------------------------------------------ static files


def build_assets():
    from PIL import Image, ImageDraw, ImageFont
    for f in (ROOT / 'static').iterdir():
        shutil.copy(f, OUT / f.name)
    icon = Image.open(APP / 'tools' / 'icon_1024.png').convert('RGBA')
    for size, name in [(512, 'icon-512.png'), (192, 'icon-192.png'), (180, 'apple-touch-icon.png')]:
        icon.resize((size, size), Image.LANCZOS).save(OUT / name, optimize=True)
    icon.resize((48, 48), Image.LANCZOS).save(OUT / 'favicon.ico', sizes=[(16, 16), (32, 32), (48, 48)])

    W, H = 1200, 630
    img = Image.new('RGB', (W, H))
    px = ImageDraw.Draw(img)
    a, b = (154, 52, 18), (15, 118, 110)
    for x in range(W):
        t = x / W
        px.line([(x, 0), (x, H)], fill=tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3)))

    def font(name, size):
        for p in (f'C:/Windows/Fonts/{name}', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'):
            try:
                return ImageFont.truetype(p, size)
            except OSError:
                continue
        return ImageFont.load_default()
    ic = icon.resize((150, 150), Image.LANCZOS)
    mask = Image.new('L', ic.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, 150, 150], 34, fill=255)
    img.paste(ic, (80, 80), mask)
    px.text((80, 270), 'Pass the CFOT exam.', font=font('segoeuib.ttf', 76), fill='white')
    px.text((80, 355), 'Master the dB math.', font=font('segoeuib.ttf', 76), fill='white')
    px.text((80, 470), f'{fmt(TOTAL_Q)} practice questions · Loss budgets · OTDR traces',
            font=font('segoeui.ttf', 32), fill=(253, 238, 227))
    px.text((80, 540), DOMAIN.split('//')[1], font=font('segoeuib.ttf', 32), fill='white')
    img.save(OUT / 'og.png', optimize=True)


def build_meta():
    (OUT / 'robots.txt').write_text(f'User-agent: *\nAllow: /\n\nSitemap: {DOMAIN}/sitemap.xml\n', encoding='utf-8')
    urls = ''.join(f'  <url><loc>{url(p)}</loc><lastmod>{SITE_UPDATED}</lastmod><priority>{pr}</priority></url>\n'
                   for p, pr in PAGES)
    (OUT / 'sitemap.xml').write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}</urlset>\n', encoding='utf-8')
    lines = [f'# {BRAND}', '',
             f'> Exam prep app for the FOA CFOT (Certified Fiber Optic Technician) written exam. {fmt(TOTAL_Q)} '
             f'original practice questions, {N_MATH} step-by-step dB math and OTDR trace problem types, {N_CARDS} '
             f'concept cards and a 100-question timed simulator. iPhone and iPad. Free to start; {PRICE} one-time. '
             f'Independent; not affiliated with the FOA.', '', *([f'Download: {APP_STORE}', ''] if APP_STORE else []), '## Pages', '']
    lines += [f'- [{t}]({url(p)})' for p, t in NAV]
    lines += [f'- [{d["short"]}]({url("cfot-exam/" + d["slug"] + "/")})' for d in DOMAINS]
    lines += [f'- [Support]({url("support/")})', f'- [Privacy policy]({url("privacy/")})', '']
    (OUT / 'llms.txt').write_text('\n'.join(lines), encoding='utf-8')
    (OUT / '_headers').write_text(
        '/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n'
        '/*.png\n  Cache-Control: public, max-age=604800\n', encoding='utf-8')
    # GitHub Pages: custom domain + skip Jekyll.
    (OUT / 'CNAME').write_text(DOMAIN.split('//')[1] + '\n', encoding='utf-8')
    (OUT / '.nojekyll').write_text('', encoding='utf-8')


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    build_home()
    build_exam()
    for d in DOMAINS:
        build_domain(d)
    build_test()
    build_db()
    build_otdr()
    build_sheet()
    build_support()
    build_privacy()
    build_404()
    build_assets()
    build_meta()
    used = sum(len(v) for v in DOMAIN_QS.values()) + len(EXAM_QS) + len(TEST_QS)
    print(f'Built {len(PAGES)} indexable pages into {OUT} ({used} free questions published).')


if __name__ == '__main__':
    main()
