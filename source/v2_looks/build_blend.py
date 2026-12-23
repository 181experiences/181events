#!/usr/bin/env python3
"""181residents.com 2.0, the chosen look built out. MOCKUPS.

Leo picked the blend of Limestone and Marble and brass on Dec 23 and asked to
see the rest of the resident side in it: the calendar, an event page, the RSVP
step, My RSVPs, Neighbor Notes, the building's notices, the sign-in, and the
hosting page. This writes every resident screen into blend/ and the cover
(index.html) that shows them together with the staff side from
build_admin_mock.py.

Same rules as before: the surfaces come from make_textures.py, the fonts and
photographs are the site's own, no page runs a script (the menu, the folds and
the Month / List switch are plain HTML and CSS), and all content is sample.
Nothing here is published.

Run: python build_blend.py
"""
import calendar, datetime, html, os

from build_looks import (BLEND_CSS, BLEND_POS, CONTACT, DOORS, EVENTS, FOLDS, HOW, INSURANCE,
                         NOTICE, NOTICE_ROW)

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "blend")

SCREENS = [
    ("index.html", "Home", "The week, a notice from the building, and the doors."),
    ("calendar.html", "Calendar", "The month and the list, with the building's notices on their days."),
    ("event.html", "An event", "A photograph, the facts, one paragraph, one button."),
    ("rsvp.html", "The RSVP", "Two questions and a button."),
    ("my.html", "My RSVPs", "What you are down for, and your own calendar feed."),
    ("notes.html", "Neighbor Notes", "The board, with hands up."),
    ("notices.html", "Notices", "Everything the building has said, newest first."),
    ("hosting.html", "Hosting", "An information page, drawn the welcoming way."),
    ("signin.html", "Sign in", "A proposal: sign in once, then your phone remembers."),
]
MENU = [("index.html", "Home"), ("calendar.html", "Calendar"), ("my.html", "My RSVPs"),
        ("notes.html", "Neighbor Notes"), ("notices.html", "From the building"),
        ("hosting.html", "Hosting"), ("signin.html", "Sign in")]

MORE_CSS = r"""
/* the header: over the picture where there is one, a band of dark marble where there is not */
.top{align-items:center}
.top a.wm{font-family:'Marcellus',serif;font-size:20px;letter-spacing:.22em;text-transform:none;font-weight:400;color:#fff}
.band{position:relative;padding:14px 22px;background:#0e0d0e url(../tex/marble-dark.jpg) 40% 30%/1100px}
.menu{position:relative;border-radius:0;background:none;box-shadow:none}
.menu summary::after,.menu[open] summary::after{content:none}
.menu summary{display:flex;align-items:center;justify-content:flex-end;min-height:44px;padding:0 0 0 16px;font-family:'Hanken Grotesk',sans-serif;font-size:12.5px;letter-spacing:.2em;text-transform:uppercase;font-weight:600;color:var(--brass-hi)}
.menu nav{position:absolute;right:0;top:48px;z-index:9;min-width:262px;padding:14px 0;background:#0e0d0e url(../tex/marble-dark.jpg) 60% 60%/1000px;box-shadow:0 24px 36px -18px rgba(20,12,4,.85)}
.menu nav::after{content:"";position:absolute;inset:6px;border:1px solid rgba(215,180,110,.5);pointer-events:none}
.top .menu nav a{display:flex;align-items:center;min-height:46px;padding:0 26px;font-family:'Marcellus',serif;font-size:19px;letter-spacing:0;text-transform:none;font-weight:400;color:var(--cream)}
.top .menu nav a.here{color:var(--brass-hi)}

.pagehead{text-align:center;padding:36px 22px 0;max-width:680px;margin:0 auto}
.pagehead h1{font-size:clamp(35px,8.6vw,54px);line-height:1.08;margin:8px 0 0}
.pagehead p{margin:14px 0 0;font-size:clamp(17px,4.4vw,19.5px);color:#3d362d}
.pagehead .facts{margin:16px 0 0;font-size:12.5px;letter-spacing:.2em;text-transform:uppercase;font-weight:600;color:var(--soft);line-height:2}
.slab{border-radius:3px;background:#f4f2ee url(../tex/marble-pale.jpg) var(--p,0 0)/760px;
  box-shadow:inset 0 1px 0 #fff,inset 0 0 0 1px rgba(255,255,255,.5),0 1px 1px rgba(70,52,24,.18),0 14px 26px -16px rgba(70,52,24,.55)}
.btn.wide{display:flex;justify-content:center;width:100%;padding:10px 16px;text-align:center;line-height:1.4}
.fine{max-width:560px;margin:18px auto 0;padding:0 22px;text-align:center;font-size:15px;color:var(--soft)}
.fine a{color:var(--bronze);text-underline-offset:3px}

/* the calendar */
.monthnav{display:flex;justify-content:center;gap:26px;margin-top:6px}
.monthnav a{display:inline-flex;align-items:center;min-height:44px;font-size:12px;letter-spacing:.2em;text-transform:uppercase;font-weight:600;color:var(--bronze);text-decoration:none}
.cal{padding:0 22px}
input.v{position:absolute;opacity:0;pointer-events:none}
.views{display:flex;justify-content:center;margin:14px 0 0}
.views label{display:inline-flex;align-items:center;min-height:44px;padding:0 28px;cursor:pointer;font-size:12.5px;letter-spacing:.2em;text-transform:uppercase;font-weight:600;color:var(--bronze);box-shadow:inset 0 0 0 1.5px var(--brass-lo)}
.views label + label{margin-left:-1.5px}
#v-month:checked ~ .views label[for=v-month],#v-list:checked ~ .views label[for=v-list]{color:#201708;background:linear-gradient(180deg,var(--brass-hi),var(--brass) 45%,var(--brass-lo));box-shadow:inset 0 1px 0 rgba(255,255,255,.6)}
#v-month:checked ~ .listview,#v-list:checked ~ .monthview{display:none}
.grid{display:grid;grid-template-columns:repeat(7,1fr);max-width:520px;margin:24px auto 0;padding:16px 10px 12px}
.grid .dw{padding-bottom:8px;text-align:center;font-size:10.5px;letter-spacing:.14em;text-transform:uppercase;font-weight:600;color:var(--soft)}
.grid .c{position:relative;aspect-ratio:1;display:flex;align-items:center;justify-content:center;padding-bottom:6px;font-family:'Marcellus',serif;font-size:19px;color:#4a4136;text-decoration:none}
.grid .c.has::after{content:"";position:absolute;bottom:17%;width:5px;height:5px;background:var(--brass-lo);transform:rotate(45deg)}
.grid .c.note::after{background:#17130f}
.grid .c.today{box-shadow:inset 0 0 0 1.5px var(--brass-lo)}
.grid .c.sel{background:#17130f;color:var(--cream)}
.grid .c.sel::after{background:var(--brass)}
.key{display:flex;justify-content:center;gap:22px;margin:14px 0 0;font-size:12.5px;color:var(--soft)}
.key i{display:inline-block;width:6px;height:6px;margin-right:8px;background:var(--brass-lo);transform:rotate(45deg) translateY(-2px)}
.key i.n{background:#17130f}
.day{max-width:520px;margin:30px auto 0}
.day h2{text-align:center;font-size:clamp(24px,5.6vw,30px)}
.day a{display:block;padding:14px 0 2px;text-decoration:none;text-align:center}
.day .when{font-size:12px;letter-spacing:.22em;text-transform:uppercase;font-weight:600;color:var(--bronze)}
.day h3{font-size:23px;margin:3px 0 1px}
.day p{margin:0;font-size:16px;color:var(--soft)}
.day .tag{display:inline-block;margin:0 0 6px;padding:3px 9px 2px;font-size:10.5px;letter-spacing:.2em;text-transform:uppercase;font-weight:700;color:var(--brass-hi);background:#17130f}
.listview .week{margin-top:22px}
.wk{margin:22px 0 4px;text-align:center;font-size:11.5px;letter-spacing:.24em;text-transform:uppercase;font-weight:600;color:var(--soft)}
.pocket{max-width:560px;margin:44px auto 0;padding:0 22px;text-align:center}
.pocket h2{font-size:clamp(24px,5.6vw,30px);line-height:1.2}
.pocket p{margin:10px 0 18px;color:#3d362d}

/* the RSVP, My RSVPs, notes */
.sheet{max-width:560px;margin:26px auto 0;padding:24px 22px 26px}
.sheet .caps{display:block}
.seg{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0 22px}
.seg span{display:inline-flex;align-items:center;min-height:46px;padding:0 18px;font-size:15.5px;background:rgba(255,255,255,.55);box-shadow:inset 0 0 0 1.5px rgba(138,104,56,.45)}
.seg span.on{background:#17130f;color:var(--cream);box-shadow:none}
.sheet textarea,.sheet input{display:block;width:100%;margin:10px 0 22px;padding:13px 14px;border:0;border-radius:0;font:inherit;color:var(--ink);background:rgba(255,255,255,.7);box-shadow:inset 0 0 0 1.5px rgba(138,104,56,.45)}
.sheet textarea{min-height:88px;resize:vertical}
.sheet input.code{font-family:'Marcellus',serif;font-size:24px;letter-spacing:.24em;text-align:center;text-transform:uppercase}
.week .state{display:inline-block;margin-top:4px;font-size:11px;letter-spacing:.2em;text-transform:uppercase;font-weight:700;color:var(--bronze)}
.week .state.w{color:var(--soft)}
.notes{max-width:560px;margin:28px auto 0;padding:0 22px;display:grid;gap:12px}
.pin{padding:20px 20px 16px}
.pin p{margin:0;font-family:Georgia,'Times New Roman',serif;font-size:18px;line-height:1.5;color:#2f2922}
.pin .by{display:flex;justify-content:space-between;align-items:center;gap:12px;margin-top:12px;font-size:12px;letter-spacing:.16em;text-transform:uppercase;font-weight:600;color:var(--soft)}
.pin .hand{text-decoration:none;display:inline-flex;align-items:center;min-height:40px;padding:0 14px;color:var(--bronze);box-shadow:inset 0 0 0 1.5px var(--brass-lo)}
.pin .hand.up{color:#201708;background:linear-gradient(180deg,var(--brass-hi),var(--brass) 45%,var(--brass-lo));box-shadow:none}

/* notices on their own page: the slab sits in the page, not across a picture */
.notice.flat{margin:28px auto 0}
.rule{max-width:620px;margin:0 auto}

/* sign-in */
.or{display:flex;align-items:center;gap:14px;max-width:560px;margin:26px auto 0;padding:0 22px;font-size:11.5px;letter-spacing:.24em;text-transform:uppercase;font-weight:600;color:var(--soft)}
.or::before,.or::after{content:"";flex:1;height:1px;background:linear-gradient(90deg,transparent,var(--brass-lo))}
.or::after{transform:scaleX(-1)}
.sheet details{margin-top:10px;background:none;box-shadow:none}
.proposal{max-width:560px;margin:22px auto 0;padding:0 22px;text-align:center;font-size:14px;color:var(--soft)}
"""

STRIP_CSS = """
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;font-family:'Hanken Grotesk',-apple-system,'Segoe UI',sans-serif;font-size:18px;line-height:1.6}
img{display:block;max-width:100%}
a{color:inherit}
summary{list-style:none;cursor:pointer}
summary::-webkit-details-marker{display:none}
.mock{display:flex;gap:6px 18px;flex-wrap:wrap;align-items:center;justify-content:center;background:#1b3a6b;color:#fff;
  font:600 11.5px/1.3 Arial,sans-serif;letter-spacing:.12em;text-transform:uppercase;padding:8px 12px;
  padding-top:max(8px,env(safe-area-inset-top))}
.mock a{color:#cfe0ff;text-underline-offset:3px}
"""


def head(here, over):
    links = "".join(f'<a href="{f}"{" class=\"here\"" if f == here else ""}>{t}</a>' for f, t in MENU)
    return (f'<header class="top{"" if over else " band"}"><a class="wm" href="index.html">181 FREMONT</a>'
            f'<details class="menu"><summary>Menu</summary><nav>{links}</nav></details></header>')


def foot(contact=False):
    ask = (f'<div class="ask"><div class="orn"><i></i></div><span class="caps">{CONTACT[0]}</span>'
           f'<a href="#">{CONTACT[1]}</a><a href="#">{CONTACT[2]}</a></div>') if contact else '<div class="orn"><i></i></div>'
    return (f'<footer class="dark">{ask}<span class="wm">181 FREMONT</span>'
            '<small>The Residents&rsquo; Club &middot; Resident Experiences</small></footer>')


def page(here, body, cls=""):
    i = [f for f, _, _ in SCREENS].index(here)
    nxt = SCREENS[(i + 1) % len(SCREENS)]
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{SCREENS[i][1]} &middot; 181 Fremont &middot; mockup</title>
<meta name="robots" content="noindex, nofollow">
<link rel="stylesheet" href="../fonts/fonts.css">
<style>{STRIP_CSS}{BLEND_CSS}{MORE_CSS}</style>
</head>
<body class="{cls}">
<div class="mock"><span>Mockup &middot; sample content</span><a href="{nxt[0]}">Next: {nxt[1]}</a><a href="../index.html">All screens</a></div>
{body}
</body>
</html>
"""


def row(dow, d, title, when, sub, tag="", state=""):
    t = f'<span class="tag">{tag}</span><br>' if tag else ""
    s = f'<br><span class="state{" w" if state.startswith("Waitlist") else ""}">{state}</span>' if state else ""
    return (f'<a href="event.html"><div class="d cut"><b>{d}</b><span>{dow}</span></div>'
            f'<div>{t}<h3 class="cut">{title}</h3><p><span class="when">{when}</span> &middot; {sub}{s}</p></div></a>')


# ------------------------------------------------------------------ home
def home():
    rows = [EVENTS[0], NOTICE_ROW, EVENTS[1], EVENTS[2]]
    week = "".join(row(dow, d, t, tm, s, "Building notice" if r is NOTICE_ROW else "")
                   for r in rows for dow, d, mo, tm, t, s in [r])
    link = {"club": "calendar.html", "hosting": "hosting.html", "notes": "notes.html", "building": "notices.html"}
    doors = ""
    for i, (k, t, s, img, op) in enumerate(DOORS):
        href = link.get(k, "#")
        if i < 2:
            doors += (f'<a class="door pic" href="{href}"><img src="../img/{img}.jpg" alt="" style="object-position:{op}">'
                      f'<div class="t"><h3>{t}</h3><p>{s}</p></div></a>')
        else:
            doors += f'<a class="door slab" href="{href}" style="--p:{BLEND_POS[i]}"><div class="t"><h3 class="cut">{t}</h3><p>{s}</p></div></a>'
    return f"""
{head("index.html", True)}
<div class="hero"><img src="../img/lounge.jpg" alt="" style="object-position:62% 50%">
  <div class="say"><div class="orn"><i></i></div><h1>Welcome home</h1><p>The Club, the building and the neighborhood, in one place.</p></div></div>
<div class="wrap">
<a class="notice" href="notices.html"><span class="caps">{NOTICE[0]}</span><h2>{NOTICE[1]}</h2><p>{NOTICE[2]}</p></a>
<section>
  <div class="lead"><div class="orn"><i></i></div><span class="caps">This week</span><h2 class="cut">At 181 Fremont</h2></div>
  <div class="week">{week}</div>
  <a class="more" href="calendar.html">The full calendar</a>
</section>
<section>
  <div class="lead"><div class="orn"><i></i></div><span class="caps">181 Fremont</span><h2 class="cut">Everything else</h2></div>
  <div class="doors">{doors}</div>
</section>
</div>
{foot()}
"""


# ------------------------------------------------------------------ calendar
YEAR, MONTH, TODAY, PICK = 2027, 1, 5, 7


def month_events():
    """Sample January: the standing weekly offerings, a few one-offs, one notice."""
    ev = {}

    def add(day, when, title, sub, tag=""):
        ev.setdefault(day, []).append((when, title, sub, tag))

    for day in range(1, 32):
        wd = datetime.date(YEAR, MONTH, day).weekday()
        if wd == 2:
            add(day, "7:00 AM", "Caf&eacute; 181", "Coffee and pastries in the South Lounge.")
        if wd in (1, 3):
            add(day, "5:30 PM", "Happy Hour", "The full bar, at The Residents&rsquo; Club.")
    add(7, "9:00 AM to 1:00 PM", "Elevator service", "One elevator out for maintenance.", "Building notice")
    add(12, "4:30 PM", "Book Club", "This month&rsquo;s book, and a glass of something.")
    add(15, "6:30 PM", "A Winter Table", "Community Dinner in the Dining Room.")
    add(23, "3:00 PM", "The Dumpling Table", "A Culinary Experience, hands on.")
    for day in ev:
        ev[day].sort(key=lambda r: datetime.datetime.strptime(r[0].split(" to ")[0], "%I:%M %p"))
    return ev


def cal():
    ev = month_events()
    first = datetime.date(YEAR, MONTH, 1)
    lead = (first.weekday() + 1) % 7                     # the week starts on Sunday
    cells = "".join(f'<span class="dw">{d}</span>' for d in ("Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"))
    cells += "<span></span>" * lead
    for day in range(1, calendar.monthrange(YEAR, MONTH)[1] + 1):
        cls = ["c"]
        if day in ev:
            cls.append("has")
            if any(r[3] for r in ev[day]):
                cls.append("note")
        if day == TODAY:
            cls.append("today")
        if day == PICK:
            cls.append("sel")
        cells += f'<a class="{" ".join(cls)}" href="#">{day}</a>'
    picked = "".join(
        f'<a href="event.html">{"<span class=\"tag\">" + tag + "</span><br>" if tag else ""}'
        f'<span class="when">{when}</span><h3 class="cut">{title}</h3><p>{sub}</p></a>'
        for when, title, sub, tag in ev[PICK])
    rows, last_week = "", None
    for day in sorted(ev):
        if day < TODAY:
            continue
        dt = datetime.date(YEAR, MONTH, day)
        wk = dt - datetime.timedelta(days=(dt.weekday() + 1) % 7)
        if wk != last_week:
            label = "This week" if last_week is None else f"Week of January {max(wk.day, 1) if wk.month == MONTH else 1}"
            rows += f'<div class="wk">{label}</div>'
            last_week = wk
        for when, title, sub, tag in ev[day]:
            rows += row(dt.strftime("%a"), day, title, when, sub, tag)
    return f"""
{head("calendar.html", False)}
<div class="pagehead"><div class="orn"><i></i></div><span class="caps">The calendar</span>
  <h1 class="cut">January</h1>
  <div class="monthnav"><a href="#">&larr; December</a><a href="#">February &rarr;</a></div></div>
<div class="cal">
  <input class="v" type="radio" name="v" id="v-month" checked><input class="v" type="radio" name="v" id="v-list">
  <div class="views"><label for="v-month">Month</label><label for="v-list">List</label></div>
  <div class="monthview">
    <div class="grid slab">{cells}</div>
    <div class="key"><span><i></i>An event</span><span><i class="n"></i>A notice from the building</span></div>
    <div class="day"><div class="orn"><i></i></div><h2 class="cut">Thursday, January 7</h2>{picked}</div>
  </div>
  <div class="listview"><div class="week">{rows}</div></div>
</div>
<div class="pocket"><div class="orn"><i></i></div><h2 class="cut">Keep the calendar in your pocket</h2>
  <p>Subscribe once, and every event lives in your own calendar and keeps itself current.</p>
  <a class="btn q" href="#">Subscribe</a></div>
{foot()}
"""


# ------------------------------------------------------------------ an event, and its RSVP
def event():
    also = row("Thu", 7, "Happy Hour", "5:30 PM", "The full bar.") + row("Tue", 12, "Book Club", "4:30 PM", "This month&rsquo;s book.")
    return f"""
{head("event.html", True)}
<div class="hero"><img src="../img/dining.jpg" alt="" style="object-position:50% 62%"></div>
<div class="intro">
  <div class="orn"><i></i></div>
  <span class="caps">Community Dinner</span>
  <h1 class="cut">A Winter Table</h1>
  <div class="facts">Friday, January 15 &middot; 6:30 PM<br>The Dining Room &middot; 24 seats, 9 left</div>
  <p class="l">One long table, set for the season. Three courses from the kitchen, served family style, with wine poured alongside. Come as you are, and sit next to someone new.</p>
  <div class="btns"><a class="btn" href="rsvp.html">RSVP</a><a class="btn q" href="#">Add to my calendar</a></div>
</div>
<p class="fine">RSVPs close Wednesday, January 13. Tell us about any allergies when you RSVP.</p>
<div class="wrap"><section>
  <div class="lead"><div class="orn"><i></i></div><span class="caps">Also coming up</span></div>
  <div class="week">{also}</div>
  <a class="more" href="calendar.html">The full calendar</a>
</section></div>
{foot()}
"""


def rsvp():
    return f"""
{head("rsvp.html", False)}
<div class="pagehead"><div class="orn"><i></i></div><span class="caps">RSVP</span>
  <h1 class="cut">A Winter Table</h1>
  <div class="facts">Friday, January 15 &middot; 6:30 PM<br>The Dining Room</div></div>
<div class="wrap"><form class="sheet slab" style="--p:-120px -520px" action="my.html">
  <span class="caps">Who is coming</span>
  <div class="seg"><span>Just myself</span><span class="on">Myself and one guest</span><span>Myself and two</span></div>
  <label class="caps" for="n">Anything the kitchen should know</label>
  <textarea id="n" autocapitalize="sentences" placeholder="Allergies, or a seat near a friend"></textarea>
  <a class="btn wide" href="my.html">Save my seats</a>
</form></div>
<p class="fine">Signed in as Unit 42B. Change your party or cancel any time under <a href="my.html">My RSVPs</a>.</p>
{foot()}
"""


def my():
    rows = (row("Thu", 7, "Happy Hour", "5:30 PM", "The Residents&rsquo; Club", state="Going")
            + row("Fri", 15, "A Winter Table", "6:30 PM", "The Dining Room", state="Confirmed &middot; 2 seats")
            + row("Sat", 23, "The Dumpling Table", "3:00 PM", "The Residents&rsquo; Club", state="Waitlist &middot; second in line"))
    return f"""
{head("my.html", False)}
<div class="pagehead"><div class="orn"><i></i></div><span class="caps">Unit 42B</span>
  <h1 class="cut">My RSVPs</h1></div>
<div class="wrap"><div class="week" style="margin-top:22px">{rows}</div></div>
<p class="fine">Tap any RSVP to change your party or cancel.</p>
<div class="pocket"><div class="orn"><i></i></div><h2 class="cut">Your own calendar</h2>
  <p>Subscribe once, and your RSVPs appear in your phone&rsquo;s calendar and keep themselves current.</p>
  <a class="btn q" href="#">Subscribe</a></div>
<p class="fine"><a href="signin.html">Sign out on this device</a></p>
{foot()}
"""


def notes():
    pins = [
        ("Going to Book Club on Tuesday and bringing an extra copy. Anyone still need the book?", "Unit 42B", "3 hands up", True),
        ("Thinking of a walk to the Ferry Building on Saturday morning, around nine. Company welcome.", "Unit 51A", "5 hands up", False),
        ("Looking for a fourth for A Winter Table. We have three and a very good bottle.", "Unit 60D", "1 hand up", False),
    ]
    out = "".join(
        f'<div class="pin slab" style="--p:{BLEND_POS[i + 1]}"><p>{t}</p>'
        f'<div class="by"><span>{who}</span><a class="hand{" up" if up else ""}" href="#">{hands}</a></div></div>'
        for i, (t, who, hands, up) in enumerate(pins))
    return f"""
{head("notes.html", False)}
<div class="pagehead"><div class="orn"><i></i></div><span class="caps">Neighbor Notes</span>
  <h1 class="cut">A note to your neighbors</h1>
  <p>Going to something and wondering who else is? Pin a note and see the hands go up.</p></div>
<div class="notes">{out}</div>
<div class="wrap"><form class="sheet slab" action="#">
  <label class="caps" for="p">Your note, pinned as Unit 42B</label>
  <textarea id="p" autocapitalize="sentences" placeholder="Who is in?"></textarea>
  <a class="btn wide" href="#">Pin it</a>
</form></div>
<p class="fine">Every note is signed, and each one quietly comes down after three days.</p>
{foot()}
"""


def notices():
    rows = (row("Mon", 11, "Window washing, north side", "January 11 to 13", "Keep north windows closed during the day.")
            + row("Tue", 19, "Fire alarm test", "10:00 AM", "About fifteen minutes. No need to leave your home."))
    return f"""
{head("notices.html", False)}
<div class="pagehead"><div class="orn"><i></i></div><span class="caps">From the building</span>
  <h1 class="cut">Notices</h1></div>
<div class="wrap">
  <div class="notice flat"><span class="caps">This week</span><h2>{NOTICE[1]}</h2><p>{NOTICE[2]}</p></div>
  <section><div class="lead"><div class="orn"><i></i></div><span class="caps">Coming up</span></div>
  <div class="week">{rows}</div></section>
</div>
<p class="fine">Each notice also sits on its day in the <a href="calendar.html">calendar</a>.</p>
{foot(True)}
"""


def hosting():
    folds = "".join(f'<details style="--p:{BLEND_POS[i]}"><summary class="cut">{t}</summary><p>{b}</p></details>' for i, (t, b) in enumerate(FOLDS))
    return f"""
{head("hosting.html", True)}
<div class="hero"><img src="../img/bar.jpg" alt="" style="object-position:50% 58%"></div>
<div class="intro">
  <div class="orn"><i></i></div>
  <span class="caps">The Residents&rsquo; Club</span>
  <h1 class="cut">Hosting at The Residents&rsquo; Club</h1>
  <div class="facts">Fifty guests, comfortably<br>Five days a week &middot; 8:00 AM to 10:00 PM</div>
  <p class="l">Reserve the Dining Room and South Lounge Bar, bring in whoever you like to cook and pour, and we take care of the room around you.</p>
  <div class="btns"><a class="btn" href="#">Ask about a date</a><a class="btn q" href="#">Introduce your vendor</a></div>
</div>
<div class="prose"><div class="orn"><i></i></div><h2 class="cut">How it works</h2><p>{HOW}</p></div>
<figure class="set"><div><img src="../img/dining.jpg" alt=""></div><figcaption>The Dining Room</figcaption></figure>
<div class="prose">
  <div class="orn"><i></i></div><h2 class="cut">Leave the insurance to us</h2><p>{INSURANCE}</p>
  <div class="orn"><i></i></div><h2 class="cut">Good to know</h2>
</div>
<div class="folds">{folds}</div>
{foot(True)}
"""


def signin():
    return f"""
{head("signin.html", False)}
<div class="pagehead"><div class="orn"><i></i></div><span class="caps">Residents</span>
  <h1 class="cut">Sign in</h1>
  <p>Once on this phone, and it remembers you.</p></div>
<div class="wrap"><div class="sheet slab" style="--p:-300px -180px">
  <a class="btn wide" href="my.html">Use Face ID or fingerprint</a>
</div></div>
<div class="or">or</div>
<div class="wrap"><form class="sheet slab" style="--p:-460px -80px;margin-top:22px" action="my.html">
  <label class="caps" for="c">Resident code</label>
  <input class="code" id="c" type="text" autocomplete="off" autocapitalize="characters" spellcheck="false" placeholder="XXXX-XXXX">
  <a class="btn q wide" href="my.html">Sign in with my code</a>
</form></div>
<p class="fine">Have your card? Point your camera at the square on it, and this phone signs in on its own.</p>
<p class="fine">No card, or lost it? The front desk can hand you a fresh one any hour of the day.</p>
<p class="proposal">A proposal, not how sign-in works today.</p>
{foot()}
"""


# ------------------------------------------------------------------ the cover
def cover():
    phones = "".join(
        f'<figure><div class="phone"><iframe src="blend/{f}" title="{t}" loading="lazy"></iframe></div>'
        f'<figcaption><b>{t}</b><span>{line}</span><a href="blend/{f}">Open it</a></figcaption></figure>'
        for f, t, line in SCREENS)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>181residents.com 2.0 &middot; the look, built out</title>
<meta name="robots" content="noindex, nofollow">
<link rel="stylesheet" href="fonts/fonts.css">
<style>
*{{box-sizing:border-box}}
body{{margin:0;background:#f3f1ed;color:#2a2826;font-family:'Hanken Grotesk',-apple-system,'Segoe UI',sans-serif;font-size:17px;line-height:1.55}}
header,section,footer{{max-width:1320px;margin:0 auto;padding:0 24px}}
header{{padding-top:44px}}
h1{{font-family:'Marcellus',Georgia,serif;font-weight:400;font-size:clamp(30px,5vw,42px);margin:0 0 10px;line-height:1.1}}
h2{{font-family:'Marcellus',Georgia,serif;font-weight:400;font-size:30px;margin:46px 0 4px}}
p{{margin:0;max-width:46em;color:#55524d}}
.row{{display:flex;gap:34px 30px;flex-wrap:wrap;margin-top:24px}}
figure{{margin:0;width:375px;max-width:100%}}
.phone{{height:740px;border-radius:30px;overflow:hidden;background:#000;box-shadow:0 0 0 9px #1b1b1d,0 0 0 10px #3a3a3e,0 30px 50px -24px rgba(0,0,0,.5)}}
iframe{{width:100%;height:100%;border:0;display:block}}
figcaption{{margin:22px 4px 0;font-size:15px;color:#6b6761}}
figcaption b{{display:block;font-family:'Marcellus',Georgia,serif;font-weight:400;font-size:22px;color:#2a2826}}
figcaption span{{display:block}}
a{{color:#1b3a6b}}
.desk{{margin-top:24px;border-radius:10px;overflow:hidden;height:760px;box-shadow:0 0 0 1px #cfcac2,0 30px 50px -28px rgba(0,0,0,.45)}}
.desk + p{{margin-top:12px}}
footer{{padding-top:44px;padding-bottom:60px;color:#6b6761;font-size:15px}}
</style>
</head>
<body>
<header>
  <h1>181residents.com 2.0: the look, built out</h1>
  <p>Limestone and brass, carried through the resident side, and a staff side that looks like software.
  Each phone scrolls. Sample content throughout, and nothing here is published.</p>
</header>
<section><h2>For residents</h2>
  <div class="row">{phones}</div></section>
<section><h2>For staff</h2>
  <p>Not in the resident look on purpose: plain, dense and quick, the way working software is.</p>
  <div class="desk"><iframe src="admin/event.html" title="The event editor" loading="lazy"></iframe></div>
  <p><a href="admin/event.html">Open the event editor</a></p>
  <div class="desk"><iframe src="admin/events.html" title="The events list" loading="lazy"></iframe></div>
  <p><a href="admin/events.html">Open the events list</a></p></section>
<footer>The first three looks are kept at <a href="looks.html">looks.html</a>.
The Building and The Neighborhood are examples of where the site could grow, not features that exist.</footer>
</body>
</html>
"""


BUILD = {"index.html": (home, "home"), "calendar.html": (cal, ""), "event.html": (event, "info"),
         "rsvp.html": (rsvp, ""), "my.html": (my, ""), "notes.html": (notes, ""),
         "notices.html": (notices, ""), "hosting.html": (hosting, "info"), "signin.html": (signin, "")}

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name, (fn, cls) in BUILD.items():
        with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(page(name, fn(), cls))
    with open(os.path.join(HERE, "index.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(cover())
    print("built the cover and", len(BUILD), "resident screens")
