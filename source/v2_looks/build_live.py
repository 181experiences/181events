#!/usr/bin/env python3
"""181residents.com 2.0, whole, to walk around in. MOCKUPS.

Leo, Dec 23: "a live mock version of all the current events, plus the happy
hour tracker", then: "lets draw the backend. lets get a fully fleshed out 2.0
for me to look at and walk around. Also I need something to start to fill in
'neighborhood'". And: 2.0 does NOT roll out over 181residents.com until it
has been announced by email. So this stays a mockup; nothing here is published.

Two folders, each one world with one menu, so a walk never leaves it:
  live/        the resident side
  live-admin/  the staff side, every item of its menu drawn

What is real and what is not:
  The events are real. pull_live.py reads them off the live site's own home
  page (the practice copy the local server keeps is NOT the live calendar)
  and saves live_events.json. Every word of an event is the live site's.
  The neighborhood is real too: it is the Black Book, the front desk's own
  restaurant guide (source/guide_places.json), shown to residents without
  the desk's private notes. That is the "something to start to fill it in":
  the building already keeps 62 places, so the page begins full.
  Everything else is a sample: the resident (Unit 61B), the notices, the
  requests, the directory, the people on the roster and at the bar, and the
  bar's numbers (bar_practice.json, which never held a name).
  The screens stand on January 5, 2027, the day the sample notices were
  written around, so the real January calendar and the notices agree.

The sample screens are the ones build_blend.py and build_admin_mock.py
already draw; here they are written again inside these two folders, under
these menus, so every link stays in the walk.

Run: python pull_live.py   (to read the calendar again)
     python build_live.py
"""
import calendar, collections, datetime, html, io, json, math, os, re

import build_admin_mock as bm
import build_blend as bb
from build_looks import BLEND_CSS, BLEND_POS, DOORS, NOTICE
from build_blend import STRIP_CSS, MORE_CSS, foot, row
from build_admin_mock import CSS as ADMIN_CSS, i as info

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "live")
OUT_ADMIN = os.path.join(HERE, "live-admin")
esc = html.escape
day = datetime.timedelta(days=1)

DATA = json.load(io.open(os.path.join(HERE, "live_events.json"), encoding="utf-8"))
SITE = DATA["site"]
READ = datetime.date.fromisoformat(DATA["read"])
NOTICE_MONTH = (bb.YEAR, bb.MONTH)
NOW = max(READ, datetime.date(bb.YEAR, bb.MONTH, bb.TODAY))      # "today" on every screen
EVENTS = DATA["events"]
BY = {}
for e in EVENTS:
    e["d"] = datetime.date.fromisoformat(e["date"])
    e["t"] = datetime.datetime.strptime(e["start"], "%I:%M %p").time()
    e["past"] = e["past"] or e["d"] < NOW
    BY.setdefault(e["d"], []).append(e)
AHEAD = [e for e in EVENTS if not e["past"]]
MONTHS = sorted({(e["d"].year, e["d"].month) for e in EVENTS})
HOME_MONTH = (NOW.year, NOW.month) if (NOW.year, NOW.month) in MONTHS else MONTHS[-1]
NEXT = next((e for e in AHEAD if e["rsvp"]), EVENTS[-1])        # the next event with an RSVP

# the sample notices sit on their days in the one month they were written for
NOTICES = {}
if (NOW.year, NOW.month) == NOTICE_MONTH:
    for n, lst in bb.month_events().items():
        told = [(w, t, s) for w, t, s, tag in lst if tag]
        if told:
            NOTICES[datetime.date(bb.YEAR, bb.MONTH, n)] = told
# Leo, Dec 23: a day with the black mark must open. A notice that runs for days is said once in a list, on
# its first day, but in the month every one of its days carries the mark and opens to the notice.
RUNNING = {}
for d0, told in NOTICES.items():
    for w, t, s in told:
        m = re.match(r"\w+ (\d+) to (\d+)$", w)
        for n in (range(int(m.group(1)), int(m.group(2)) + 1) if m else [d0.day]):
            RUNNING.setdefault(datetime.date(d0.year, d0.month, n), []).append((w, t, s))


def long(d):
    return f'{d.strftime("%A")}, {d.strftime("%B")} {d.day}'


def said(d):
    return f'{d.strftime("%B")} {d.day}'


def short(d):
    return f'{d.strftime("%a, %b")} {d.day}'


def hours(e):
    return f'{e["start"]} to {e["end"]}'


def place(e):
    """The live site's own words for the place; a bar between two parts becomes a dot."""
    return " &middot; ".join(f'<span class="nb">{esc(p.strip())}</span>' for p in e["where"].split("|"))


def room(e):
    return esc(e["where"].split("|")[-1].strip())


def cal_file(ym):
    return "calendar.html" if ym == HOME_MONTH else f"calendar-{ym[0]}-{ym[1]:02d}.html"


def file(e):
    return e["key"] + ".html"


def sunday(d):
    return d - day * ((d.weekday() + 1) % 7)


def week_label(d):
    k = (sunday(d) - sunday(NOW)).days // 7
    return "This week" if k == 0 else "Next week" if k == 1 else "Week of " + said(sunday(d))


# ------------------------------------------------------------------ the neighborhood: the Black Book, without the desk's notes
GUIDE = json.load(io.open(os.path.join(HERE, "..", "guide_places.json"), encoding="utf-8"))["places"]
HOME_AT = json.load(io.open(os.path.join(HERE, "..", "guide_map.json"), encoding="utf-8"))["home"]


def walk(p):
    """Minutes on foot from the lobby, about: the straight line, a quarter added for the streets, at an easy pace."""
    a = math.radians
    x = (math.sin(a(p["lat"] - HOME_AT["lat"]) / 2) ** 2
         + math.cos(a(HOME_AT["lat"])) * math.cos(a(p["lat"])) * math.sin(a(p["lon"] - HOME_AT["lon"]) / 2) ** 2)
    return math.ceil(2 * 6371000 * math.asin(math.sqrt(x)) * 1.25 / 80)


def one_line(s):
    m = re.match(r"(.+?[.!?])\s+(?=[A-Z])", s)
    return m.group(1) if m and len(m.group(1)) > 50 else s


for p in GUIDE:
    p["walk"] = walk(p)
GUIDE.sort(key=lambda p: (p["walk"], p["name"]))
NEAR = [p for p in GUIDE if p["walk"] <= 20]
# Leo, Dec 23: beyond restaurants it holds "coffee, parks and walks, markets, gyms, and dry cleaners".
# neighborhood_start.json is a starter list from public listings; nobody on the team has confirmed it yet.
KINDS = [("coffee", "Coffee", "Coffee"), ("parks", "Parks and walks", "A park or a walk"), ("markets", "Markets", "A market"),
         ("gyms", "Gyms", "A gym"), ("cleaners", "Dry cleaners", "A dry cleaner")]
START = json.load(io.open(os.path.join(HERE, "neighborhood_start.json"), encoding="utf-8"))
GATHERED = datetime.date.fromisoformat(START["gathered"])
EXTRA = START["places"]
for p in EXTRA:
    p["walk"] = max(1, walk(p))
EXTRA.sort(key=lambda p: (p["walk"], p["name"]))


def on_foot(p):
    return p.get("where") or f'About {p["walk"]} minutes on foot'
BANDS = (("Ten minutes or less, on foot", lambda p: p["walk"] <= 10),
         ("A longer walk", lambda p: 10 < p["walk"] <= 20),
         ("Worth the ride", lambda p: p["walk"] > 20))

# ------------------------------------------------------------------ the resident side
MENU = [("index.html", "Home"), ("calendar.html", "Calendar"), ("my.html", "My calendar"),
        ("notes.html", "Neighbor Notes"), ("notices.html", "From the building"),
        ("spaces.html", "Spaces"), ("directory.html", "The directory"), ("neighborhood.html", "The neighborhood"),
        ("signin.html", "Sign in")]
# the sample screens build_blend.py draws, written again here under this menu
SAMPLES = ["notes.html", "notices.html", "notice.html", "hosting.html", "spaces.html", "reserve.html", "request.html",
           "services.html", "directory.html", "card.html", "signin.html", "remember.html", "welcome.html"]

LIVE_CSS = r"""
/* the real calendar: more than one paragraph, and a day that opens when it is tapped */
.intro p.l + p.l{margin-top:12px}
/* the live site's own picture has its title drawn into it, so it is shown whole and never cut */
.hero.whole{height:auto;min-height:0;max-width:1040px;margin:0 auto}
.hero.whole img{height:auto}
.hero.whole::before,.hero.whole::after{content:none}
.days .day{display:none;scroll-margin-top:470px}
.days .day.first,.days .day:target{display:block}
.days .day:target ~ .day.first{display:none}
.cal:has(.day:target) .c.sel{background:none;color:#4a4136}
.cal:has(.day:target) .c.sel .ms i{background:var(--brass-lo)}
.cal:has(.day:target) .c.sel .ms i.n{background:#17130f}
"""


def head(here, over):
    links = "".join(f'<a href="{f}"{" class=\"here\"" if f == here else ""}>{t}</a>' for f, t in MENU)
    return (f'<header class="top{"" if over else " band"}"><a class="wm" href="index.html">181 FREMONT</a>'
            f'<details class="menu"><summary>Menu</summary><nav>{links}</nav></details></header>')


def page(title, body, cls="", style=""):
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)} &middot; 181 Fremont &middot; mockup</title>
<meta name="robots" content="noindex, nofollow">
<link rel="stylesheet" href="../fonts/fonts.css">
<link rel="stylesheet" href="live.css">{f"<style>{style}</style>" if style else ""}
</head>
<body class="{cls}">
<div class="mock"><span>Mockup &middot; real events, sample notices and people</span><a href="../live-admin/index.html">Staff side</a><a href="../index.html">All screens</a></div>
{body}
</body>
</html>
"""


def event_row(e, state=""):
    return row(e["d"].strftime("%a"), e["d"].day, esc(e["title"]), e["start"], room(e), state=state, href=file(e))


def notice_href(title):
    return "notice.html" if title.startswith("Fire") else "notices.html"


def notice_rows(d):
    ns = NOTICES.get(d, [])
    if not ns:
        return ""
    if len(ns) == 1:
        w, t, s = ns[0]
        return row(d.strftime("%a"), d.day, t, w, s, "Building notice", href=notice_href(t))
    names = ", and ".join(n if k == 0 else n[0].lower() + n[1:] for k, n in enumerate(t.split(" for ")[0] for w, t, s in ns))
    return row(d.strftime("%a"), d.day, f"{len(ns)} building notices", "From " + ns[0][0].split(" to ")[0], names + ".",
               "Building notice", href="notices.html")


def listing(days):
    """Every day's notices and events, under the week they fall in."""
    out, last = "", None
    for d in days:
        lab = week_label(d)
        if lab != last:
            out += ("</div>" if last else "") + f'<div class="wk">{lab}</div><div class="week">'
            last = lab
        out += notice_rows(d) + "".join(event_row(e) for e in BY.get(d, []))
    return out + ("</div>" if last else "")


def week_rows(events, states=None):
    """One block per month, each under its month."""
    out, by = "", {}
    for k, e in enumerate(events):
        by.setdefault((e["d"].year, e["d"].month), []).append((e, states[k] if states else ""))
    for ym, evs in by.items():
        out += (f'<div class="wk">{evs[0][0]["d"].strftime("%B")}</div><div class="week">'
                + "".join(event_row(e, s) for e, s in evs) + "</div>")
    return out


def doors_html():
    link = {"club": "calendar.html", "hosting": "spaces.html", "notes": "notes.html", "building": "notices.html",
            "around": "neighborhood.html"}
    out = ""
    for n, (k, t, s, img, op) in enumerate(DOORS):
        if k == "hosting":
            t, s = "Spaces and the directory", "Reserve a room, or find a chef or a trainer already at home here."
        if k == "around":
            s = "Where we send our own guests to eat, a short walk from the lobby."
        href = link.get(k, "#")
        if n < 2:
            out += (f'<a class="door pic" href="{href}"><img src="../img/{img}.jpg" alt="" style="object-position:{op}">'
                    f'<div class="t"><h3>{t}</h3><p>{s}</p></div></a>')
        else:
            out += f'<a class="door slab" href="{href}" style="--p:{BLEND_POS[n]}"><div class="t"><h3 class="cut">{t}</h3><p>{s}</p></div></a>'
    return out


def home():
    until = sunday(NOW) + day * 14
    days = sorted(d for d in set(BY) | set(NOTICES) if NOW <= d < until)
    if not days:
        days = sorted({e["d"] for e in AHEAD[:6]})
    notice = (f'<a class="notice" href="notices.html"><span class="caps">{NOTICE[0]}</span><h2>{NOTICE[1]}</h2><p>{NOTICE[2]}</p>'
              '<span class="since by">The 181 Fremont Residences Team</span></a>'
              '<div class="also"><a class="mine" href="request.html"><span>Saturday, February 13</span> Your request for the Dining Room is approved</a></div>'
              if NOTICES else "")
    return page("Home", f"""
{head("index.html", True)}
<div class="hero"><img src="../img/lounge.jpg" alt="" style="object-position:62% 50%">
  <div class="say"><div class="orn"><i></i></div><h1>Welcome home</h1><p>The Club, the building and the neighborhood, in one place.</p></div></div>
<div class="wrap">
{notice}
<section>
  <div class="lead"><div class="orn"><i></i></div><span class="caps">Coming up</span><h2 class="cut">At 181 Fremont</h2></div>
  {listing(days)}
  <a class="more" href="calendar.html">The full calendar</a>
</section>
<section>
  <div class="lead"><div class="orn"><i></i></div><span class="caps">181 Fremont</span><h2 class="cut">Everything else</h2></div>
  <div class="doors">{doors_html()}</div>
</section>
</div>
{foot()}
""")


def cal(ym):
    year, month = ym
    last_day = calendar.monthrange(year, month)[1]
    dates = [datetime.date(year, month, n) for n in range(1, last_day + 1)]
    open_days = [d for d in dates if d in BY or d in RUNNING]             # a day with a mark is a day that opens
    ahead = [d for d in open_days if d >= NOW]
    pick = ahead[0] if ahead else open_days[0]
    cells = "".join(f'<span class="dw">{d}</span>' for d in ("Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"))
    cells += "<span></span>" * ((dates[0].weekday() + 1) % 7)             # the week starts on Sunday
    for d in dates:
        cls = "c" + (" today" if d == NOW else "") + (" sel" if d == pick else "")
        marks = ("<i></i>" if d in BY else "") + ('<i class="n"></i>' if d in RUNNING else "")
        marks = f'<span class="ms">{marks}</span>' if marks else ""
        cells += f'<a class="{cls}" href="#d{d.day}">{d.day}{marks}</a>' if d in open_days else f'<span class="{cls}">{d.day}{marks}</span>'
    days = ""
    for d in [x for x in open_days if x != pick] + [pick]:                # the one shown at first comes last
        ns = RUNNING.get(d, [])
        grp = ('<div class="grp"><span class="caps">From the building</span>'
               + "".join(f'<a href="{notice_href(t)}"><span>{w}</span><b>{t}</b></a>' for w, t, s in ns) + "</div>") if ns else ""
        days += (f'<div class="day{" first" if d == pick else ""}" id="d{d.day}"><div class="orn"><i></i></div><h2 class="cut">{long(d)}</h2>{grp}'
                 + "".join(f'<a href="{file(e)}"><span class="when">{hours(e)}</span><h3 class="cut">{esc(e["title"])}</h3><p>{place(e)}</p></a>'
                           for e in BY.get(d, [])) + "</div>")
    k = MONTHS.index(ym)
    nav = ""
    if k > 0:
        nav += f'<a href="{cal_file(MONTHS[k - 1])}">&larr; {datetime.date(*MONTHS[k - 1], 1).strftime("%B")}</a>'
    if k < len(MONTHS) - 1:
        nav += f'<a href="{cal_file(MONTHS[k + 1])}">{datetime.date(*MONTHS[k + 1], 1).strftime("%B")} &rarr;</a>'
    on = [f'.cal:has(#d{d.day}:target) .c[href="#d{d.day}"]' for d in open_days]
    style = (",".join(on) + "{background:#17130f;color:var(--cream)}" + ",".join(s + " .ms i" for s in on) + "{background:var(--brass)}"
             + ",".join(s + " .ms i.n" for s in on) + "{background:var(--cream)}")
    key = ('<div class="key"><span><i></i>An event</span><span><i class="n"></i>A notice from the building</span></div>'
           if any(d in RUNNING for d in dates) else "")
    return page(dates[0].strftime("%B") + " calendar", f"""
{head("calendar.html", False)}
<div class="pagehead"><div class="orn"><i></i></div><span class="caps">The calendar</span>
  <h1 class="cut">{dates[0].strftime("%B")}</h1>
  <div class="monthnav">{nav}</div></div>
<div class="cal">
  <input class="v" type="radio" name="v" id="v-month" checked><input class="v" type="radio" name="v" id="v-list">
  <div class="views"><label for="v-month">Month</label><label for="v-list">List</label></div>
  <div class="monthview">
    <div class="grid slab">{cells}</div>
    {key}
    <div class="days">{days}</div>
  </div>
  <div class="listview">{listing([d for d in (ahead or open_days) if d in BY or d in NOTICES])}</div>
</div>
<div class="pocket"><div class="orn"><i></i></div><h2 class="cut">Keep the calendar in your pocket</h2>
  <p>Subscribe once, and every event lives in your own calendar and keeps itself current.</p>
  <a class="btn q" href="connect.html">Subscribe</a></div>
{foot()}
""", style=style)


def event(e):
    facts = [f'<span class="nb">{long(e["d"])}</span>', f'<span class="nb">{hours(e)}</span>'] + [esc(p.strip()) for p in e["where"].split("|")]
    if e["repeats"]:
        facts.append(esc(e["repeats"]))
    if e["capacity"]:
        facts.append(esc(e["capacity"]))
    if e["host"] and e["host"] != "Resident Experiences":
        facts.append("Hosted by " + esc(e["host"]))
    words = "".join('<p class="l">' + "<br>".join(esc(x) for x in p) + "</p>" for p in e["copy"])
    if e["past"]:
        btns = '<a class="btn q" href="calendar.html">The calendar</a>'
        fine = "This one has passed. The calendar has what&rsquo;s coming next; we&rsquo;d love to see you there."
    else:
        btns = ((f'<a class="btn" href="rsvp_{file(e)}">{esc(e["rsvp"])}</a>' if e["rsvp"] else "")
                + f'<a class="btn q" href="save_{file(e)}">Save to my calendar</a>')
        if e["guests"]:
            fine = esc(" ".join(e["guests"]))
        elif e["rsvp"]:
            fine = "Saving is not an RSVP: it keeps the date in your calendar, and follows it if anything changes."
        else:
            fine = "Saving keeps the date in your calendar, and follows it if anything changes."
        if e["rsvp_by"]:
            fine = "RSVP by " + esc(e["rsvp_by"]) + ". " + fine
    after = [x for x in AHEAD if (x["d"], x["t"]) > (e["d"], e["t"])][:2]
    also = (f"""<div class="wrap"><section>
  <div class="lead"><div class="orn"><i></i></div><span class="caps">Also coming up</span></div>
  {week_rows(after)}
  <a class="more" href="calendar.html">The full calendar</a>
</section></div>""" if after else "")
    top = head("calendar.html", False) + (f'\n<div class="hero whole"><img src="{SITE}{e["hero"]}" alt=""></div>' if e["hero"] else "")
    return page(e["title"], f"""
{top}
<div class="intro">
  <div class="orn"><i></i></div>
  <span class="caps">{esc(e["category"])}</span>
  <h1 class="cut">{esc(e["title"])}</h1>
  <div class="facts">{"<br>".join(facts)}</div>
  {words}
  <div class="btns">{btns}</div>
</div>
<p class="fine">{fine}</p>
{also}
{foot()}
""")


def rsvp(e):
    if e["guests"]:                                   # a count of guests from outside the building, nothing more
        form = ('<span class="caps">Guests from outside the building</span>'
                '<div class="seg"><span class="on">One guest</span><span>Two guests</span></div>'
                '<a class="btn wide" href="my.html">Save my guests</a>')
        fine = "You are always welcome on your own, with no RSVP needed."
    else:
        form = ('<span class="caps">Who is coming</span>'
                '<div class="seg"><span>Just myself</span><span class="on">Myself and one guest</span><span>Myself and two</span></div>'
                '<label class="caps" for="n">Anything the kitchen should know</label>'
                '<textarea id="n" autocapitalize="sentences" placeholder="Allergies, or a seat near a friend"></textarea>'
                '<a class="btn wide" href="my.html">Save my seats</a>')
        fine = 'Change your party or cancel any time under <a href="my.html">My calendar</a>.'
    return page("RSVP, " + e["title"], f"""
{head("calendar.html", False)}
<div class="pagehead"><div class="orn"><i></i></div><span class="caps">{esc(e["rsvp"])}</span>
  <h1 class="cut">{esc(e["title"])}</h1>
  <div class="facts"><span class="nb">{long(e["d"])}</span><br><span class="nb">{hours(e)}</span><br><span class="nb">{room(e)}</span></div></div>
<div class="wrap"><form class="sheet slab" style="--p:-120px -520px" action="my.html">
  {form}
</form></div>
<p class="fine">Signed in as Unit 61B. {fine}</p>
{foot()}
""")


def save(e):
    return page("Save, " + e["title"], f"""
{head("my.html", False)}
<div class="pagehead"><div class="orn"><i></i></div><span class="caps">{esc(e["title"])}<br><span class="nb">{long(e["d"])}</span></span>
  <h1 class="cut">Save to my calendar</h1>
  <p>Connect your calendar once. After that, saving is one tap.</p></div>
<div class="wrap"><div class="sheet slab" style="--p:-380px -260px">
  <span class="caps">Which calendar do you use</span>
  <a class="btn wide" href="my.html">Apple Calendar</a>
  <a class="btn q wide" href="my.html">Google Calendar</a>
  <a class="btn q wide" href="my.html">Outlook</a>
</div></div>
<p class="fine">What you save or RSVP to appears in your calendar. If we move the date, it moves. If we cancel, it says so and then leaves.</p>
{foot()}
""")


def my():
    """A sample resident's own list, made of real events: the first of each kind still ahead."""
    seen, mine = set(), []
    for e in AHEAD:
        if e["title"] in seen or not e["rsvp"]:
            continue
        seen.add(e["title"])
        mine.append(e)
    states = ["Going &middot; one guest", "Saved &middot; no RSVP", "Confirmed &middot; 2 seats", "Confirmed &middot; 1 seat", "Saved &middot; no RSVP"]
    asked = (row("Fri", 22, "The Board Room", "10:00 AM to noon", "January", state="Requested", href="request.html")
             + row("Sat", 13, "The Dining Room and South Lounge Bar", "6:00 PM to 10:00 PM", "February", state="Approved", href="request.html"))
    return page("My calendar", f"""
{head("my.html", False)}
<div class="pagehead"><div class="orn"><i></i></div><span class="caps">Unit 61B</span>
  <h1 class="cut">My calendar</h1></div>
<div class="wrap">{week_rows(mine[:5], states)}
  <div class="wk">Your requests</div><div class="week">{asked}</div></div>
<p class="fine">Tap any entry to change your party, cancel, or take it off your calendar.</p>
<div class="pocket"><div class="orn"><i></i></div><h2 class="cut">Your phone follows this page</h2>
  <p>Connected to Apple Calendar. Whatever is listed here is in your calendar, and stays current on its own.</p>
  <a class="btn q" href="connect.html">Connect another calendar</a></div>
<p class="fine"><a href="welcome.html">Sign out</a> &middot; <a href="signin.html">Forget this phone</a></p>
{foot()}
""")


def links_of(p, booking=""):
    return ((f'<a href="tel:{re.sub(r"[^0-9]", "", p["phone"])}">{esc(p["phone"])}</a>' if p["phone"] else "")
            + (f'<a href="{esc(booking)}">Reserve</a>' if booking else f'<a href="{esc(p["website"])}">Website</a>' if p["website"] else ""))


def place_card(p):
    """A table from the Black Book. The last fact sits on its own line, never broken."""
    facts = " &middot; ".join([esc(", ".join(p["cuisines"][:2]))] + ([p["price"]] if p["price"] else []))
    where = esc(p["neighborhood"]) if p["walk"] > 20 else on_foot(p)
    return (f'<div class="biz"><h3 class="cut">{esc(p["name"])}</h3><p>{esc(one_line(p["description"]))}</p>'
            f'<div class="on">{facts}<br><span class="nb">{where}</span></div><div class="links">{links_of(p, p["book"]["url"])}</div></div>')


def near_card(p):
    """Coffee, a park, a market, a gym, a dry cleaner: the same card."""
    return (f'<div class="biz"><h3 class="cut">{esc(p["name"])}</h3><p>{esc(p["line"])}</p>'
            f'<div class="on">{esc(p["address"])}<br><span class="nb">{on_foot(p)}</span></div><div class="links">{links_of(p)}</div></div>')


def neighborhood():
    folds = [("Where to eat", "".join(place_card(p) for p in NEAR))]
    folds += [(title, "".join(near_card(p) for p in EXTRA if p["kind"] == k)) for k, title, one in KINDS]
    folds += [("Tables worth the ride", "".join(place_card(p) for p in GUIDE if p["walk"] > 20))]
    folds = "".join(f'<details{" open" if n == 0 else ""} style="--p:{BLEND_POS[n % len(BLEND_POS)]}"><summary class="cut">{title}</summary>{cards}</details>'
                    for n, (title, cards) in enumerate(folds))
    return page("The neighborhood", f"""
{head("neighborhood.html", False)}
<div class="pagehead"><div class="orn"><i></i></div><span class="caps">Resident Experiences</span>
  <h1 class="cut">The neighborhood</h1>
  <p>The places we point our own guests to, nearest first.</p></div>
<div class="folds" style="margin-top:28px">{folds}</div>
<div class="pocket"><div class="orn"><i></i></div><h2 class="cut">Somewhere in mind</h2>
  <p>The front desk is glad to call ahead for you, or to suggest a table for the evening you have planned.</p>
  <a class="btn q" href="#">Ask the front desk</a></div>
{foot(True)}
""")


# ------------------------------------------------------------------ the staff side
NAV = [("Dashboard", "index.html"), ("Events", "events.html"), ("Calendar", "calendar.html"), ("Notices", "notices.html"),
       ("Residents", "residents.html"), ("Services", "requests.html"), ("Operations", "bar.html"),
       ("Developer", "pages.html"), ("Settings", "settings.html")]
SUBS = {"Residents": [("residents.html", "Roster"), ("messages.html", "Messages"), ("board.html", "Neighbor Notes")],
        "Developer": [("pages.html", "Pages"), ("assets.html", "Assets")],
        "Settings": [("settings.html", "The shelf"), ("staff.html", "Staff")]}
SERV = (("Requests", "requests.html"), ("The directory", "directory.html"), ("Neighborhood", "neighborhood.html"), ("Black Book", "blackbook.html"))

STAFF_CSS = r"""
/* happy hour: who is here on the left, the drinks on the right */
.tabs.loose{flex-wrap:wrap;margin-bottom:18px}
.hh{display:grid;grid-template-columns:300px minmax(0,1fr);gap:20px;align-items:start}
.b.big{width:100%;min-height:52px}
.hhn{margin:12px 2px;font-size:13px;color:var(--mute)}
.hhn b{display:block;font-size:14px;font-weight:600;color:var(--text);white-space:nowrap}
.ppl{display:flex;flex-direction:column;gap:6px}
.ppl a{display:flex;justify-content:space-between;align-items:center;gap:10px;min-height:56px;padding:8px 14px;border:1px solid var(--line);border-radius:8px;background:#fff;color:var(--text)}
.ppl b{display:block;font-weight:600}
.ppl small{font-size:12.5px;color:var(--mute)}
.ppl .n{font-size:17px;font-weight:600;font-variant-numeric:tabular-nums}
.ppl a.on{border-color:var(--accent);background:var(--accent-soft);box-shadow:inset 3px 0 0 var(--accent)}
.sel{display:flex;flex-wrap:wrap;gap:12px;align-items:center;justify-content:space-between;padding:16px 18px}
.sel h2{margin:0 0 6px;font-size:19px;font-weight:600}
.sel label,.fld{display:flex;align-items:center;gap:8px;font-size:12.5px;font-weight:600;color:#3b4656}
.sel .in,.fld .in{width:auto}
.acts{display:flex;flex-wrap:wrap;gap:8px}
.had{display:flex;flex-wrap:wrap;gap:8px;padding:0 18px 16px}
.had span{display:inline-flex;align-items:center;gap:8px;min-height:40px;padding:0 12px;border:1px solid var(--line-2);border-radius:6px;background:#fff;font-weight:500}
.had small{font-weight:400;color:var(--mute)}
.sec{margin:18px 0 8px;font-size:12px;font-weight:600;letter-spacing:.06em;text-transform:uppercase;color:var(--mute)}
.dr{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px}
.dr a{display:block;min-height:64px;padding:10px 12px;border:1px solid var(--line-2);border-radius:8px;background:#fff;color:var(--text);font-weight:600;line-height:1.25}
.dr small{display:block;margin-top:2px;font-size:12.5px;font-weight:400;color:var(--mute)}
.toolsrow{display:flex;flex-wrap:wrap;gap:12px;align-items:center;margin-bottom:16px}
.plain{border:1px solid var(--line);border-radius:8px}
.read{max-width:74ch;margin:0 0 18px;font-size:15px}
.read p{margin:0 0 6px}
.charts{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:16px;align-items:start}
.charts.one{display:block}
.charts .card{margin:0;padding:0 18px 18px}
.charts .card + .card{margin-top:16px}
.charts .card > h2{margin:0 -18px 14px}
.charts h3{margin:18px 0 0;font-size:13px;font-weight:600}
.charts p{margin:2px 0 12px;font-size:12.5px;color:var(--mute)}
.hb{display:grid;grid-template-columns:150px 1fr 30px;gap:8px;align-items:center;min-height:25px;font-size:13px}
.hb i{display:block;height:12px;border-radius:0 3px 3px 0;background:var(--accent)}
.hb span:last-child{text-align:right;font-variant-numeric:tabular-nums}
.vb{display:flex;align-items:flex-end;gap:3px;height:150px;border-bottom:1px solid var(--line-2)}
.vb div{flex:1;display:flex;flex-direction:column;justify-content:flex-end;align-items:center;height:100%;font-size:12px}
.vb i{display:block;width:100%;max-width:44px;margin-top:3px;border-radius:3px 3px 0 0;background:var(--accent)}
.vl{display:flex;gap:3px;font-size:12px;color:var(--mute)}
.vl span{flex:1;padding-top:4px;text-align:center}
table.heat{border-collapse:separate;border-spacing:2px;min-width:0}
.heat th,.heat td{height:auto;padding:7px 6px;border:0;background:none;text-align:center;font-size:13px;font-weight:500;color:var(--text)}
.heat th:first-child{text-align:left}
.heat tbody tr:hover{background:none}
.line{display:flex;gap:10px;align-items:center;padding:0 18px 10px}
.line b{flex:none;width:56px}
.line code{flex:1;min-width:0;overflow-x:auto;white-space:nowrap;padding:9px 10px;border-radius:6px;background:#f1f3f6;color:#2b3442;font:12.5px ui-monospace,Consolas,monospace}
.card > p.txt{margin:0;padding:14px 18px;max-width:78ch}
td .sw{display:inline-block;vertical-align:middle}
/* the rest of the staff side */
.log li:first-child{border-top:0}
/* the RSVP list on the dashboard: each date is a block of its own with a shaded heading; its parties sit
   inside, set in from the heading and lighter, so a date never reads as one more name in the list (Leo, Dec 23) */
.rs{margin:0 18px 10px;border:1px solid var(--line-2);border-radius:8px;overflow:hidden;background:#fff}
.rs > summary{display:flex;flex-wrap:wrap;align-items:center;gap:2px 12px;min-height:48px;padding:8px 14px;cursor:pointer;list-style:none;background:var(--bg)}
.rs > summary::-webkit-details-marker{display:none}
.rs > summary::before{content:"\203A";flex:none;width:10px;font-size:20px;line-height:1;color:var(--mute)}
.rs[open] > summary::before{transform:rotate(90deg)}
.rs[open]{border-color:var(--accent)}
.rs[open] > summary{background:var(--accent);color:#fff}
.rs[open] > summary::before,.rs[open] > summary .d,.rs[open] > summary .c{color:#fff}
.rs > summary .d{flex:none;width:92px;white-space:nowrap;color:var(--mute);font-variant-numeric:tabular-nums}
.rs > summary b{font-weight:700}
.rs > summary .c{margin-left:auto;font-size:13px;font-weight:600;color:var(--mute);white-space:nowrap}
.rs .rows{padding:2px 14px 0 36px}
.rr{display:flex;flex-wrap:wrap;align-items:center;gap:6px 10px;padding:8px 0;border-top:1px solid var(--line)}
.rr:first-child{border-top:0}
.rr .who{flex:1 1 170px;min-width:0}
.rr .who b{display:block;font-weight:500}
.rr .who small{font-size:12.5px;color:var(--mute)}
.rr .acts{gap:6px}
.rs .foot{display:flex;justify-content:flex-end;padding:8px 0;border-top:1px solid var(--line)}
@media(max-width:600px){.rs{margin:0 10px 10px}.rs .rows{padding-left:14px}}
.addr{padding:14px 18px 16px}
.addr > summary{list-style:none;display:inline-flex;cursor:pointer}
.addr > summary::-webkit-details-marker{display:none}
.addr .f{padding:14px 0 2px}
.log li span{flex:0 1 auto;text-align:right}
.two > *{min-width:0}
.log li a{color:var(--text);font-weight:600}
.two .stack > * + *{margin-top:16px}
.mcal{display:grid;grid-template-columns:repeat(7,minmax(120px,1fr));min-width:860px;border-top:1px solid var(--line);border-left:1px solid var(--line);background:#fff}
.mcal > div{min-height:104px;padding:6px 6px 8px;border-right:1px solid var(--line);border-bottom:1px solid var(--line);min-width:0}
.mcal .dw{min-height:0;padding:8px;font-size:12px;font-weight:600;color:var(--mute);background:#fafbfc}
.mcal b{display:block;margin-bottom:2px;font-size:12px;font-weight:600;color:var(--mute)}
.mcal .now{box-shadow:inset 0 0 0 2px var(--accent)}
.mcal .now b{color:var(--accent)}
.mcal a{display:block;margin-top:3px;padding:2px 6px;border-radius:4px;font-size:12px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;background:var(--ok-soft);color:#145c39}
.mcal a.n{background:#1b2330;color:#fff}
.mcal a.q{background:var(--warn-soft);color:var(--warn)}
.places{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:12px}
.places .card{margin:0;padding:14px 16px}
.places b{display:block;font-size:15px;font-weight:600}
.places small{display:block;color:var(--mute);font-size:12.5px}
.places p{margin:8px 0 0;font-size:13px}
.tags{display:flex;flex-wrap:wrap;gap:6px;padding:14px 18px 4px}
td.w{white-space:normal;min-width:240px;padding-top:8px;padding-bottom:8px;color:#3b4656}
@media(max-width:1000px){.hh{grid-template-columns:260px minmax(0,1fr)}.charts{grid-template-columns:minmax(0,1fr)}}
@media(max-width:700px){
  .hh{grid-template-columns:minmax(0,1fr)}
  .ppl{flex-direction:row;overflow-x:auto;padding-bottom:4px}
  .ppl a{flex:none;min-width:190px}
  .dr{grid-template-columns:1fr 1fr}
  .hb{grid-template-columns:118px 1fr 26px}
  .line{flex-wrap:wrap}
}
"""


def shell(title, here, bar, body, who="Elena"):
    nav = "".join(f'<a href="{h}"{" class=\"on\"" if t == here else ""}>{t}</a>' for t, h in NAV)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} &middot; 181 Fremont admin &middot; mockup</title>
<meta name="robots" content="noindex, nofollow">
<link rel="stylesheet" href="../fonts/fonts.css">
<link rel="stylesheet" href="admin.css">
</head>
<body>
<div class="mock"><span>Mockup &middot; staff side &middot; real events, sample people</span><a href="../live/index.html">Resident side</a><a href="../index.html">All screens</a></div>
<div class="app">
<aside class="side">
  <div class="brand"><b>181 Fremont</b><span>Resident Experiences</span></div>
  {nav}
  <div class="who">Signed in as<b>{who}</b></div>
</aside>
<div class="main">
<div class="bar">{bar}</div>
<div class="body">{body}</div>
</div></div>
</body>
</html>
"""


def serv_seg(on):
    return '<div class="seg">' + "".join(f'<a href="{h}"{" class=\"on\"" if t == on else ""}>{t}</a>' for t, h in SERV) + "</div>"


def sub(group, here):
    return '<div class="tabs loose">' + "".join(f'<a href="{f}"{" class=\"on\"" if f == here else ""}>{t}</a>' for f, t in SUBS[group]) + "</div>"


def crumb(*parts):
    return '<span class="crumb">' + " &nbsp;/&nbsp; ".join(parts[:-1] + (f"<b>{parts[-1]}</b>",)) + '</span><span class="grow"></span>'


def grid(head_row, trs):
    """A table whose rows are already written."""
    return (f'<div class="tablewrap plain"><table><thead><tr>{"".join(f"<th>{c}</th>" for c in head_row)}</tr></thead>'
            f'<tbody>{trs}</tbody></table></div>')


def table(head_row, body_rows):
    return grid(head_row, "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in body_rows))


def log(items):
    return '<ul class="log">' + "".join(f'<li><a href="{h}">{a}</a><span>{b}</span></li>' for a, b, h in items) + "</ul>"


def sw(on=True):
    return f'<span class="sw{" on" if on else ""}"></span>'


# invented people; nobody here is a resident
PEOPLE = [("Ines Calloway", "61B"), ("Theo Marchetti", "58A"), ("Odette Varga", "66C"), ("Rowan Pell", "57D"),
          ("Nadia Okafor", "63A"), ("Julian Hart", "69B"), ("Mirela Stone", "55C"), ("Desmond Lowe", "60A"),
          ("Priscilla Tan", "64D"), ("Hollis Avery", "67A"), ("Camille Roux", "56B")]


def rsvp_kind(e):
    k = {"Register Guests": "Guest count", "RSVP": "Seats"}.get(e["rsvp"], "")
    return k + (", " + esc(e["capacity"]) if k and e["capacity"] else "")


def parties(e, k):
    """Sample parties for a real date. Nobody here is a resident."""
    out = []
    for j in range(3 + (k * 2 + e["d"].day) % 3):
        name, unit = PEOPLE[(k * 3 + j * 2) % len(PEOPLE)]
        out.append({"name": name, "unit": unit, "count": 1 + (j + k) % 2, "wait": False})
    if e["capacity"] and not e["guests"] and k % 2 == 0:
        out[-1]["wait"] = True                              # the last to ask, on a date that is full
    return out


def party_words(e, r):
    n = r["count"]
    if e["guests"]:
        return f'{n} guest{"" if n == 1 else "s"} from outside'
    return "Just themselves" if n == 1 else f"Party of {n}"


def rsvp_fold(e, k, came=None, is_open=False):
    """One date. Ahead: a Check in button for each party. Passed: who came."""
    rows, body = parties(e, k), ""
    heads = sum(r["count"] for r in rows if not r["wait"])
    waiting = sum(r["count"] for r in rows if r["wait"])
    for j, r in enumerate(rows):
        who = f'<span class="who"><b>{r["name"]}</b><small>Unit {r["unit"]} &middot; {"Waitlist, " + party_words(e, r).lower() if r["wait"] else party_words(e, r)}</small></span>'
        if came is not None:
            inn = max(0, r["count"] - (1 if j == came else 0))
            acts = f'<span class="chip {"live" if inn == r["count"] else "draft"}">{inn} of {r["count"]} in</span>'
        elif r["wait"]:
            acts = '<span class="acts"><a class="b" href="#">Confirm seats</a><a class="b quiet" href="#">Edit</a><a class="b quiet" href="#">Cancel</a></span>'
        else:
            acts = '<span class="acts"><a class="b" href="#">Check in</a><a class="b quiet" href="#">Edit</a><a class="b quiet" href="#">Cancel</a></span>'
        body += f'<div class="rr">{who}{acts}</div>'
    if came is not None:
        count = f'{heads} said yes, {heads - 1} came'
    elif e["guests"]:
        count = f'{len(rows)} homes, {heads} guests'
    else:
        count = f'{heads} going' + (f', {waiting} waiting' if waiting else "")
    foot_ = "" if came is not None else '<div class="foot"><a class="b sm quiet" href="#">Print the check-in list</a></div>'
    return (f'<details class="rs"{" open" if is_open else ""}><summary><span class="d">{short(e["d"])}</span><b>{esc(e["title"])}</b>'
            f'<span class="c">{count}</span></summary><div class="rows">{body}{foot_}</div></details>')


def dashboard():
    waits = [("3 requests wait on a leader", "Services", "requests.html"),
             ("Elevator L inspection is up, and comes down Thursday at 2:00 PM", "Notices", "notice-up.html"),
             ("2 messages are new", "Residents", "messages.html"),
             ("1 certificate runs out within 30 days", "The directory", "directory.html"),
             (f"{len(EXTRA)} neighborhood places wait to be confirmed", "Services", hood_file(KINDS[0][0]))]
    hh = next((e for e in AHEAD if e["category"] == "Happy Hour"), None)
    if hh:
        waits.append((f'{esc(hh["title"])} is {"tonight" if hh["d"] == NOW else "on " + long(hh["d"])}', "Happy Hour", "bar.html"))
    # Leo, Dec 23: the RSVP list belongs on the dashboard, as it is on the live site: "a simple place to
    # check in guests/modify an rsvp". One fold per date ahead that takes RSVPs, the next one open.
    takes = [e for e in AHEAD if e["rsvp"]]
    shown = [e for e in takes if e["d"] < NOW + day * 28] or takes[:6]          # the four weeks ahead
    folds = "".join(rsvp_fold(e, k, is_open=(k == 0)) for k, e in enumerate(shown))
    more = (f'<div class="note" style="padding-top:12px;border-top:1px solid var(--line)">{len(takes) - len(shown)} more dates ahead take RSVPs. '
            '<a href="events.html">See them all</a></div>') if len(takes) > len(shown) else ""
    twin = {e["title"]: e for e in takes}                                       # a passed date no longer says how it took RSVPs
    gone = [dict(e, guests=twin[e["title"]]["guests"], capacity=twin[e["title"]]["capacity"]) for e in EVENTS if e["past"] and e["title"] in twin]
    past = ('<div class="card"><h2>The last one <span>Who said yes, beside who came</span></h2>'
            + rsvp_fold(gone[-1], 1, came=1).replace('class="rs"', 'class="rs" style="margin-top:16px"')
            + '<div class="note" style="padding-top:12px;border-top:1px solid var(--line)"><a href="events-past.html">Past events</a> keep their lists.</div></div>') if gone else ""
    events_ = "".join(f'<option>{short(e["d"])} &middot; {esc(e["title"])}</option>' for e in takes)
    add = f"""<details class="addr"><summary class="b">Add an RSVP for someone</summary><div class="f">
      <div class="c6"><label class="lab">Person</label><input class="in" placeholder="Name or unit" autocapitalize="words"></div>
      <div class="c6"><label class="lab">Event</label><select class="in">{events_}</select></div>
      <div class="c4"><label class="lab">Party, or outside guests</label><select class="in"><option>1</option><option>2</option><option>3</option><option>4</option></select></div>
      <div class="c8"><label class="lab">Their names, optional</label><input class="in" autocapitalize="words"></div>
      <div class="c12"><button class="b pri">Save the RSVP</button></div></div></details>"""
    help_ = info("Every date ahead that takes RSVPs, with its parties. At the door, tap Check in; a partial count is fine and reads as 2 of 4 in. "
                 "Edit changes the party or the names, or moves it to another date. Cancel takes them off the list, and you choose whether a note goes. "
                 "The same capacity and waitlist apply here as on the site, so one queue stays one queue.")
    cats = collections.Counter(e["category"] for e in AHEAD).most_common()
    bars = "".join(f'<div class="hb"><span>{esc(c)}</span><i style="width:{n / cats[0][1] * 100:.0f}%"></i><span>{n}</span></div>' for c, n in cats)
    visits = [4, 7, 3, 6, 2, 1, 3, 8, 4, 9, 3, 2, 5, 9]
    cols = ('<div class="vb">' + "".join(f'<div>{x}<i style="height:{x / max(visits) * 112:.0f}px"></i></div>' for x in visits) + "</div>"
            + '<div class="vl">' + "".join(f"<span>{(NOW - day * (13 - k)).strftime('%a')[0]}</span>" for k in range(14)) + "</div>")
    body = f"""
<div class="h"><h1>{long(NOW)}</h1></div>
<div class="two" style="margin-top:0">
  <div class="stack"><div class="card" id="rsvps"><h2>RSVPs {help_}</h2>
      {add}
      {folds}
      {more}</div>
    {past}</div>
  <div class="stack"><div class="card"><h2>Waiting on you</h2>{log(waits)}</div>
    <div class="charts one"><div class="card"><h2>The calendar ahead, by category</h2><p>{len(AHEAD)} dates, grouped the way the budget lines are.</p>{bars}</div>
    <div class="card"><h2>Visits, the last two weeks {info("One visit is one person opening the site, however many pages they look at. In a small building two people is a large share, so read these as counts.")}</h2><p>Sample numbers.</p>{cols}</div></div></div>
</div>
"""
    return shell("Dashboard", "Dashboard", crumb("Dashboard") + '<a class="b pri" href="event.html">New event</a>', body)


def events_list(past):
    evs = [e for e in EVENTS if e["past"] == past]
    if past:
        evs = evs[::-1]                                   # the latest first
    trs = ""
    for e in evs:
        under = " &middot; ".join(x for x in (esc(e["repeats"]), "Hosted by " + esc(e["host"]) if e["host"] != "Resident Experiences" else "") if x)
        trs += (f'<tr><td class="n">{short(e["d"])}</td><td class="n">{e["start"]}</td>'
                f'<td class="t"><a href="edit_{file(e)}">{esc(e["title"])}</a>{"<small>" + under + "</small>" if under else ""}</td>'
                f'<td>{esc(e["category"])}</td><td>{room(e)}</td><td>{rsvp_kind(e) or ("" if past else "No RSVP")}</td>'
                f'<td><span class="chip {"plain" if past else "live"}">{"Past" if past else "Live"}</span></td></tr>')
    body = f"""
<div class="h"><h1>Events</h1>{info(f"The real calendar, read from the live site on {said(READ)}. Drafts and archived events are not on the public page, so they are not in this list.")}<span class="grow"></span>
  <input class="search" type="search" placeholder="Find an event" inputmode="search">
  <a class="b pri" href="event.html">New event</a></div>
<div class="tabs"><a{"" if past else ' class="on"'} href="events.html">Upcoming <span>{len(AHEAD)}</span></a><a{' class="on"' if past else ""} href="events-past.html">Past <span>{len(EVENTS) - len(AHEAD)}</span></a><a href="event.html">Drafts <span>1</span></a></div>
<div class="tablewrap"><table>
<thead><tr><th>Date</th><th>Time</th><th>Event</th><th>Category</th><th>Where</th><th>RSVP</th><th>Status</th></tr></thead>
<tbody>{trs}</tbody></table></div>
"""
    return shell("Events", "Events", crumb("Events") + '<a class="b quiet" href="calendar.html">View the calendar</a>', body)


CATS = ["Morning Offering", "Happy Hour", "Community Dinner", "Culinary Experience", "Enrichment Experience", "Signature Event", "Board Meeting"]
PLACES = sorted({e["where"] for e in EVENTS})
HOSTS = sorted({e["host"] for e in EVENTS if e["host"]})


def editor(e):
    """The event editor of build_admin_mock.py, holding a real event."""
    opt = lambda items, on: "".join(f'<option{" selected" if x == on else ""}>{esc(x)}</option>' for x in ([on] if on and on not in items else []) + list(items))
    seg = lambda items, on: '<div class="seg">' + "".join(f'<span{" class=\"on\"" if x == on else ""}>{x}</span>' for x in items) + "</div>"
    rep = "Weekly" if e["repeats"].startswith("Every") else "Monthly" if e["repeats"] else "Does not repeat"
    kind = {"Register Guests": "Guest count only", "RSVP": "Seat"}.get(e["rsvp"], "None")
    series = [x for x in AHEAD if x["title"] == e["title"]] if e["repeats"] else []
    which = (f'<div class="c12"><label class="lab">Editing which date {info("A series is one row per date, so a single week can be moved or skipped without touching the rest.")}</label>'
             f'<select class="in"><option>This date only, {long(e["d"])}</option><option>The whole series, {len(series)} dates ahead</option></select></div>'
             if series else "")
    opts = [("Feature on the calendar", False), ("Coming soon: show the date and title, hold the details", False),
            ("Also take outside guests", False), ("Count in engagement reporting", e["host"] == "Resident Experiences")]
    switches = "".join(f'<div class="opt">{sw(on)}<span class="name">{n}</span></div>' for n, on in opts)
    words = "\n\n".join("\n".join(p) for p in e["copy"])
    pic = f'<img src="{SITE}{e["hero"]}" alt="">' if e["hero"] else ""
    checks = [("Title, date and time", True), ("Location", bool(e["where"])), ("Description", bool(e["copy"])),
              ("A picture in the kit" if e["hero"] else "No picture in the kit yet", bool(e["hero"]))]
    bar = (f'<span class="crumb"><a href="events.html">Events</a> / <b>{esc(e["title"])}</b></span><span class="chip {"plain" if e["past"] else "live"}">{"Past" if e["past"] else "Live"}</span>'
           f'<span class="grow"></span><a class="b quiet" href="../live/{file(e)}">View the page</a><button class="b pri">Save changes</button>')
    body = f"""
<div class="cols">
<div>
  <input class="title" value="{esc(e["title"])}" aria-label="Event title" autocapitalize="words">
  <div class="card"><h2>What and where</h2><div class="f">
    <div class="c6"><label class="lab">Category {info("Sets the label residents see above the title, and how the event is counted.")}</label><select class="in">{opt(CATS, e["category"])}</select></div>
    <div class="c6"><label class="lab">Location</label><select class="in">{opt(PLACES, e["where"])}</select></div>
    <div class="c6"><label class="lab">Hosted by {info("Shown to residents when it is someone other than Resident Experiences.")}</label><select class="in">{opt(HOSTS, e["host"])}</select></div>
  </div></div>
  <div class="card"><h2>When</h2><div class="f">
    {which}
    <div class="c4"><label class="lab">Date</label><input class="in" type="date" value="{e["date"]}"></div>
    <div class="c4"><label class="lab">Starts</label><input class="in" value="{e["start"]}" inputmode="text" autocapitalize="characters"></div>
    <div class="c4"><label class="lab">Ends</label><input class="in" value="{e["end"]}" inputmode="text" autocapitalize="characters"></div>
    <div class="c6"><label class="lab">Repeats</label>{seg(["Does not repeat", "Weekly", "Monthly"], rep)}</div>
    <div class="c6"><label class="lab">As residents read it {info("The line under the date. It writes itself from the rule; change it if you would say it another way.")}</label><input class="in" value="{esc(e["repeats"])}"></div>
  </div></div>
  <div class="card"><h2>RSVP</h2><div class="f">
    <div class="c12"><label class="lab">How residents RSVP {info("Seat holds a place for each person against the capacity. Guest count only asks how many are coming from outside the building.")}</label>
      {seg(["None", "Guest count only", "Seat", "Paid seat", "Partner email"], kind)}</div>
    <div class="c6"><label class="lab">Capacity, as residents read it</label><input class="in" value="{esc(e["capacity"])}"></div>
    <div class="c6"><label class="lab">RSVPs close</label><input class="in" value="{esc(e["rsvp_by"])}"></div>
  </div></div>
  <div class="card"><h2>The words <span>Shown exactly as typed</span></h2><div class="f">
    <div class="c12"><div class="tools"><span>B</span><span><i>I</i></span><span><u>U</u></span><span>Link</span><span>List</span></div>
    <textarea class="in" autocapitalize="sentences">{esc(words)}</textarea></div>
  </div></div>
  <div class="card"><h2>Options</h2><div class="opts">{switches}</div></div>
  <div style="display:flex;gap:10px;flex-wrap:wrap"><button class="b quiet" style="color:var(--danger)">Cancel this date</button><button class="b quiet">Archive</button></div>
</div>
<aside class="rail">
  <div class="card"><h2>As residents see it</h2>
    <div class="pv">{pic}<div><small>{esc(e["category"])}</small><b>{esc(e["title"])}</b>
      <em>{long(e["d"])}<br>{e["start"]} &middot; {room(e)}</em>{f"<i>{esc(e['rsvp'])}</i>" if e["rsvp"] else ""}</div></div></div>
  <div class="card"><h2>The checklist</h2><ul class="check">{"".join(f'<li class="{"ok" if ok else "no"}">{t}</li>' for t, ok in checks)}</ul></div>
  <div class="card"><h2>Asset kit</h2><div class="kit"><code>{e["key"]}</code>Every file in the kit carries this name. <a href="assets.html">Open the kit</a></div></div>
  <div class="card"><h2>On paper {info("One letter page for the elevator or the lobby frame, made from this event. Nothing is typed twice.")}</h2>
    <div class="say" style="padding-bottom:16px"><a class="b" href="../sheets/event.html">Print the sheet</a></div></div>
</aside>
</div>
"""
    return shell(esc(e["title"]), "Events", bar, body)


def staff_cal(ym):
    year, month = ym
    dates = [datetime.date(year, month, n) for n in range(1, calendar.monthrange(year, month)[1] + 1)]
    asks = {datetime.date(2027, 1, 22): "The Board Room, requested", datetime.date(2027, 2, 13): "Dining Room, approved"}
    cells = "".join(f'<div class="dw">{d}</div>' for d in ("Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"))
    cells += "<div></div>" * ((dates[0].weekday() + 1) % 7)
    for d in dates:
        chips = "".join(f'<a class="n" href="notices.html">{t}</a>' for w, t, s in RUNNING.get(d, []))
        chips += "".join(f'<a href="edit_{file(e)}">{e["start"].replace(":00", "").replace(" ", "").lower()} {esc(e["title"])}</a>' for e in BY.get(d, []))
        if d in asks:
            chips += f'<a class="q" href="request.html">{asks[d]}</a>'
        cells += f'<div{" class=\"now\"" if d == NOW else ""}><b>{d.day}</b>{chips}</div>'
    k = MONTHS.index(ym)
    nav = ((f'<a class="b sm" href="{cal_file(MONTHS[k - 1])}">&larr;</a>' if k > 0 else "")
           + (f'<a class="b sm" href="{cal_file(MONTHS[k + 1])}">&rarr;</a>' if k < len(MONTHS) - 1 else "")
           + '<a class="b sm quiet" href="calendar.html">Today</a>')
    body = f"""
<div class="h"><h1>{dates[0].strftime("%B %Y")}</h1>{nav}<span class="grow"></span>
  <span class="chip live">Event</span><span class="chip plain" style="background:#1b2330;color:#fff">Notice</span><span class="chip draft">Request</span></div>
<div style="overflow-x:auto;border-radius:8px"><div class="mcal">{cells}</div></div>
"""
    return shell("Calendar", "Calendar", crumb("Calendar") + f'<a class="b quiet" href="../live/{cal_file(ym)}">As residents see it</a>', body)


def residents():
    signs = ["The card, and this phone remembered", "This phone remembered", "The code", "The card, and this phone remembered"]
    cals = ["Apple, today", "Google, yesterday", "Not connected", "Apple, today", "Outlook, today"]
    trs = "".join(
        f'<tr><td class="n">{u}</td><td class="t"><a href="resident.html">{n}</a></td><td>{"Tenant" if k % 4 == 3 else "Owner"}</td>'
        f'<td>{signs[k % len(signs)]}</td><td>{cals[k % len(cals)]}</td><td><span class="chip live">Active</span></td></tr>'
        for k, (n, u) in enumerate(sorted(PEOPLE, key=lambda p: p[1])))
    trs += ('<tr><td class="n"></td><td class="t"><a href="resident.html">Front Desk</a><small>Role account, no unit</small></td><td></td>'
            '<td>The code</td><td>Not connected</td><td><span class="chip live">Active</span></td></tr>')
    body = f"""
<div class="h"><h1>Residents</h1>{info("One sign-in per person, grouped by unit; couples each get their own. A renter or a visiting family member gets their own row with an end date, and the sign-in simply stops that day.")}<span class="grow"></span>
  <input class="search" type="search" placeholder="Name or unit" inputmode="search">
  <a class="b" href="#">Upload from BuildingLink</a><a class="b" href="../live/card.html">Print the cards</a><a class="b pri" href="resident.html">Add a person</a></div>
{sub("Residents", "residents.html")}
{grid(["Unit", "Name", "Owner or tenant", "Signs in with", "Calendar last checked in", "Status"], trs)}
"""
    return shell("Residents", "Residents", crumb("Residents", "Roster") + '<a class="b quiet" href="settings.html">Change log</a>', body)


def resident_one():
    name, unit = PEOPLE[0]
    mine = [e for e in AHEAD if e["rsvp"]][:3]
    rs = "".join(f'<tr><td class="n">{short(e["d"])}</td><td class="t"><a href="edit_{file(e)}">{esc(e["title"])}</a></td>'
                 f'<td>{("One guest", "2 seats", "Saved, no RSVP")[k % 3]}</td></tr>' for k, e in enumerate(mine))
    bar = (f'<span class="crumb"><a href="residents.html">Residents</a> / <b>{name}</b></span><span class="chip live">Active</span>'
           '<span class="grow"></span><button class="b quiet" style="color:var(--danger)">Disable</button><button class="b pri">Save changes</button>')
    body = f"""
<div class="cols">
<div>
  <div class="card"><h2>The person</h2><div class="f">
    <div class="c3"><label class="lab">Unit</label><input class="in" value="{unit}" autocapitalize="characters"></div>
    <div class="c6"><label class="lab">Name</label><input class="in" value="{name}" autocapitalize="words"></div>
    <div class="c3"><label class="lab">Owner or tenant</label><select class="in"><option>Owner</option><option>Tenant</option><option>Not said</option></select></div>
    <div class="c6"><label class="lab">Email, for sending the card</label><input class="in" type="email" inputmode="email" autocapitalize="none" value="ines@example.com"></div>
    <div class="c6"><label class="lab">Access ends {info("Only for a temporary stay. The sign-in stops by itself that day.")}</label><input class="in" type="date"></div>
  </div></div>
  <div class="card"><h2>What they are going to</h2><div style="overflow-x:auto"><table><tbody>{rs}</tbody></table></div>
    <div class="rowline"><a class="b sm" href="index.html#rsvps">Add an RSVP for them</a></div></div>
</div>
<aside class="rail">
  <div class="card"><h2>Signing in {info("The card carries a square that signs a phone in. After the first time the phone remembers them by face or fingerprint. The code is the way in when all else fails.")}</h2>
    <ul class="check"><li class="ok">Card printed</li><li class="ok">iPhone remembered, last seen today</li><li class="ok">iPad remembered, last seen Sunday</li></ul>
    <div class="rowline"><a class="b sm" href="../live/card.html">Print a card</a><a class="b sm" href="#">Make a new code</a><a class="b sm quiet" href="#">Forget their phones</a></div></div>
  <div class="card"><h2>Their calendar</h2><div class="kit">Connected to Apple Calendar. It last checked in today, so a moved or cancelled event reaches them within the hour.</div></div>
</aside>
</div>
"""
    return shell(name, "Residents", bar, body)


def messages():
    sent = [("Tuesday, 9:12 AM", PEOPLE[4], "A question", "New", "draft"), ("Monday, 6:40 PM", PEOPLE[1], "The calendar", "New", "draft"),
            ("Sunday, 11:05 AM", PEOPLE[7], "An idea", "Answered in 3 hours", "live"), ("Friday, 4:22 PM", PEOPLE[2], "A question", "Answered in 1 hour", "live")]
    trs = "".join(f'<tr><td class="n">{w}</td><td class="t"><a href="resident.html">{n}</a><small>Unit {u}</small></td><td>{t}</td>'
                  f'<td><span class="chip {c}">{s}</span></td><td><a class="lnk" href="#">{"Reply" if s == "New" else "Open"}</a></td></tr>' for w, (n, u), t, s, c in sent)
    body = f"""
<div class="h"><h1>Messages</h1>{info("What residents send from the site, with the promise of a reply within one business day. The words are private to whoever answers; this list shows who wrote, when, and whether it has been answered.")}</div>
{sub("Residents", "messages.html")}
{grid(["Sent", "From", "About", "", ""], trs)}
"""
    return shell("Messages", "Residents", crumb("Residents", "Messages"), body)


def board():
    pinned = [("Would anyone like to share a ride to the airport Friday morning?", PEOPLE[3], "2 days left", 2),
              ("Two tickets to the symphony on Saturday that we cannot use. Yours if you would like them.", PEOPLE[8], "1 day left", 4),
              ("Looking for a fourth for bridge on Wednesday afternoons.", PEOPLE[5], "3 days left", 1)]
    trs = "".join(f'<tr><td class="w">{t}</td><td class="t"><a href="resident.html">{n}</a><small>Unit {u}</small></td><td class="n">{h} hands</td>'
                  f'<td>{left}</td><td><a class="lnk rm" href="#">Take down</a></td></tr>' for t, (n, u), left, h in pinned)
    body = f"""
<div class="h"><h1>Neighbor Notes</h1>{info("The residents' board: signed notes that fade after three days, answered with raised hands. Take any note down without ceremony. Switch the board off and it rests at once, until it is switched back.")}<span class="grow"></span>
  <span style="display:inline-flex;align-items:center;gap:10px">{sw(True)} The board is open</span></div>
{sub("Residents", "board.html")}
{grid(["The note", "From", "Raised", "Fades", ""], trs)}
"""
    return shell("Neighbor Notes", "Residents", crumb("Residents", "Neighbor Notes") + '<a class="b quiet" href="../live/notes.html">As residents see it</a>', body)


def blackbook():
    cards = "".join(
        f'<div class="card"><b>{esc(p["name"])}</b><small>{esc(", ".join(p["cuisines"][:3]))}{" &middot; " + p["price"] if p["price"] else ""} &middot; {esc(p["neighborhood"])}</small>'
        f'<p>{esc(p["address"].split(", San Francisco")[0])} &middot; about {p["walk"]} minutes on foot</p>'
        f'<p>{esc(p["phone"] or "")}{" &middot; " + esc(p["book"]["how"]) if p["book"]["how"] else ""}</p></div>' for p in NEAR)
    body = f"""
<div class="h"><h1>The Black Book</h1>{info("The front desk's own city guide, for the moment a resident calls down asking where to eat. Each card also holds the desk's private note and whom to ask for, which are left out of this mockup. The book checks its own places and asks the desk to confirm what changed.")}<span class="grow"></span>{serv_seg("Black Book")}</div>
<div class="toolsrow"><input class="search" style="width:340px" type="search" placeholder="What did they ask for? Sushi, a view, tonight at eight" inputmode="search">
  <div class="seg"><a class="on" href="#">Nearby, {len(NEAR)}</a><a href="#">The city, {len(GUIDE)}</a></div><span class="grow"></span><a class="b pri" href="#">Add a place</a></div>
<div class="places">{cards}</div>
"""
    return shell("The Black Book", "Services", crumb("Services", "Black Book"), body)


def hood_file(k):
    return "neighborhood.html" if not k else f"neighborhood-{k}.html"


def neighborhood_staff(kind=""):
    """Services > Neighborhood. One screen per kind: the tables come from the Black Book, the rest are typed here."""
    tabs = [("", "Where to eat", len(GUIDE))] + [(k, title, sum(1 for p in EXTRA if p["kind"] == k)) for k, title, one in KINDS]
    tabs = '<div class="tabs loose">' + "".join(f'<a href="{hood_file(k)}"{" class=\"on\"" if k == kind else ""}>{t} <span>{n}</span></a>' for k, t, n in tabs) + "</div>"
    if kind:
        title = next(t for k, t, one in KINDS if k == kind)
        mine = [p for p in EXTRA if p["kind"] == kind]
        trs = "".join(
            f'<tr><td>{sw()}</td><td class="t"><b>{esc(p["name"])}</b><small>{esc(p["address"])}</small></td>'
            f'<td class="n">{esc(p["where"]) if p.get("where") else str(p["walk"]) + " min"}</td><td class="w">{esc(p["line"])}</td>'
            f'<td><span class="chip draft">To confirm</span></td><td><a class="lnk" href="#">Edit</a><a class="lnk" href="#">Confirm</a></td></tr>' for p in mine)
        help_ = info(f"A starter list, gathered from public listings on {said(GATHERED)}. Nobody on the team has confirmed these yet. In the working version a place reaches residents only once someone has confirmed it; this mockup shows them all on the resident page so the look can be judged. Walking times are worked out from the address, and are close, not exact.")
        state = (f'<div class="state"><span><b>{len(mine)}</b> under {title}</span><span><span class="chip draft">{len(mine)} to confirm</span></span>'
                 '<span class="grow"></span><a href="../live/neighborhood.html">As residents see it</a></div>')
        listing_ = grid(["Shown", "Place", "On foot", "The line residents read", "", ""], trs)
        eg = {"small": on_foot(mine[0]), "name": mine[0]["name"], "line": mine[0]["line"]}
    else:
        title = "Where to eat"
        listed = GUIDE[:14]
        trs = "".join(
            f'<tr><td>{sw(p["walk"] <= 20)}</td><td class="t"><b>{esc(p["name"])}</b><small>{esc(", ".join(p["cuisines"][:2]))} &middot; {esc(p["neighborhood"])}</small></td>'
            f'<td class="n">{p["walk"]} min</td><td class="w">{esc(one_line(p["description"]))}</td><td><a class="lnk" href="#">Edit the line</a></td></tr>'
            for p in listed)
        help_ = info("The tables come from the Black Book, so nobody types a restaurant twice. This screen only chooses which ones residents see, and the one line they read. The desk's private notes and contacts never leave the Black Book. A place that closes steps back by itself when the Black Book marks it closed. Walking times are worked out from the address, and are close, not exact.")
        state = (f'<div class="state"><span><b>{len(GUIDE)}</b> places in the Black Book</span><span><span class="chip live">{len(NEAR)} shown to residents</span></span>'
                 f'<span><span class="chip plain">{len(GUIDE) - len(NEAR)} kept for the desk</span></span><span class="grow"></span><a href="../live/neighborhood.html">As residents see it</a></div>')
        listing_ = (grid(["Shown", "Place", "On foot", "The line residents read", ""], trs)
                    + f'<div class="hint">The nearest {len(listed)} of {len(GUIDE)}. <a href="#">Show them all</a></div>')
        eg = {"small": on_foot(NEAR[0]), "name": NEAR[0]["name"], "line": one_line(NEAR[0]["description"])}
    what = "".join(f'<option{" selected" if k == kind else ""}>{one}</option>' for k, t, one in KINDS) + "<option>Something else</option>"
    body = f"""
<div class="h"><h1>The neighborhood</h1>{help_}<span class="grow"></span>{serv_seg("Neighborhood")}</div>
{tabs}
{state}
{listing_}
<div class="two">
  <div class="card"><h2>Add a place {info("Coffee, a park, a market, a gym, a dry cleaner. It appears on the resident page under its own heading. A restaurant is added in the Black Book instead, and arrives here by itself.")}</h2><div class="f">
    <div class="c6"><label class="lab">Name</label><input class="in" autocapitalize="words"></div>
    <div class="c6"><label class="lab">What it is</label><select class="in">{what}</select></div>
    <div class="c6"><label class="lab">Address {info("The walking time works itself out from this.")}</label><input class="in" autocapitalize="words"></div>
    <div class="c6"><label class="lab">Website</label><input class="in" type="url" inputmode="url" autocapitalize="none"></div>
    <div class="c12"><label class="lab">One line, as you would say it to a resident</label><textarea class="in short" autocapitalize="sentences"></textarea></div>
    <div class="c12"><button class="b pri">Add it</button></div>
  </div></div>
  <div class="card"><h2>As residents see it</h2><div class="pv"><div><small>{esc(eg["small"])}</small><b>{esc(eg["name"])}</b>
    <em style="text-transform:none;letter-spacing:0;font-size:12.5px;font-weight:400;line-height:1.5">{esc(eg["line"])}</em></div></div></div>
</div>
"""
    return shell("The neighborhood", "Services", crumb("Services", "Neighborhood", title), body)


def pages():
    kept = [("Hosting at 181 Fremont", "/hosting", "Built in code", True), ("Lights, Camera, Gala: the guide", "/gala", "Built in code", True),
            ("Friendsgiving", "/friendsgiving", "Built in code", False), ("Fleet Week", "/fleetweek", "Built in code", False),
            ("The neighborhood", "/neighborhood", "Kept under Services", True)]
    trs = "".join(f'<tr><td class="t"><b>{t}</b><small>181residents.com{a}</small></td><td>{k}</td><td>{sw(on)}</td>'
                  f'<td><a class="lnk" href="#">Copy the link</a></td></tr>' for t, a, k, on in kept)
    body = f"""
<div class="h"><h1>Pages</h1>{info("Standalone pages for the occasions bigger than one event: a festival week, a holiday guide. Residents reach a page by its link, from an event, or from the home screen. Whether a page is on the air is decided here, with one switch.")}<span class="grow"></span><a class="b pri" href="#">New page</a></div>
{sub("Developer", "pages.html")}
{grid(["Page", "How it is kept", "On the air", ""], trs)}
"""
    return shell("Pages", "Developer", crumb("Developer", "Pages"), body)


def assets():
    seen, kits = set(), []
    for e in AHEAD:
        if e["title"] not in seen:
            seen.add(e["title"])
            kits.append(e)
    trs = "".join(
        f'<tr><td class="t"><a href="edit_{file(e)}">{esc(e["title"])}</a><small>{e["key"].split("_", 1)[1]}</small></td>'
        f'<td><span class="chip {"live" if e["hero"] else "draft"}">{"In the kit" if e["hero"] else "Missing"}</span></td>'
        f'<td><a href="../sheets/event.html">Made by itself</a></td><td><a href="#">Open in Canva</a></td></tr>' for e in kits)
    body = f"""
<div class="h"><h1>Assets</h1>{info("One kit per event. The uploaded file is the final version, here for anyone on the team to download; the Canva link beside it opens the living design. Every file in a kit carries the same name, so it stays identifiable wherever it ends up.")}<span class="grow"></span><a class="b" href="events-past.html">The archive</a></div>
{sub("Developer", "assets.html")}
{grid(["Kit", "The picture for the page", "The printed sheet", "The design"], trs)}
"""
    return shell("Assets", "Developer", crumb("Developer", "Assets"), body)


def settings():
    docs = [("Creating and archiving events", "The full loop: draft, kit, publish, archive.", "#"), ("Posting a notice", "Planned or urgent, updates, and All clear.", "#"),
            ("Requests and the directory", "Approving a room, and keeping a certificate current.", "#"), ("Happy Hour", "Logging a night at the bar, and the export.", "#"),
            ("Private events and guest lists", "Registration pages for invited guests.", "#"), ("Screens and print", "The lobby frames, and the printed sheet.", "#")]
    apps = [("Apple", 21), ("Google", 9), ("Outlook", 4), ("A browser", 2)]
    bars = "".join(f'<div class="hb"><span>{a}</span><i style="width:{n / apps[0][1] * 100:.0f}%"></i><span>{n}</span></div>' for a, n in apps)
    tags = lambda items: '<div class="tags">' + "".join(f'<span class="chip plain">{esc(x.replace(" | ", ", "))}</span>' for x in items) + "</div>"
    add = lambda what: f'<div class="rowline"><input class="in" style="width:240px" placeholder="{what}" autocapitalize="words"><a class="b sm" href="#">Add</a></div>'
    body = f"""
<div class="h"><h1>Settings</h1></div>
{sub("Settings", "settings.html")}
<div class="two" style="margin-top:0">
  <div class="stack"><div class="card"><h2>Instructions</h2>{log(docs)}</div>
    <div class="card"><h2>Locations <span>Offered by the event form</span></h2>{tags(PLACES)}{add("A new location")}</div>
    <div class="card"><h2>Hosts <span>Who an event can be hosted by</span></h2>{tags(HOSTS)}{add("A new host")}</div></div>
  <div class="stack"><div class="card"><h2>Signing in {info("All three steps are our own: no outside company, no tracking. Each can be switched off here, and the code always stays as the way in.")}</h2><div class="opts">
      <div class="opt">{sw()}<span class="name">The card signs a phone in</span></div><div class="opt">{sw()}<span class="name">A phone may remember its resident</span></div>
      <div class="opt">{sw()}<span class="name">A sign-in renews itself while they keep visiting</span></div></div></div>
    <div class="charts one"><div class="card"><h2>Calendar subscriptions {info("Each time a calendar app comes back for the feed it is counted here by the kind of app. A count that falls away means calendars have stopped checking in.")}</h2><p>Calendars that checked in over the last fourteen days. Sample numbers.</p>{bars}</div></div>
    <div class="card"><h2>The paper trail</h2>{log([("Staff", "Who can sign in, and as what", "staff.html"), ("Change log", "Every change to the roster, newest first", "#")])}</div></div>
</div>
"""
    return shell("Settings", "Settings", crumb("Settings"), body)


# ---- happy hour
BAR = json.load(io.open(os.path.join(HERE, "bar_practice.json"), encoding="utf-8"))
SECTION = {"cocktails": "Club cocktails", "seasonal": "Seasonal", "beer": "Beer and cider", "wine": "Wine",
           "request": "On request", "none": "No alcohol"}
FULL = ["cocktails", "seasonal", "beer", "wine", "request", "none"]
HH_TABS = [("bar.html", "Bar"), ("bar-night.html", "The night"), ("bar-patterns.html", "Patterns"),
           ("bar-export.html", "Export"), ("bar-drinks.html", "Drinks")]
# the night on screen: the next happy hour on the real calendar, filled with one practice night
NEXT_HH = next((e for e in AHEAD if e["category"] == "Happy Hour"), AHEAD[0])
TONIGHT = sorted(max(BAR["nights"].items(), key=lambda kv: (datetime.date.fromisoformat(kv[0]).weekday() == NEXT_HH["d"].weekday(), kv[0]))[1],
                 key=lambda v: v["at"])
for k, v in enumerate(TONIGHT):
    v["name"] = PEOPLE[k % len(PEOPLE)][0]


def clock(at):
    h = int(at[:2])
    return f'{h % 12 or 12}:{at[3:5]} {"AM" if h < 12 else "PM"}'


def kind_of(iso):
    return "Wine &amp; Beer" if datetime.date.fromisoformat(iso).weekday() == 1 else "Full Bar"


def hh_page(here, body):
    tabs = "".join(f'<a href="{f}"{" class=\"on\"" if f == here else ""}>{t}</a>' for f, t in HH_TABS)
    help_ = info("Tap who, then tap the drink; the time is kept for you. Everything is saved as you tap. The night closes itself "
                 "at midnight, and a past night can still be corrected under The night. Names stay on this screen: the patterns "
                 "and the export only ever count drinks and people. The front desk does not see this page.")
    return shell("Happy Hour", "Operations", crumb("Operations", "Happy Hour") + '<span class="chip live">Saved as you go</span>',
                 f'<div class="h"><h1>Happy Hour</h1>{help_}</div><div class="tabs loose">{tabs}</div>{body}')


def hh_bar():
    full = NEXT_HH["d"].weekday() != 1
    order = FULL if full else ["wine", "beer", "none", "cocktails", "seasonal", "request"]
    poured = sum(len(v["orders"]) for v in TONIGHT)
    sel = max(TONIGHT[-4:], key=lambda v: len(v["orders"]))      # someone near the top of the list, as at a real bar
    people = "".join(
        f'<a href="#"{" class=\"on\"" if v is sel else ""}><span><b>{v["name"]}</b><small>{clock(v["at"])} &middot; '
        f'{esc(v["orders"][-1]["name"]) if v["orders"] else "nothing yet"}</small></span><span class="n">{len(v["orders"])}</span></a>'
        for v in TONIGHT[::-1])
    had = "".join(f'<span>{esc(o["name"])} <small>{clock(o["at"])} &#10005;</small></span>' for o in sel["orders"])
    menu = ""
    for s in order:
        l = [d for d in BAR["drinks"] if d["on"] and d["section"] == s]
        tiles = "".join(f'<a href="#">{esc(d["name"])}{"" if d["base"] == d["name"] or s == "none" else "<small>" + esc(d["base"]) + "</small>"}</a>' for d in l)
        if s == "request":
            tiles += '<a href="#">Something else<small>Type it in</small></a>'
        menu += f'<div class="sec">{SECTION[s]}</div><div class="dr">{tiles}</div>'
    return hh_page("bar.html", f"""
<div class="hh">
  <div><a class="b pri big" href="#">Someone arrived</a>
    <div class="hhn"><b>{long(NEXT_HH["d"])}</b>{len(TONIGHT)} people, {poured} drinks. The night closes itself at midnight.</div>
    <div class="ppl">{people}</div></div>
  <div><div class="card"><div class="sel"><div><h2>{sel["name"]}</h2><label>Arrived <input class="in" type="time" value="{sel["at"]}"></label></div>
      <div class="acts"><a class="b pri" href="#">Same again</a><a class="b" href="#">Add their guest</a><a class="b quiet" href="#">Remove</a></div></div>
    <div class="had">{had}</div></div>
    {menu}</div>
</div>
""")


def hh_night():
    wide = max(4, *(len(v["orders"]) for v in TONIGHT))
    body_rows = [[v["name"], clock(v["at"])] + [esc(v["orders"][k]["name"]) if k < len(v["orders"]) else "" for k in range(wide)] for v in TONIGHT]
    kind = "Full Bar" if NEXT_HH["d"].weekday() != 1 else "Wine &amp; Beer"
    return hh_page("bar-night.html", f"""
<div class="toolsrow"><label class="fld">Night <select class="in"><option>Tonight, {long(NEXT_HH["d"])}, {kind}</option></select></label>
  <label class="fld">Another date <input class="in" type="date"></label>
  <a class="b" href="bar.html">Add or correct</a><a class="b" href="#">Copy the table</a></div>
{table(["Name", "Arrived"] + [f"Drink {k + 1}" for k in range(wide)], body_rows)}
""")


def hh_patterns():
    nights = sorted(BAR["nights"])
    V = [(n, v["at"]) for n in nights for v in BAR["nights"][n]]
    O = [(n, o) for n in nights for v in BAR["nights"][n] for o in v["orders"]]
    menu = [d for d in BAR["drinks"] if d["on"]]
    count = {d["name"]: 0 for d in menu}
    types = {}
    for n, o in O:
        count[o["name"]] = count.get(o["name"], 0) + 1
        types[o["base"]] = types.get(o["base"], 0) + 1
    rank = sorted(count.items(), key=lambda kv: -kv[1])
    types = sorted(types.items(), key=lambda kv: -kv[1])
    most = rank[0][1]
    pct = lambda a, b: round(100 * a / b) if b else 0
    slow = [d["name"] for d in menu if d["section"] not in ("request", "none") and count[d["name"]] <= 2]
    led = [r[0] for r in rank if r[1]][:3]
    say = [f'{led[0]} is ordered most, followed by {" and ".join(led[1:])}. By type, {types[0][0].lower()} leads at {pct(types[0][1], len(O))}% of all drinks.']
    early = set(nights[:len(nights) // 2])
    a, b = [o for n, o in O if n in early], [o for n, o in O if n not in early]
    ca, cb = {}, {}
    for o in a:
        ca[o["base"]] = ca.get(o["base"], 0) + 1
    for o in b:
        cb[o["base"]] = cb.get(o["base"], 0) + 1
    m = max(((k, pct(ca.get(k, 0), len(a)), pct(cb.get(k, 0), len(b))) for k, _ in types), key=lambda x: abs(x[2] - x[1]))
    if m[1] != m[2]:
        say.append(f"The biggest change is {m[0].lower()}, from {m[1]}% of drinks in the earlier nights to {m[2]}% in the later ones.")
    if slow:
        say.append(f'Barely moving, two orders or fewer: {", ".join(slow)}.')
    mins = lambda at: int(at[:2]) * 60 + int(at[3:5])
    slot = lambda at: max(0, min(7, (mins(at) - 1050) // 15))
    slots = [1050 + k * 15 for k in range(8)]
    came, poured = [0] * 8, [0] * 8
    for n, at in V:
        came[slot(at)] += 1
    for n, o in O:
        poured[slot(o["at"])] += 1
    avg = lambda x: round(x / len(nights) * 10) / 10
    tick = lambda mm: f"{mm // 60 - 12}:{mm % 60:02d}"
    say.append(f"An average night brings {avg(len(V))} people and {avg(len(O))} drinks. The busiest quarter hour at the bar starts at {tick(slots[poured.index(max(poured))])} PM.")

    def cols(v):
        return ('<div class="vb">' + "".join(f'<div>{avg(x)}<i style="height:{x / max(1, *v) * 118:.0f}px"></i></div>' for x in v) + "</div>"
                + '<div class="vl">' + "".join(f"<span>{tick(s)}</span>" for s in slots) + "</div>")
    week_of = lambda n: (datetime.date.fromisoformat(n) - day * datetime.date.fromisoformat(n).weekday()).isoformat()
    spans = sorted({week_of(n) for n in nights})
    cell = {}
    for n, o in O:
        cell[(o["base"], week_of(n))] = cell.get((o["base"], week_of(n)), 0) + 1
    hot = max(cell.values())

    def shade(x):
        t = x / hot
        rgb = [round(p + (q - p) * t) for p, q in zip((238, 243, 249), (44, 92, 143))]
        return f'background:rgb({rgb[0]},{rgb[1]},{rgb[2]});color:{"#fff" if t > .5 else "#1b2330"}'
    span_name = lambda s: f'{datetime.date.fromisoformat(s).strftime("%b")} {datetime.date.fromisoformat(s).day}'
    heat = ('<table class="heat"><thead><tr><th>Week of</th>' + "".join(f"<th>{span_name(s)}</th>" for s in spans) + "</tr></thead><tbody>"
            + "".join(f"<tr><th>{esc(k)}</th>" + "".join(f'<td style="{shade(cell.get((k, s), 0))}">{cell.get((k, s), 0)}</td>' for s in spans) + "</tr>" for k, _ in types)
            + "</tbody></table>")
    bars = "".join(f'<div class="hb"><span>{esc(n)}</span><i style="width:{x / most * 100:.0f}%"></i><span>{x}</span></div>' for n, x in rank)
    return hh_page("bar-patterns.html", f"""
<div class="toolsrow"><label class="fld">Nights <select class="in"><option>Every night</option><option>Wine &amp; Beer</option><option>Full Bar</option></select></label>
  <label class="fld">Dates <select class="in"><option>All dates</option></select></label></div>
<div class="read">{"".join(f"<p>{esc(s)}</p>" for s in say)}</div>
<div class="charts">
  <div class="card"><h2>Every drink, most ordered first</h2><p>Orders across {len(nights)} nights.</p>{bars}</div>
  <div><div class="card"><h2>What kind, week by week</h2><p>Orders by main spirit, wine or beer. Darker means more.</p><div style="overflow-x:auto">{heat}</div></div>
    <div class="card"><h2>When people arrive</h2><p>Average night, by quarter hour.</p>{cols(came)}
      <h3>When drinks are ordered</h3><p>Average night, by quarter hour.</p>{cols(poured)}</div></div>
</div>
""")


def hh_export():
    lines = "".join(f'<div class="line"><b>{t}</b><code>=IMPORTDATA("https://181residents.com/bar/your-private-address/{t.lower()}")</code>'
                    f'<a class="b sm" href="#">Copy</a></div>' for t in ("Log", "Nights", "Drinks"))
    wide = max(4, *(len(v["orders"]) for n in BAR["nights"].values() for v in n))
    rows_ = []
    for n in sorted(BAR["nights"], reverse=True)[:2]:
        r = g = 0
        for v in sorted(BAR["nights"][n], key=lambda v: v["at"]):
            if v["guest"]:
                g += 1
            else:
                r += 1
            rows_.append([f"{n[5:7]}-{n[8:]}-{n[:4]}", kind_of(n), f"Guest {g}" if v["guest"] else f"Resident {r}", clock(v["at"])]
                         + [esc(v["orders"][k]["name"]) if k < len(v["orders"]) else "" for k in range(wide)])
    seg = '<div class="seg"><a class="on" href="#">Log</a><a href="#">Nights</a><a href="#">Drinks</a></div>'
    return hh_page("bar-export.html", f"""
<div class="card"><h2>Connected by a private address</h2>
  <p class="txt">In a Google Sheet, name three tabs Log, Nights and Drinks, and paste each line into cell A1 of its tab. Google checks for new nights about once an hour.</p>
  {lines}
  <div class="rowline"><a class="b sm" href="#">Make a new address</a><a class="b sm quiet" href="#">Switch it off</a>
    {info("Anyone holding these lines can read the sheet, though never a name. If they travel too far, make a new address and paste the new lines.")}</div></div>
<div class="toolsrow">{seg}<span style="color:var(--mute);font-size:13px">What the export holds. People are numbered fresh each night.</span></div>
{table(["Date", "Night", "Who", "Arrived"] + [f"Drink {k + 1}" for k in range(wide)], rows_)}
""")


def hh_drinks():
    secs = ""
    for s in FULL:
        l = [d for d in BAR["drinks"] if d["section"] == s]
        secs += (f'<div class="sec">{SECTION[s]}</div><div class="tablewrap plain"><table><tbody>'
                 + "".join(f'<tr><td class="t"><b>{esc(d["name"])}</b></td><td>{esc(d["base"])}</td><td style="width:1%">{sw(d["on"])}</td></tr>' for d in l)
                 + "</tbody></table></div>")
    opts = "".join(f"<option>{SECTION[s]}</option>" for s in FULL)
    return hh_page("bar-drinks.html", f"""
<div class="toolsrow"><input class="in" style="width:220px" placeholder="New drink" autocapitalize="words">
  <input class="in" style="width:180px" placeholder="Main spirit" autocapitalize="words">
  <select class="in" style="width:auto">{opts}</select><a class="b pri" href="#">Add to the menu</a>
  {info("Switch a drink off when it leaves the menu. Past orders keep the name they were poured under.")}</div>
{secs}
""")


# ------------------------------------------------------------------ write it all
def write(folder, name, text):
    with open(os.path.join(folder, name), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


if __name__ == "__main__":
    for folder in (OUT, OUT_ADMIN):
        os.makedirs(folder, exist_ok=True)
        for old in os.listdir(folder):                       # an event that left the calendar leaves here too
            os.remove(os.path.join(folder, old))

    # the resident side
    write(OUT, "live.css", STRIP_CSS + BLEND_CSS + MORE_CSS + LIVE_CSS)
    write(OUT, "index.html", home())
    for ym in MONTHS:
        write(OUT, cal_file(ym), cal(ym))
    for e in EVENTS:
        write(OUT, file(e), event(e))
        if not e["past"]:
            write(OUT, "save_" + file(e), save(e))
            if e["rsvp"]:
                write(OUT, "rsvp_" + file(e), rsvp(e))
    write(OUT, "my.html", my())
    write(OUT, "neighborhood.html", neighborhood())
    write(OUT, "next.html", event(NEXT))                     # for the cover
    write(OUT, "event.html", event(NEXT))                    # the sample screens point at "the event": the next real one
    write(OUT, "rsvp.html", rsvp(NEXT) if NEXT["rsvp"] else event(NEXT))
    write(OUT, "connect.html", save(NEXT))
    bb.head = head                                           # the sample screens, under this menu
    titles = {s[0]: s[1] for s in bb.SCREENS}
    for name in SAMPLES:
        fn, cls = bb.BUILD[name]
        write(OUT, name, page(titles[name], fn(), cls))

    # the staff side
    write(OUT_ADMIN, "admin.css", ADMIN_CSS + STAFF_CSS)
    for name, fn in (("index.html", dashboard), ("events.html", lambda: events_list(False)), ("events-past.html", lambda: events_list(True)),
                     ("residents.html", residents), ("resident.html", resident_one), ("messages.html", messages),
                     ("board.html", board), ("blackbook.html", blackbook), ("neighborhood.html", neighborhood_staff),
                     ("pages.html", pages), ("assets.html", assets), ("settings.html", settings),
                     ("bar.html", hh_bar), ("bar-night.html", hh_night), ("bar-patterns.html", hh_patterns),
                     ("bar-export.html", hh_export), ("bar-drinks.html", hh_drinks)):
        write(OUT_ADMIN, name, fn())
    for ym in MONTHS:
        write(OUT_ADMIN, cal_file(ym), staff_cal(ym))
    for e in EVENTS:
        write(OUT_ADMIN, "edit_" + file(e), editor(e))
    write(OUT_ADMIN, "edit-next.html", editor(NEXT))         # for the cover
    for k, title, one in KINDS:
        write(OUT_ADMIN, hood_file(k), neighborhood_staff(k))
    bm.shell, bm.serv_seg = shell, serv_seg                  # the sample staff screens, under this menu
    for name, fn in (("event.html", bm.event), ("notices.html", bm.notices), ("notice.html", bm.notice), ("notice-up.html", bm.notice_up),
                     ("staff.html", bm.staff), ("requests.html", bm.requests), ("request.html", bm.request_one), ("directory.html", bm.directory)):
        text = fn().replace("../blend/busy.html", "../live/index.html").replace("../blend/", "../live/")
        if name == "staff.html":
            text = text.replace('<div class="body">', '<div class="body">' + sub("Settings", "staff.html"), 1)
        write(OUT_ADMIN, name, text)
    print(f"built {len(os.listdir(OUT))} resident files and {len(os.listdir(OUT_ADMIN))} staff files: {len(EVENTS)} real events read {DATA['read']}, "
          f"{len(GUIDE)} Black Book places, the screens standing on {NOW.isoformat()}")
