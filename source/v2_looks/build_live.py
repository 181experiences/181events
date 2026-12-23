#!/usr/bin/env python3
"""181residents.com 2.0, with the real calendar in it. MOCKUPS.

Leo, Dec 23: "a live mock version of all the current events, plus the happy
hour tracker", both sides, built from what is already here. And: 2.0 does NOT
roll out over 181residents.com until it has been announced by email. So this
stays a mockup like the rest of v2_looks; nothing here is published.

What is real and what is not:
  The events are real. pull_live.py reads them off the live site's own home
  page (the practice copy the local server keeps is NOT the live calendar)
  and saves live_events.json. Every word of an event here is the live site's
  word: the title, the day, the hours, the place, the paragraphs. Only the
  shape is new. The photographs are the live site's own, shown from there.
  The resident is a sample (Unit 61B), and so is what they are going to.
  The happy hour screens use the practice numbers from the local server
  (bar_practice.json, which never held a name) and invented people. The
  drinks menu is the one the tracker was set up with.

Resident side, into live/: the home screen, one calendar page for each month
the live site shows, a page for every event, the RSVP step and the
save-to-calendar step for each one still ahead, and My calendar. A day in the
month opens when it is tapped, with no script: each day is a block the
address points at.

Staff side, into live-admin/: the events list (upcoming and past) and the
happy hour tracker's five tabs, in the software look of build_admin_mock.py.
Drafts and archived events are not on the public page, so they are not here.

Run: python pull_live.py   (to read the calendar again)
     python build_live.py
"""
import calendar, datetime, html, io, json, os

from build_looks import BLEND_CSS, BLEND_POS, DOORS
from build_blend import STRIP_CSS, MORE_CSS, foot, row
from build_admin_mock import CSS as ADMIN_CSS, i as info

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "live")
OUT_ADMIN = os.path.join(HERE, "live-admin")

DATA = json.load(io.open(os.path.join(HERE, "live_events.json"), encoding="utf-8"))
SITE = DATA["site"]
READ = datetime.date.fromisoformat(DATA["read"])          # the day the calendar was read: "today" on every screen
EVENTS = DATA["events"]
for e in EVENTS:
    e["d"] = datetime.date.fromisoformat(e["date"])
    e["t"] = datetime.datetime.strptime(e["start"], "%I:%M %p").time()
AHEAD = [e for e in EVENTS if not e["past"]]
MONTHS = sorted({(e["d"].year, e["d"].month) for e in EVENTS})
HOME_MONTH = (AHEAD[0]["d"].year, AHEAD[0]["d"].month) if AHEAD else MONTHS[-1]

esc = html.escape


def long(d):
    return f'{d.strftime("%A")}, {d.strftime("%B")} {d.day}'


def said(d):
    return f'{d.strftime("%B")} {d.day}'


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


# ------------------------------------------------------------------ the resident side
MENU = [("index.html", "Home"), ("calendar.html", "Calendar"), ("my.html", "My calendar"),
        ("../blend/notes.html", "Neighbor Notes"), ("../blend/notices.html", "From the building"),
        ("../blend/spaces.html", "Spaces"), ("../blend/directory.html", "The directory"),
        ("../blend/signin.html", "Sign in")]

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
<div class="mock"><span>Mockup &middot; the real calendar, read {said(READ)}</span><a href="../live-admin/events.html">Staff side</a><a href="../index.html">All screens</a></div>
{body}
</body>
</html>
"""


def week_rows(events):
    """One .week block per month, each under its month."""
    out, by = "", {}
    for e in events:
        by.setdefault((e["d"].year, e["d"].month), []).append(e)
    for ym, evs in by.items():
        out += (f'<div class="wk">{evs[0]["d"].strftime("%B")}</div><div class="week">'
                + "".join(row(e["d"].strftime("%a"), e["d"].day, esc(e["title"]), e["start"], room(e), href=file(e)) for e in evs)
                + "</div>")
    return out


def doors_html():
    link = {"club": "calendar.html", "hosting": "../blend/spaces.html", "notes": "../blend/notes.html", "building": "../blend/notices.html"}
    out = ""
    for n, (k, t, s, img, op) in enumerate(DOORS):
        if k == "hosting":
            t, s = "Spaces and the directory", "Reserve a room, or find a chef or a trainer already at home here."
        href = link.get(k, "#")
        if n < 2:
            out += (f'<a class="door pic" href="{href}"><img src="../img/{img}.jpg" alt="" style="object-position:{op}">'
                    f'<div class="t"><h3>{t}</h3><p>{s}</p></div></a>')
        else:
            out += f'<a class="door slab" href="{href}" style="--p:{BLEND_POS[n]}"><div class="t"><h3 class="cut">{t}</h3><p>{s}</p></div></a>'
    return out


def home():
    nxt = AHEAD[:6]
    return page("Home", f"""
{head("index.html", True)}
<div class="hero"><img src="../img/lounge.jpg" alt="" style="object-position:62% 50%">
  <div class="say"><div class="orn"><i></i></div><h1>Welcome home</h1><p>The Club, the building and the neighborhood, in one place.</p></div></div>
<div class="wrap">
<section>
  <div class="lead"><div class="orn"><i></i></div><span class="caps">Coming up</span><h2 class="cut">At 181 Fremont</h2></div>
  {week_rows(nxt)}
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
    evs = [e for e in EVENTS if (e["d"].year, e["d"].month) == ym]
    by = {}
    for e in evs:
        by.setdefault(e["d"].day, []).append(e)
    first = datetime.date(year, month, 1)
    ahead = [d for d in sorted(by) if datetime.date(year, month, d) >= READ]
    pick = ahead[0] if ahead else sorted(by)[0]
    cells = "".join(f'<span class="dw">{d}</span>' for d in ("Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"))
    cells += "<span></span>" * ((first.weekday() + 1) % 7)                  # the week starts on Sunday
    for day in range(1, calendar.monthrange(year, month)[1] + 1):
        cls = "c" + (" today" if datetime.date(year, month, day) == READ else "") + (" sel" if day == pick else "")
        if day in by:
            cells += f'<a class="{cls}" href="#d{day}">{day}<span class="ms"><i></i></span></a>'
        else:
            cells += f'<span class="{cls}">{day}</span>'
    days = ""
    for day in [d for d in sorted(by) if d != pick] + [pick]:               # the one shown at first comes last
        dt = datetime.date(year, month, day)
        days += (f'<div class="day{" first" if day == pick else ""}" id="d{day}"><div class="orn"><i></i></div><h2 class="cut">{long(dt)}</h2>'
                 + "".join(f'<a href="{file(e)}"><span class="when">{hours(e)}</span><h3 class="cut">{esc(e["title"])}</h3><p>{place(e)}</p></a>'
                           for e in by[day]) + "</div>")
    lst, last_week = "", None
    for e in evs:
        wk = e["d"] - datetime.timedelta(days=(e["d"].weekday() + 1) % 7)
        if wk != last_week:
            now = wk <= READ < wk + datetime.timedelta(days=7)
            lst += ("</div>" if last_week else "") + f'<div class="wk">{"This week" if now else "Week of " + said(max(wk, first))}</div><div class="week">'
            last_week = wk
        lst += row(e["d"].strftime("%a"), e["d"].day, esc(e["title"]), e["start"], room(e), href=file(e))
    lst += "</div>"
    k = MONTHS.index(ym)
    nav = ""
    if k > 0:
        nav += f'<a href="{cal_file(MONTHS[k - 1])}">&larr; {datetime.date(*MONTHS[k - 1], 1).strftime("%B")}</a>'
    if k < len(MONTHS) - 1:
        nav += f'<a href="{cal_file(MONTHS[k + 1])}">{datetime.date(*MONTHS[k + 1], 1).strftime("%B")} &rarr;</a>'
    on = ",".join(f'.cal:has(#d{d}:target) .c[href="#d{d}"]' for d in by)
    style = (f'{on}{{background:#17130f;color:var(--cream)}}'
             + ",".join(f'.cal:has(#d{d}:target) .c[href="#d{d}"] .ms i' for d in by) + "{background:var(--brass)}")
    return page(first.strftime("%B") + " calendar", f"""
{head("calendar.html", False)}
<div class="pagehead"><div class="orn"><i></i></div><span class="caps">The calendar</span>
  <h1 class="cut">{first.strftime("%B")}</h1>
  <div class="monthnav">{nav}</div></div>
<div class="cal">
  <input class="v" type="radio" name="v" id="v-month" checked><input class="v" type="radio" name="v" id="v-list">
  <div class="views"><label for="v-month">Month</label><label for="v-list">List</label></div>
  <div class="monthview">
    <div class="grid slab">{cells}</div>
    <div class="days">{days}</div>
  </div>
  <div class="listview">{lst}</div>
</div>
<div class="pocket"><div class="orn"><i></i></div><h2 class="cut">Keep the calendar in your pocket</h2>
  <p>Subscribe once, and every event lives in your own calendar and keeps itself current.</p>
  <a class="btn q" href="../blend/connect.html">Subscribe</a></div>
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
        save = f'<a class="btn q" href="save_{file(e)}">Save to my calendar</a>'
        btns = (f'<a class="btn" href="rsvp_{file(e)}">{esc(e["rsvp"])}</a>' if e["rsvp"] else "") + save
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
  <a class="more" href="{cal_file(HOME_MONTH)}">The full calendar</a>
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
    out, by = "", {}
    for k, e in enumerate(mine[:5]):
        by.setdefault((e["d"].year, e["d"].month), []).append((e, states[k]))
    for ym, evs in by.items():
        out += (f'<div class="wk">{evs[0][0]["d"].strftime("%B")}</div><div class="week">'
                + "".join(row(e["d"].strftime("%a"), e["d"].day, esc(e["title"]), e["start"], room(e), state=s, href=file(e)) for e, s in evs)
                + "</div>")
    return page("My calendar", f"""
{head("my.html", False)}
<div class="pagehead"><div class="orn"><i></i></div><span class="caps">Unit 61B</span>
  <h1 class="cut">My calendar</h1></div>
<div class="wrap">{out}</div>
<p class="fine">Tap any entry to change your party, cancel, or take it off your calendar.</p>
<div class="pocket"><div class="orn"><i></i></div><h2 class="cut">Your phone follows this page</h2>
  <p>Connected to Apple Calendar. Whatever is listed here is in your calendar, and stays current on its own.</p>
  <a class="btn q" href="../blend/connect.html">Connect another calendar</a></div>
{foot()}
""")


# ------------------------------------------------------------------ the staff side
NAV = [("Dashboard", "#"), ("Events", "events.html"), ("Calendar", "#"), ("Notices", "../admin/notices.html"),
       ("Residents", "#"), ("Services", "../admin/requests.html"), ("Operations", "bar.html"), ("Developer", "#"),
       ("Settings", "../admin/staff.html")]

BAR_CSS = r"""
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
.plain td.off{color:var(--mute)}
.read{max-width:74ch;margin:0 0 18px;font-size:15px}
.read p{margin:0 0 6px}
.charts{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:16px;align-items:start}
.charts .card{margin:0;padding:0 18px 18px}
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
<div class="mock"><span>Mockup &middot; staff side</span><a href="events.html">Events</a><a href="bar.html">Happy Hour</a><a href="../live/index.html">Resident side</a><a href="../index.html">All screens</a></div>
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


def events_list(past):
    evs = [e for e in EVENTS if e["past"] == past]
    if past:
        evs = evs[::-1]                                   # the latest first
    trs = ""
    for e in evs:
        sub = " &middot; ".join(x for x in (esc(e["repeats"]), "Hosted by " + esc(e["host"]) if e["host"] != "Resident Experiences" else "") if x)
        kind = {"Register Guests": "Guest count", "RSVP": "Seats"}.get(e["rsvp"], "")
        if kind and e["capacity"]:
            kind += ", " + esc(e["capacity"])
        trs += (f'<tr><td class="n">{e["d"].strftime("%a, %b")} {e["d"].day}</td><td class="n">{e["start"]}</td>'
                f'<td class="t"><a href="../live/{file(e)}">{esc(e["title"])}</a>{"<small>" + sub + "</small>" if sub else ""}</td>'
                f'<td>{esc(e["category"])}</td><td>{room(e)}</td>'
                f'<td>{kind or "<span style=\"color:var(--mute)\">" + ("" if past else "No RSVP") + "</span>"}</td>'
                f'<td><span class="chip {"plain" if past else "live"}">{"Past" if past else "Live"}</span></td></tr>')
    n_up, n_past = len(AHEAD), len(EVENTS) - len(AHEAD)
    bar = ('<span class="crumb"><b>Events</b></span><span class="grow"></span>'
           '<a class="b quiet" href="../live/calendar.html">View the calendar</a>')
    body = f"""
<div class="h"><h1>Events</h1>{info(f"The real calendar, read from the live site on {said(READ)}. Drafts and archived events are not on the public page, so they are not in this list.")}<span class="grow"></span>
  <input class="search" type="search" placeholder="Find an event" inputmode="search">
  <a class="b pri" href="../admin/event.html">New event</a></div>
<div class="tabs"><a{"" if past else ' class="on"'} href="events.html">Upcoming <span>{n_up}</span></a><a{' class="on"' if past else ""} href="events-past.html">Past <span>{n_past}</span></a></div>
<div class="tablewrap"><table>
<thead><tr><th>Date</th><th>Time</th><th>Event</th><th>Category</th><th>Where</th><th>RSVP</th><th>Status</th></tr></thead>
<tbody>{trs}</tbody></table></div>
"""
    return shell("Events", "Events", bar, body)


# ---- happy hour
BAR = json.load(io.open(os.path.join(HERE, "bar_practice.json"), encoding="utf-8"))
SECTION = {"cocktails": "Club cocktails", "seasonal": "Seasonal", "beer": "Beer and cider", "wine": "Wine",
           "request": "On request", "none": "No alcohol"}
FULL = ["cocktails", "seasonal", "beer", "wine", "request", "none"]
# invented people; nobody here is a resident
PEOPLE = [("Ines Calloway", "61B"), ("Theo Marchetti", "58A"), ("Odette Varga", "66C"), ("Rowan Pell", "57D"),
          ("Nadia Okafor", "63A"), ("Julian Hart", "69B"), ("Mirela Stone", "55C"), ("Desmond Lowe", "60A"),
          ("Priscilla Tan", "64D"), ("Hollis Avery", "67A"), ("Camille Roux", "56B")]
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
    bar = '<span class="crumb">Operations &nbsp;/&nbsp; <b>Happy Hour</b></span><span class="grow"></span><span class="chip live">Saved as you go</span>'
    return shell("Happy Hour", "Operations", bar,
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


def table(head_row, body_rows, cls="plain"):
    return (f'<div class="tablewrap {cls}"><table><thead><tr>{"".join(f"<th>{c}</th>" for c in head_row)}</tr></thead><tbody>'
            + "".join("<tr>" + "".join(f'<td{" class=\"n\"" if isinstance(c, (int, float)) else ""}>{c}</td>' for c in r) + "</tr>" for r in body_rows)
            + "</tbody></table></div>")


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
    week_of = lambda n: (datetime.date.fromisoformat(n) - datetime.timedelta(days=datetime.date.fromisoformat(n).weekday())).isoformat()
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
    <div class="card" style="margin-top:16px"><h2>When people arrive</h2><p>Average night, by quarter hour.</p>{cols(came)}
      <h3>When drinks are ordered</h3><p>Average night, by quarter hour.</p>{cols(poured)}</div></div>
</div>
""")


def hh_export():
    lines = "".join(f'<div class="line"><b>{t}</b><code>=IMPORTDATA("https://181residents.com/bar/your-private-address/{t.lower()}")</code>'
                    f'<a class="b sm" href="#">Copy</a></div>' for t in ("Log", "Nights", "Drinks"))
    wide = max(4, *(len(v["orders"]) for n in BAR["nights"].values() for v in n))
    log = []
    for n in sorted(BAR["nights"], reverse=True)[:2]:
        r = g = 0
        for v in sorted(BAR["nights"][n], key=lambda v: v["at"]):
            if v["guest"]:
                g += 1
            else:
                r += 1
            log.append([f"{n[5:7]}-{n[8:]}-{n[:4]}", kind_of(n), f"Guest {g}" if v["guest"] else f"Resident {r}", clock(v["at"])]
                       + [esc(v["orders"][k]["name"]) if k < len(v["orders"]) else "" for k in range(wide)])
    seg = '<div class="seg"><a class="on" href="#">Log</a><a href="#">Nights</a><a href="#">Drinks</a></div>'
    return hh_page("bar-export.html", f"""
<div class="card"><h2>Connected by a private address</h2>
  <p class="txt">In a Google Sheet, name three tabs Log, Nights and Drinks, and paste each line into cell A1 of its tab. Google checks for new nights about once an hour.</p>
  {lines}
  <div class="rowline"><a class="b sm" href="#">Make a new address</a><a class="b sm quiet" href="#">Switch it off</a>
    {info("Anyone holding these lines can read the sheet, though never a name. If they travel too far, make a new address and paste the new lines.")}</div></div>
<div class="toolsrow">{seg}<span style="color:var(--mute);font-size:13px">What the export holds. People are numbered fresh each night.</span></div>
{table(["Date", "Night", "Who", "Arrived"] + [f"Drink {k + 1}" for k in range(wide)], log)}
""")


def hh_drinks():
    secs = ""
    for s in FULL:
        l = [d for d in BAR["drinks"] if d["section"] == s]
        secs += (f'<div class="sec">{SECTION[s]}</div><div class="tablewrap plain"><table><tbody>'
                 + "".join(f'<tr><td class="t"><b>{esc(d["name"])}</b></td><td>{esc(d["base"])}</td>'
                           f'<td style="width:1%"><span class="sw{" on" if d["on"] else ""}"></span></td></tr>' for d in l)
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
    nxt = next((e for e in AHEAD if e["rsvp"]), EVENTS[-1])
    write(OUT, "next.html", event(nxt))                      # the cover shows this one: the next event with an RSVP
    write(OUT_ADMIN, "admin.css", ADMIN_CSS + BAR_CSS)
    write(OUT_ADMIN, "events.html", events_list(False))
    write(OUT_ADMIN, "events-past.html", events_list(True))
    for name, fn in (("bar.html", hh_bar), ("bar-night.html", hh_night), ("bar-patterns.html", hh_patterns),
                     ("bar-export.html", hh_export), ("bar-drinks.html", hh_drinks)):
        write(OUT_ADMIN, name, fn())
    print(f"built {len(os.listdir(OUT))} resident files and {len(os.listdir(OUT_ADMIN))} staff files from {len(EVENTS)} real events, read {DATA['read']}")
