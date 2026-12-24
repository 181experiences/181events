#!/usr/bin/env python3
"""181residents.com 2.0, the chosen look built out. MOCKUPS.

Leo picked the blend of Limestone and Marble and brass on Dec 23 and asked to
see the rest of the resident side in it: the calendar, an event page, the RSVP
step, My RSVPs, Neighbor Notes, the building's notices, the sign-in, and the
hosting page.

Ruled the same evening, and drawn here:
  Notices. Any leader may post one. Each is planned or urgent, and may come
  down on its own. Every notice sits on its day in the calendar and on the
  Notices page, which is the whole record. The home screen holds ONE slab:
  an urgent notice takes it without asking, otherwise the one a leader chose
  to feature. Anything else that day is a single line each beneath it (two at
  most, then "and N more"), so a busy day never buries the week. In the week
  and the list, a day's notices fold into one row. A board meeting is an
  event, not a notice. busy.html shows such a day.
  Sign-in, all three steps. The card carries a square that signs a phone in
  (card.html); the first sign-in offers to remember the phone by face or
  fingerprint (remember.html); after that it is one touch (welcome.html);
  and a sign-in renews itself while the resident keeps visiting. The code
  stays as the way in when all else fails.
  A notice is signed: the poster's own first name, or "The 181 Fremont
  Residences Team", as they choose on the staff form. Sample names only.

Ruled later that night: the notice handling above is right, and notices stay
on the site only (email remains with BuildingLink and Mailchimp).
  Add to my calendar, the one-way copy. A single event added to a personal
  calendar was a copy that never heard of a change or a cancellation. Leo's
  fix, drawn here: the button SAVES the event to the resident's own feed,
  with no RSVP implied. The calendar is connected once (connect.html); after
  that a save is one tap, a moved date moves, and a cancelled event is said
  to be cancelled and then leaves. My RSVPs becomes My calendar: what you
  are going to, what you saved, and anything the building cancelled.

Leo's own notices, Dec 23. He sent the thirteen emails the building posted
from August to December (twelve notices, one sent twice; three people wrote
them). What they asked of the design, and what is drawn here for it:
  Half were about the two residential elevators, K and L, which the building
  names, so the notices name them. Every one said in bold what still works.
  Three were a new date for something moved. Two ran for days, differently
  each day. One gave every floor its own hour, which the site can turn into
  the resident's own hour, since it knows their unit (notice.html). Two
  were in the small hours, so they show the evening before as Tonight. Two
  told a story over several emails; here that is one notice with updates.
  Three carried a letter. And two were not disruptions at all (a courtesy
  reminder, the Holiday Fund): a third kind, a word from the team, that
  never wears the urgent look. The Holiday Fund itself stays off the site,
  his word the same day: a matter of personal choice. A planned notice can be saved to a resident's
  calendar like an event, so a moved test moves there too.

This writes every resident screen into blend/ and the cover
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
    # file, title, one line, group
    ("index.html", "Home, a quiet day", "The week, one notice from the building, and the doors.", "res"),
    ("busy.html", "Home, a busy day", "An urgent notice takes the slab. The rest are one line each.", "res"),
    ("calendar.html", "Calendar", "The month and the list. A day's notices fold into one row.", "res"),
    ("notices.html", "Notices", "The whole record: now, today, tonight, coming up, and a word from the team.", "res"),
    ("notice.html", "A notice, opened", "Your own floor's hour first. The detail waits behind a fold.", "res"),
    ("event.html", "An event", "A photograph, the facts, one paragraph, and two buttons: RSVP, or just save it.", "res"),
    ("connect.html", "Save to my calendar", "The first time only: connect your calendar, once.", "res"),
    ("rsvp.html", "The RSVP", "Two questions and a button.", "res"),
    ("my.html", "My calendar", "Going, saved, and cancelled. Your phone's calendar follows it.", "res"),
    ("notes.html", "Neighbor Notes", "The board, with hands up.", "res"),
    ("hosting.html", "Hosting", "An information page, drawn the welcoming way.", "res"),
    ("spaces.html", "Spaces", "Every room, and the hours already spoken for.", "ask"),
    ("reserve.html", "Reserve a room", "One short form. The Board Room needs only its first three lines.", "ask"),
    ("request.html", "A request, followed", "What is held, what waits on you, and who is cleared to come up.", "ask"),
    ("services.html", "Services, standing by", "Not in the menu yet. The real list comes in 2027.", "ask"),
    ("directory.html", "The directory", "Businesses with insurance on file. A lapsed one steps back by itself.", "ask"),
    ("card.html", "1. The card", "Point the camera at the square, and the phone is signed in.", "in"),
    ("signin.html", "The sign-in page", "For a phone with no card to hand: the code, typed once.", "in"),
    ("remember.html", "2. Remember this phone", "Offered once, right after the first sign-in.", "in"),
    ("welcome.html", "3. Every time after", "One touch. And it renews itself while you keep visiting.", "in"),
]
MENU = [("index.html", "Home"), ("calendar.html", "Calendar"), ("my.html", "My calendar"),
        ("notes.html", "Neighbor Notes"), ("notices.html", "From the building"),
        ("spaces.html", "Spaces"), ("directory.html", "The directory"),
        ("signin.html", "Sign in")]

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
.grid .c .ms{position:absolute;left:0;right:0;bottom:17%;display:flex;justify-content:center;gap:5px}
.grid .c .ms i{width:5px;height:5px;background:var(--brass-lo);transform:rotate(45deg)}
.grid .c .ms i.n{background:#17130f}
.grid .c.today{box-shadow:inset 0 0 0 1.5px var(--brass-lo)}
.grid .c.sel{background:#17130f;color:var(--cream)}
.grid .c.sel .ms i{background:var(--brass)}
.grid .c.sel .ms i.n{background:var(--cream)}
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

/* urgent: garnet instead of marble, and it says when */
.notice.urgent{background:linear-gradient(180deg,#7d1b21,#5c1217);box-shadow:0 22px 34px -20px rgba(60,10,10,.8),0 2px 3px rgba(60,10,10,.4)}
.notice.urgent::after{border-color:rgba(255,226,208,.5)}
.notice.urgent .caps{display:inline-flex;align-items:center;gap:9px;color:#ffd9c6}
.notice.urgent .caps::before{content:"";width:8px;height:8px;border-radius:50%;background:#ffd9c6}
.notice.urgent p{color:#f6e3da}
.notice .since.by{color:var(--brass)}
.notice .since{display:block;margin-top:10px;font-size:12px;letter-spacing:.18em;text-transform:uppercase;font-weight:600;color:#f0c9b8}
.alert{display:block;padding:11px 16px;text-align:center;text-decoration:none;font-size:14.5px;line-height:1.35;color:#fff;background:#6b151a}
.alert b{font-weight:600}
/* the rest of the day's notices: one line each, never a second slab */
.also{max-width:640px;margin:16px auto 0;text-align:center}
.also a{display:block;padding:5px 0;text-decoration:none;font-size:16px;color:#3d362d}
.also a span{color:var(--bronze);font-weight:600}
.also a.mine span{display:block}
.also .all{margin-top:6px;font-size:12.5px;letter-spacing:.2em;text-transform:uppercase;font-weight:600;color:var(--bronze)}
.day .grp{margin:16px 0 4px;padding:14px 16px 12px;text-align:center;background:#17130f;color:var(--cream)}
.day .grp .caps{color:var(--brass)}
.day .grp a{padding:8px 0 0;color:var(--cream)}
.day .grp a span{display:block;font-size:11.5px;letter-spacing:.2em;text-transform:uppercase;font-weight:600;color:var(--brass-hi)}
.day .grp a b{font-family:'Marcellus',serif;font-weight:400;font-size:20px}
.sec{margin:34px 0 6px;text-align:center}

/* the card in a resident's hand */
.cardwrap{padding:34px 22px 0;display:grid;grid-template-columns:minmax(0,1fr);gap:18px;justify-items:center}
.rcard{position:relative;width:100%;max-width:330px;aspect-ratio:86/54;padding:20px 22px;color:var(--cream);background:#0e0d0e url(../tex/marble-dark.jpg) 30% 40%/900px;border-radius:12px;box-shadow:0 26px 40px -22px rgba(40,28,10,.85)}
.rcard::after{content:"";position:absolute;inset:8px;border:1px solid rgba(215,180,110,.55);border-radius:7px;pointer-events:none}
.rcard .wm{font-family:'Marcellus',serif;font-size:17px;letter-spacing:.22em}
.rcard small{display:block;margin-top:3px;font-size:9.5px;letter-spacing:.24em;text-transform:uppercase;font-weight:600;color:var(--brass)}
.rcard .line{position:absolute;left:22px;bottom:20px;font-size:10px;letter-spacing:.2em;text-transform:uppercase;font-weight:600;color:#b8ab96}
.rcard.back{display:grid;grid-template-columns:auto 1fr;gap:18px;align-items:center;color:var(--ink);background:#f4f2ee url(../tex/marble-pale.jpg) 0 0/700px}
.rcard.back::after{border-color:rgba(166,124,54,.6)}
.rcard.back svg{display:block;width:118px;height:118px}
.rcard.back p{margin:0;font-size:12.5px;line-height:1.45;color:#4a4136}
.rcard.back b{display:block;margin-top:8px;font-family:'Marcellus',serif;font-weight:400;font-size:17px;letter-spacing:.16em;color:#2b2620}
.steps{max-width:560px;margin:26px auto 0;padding:0 22px;text-align:center}
.steps p{margin:0 0 12px;color:#3d362d}
.glyph{display:block;width:64px;height:64px;margin:0 auto 14px}
.sheet .btn + .btn{margin-top:12px}
.sheet .caps + .btn{margin-top:14px}
.thisphone{max-width:560px;margin:44px auto 0;padding:0 22px;text-align:center}
.thisphone h2{font-size:clamp(24px,5.6vw,30px);line-height:1.2}
.thisphone p{margin:10px 0 0;color:#3d362d}

.week .state.c{color:#8a1f25}
footer .logo{display:block;height:104px;width:auto;margin:0 auto 18px}
/* a date never breaks across two lines (Leo, Dec 23): it gets a line of its own, and is held together */
.nb,.week .when,.also a span,.day .grp a span,.pagehead .tag,.trail b{white-space:nowrap}
/* a notice, opened; the newest update on an urgent slab; a word from the team */
.pagehead .tag{display:inline-block;margin-top:16px;padding:4px 10px 3px;font-size:10.5px;letter-spacing:.2em;text-transform:uppercase;font-weight:700;color:var(--brass-hi);background:#17130f}
.notice .upd{display:block;margin-top:14px;font-size:15.5px;line-height:1.45;color:#fff}
.notice .upd b{font-weight:600;color:#ffd9c6;margin-right:6px}
.trail{max-width:560px;margin:44px auto 0;padding:0 22px;text-align:center}
.trail p{margin:8px 0 0;font-size:16.5px;color:#3d362d}
.trail b{font-weight:600;color:var(--bronze);margin-right:6px}
.folds a{color:var(--bronze);text-underline-offset:3px}
.words{max-width:560px;margin:0 auto;text-align:center}
.words h3{font-size:23px;line-height:1.2}
.words p{margin:4px 0 0;font-size:16px;color:var(--soft)}
/* a short page ends in the dark footer, not in a strip of stone beneath it */
html{background:#14110e}

/* sign-in */
.or{display:flex;align-items:center;gap:14px;max-width:560px;margin:26px auto 0;padding:0 22px;font-size:11.5px;letter-spacing:.24em;text-transform:uppercase;font-weight:600;color:var(--soft)}
.or::before,.or::after{content:"";flex:1;height:1px;background:linear-gradient(90deg,transparent,var(--brass-lo))}
.or::after{transform:scaleX(-1)}
.sheet details{margin-top:10px;background:none;box-shadow:none}
.proposal{max-width:560px;margin:22px auto 0;padding:0 22px;text-align:center;font-size:14px;color:var(--soft)}

/* spaces, a request, services, the directory */
.pair{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.sheet .ok{margin:-12px 0 22px;font-size:14.5px;font-weight:600;color:var(--bronze)}
.pick{margin:0 0 8px;padding:12px 14px;background:rgba(255,255,255,.6);box-shadow:inset 0 0 0 1.5px rgba(138,104,56,.45)}
.pick b{display:block;font-family:'Marcellus',serif;font-weight:400;font-size:20px;line-height:1.2}
.pick span{display:block;margin-top:2px;font-size:14.5px;color:var(--soft)}
.adds,.biz .links{display:flex;flex-wrap:wrap;gap:0 24px}
.adds{margin:4px 0 16px}
.adds a,.biz .links a{display:inline-flex;align-items:center;min-height:44px;font-size:12.5px;letter-spacing:.2em;text-transform:uppercase;font-weight:600;color:var(--bronze);text-underline-offset:4px;white-space:nowrap}
.biz{margin:0 12px 12px;padding:16px 18px 6px;background:#fbf9f5;box-shadow:0 1px 2px rgba(70,52,24,.2)}
.biz h3{font-size:23px;line-height:1.2;margin:0 0 4px}
.biz p{margin:0;padding:0;font-size:16.5px;color:#3d362d}
.biz .on{margin-top:8px;font-size:14.5px;font-weight:600;color:#7a5a2c}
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
    # Leo, Dec 23: the logo closes every page, then "Resident Experiences". No "181 Fremont" line
    # beneath it: the logo already says it.
    # The Residents' Club leaves the footer: the site is the whole resident experience now.
    return (f'<footer class="dark">{ask}<img class="logo" src="../img/logo-181-white.svg" alt="181 Fremont Residences">'
            '<small>Resident Experiences</small></footer>')


def page(here, body, cls=""):
    i = [s[0] for s in SCREENS].index(here)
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


def row(dow, d, title, when, sub, tag="", state="", href="event.html"):
    t = f'<span class="tag">{tag}</span><br>' if tag else ""
    kind = " w" if state.startswith("Waitlist") else " c" if state.startswith("Cancelled") else ""
    s = f'<br><span class="state{kind}">{state}</span>' if state else ""
    return (f'<a href="{href}"><div class="d cut"><b>{d}</b><span>{dow}</span></div>'
            f'<div>{t}<h3 class="cut">{title}</h3><p><span class="when">{when}</span> &middot; {sub}{s}</p></div></a>')


# ------------------------------------------------------------------ home
URGENT = ("Happening now", "Elevator K is out of service",
          "Elevator L and the service elevator are running. Please allow a few extra minutes.",
          "Since 8:40 AM &middot; Marcus")
UPDATE = '<span class="upd"><b>11:15 AM</b>The part has arrived and the repair has begun.</span>'
ALERT = '<a class="alert" href="notices.html"><b>Elevator K is out of service.</b> Elevator L is running.</a>'
# the second line is the resident's own hour: the site knows which floor is theirs
TODAYS = [("7:00 AM to noon", "Parking ramp closed for cleaning", "notices.html"),
          ("Your floor, 11:30 AM to 12:15 PM", "Fire and life safety testing", "notice.html")]
FLOORS = ("Units 70 to 67 from 10:00 to 10:45 AM. Units 66 to 62 from 10:45 to 11:30 AM. "
          "Units 61 to 57 from 11:30 AM to 12:15 PM. Units 56 to 54, and The Residents&rsquo; Club, from 12:15 to 1:00 PM.")


def doors_html():
    link = {"club": "calendar.html", "hosting": "spaces.html", "notes": "notes.html", "building": "notices.html"}
    out = ""
    for i, (k, t, s, img, op) in enumerate(DOORS):
        if k == "hosting":      # Leo, Dec 23: hosting grows into spaces, services and the directory
            t, s = "Spaces and the directory", "Reserve a room, or find a chef or a trainer already at home here."
        href = link.get(k, "#")
        if i < 2:
            out += (f'<a class="door pic" href="{href}"><img src="../img/{img}.jpg" alt="" style="object-position:{op}">'
                    f'<div class="t"><h3>{t}</h3><p>{s}</p></div></a>')
        else:
            out += f'<a class="door slab" href="{href}" style="--p:{BLEND_POS[i]}"><div class="t"><h3 class="cut">{t}</h3><p>{s}</p></div></a>'
    return out


def busy():
    """Tuesday, January 19: one thing has gone wrong and two more are planned."""
    week = (row("Tue", 19, "2 building notices", "From 7:00 AM", "Parking ramp, and fire and life safety testing.", "Building notice", href="notices.html")
            + row("Tue", 19, "Happy Hour", "5:30 PM", "The full bar, at The Residents&rsquo; Club.")
            + row("Tue", 19, "Board Meeting", "6:00 PM", "The Dining Room.")
            + row("Wed", 20, "Caf&eacute; 181", "7:00 AM", "Coffee and pastries in the South Lounge."))
    also = "".join(f'<a href="{h}"><span>{w}</span> &middot; {t}</a>' for w, t, h in TODAYS)
    return f"""
{head("index.html", True)}
<div class="hero"><img src="../img/lounge.jpg" alt="" style="object-position:62% 50%">
  <div class="say"><div class="orn"><i></i></div><h1>Welcome home</h1><p>The Club, the building and the neighborhood, in one place.</p></div></div>
<div class="wrap">
<a class="notice urgent" href="notices.html"><span class="caps">{URGENT[0]}</span><h2>{URGENT[1]}</h2><p>{URGENT[2]}</p>{UPDATE}<span class="since">{URGENT[3]}</span></a>
<div class="also"><span class="caps">Also today</span>{also}<a class="all" href="notices.html">All notices</a></div>
<section>
  <div class="lead"><div class="orn"><i></i></div><span class="caps">This week</span><h2 class="cut">At 181 Fremont</h2></div>
  <div class="week">{week}</div>
  <a class="more" href="calendar.html">The full calendar</a>
</section>
<section>
  <div class="lead"><div class="orn"><i></i></div><span class="caps">181 Fremont</span><h2 class="cut">Everything else</h2></div>
  <div class="doors">{doors_html()}</div>
</section>
</div>
{foot()}
"""


def home():
    rows = [EVENTS[0], NOTICE_ROW, EVENTS[1], EVENTS[2]]
    week = "".join(row(dow, d, t, tm, s, "Building notice" if r is NOTICE_ROW else "", href="notices.html" if r is NOTICE_ROW else "event.html")
                   for r in rows for dow, d, mo, tm, t, s in [r])
    doors = doors_html()
    return f"""
{head("index.html", True)}
<div class="hero"><img src="../img/lounge.jpg" alt="" style="object-position:62% 50%">
  <div class="say"><div class="orn"><i></i></div><h1>Welcome home</h1><p>The Club, the building and the neighborhood, in one place.</p></div></div>
<div class="wrap">
<a class="notice" href="notices.html"><span class="caps">{NOTICE[0]}</span><h2>{NOTICE[1]}</h2><p>{NOTICE[2]}</p><span class="since by">The 181 Fremont Residences Team</span></a>
<div class="also"><a class="mine" href="request.html"><span>Saturday, February 13</span> Your request for the Dining Room is approved</a></div>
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
YEAR, MONTH, TODAY, PICK = 2027, 1, 5, 19
RUNS_ON = {12, 13, 26, 27}      # the later days of a notice that runs for days: marked in the month, said once in the list


def clock(when):
    first = when.split(" to ")[0].replace("noon", "12:00 PM")
    try:
        return datetime.datetime.strptime(first, "%I:%M %p")
    except ValueError:
        return datetime.datetime.min                              # "All day" leads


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
    add(7, "10:00 AM to 2:00 PM", "Elevator L inspection", "Elevator K runs as usual.", "Building notice")
    add(12, "4:30 PM", "Book Club", "This month&rsquo;s book, and a glass of something.")
    add(19, "7:00 AM to noon", "Parking ramp closed for cleaning", "Use the Fremont Street entrance.", "Building notice")
    add(19, "10:00 AM to 1:00 PM", "Fire and life safety testing", "Alarms and strobes, floor by floor.", "Building notice")
    add(20, "Overnight, 3:00 to 5:00 AM", "Elevator fire service testing", "Both elevators rest. The service elevator runs.", "Building notice")
    add(25, "January 25 to 27", "Exterior inspection", "East side Monday, south Tuesday, west Wednesday.", "Building notice")
    add(28, "10:00 AM to noon", "Gas off for two hours", "Stoves and ovens only. Hot water and heating stay on.", "Building notice")
    add(19, "6:00 PM", "Board Meeting", "The Dining Room.")
    add(11, "January 11 to 13", "Window washing, north side", "Keep north windows closed during the day.", "Building notice")
    add(15, "6:30 PM", "A Winter Table", "Community Dinner in the Dining Room.")
    add(23, "3:00 PM", "The Dumpling Table", "A Culinary Experience, hands on.")
    for day in ev:
        ev[day].sort(key=lambda r: (not r[3], clock(r[0])))        # the building first, then by the hour
    return ev


def cal():
    ev = month_events()
    first = datetime.date(YEAR, MONTH, 1)
    lead = (first.weekday() + 1) % 7                     # the week starts on Sunday
    cells = "".join(f'<span class="dw">{d}</span>' for d in ("Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"))
    cells += "<span></span>" * lead
    for day in range(1, calendar.monthrange(YEAR, MONTH)[1] + 1):
        cls = ["c"]
        marks = ""
        if day in ev or day in RUNS_ON:                          # one mark for events, one for the building
            here = ev.get(day, [])
            marks = ('<span class="ms">' + ("<i></i>" if any(not r[3] for r in here) else "")
                     + ('<i class="n"></i>' if day in RUNS_ON or any(r[3] for r in here) else "") + "</span>")
        if day == TODAY:
            cls.append("today")
        if day == PICK:
            cls.append("sel")
        cells += f'<a class="{" ".join(cls)}" href="#">{day}{marks}</a>'
    said = [r for r in ev[PICK] if r[3]]
    picked = ""
    if said:
        picked += ('<div class="grp"><span class="caps">From the building</span>'
                   + "".join(f'<a href="{"notice.html" if title.startswith("Fire") else "notices.html"}"><span>{when}</span><b>{title}</b></a>' for when, title, sub, tag in said)
                   + "</div>")
    picked += "".join(
        f'<a href="event.html"><span class="when">{when}</span><h3 class="cut">{title}</h3><p>{sub}</p></a>'
        for when, title, sub, tag in ev[PICK] if not tag)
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
        said = [r for r in ev[day] if r[3]]
        if len(said) == 1:
            when, title, sub, tag = said[0]
            rows += row(dt.strftime("%a"), day, title, when, sub, tag, href="notices.html")
        elif said:                                               # a day's notices fold into one row
            rows += row(dt.strftime("%a"), day, f"{len(said)} building notices", "From " + said[0][0].split(" to ")[0],
                        ", and ".join(n if k == 0 else n[0].lower() + n[1:] for k, n in enumerate(r[1].split(" for ")[0] for r in said)) + ".", "Building notice", href="notices.html")
        for when, title, sub, tag in ev[day]:
            if not tag:
                rows += row(dt.strftime("%a"), day, title, when, sub)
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
    <div class="day"><div class="orn"><i></i></div><h2 class="cut">Tuesday, January 19</h2>{picked}</div>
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
  <div class="facts"><span class="nb">Friday, January 15</span><br>6:30 PM &middot; The Dining Room<br>24 seats, 9 left</div>
  <p class="l">One long table, set for the season. Three courses from the kitchen, served family style, with wine poured alongside. Come as you are, and sit next to someone new.</p>
  <div class="btns"><a class="btn" href="rsvp.html">RSVP</a><a class="btn q" href="connect.html">Save to my calendar</a></div>
</div>
<p class="fine">RSVPs close <span class="nb">Wednesday, January 13</span>. Saving is not an RSVP: it keeps the date in your calendar, and follows it if anything changes.</p>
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
  <div class="facts"><span class="nb">Friday, January 15</span><br>6:30 PM &middot; The Dining Room</div></div>
<div class="wrap"><form class="sheet slab" style="--p:-120px -520px" action="my.html">
  <span class="caps">Who is coming</span>
  <div class="seg"><span>Just myself</span><span class="on">Myself and one guest</span><span>Myself and two</span></div>
  <label class="caps" for="n">Anything the kitchen should know</label>
  <textarea id="n" autocapitalize="sentences" placeholder="Allergies, or a seat near a friend"></textarea>
  <a class="btn wide" href="my.html">Save my seats</a>
</form></div>
<p class="fine">Signed in as Unit 61B. Change your party or cancel any time under <a href="my.html">My calendar</a>.</p>
{foot()}
"""


def connect():
    return f"""
{head("my.html", False)}
<div class="pagehead"><div class="orn"><i></i></div><span class="caps">A Winter Table<br><span class="nb">Friday, January 15</span></span>
  <h1 class="cut">Save to my calendar</h1>
  <p>Connect your calendar once. After that, saving is one tap.</p></div>
<div class="wrap"><div class="sheet slab" style="--p:-380px -260px">
  <span class="caps">Which calendar do you use</span>
  <a class="btn wide" href="my.html">Apple Calendar</a>
  <a class="btn q wide" href="my.html">Google Calendar</a>
  <a class="btn q wide" href="my.html">Outlook</a>
</div></div>
<p class="fine">What you save or RSVP to appears in your calendar. If we move the date, it moves. If we cancel, it says so and then leaves.</p>
<p class="fine">Your calendar checks in on its own schedule: Apple within the hour, Google within the day.</p>
{foot()}
"""


def my():
    rows = (row("Thu", 7, "Happy Hour", "5:30 PM", "The Residents&rsquo; Club", state="Going")
            + row("Tue", 12, "Book Club", "4:30 PM", "The Residents&rsquo; Club", state="Saved &middot; no RSVP")
            + row("Fri", 15, "A Winter Table", "6:30 PM", "The Dining Room", state="Confirmed &middot; 2 seats")
            + row("Thu", 21, "An Evening of Sake", "6:00 PM", "The Residents&rsquo; Club", state="Cancelled &middot; it has left your calendar")
            + row("Fri", 22, "The Board Room", "10:00 AM to noon", "Your request", state="Requested", href="request.html")
            + row("Sat", 23, "The Dumpling Table", "3:00 PM", "The Residents&rsquo; Club", state="Waitlist &middot; second in line"))
    feb = row("Sat", 13, "The Dining Room and South Lounge Bar", "6:00 PM to 10:00 PM", "Your request", state="Approved", href="request.html")
    return f"""
{ALERT}
{head("my.html", False)}
<div class="pagehead"><div class="orn"><i></i></div><span class="caps">Unit 61B</span>
  <h1 class="cut">My calendar</h1></div>
<div class="wrap"><div class="week" style="margin-top:22px">{rows}</div>
  <div class="wk">February</div><div class="week">{feb}</div></div>
<p class="fine">Tap any entry to change your party, cancel, or take it off your calendar.</p>
<div class="pocket"><div class="orn"><i></i></div><h2 class="cut">Your phone follows this page</h2>
  <p>Connected to Apple Calendar. Whatever is listed here is in your calendar, and stays current on its own.</p>
  <a class="btn q" href="connect.html">Connect another calendar</a></div>
<div class="thisphone"><div class="orn"><i></i></div><h2 class="cut">This phone remembers you</h2>
  <p>It signs you in with your face or fingerprint, and stays signed in while you keep visiting.</p></div>
<p class="fine"><a href="welcome.html">Sign out</a> &middot; <a href="signin.html">Forget this phone</a></p>
{foot()}
"""


def notes():
    pins = [
        ("Going to Book Club on Tuesday and bringing an extra copy. Anyone still need the book?", "Unit 61B", "3 hands up", True),
        ("Thinking of a walk to the Ferry Building on Saturday morning, around nine. Company welcome.", "Unit 58A", "5 hands up", False),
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
  <label class="caps" for="p">Your note, pinned as Unit 61B</label>
  <textarea id="p" autocapitalize="sentences" placeholder="Who is in?"></textarea>
  <a class="btn wide" href="#">Pin it</a>
</form></div>
<p class="fine">Every note is signed, and each one quietly comes down after three days.</p>
{foot()}
"""


def notices():
    n = "notices.html"
    today = (row("Tue", 19, "Parking ramp closed for cleaning", "7:00 AM to noon", "Use the Fremont Street entrance.", href=n)
             + row("Tue", 19, "Fire and life safety testing", "10:00 AM to 1:00 PM", "Alarms and strobes, floor by floor.",
                   "New date", 'Unit 61B &middot; <span class="nb">11:30 AM to 12:15 PM</span>', href="notice.html"))
    tonight = row("Wed", 20, "Elevator fire service testing", "3:00 to 5:00 AM",
                  "Both elevators rest. The service elevator runs: press its call button on your floor.", href=n)
    later = (row("Mon", 25, "Exterior inspection", "January 25 to 27", "East side Monday, south Tuesday, west Wednesday. Close your blinds for privacy.",
                 state="Letter attached", href=n)
             + row("Thu", 28, "Gas off for two hours", "10:00 AM to noon", "Stoves and ovens only. Hot water and heating stay on.",
                   state="We will say here when it is back", href=n))
    return f"""
{head("notices.html", False)}
<div class="pagehead"><div class="orn"><i></i></div><span class="caps">From the building</span>
  <h1 class="cut">Notices</h1></div>
<div class="wrap">
  <div class="notice urgent flat"><span class="caps">{URGENT[0]}</span><h2>{URGENT[1]}</h2><p>{URGENT[2]}</p>{UPDATE}<span class="since">{URGENT[3]}</span></div>
  <div class="sec"><div class="orn"><i></i></div><span class="caps">Today<br><span class="nb">Tuesday, January 19</span></span></div>
  <div class="week">{today}</div>
  <div class="sec"><div class="orn"><i></i></div><span class="caps">Tonight</span></div>
  <div class="week">{tonight}</div>
  <div class="sec"><div class="orn"><i></i></div><span class="caps">Coming up</span></div>
  <div class="week">{later}</div>
  <div class="sec"><div class="orn"><i></i></div><span class="caps">A word from the team</span></div>
  <div class="words"><h3 class="cut">Tissues and napkins at the Club</h3>
    <p>They are yours to use. Kindly leave the boxes where they are, for the next neighbor.</p></div>
</div>
<p class="fine">Each dated notice also sits on its day in the <a href="calendar.html">calendar</a>, and comes down when it is over.</p>
{foot(True)}
"""


def notice_page():
    """One notice, opened: the fullest of the real ones, the yearly fire and life safety test."""
    folds = (
        ("Every floor&rsquo;s hour", FLOORS),
        ("Coming into your home", "The testers need a moment in every home. Someone from our team unlocks your door before your "
                                  "floor&rsquo;s hour, stays with the testers throughout, and locks up after. Your keys never leave our hands."),
        ("The full letter", '<a href="#">Fire and life safety testing, <span class="nb">January 19</span></a>, one page.'))
    out = "".join(f'<details style="--p:{BLEND_POS[i + 1]}"><summary class="cut">{t}</summary><p>{b}</p></details>' for i, (t, b) in enumerate(folds))
    quiet = row("Tue", 19, "Coffee at The Residents&rsquo; Club", "10:00 AM to 12:15 PM", "Drip coffee and light bites, away from the noise.")
    return f"""
{ALERT}
{head("notices.html", False)}
<div class="pagehead"><div class="orn"><i></i></div><span class="caps">From the building</span>
  <h1 class="cut">Fire and life safety testing</h1>
  <div class="facts"><span class="nb">Tuesday, January 19</span><br><span class="nb">10:00 AM to 1:00 PM</span></div>
  <span class="tag">New date &middot; it was January 6</span>
  <p>The yearly test of the alarms, strobes and fire doors, floor by floor from the top down.</p></div>
<div class="wrap">
  <div class="notice flat"><span class="caps">Your home &middot; Unit 61B</span><h2>11:30 AM to 12:15 PM</h2>
    <p>Alarms and strobes for the whole 45 minutes. Being out for that hour is the easy way through it.</p></div>
</div>
<div class="btns" style="margin-top:24px"><a class="btn q" href="connect.html">Save to my calendar</a></div>
<p class="fine">If the date moves again, it moves in your calendar too.</p>
<div class="wrap"><section>
  <div class="lead"><div class="orn"><i></i></div><span class="caps">A quiet place meanwhile</span></div>
  <div class="week">{quiet}</div>
</section></div>
<div class="folds" style="margin-top:30px">{out}</div>
<div class="trail"><div class="orn"><i></i></div><span class="caps">What has changed</span>
  <p><b>January 14</b>Each floor&rsquo;s hour is in.</p>
  <p><b>January 8</b>New date: <span class="nb">Tuesday, January 19</span>.</p></div>
<p class="fine">Graham, for The 181 Fremont Residences Team</p>
{foot(True)}
"""


def hosting():
    folds = "".join(f'<details style="--p:{BLEND_POS[i]}"><summary class="cut">{t}</summary><p>{b}</p></details>' for i, (t, b) in enumerate(FOLDS))
    return f"""
{head("spaces.html", True)}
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


# ------------------------------------------------------------------ spaces, services, the directory
# Leo, Dec 23: "the next natural addition": an elegant way to request spaces (Board Room, Dining
# Room, South Lounge Bar, East Lounge) and services, and a directory of approved businesses with a
# certificate of insurance on file (chefs, trainers and so on). Drawn from what the live site
# already holds: the hosting page's terms and fees, and /spaces, which shows the room and the
# hours and never whose evening it is. Every business named here is invented.
# Ruled the same day: every request is "Requested" until a leader approves it; the resident hears
# on the site and by email, both; only leaders approve and keep the directory; services stand by
# until 2027, so that page is out of the menu; checks go to "the front desk", because residents
# know the people and the places, not the roles; and the tone is a host's, never an order.
ROOMS = [
    ("dining", "The Dining Room", "A long table, set for twelve.", "50% 70%"),
    ("bar", "The South Lounge Bar", "The marble bar, and the terrace beyond its doors.", "50% 60%"),
    ("lounge", "The East Lounge", "Sofas by the stone wall, for a quiet gathering.", "82% 50%"),
]
BUSINESSES = [
    ("Private chef", "Alder &amp; Rye Kitchen", "Seated dinners for up to twenty, cooked here.", "August 2027", "(415) 555-0142"),
    ("Caterer", "Juniper Lane Catering", "Receptions and buffets, with their own staff.", "April 2027", "(415) 555-0117"),
    ("Personal trainer", "Kestrel Strength", "One to one sessions, mornings and evenings.", "February 2027", "(415) 555-0163"),
    ("Florist", "Tidewater Florals", "Table flowers, delivered and set the same day.", "June 2027", "(415) 555-0128"),
]


def slab_door(i, href, t, s):
    return f'<a class="door slab" href="{href}" style="--p:{BLEND_POS[i]}"><div class="t"><h3 class="cut">{t}</h3><p>{s}</p></div></a>'


def spaces():
    pics = "".join(
        f'<a class="door pic" href="reserve.html"><img src="../img/{k}.jpg" alt="" style="object-position:{op}">'
        f'<div class="t"><h3>{t}</h3><p>{s}</p></div></a>' for k, t, s, op in ROOMS)
    rooms = pics + slab_door(2, "reserve.html", "The Board Room", "For a meeting or a call, with the door closed.") \
        + slab_door(3, "hosting.html", "A private occasion", "The Dining Room and the bar together, for up to fifty guests.")
    taken = "".join(
        f'<a href="#"><div class="d cut"><b>{d}</b><span>{dow}</span></div><div><h3 class="cut">{room}</h3>'
        f'<p><span class="when">{hrs}</span></p></div></a>'
        for dow, d, room, hrs in (("Wed", 20, "The Board Room", "2:00 PM to 5:00 PM"), ("Sun", 24, "The Dining Room", "6:00 PM to 9:00 PM"),
                                  ("Sat", 30, "The Dining Room", "5:00 PM to 9:00 PM")))
    return f"""
{head("spaces.html", False)}
<div class="pagehead"><div class="orn"><i></i></div><span class="caps">The Residents&rsquo; Club</span>
  <h1 class="cut">Reserve a space</h1>
  <p>A room that is free is yours to walk into. Reserve one when you would like it kept for you.</p></div>
<div class="wrap">
<section style="padding-top:30px"><div class="doors">{rooms}</div></section>
<section>
  <div class="lead"><div class="orn"><i></i></div><span class="caps">Already spoken for</span></div>
  <div class="week">{taken}</div>
</section>
</div>
<p class="fine">Only the room and its hours are shown. Whose evening it is stays private.</p>
<div class="pocket"><div class="orn"><i></i></div><h2 class="cut">The directory</h2>
  <p>Chefs, trainers and others who are already at home in the building.</p>
  <a class="btn q" href="directory.html">Open the directory</a></div>
{foot(True)}
"""


def reserve():
    return f"""
{head("spaces.html", False)}
<div class="pagehead"><div class="orn"><i></i></div><span class="caps">Reserve a space</span>
  <h1 class="cut">The Dining Room</h1>
  <p>Choose the day and the hours, and you will hear from us within one business day.</p></div>
<div class="wrap"><form class="sheet slab" style="--p:-300px -180px" action="request.html">
  <label class="caps" for="d">The day</label>
  <input id="d" value="Saturday, February 13">
  <p class="ok">Free all day, so far.</p>
  <div class="pair"><div><label class="caps" for="a">From</label><input id="a" value="6:00 PM"></div>
    <div><label class="caps" for="b">Until</label><input id="b" value="10:00 PM"></div></div>
  <label class="caps" for="g">How many of you</label>
  <input id="g" inputmode="numeric" value="12">
  <span class="caps">The room</span>
  <div class="seg"><span>The Dining Room</span><span class="on">With the South Lounge Bar</span></div>
  <span class="caps">Is anyone coming in to help</span>
  <div class="seg"><span>No, just us</span><span class="on">Yes</span></div>
  <div class="pick"><b>Alder &amp; Rye Kitchen</b><span>Private chef &middot; cleared to come up</span></div>
  <div class="pick"><b>Fogline Bar Service</b><span>New here &middot; we will write to them</span></div>
  <div class="adds"><a href="directory.html">Add from the directory</a><a href="#">Add someone new</a></div>
  <label class="caps" for="n">Anything else</label>
  <textarea id="n" autocapitalize="sentences" placeholder="The occasion, in a few words"></textarea>
  <a class="btn wide" href="request.html">Send my request</a>
</form></div>
<p class="fine">Signed in as Unit 61B. Each request is approved by a member of our team, and the answer reaches you here and by email.</p>
{foot()}
"""


def request_page():
    """A request, followed: what is held, what waits on the resident, and who is cleared to come up."""
    folds = (
        ("The day before", 'Your guest list, names only, by <span class="nb">Friday, February 12</span>, so the lobby can welcome each guest. <a href="#">Add the names</a>.'),
        ("On the day", "Your chef and bartenders are welcome from 4:00 PM, with two hours after to pack down. "
                       "There is a short walkthrough to sign before they arrive and once they have left."),
        ("Change or cancel", 'Plans change. Write to us, or <a href="#">release the date</a> here, whenever suits you.'))
    out = "".join(f'<details style="--p:{BLEND_POS[i + 2]}"><summary class="cut">{t}</summary><p>{b}</p></details>' for i, (t, b) in enumerate(folds))
    return f"""
{head("spaces.html", False)}
<div class="pagehead"><div class="orn"><i></i></div><span class="caps">Your request</span>
  <h1 class="cut">The Dining Room and South Lounge Bar</h1>
  <div class="facts"><span class="nb">Saturday, February 13</span><br><span class="nb">6:00 PM to 10:00 PM</span><br>12 guests</div>
  <span class="tag">Approved</span></div>
<div class="wrap">
  <div class="notice flat"><span class="caps">Before the evening</span><h2>The agreement and two checks</h2>
    <p>By <span class="nb">Saturday, February 6</span>, if you would. The checks may be left at the front desk.</p></div>
</div>
<div class="btns" style="margin-top:24px"><a class="btn" href="#">Read the agreement</a><a class="btn q" href="connect.html">Save to my calendar</a></div>
<div class="wrap"><section>
  <div class="lead"><div class="orn"><i></i></div><span class="caps">Coming in to help</span></div>
  <div class="words"><h3 class="cut">Alder &amp; Rye Kitchen</h3><p>Private chef. Cleared to come up.</p></div>
  <div class="words" style="margin-top:18px"><h3 class="cut">Fogline Bar Service</h3><p>New to the building. We have written to them for their insurance, so you do not have to.</p></div>
</section></div>
<div class="folds" style="margin-top:34px">{out}</div>
<div class="trail"><div class="orn"><i></i></div><span class="caps">So far</span>
  <p><b>January 20</b>Approved by Priya.</p>
  <p><b>January 19</b>Requested.</p></div>
<p class="fine">Your neighbors see only that the rooms are spoken for.</p>
{foot(True)}
"""


def services():
    folds = (
        ("An attendant", "Someone of ours on hand through your event. $51 an hour, four hours at least."),
        ("The loading dock", "Held for a delivery, a mover, or a vendor&rsquo;s vehicle. Tell us the vehicle and the hour."),
        ("A later evening", "The Residents&rsquo; Club past 10:00 PM. $250."),
        ("Cleanup overnight", "The room reset by morning. $204."),
        ("Music in the room", "Through the house system. Send a playlist ahead, and our team runs it for you."))
    out = "".join(f'<details style="--p:{BLEND_POS[i]}"><summary class="cut">{t}</summary><p>{b}</p></details>' for i, (t, b) in enumerate(folds))
    return f"""
{head("services.html", False)}
<div class="pagehead"><div class="orn"><i></i></div><span class="caps">Resident Experiences</span>
  <h1 class="cut">Services</h1>
  <p>Tell us what you need and when. You hear the cost before anything is set.</p></div>
<div class="folds" style="margin-top:28px">{out}</div>
<div class="wrap"><form class="sheet slab" style="--p:-460px -80px" action="#">
  <label class="caps" for="w">What can we arrange</label>
  <textarea id="w" autocapitalize="sentences" placeholder="The loading dock for a furniture delivery"></textarea>
  <label class="caps" for="t">When</label>
  <input id="t" value="Thursday, January 21">
  <a class="btn wide" href="#">Send my request</a>
</form></div>
<p class="fine">Signed in as Unit 61B. We answer within one business day.</p>
{foot(True)}
"""


def directory():
    # Leo, Dec 23: no row of buttons up top, and no marble behind the words. Each kind is a fold,
    # the same fold the rest of the site uses, and inside it every business is its own plain card.
    groups = (("Chefs and caterers", ("Private chef", "Caterer")), ("Trainers", ("Personal trainer",)), ("Florists", ("Florist",)))
    cards = "".join(
        f'<details{" open" if n == 0 else ""} style="--p:{BLEND_POS[n]}"><summary class="cut">{title}</summary>' + "".join(
            f'<div class="biz"><h3 class="cut">{name}</h3><p>{kind + ". " if len(kinds) > 1 else ""}{line}</p>'
            f'<div class="on">Insurance on file through <span class="nb">{thru}</span></div>'
            f'<div class="links"><a href="#">{tel}</a><a href="#">Website</a></div></div>'
            for kind, name, line, thru, tel in BUSINESSES if kind in kinds) + '</details>'
        for n, (title, kinds) in enumerate(groups))
    return f"""
{head("directory.html", False)}
<div class="pagehead"><div class="orn"><i></i></div><span class="caps">Resident Experiences</span>
  <h1 class="cut">The directory</h1>
  <p>Chefs, trainers and others who are already at home in the building. Their insurance is on file with us, so there is no paperwork between you and your evening.</p></div>
<div class="folds" style="margin-top:28px">{cards}</div>
<div class="pocket"><div class="orn"><i></i></div><h2 class="cut">Someone not listed</h2>
  <p>Introduce them, and we arrange the insurance with them directly. Once it is on file, they join this page.</p>
  <a class="btn q" href="#">Introduce someone</a></div>
<p class="fine">Everyone here has their insurance in order with the building. Whom you invite, and what you arrange together, is entirely yours.</p>
{foot(True)}
"""


def qr_svg(text):
    """The square on the card, drawn by the site's own QR maker."""
    import qrcode
    q = qrcode.QRCode(border=0, box_size=1, error_correction=qrcode.constants.ERROR_CORRECT_M)
    q.add_data(text)
    q.make(fit=True)
    m = q.get_matrix()
    n = len(m)
    d = "".join(f"M{x} {y}h1v1h-1z" for y, r in enumerate(m) for x, on in enumerate(r) if on)
    return f'<svg viewBox="-1 -1 {n + 2} {n + 2}" role="img" aria-label="The square on the card"><path d="{d}" fill="#17130f"/></svg>'


FACE = ('<svg class="glyph" viewBox="0 0 64 64" fill="none" stroke="#a67c36" stroke-width="2.4" stroke-linecap="round">'
        '<path d="M8 20v-6a6 6 0 0 1 6-6h6M44 8h6a6 6 0 0 1 6 6v6M56 44v6a6 6 0 0 1-6 6h-6M20 56h-6a6 6 0 0 1-6-6v-6"/>'
        '<path d="M23 25v5M41 25v5M32 25v10l-3 2M23 42c5 5 13 5 18 0"/></svg>')


def card():
    return f"""
{head("signin.html", False)}
<div class="pagehead"><div class="orn"><i></i></div><span class="caps">Step one</span>
  <h1 class="cut">The card</h1>
  <p>The card from Resident Experiences, now with a square on it.</p></div>
<div class="cardwrap">
  <div class="rcard"><span class="wm">181 FREMONT</span><small>The Residents&rsquo; Club</small><span class="line">Your key to 181residents.com</span></div>
  <div class="rcard back">{qr_svg("https://181residents.com/signin")}
    <div><p>Point your camera here, and this phone signs in.</p><b>XXXX-XXXX</b></div></div>
</div>
<div class="steps"><p>No typing. The square holds the same code that is printed beside it, so a lost card is replaced at the front desk exactly as it is today, and the old one stops working.</p></div>
<p class="proposal">The square shown is a sample.</p>
{foot()}
"""


def signin():
    return f"""
{head("signin.html", False)}
<div class="pagehead"><div class="orn"><i></i></div><span class="caps">Residents</span>
  <h1 class="cut">Sign in</h1>
  <p>Once on this phone, and it remembers you.</p></div>
<div class="wrap"><form class="sheet slab" style="--p:-460px -80px" action="remember.html">
  <label class="caps" for="c">Resident code</label>
  <input class="code" id="c" type="text" autocomplete="off" autocapitalize="characters" spellcheck="false" placeholder="XXXX-XXXX">
  <a class="btn wide" href="remember.html">Sign in</a>
</form></div>
<p class="fine">Have your card? Point your camera at the square on it instead, and skip the typing.</p>
<p class="fine">No card, or lost it? The front desk can hand you a fresh one any hour of the day.</p>
{foot()}
"""


def remember():
    return f"""
{head("signin.html", False)}
<div class="pagehead"><div class="orn"><i></i></div><span class="caps">Welcome, Unit 61B</span>
  <h1 class="cut">Remember this phone?</h1>
  <p>Next time, sign in with your face or fingerprint. No code.</p></div>
<div class="wrap"><div class="sheet slab" style="--p:-300px -180px">{FACE}
  <a class="btn wide" href="my.html">Yes, remember this phone</a>
  <a class="btn q wide" href="my.html">Not now</a>
</div></div>
<p class="fine">Your face or fingerprint never leaves your phone. We keep only a key your phone makes for this site, and nothing is shared with anyone else.</p>
{foot()}
"""


def welcome():
    return f"""
{head("signin.html", False)}
<div class="pagehead"><div class="orn"><i></i></div><span class="caps">181 Fremont</span>
  <h1 class="cut">Welcome back</h1></div>
<div class="wrap"><div class="sheet slab" style="--p:-120px -520px">{FACE}
  <a class="btn wide" href="my.html">Sign in</a>
</div></div>
<p class="fine"><a href="signin.html">Use my resident code instead</a></p>
<p class="fine">Most days you will not see this page at all. While you keep visiting, this phone stays signed in.</p>
{foot()}
"""


# ------------------------------------------------------------------ the cover
def cover():
    def phones(group):
        return "".join(
            f'<figure><div class="phone"><iframe src="blend/{f}" title="{t}" loading="lazy"></iframe></div>'
            f'<figcaption><b>{t}</b><span>{line}</span><a href="blend/{f}">Open it</a></figcaption></figure>'
            for f, t, line, g in SCREENS if g == group)

    def desk(f, t, folder="admin"):
        return (f'<div class="desk"><iframe src="{folder}/{f}" title="{t}" loading="lazy"></iframe></div>'
                f'<p><a href="{folder}/{f}">Open {t}</a></p>')

    # Leo, Dec 23: the real calendar and the happy hour tracker in the new look (build_live.py draws them)
    real = "".join(
        f'<figure><div class="phone"><iframe src="live/{f}" title="{t}" loading="lazy"></iframe></div>'
        f'<figcaption><b>{t}</b><span>{line}</span><a href="live/{f}">Open it</a></figcaption></figure>'
        for f, t, line in (("index.html", "Home", "What is coming up, straight from the live calendar."),
                           ("calendar.html", "Calendar", "Every month the live site shows. Tap a day and it opens."),
                           ("next.html", "An event", "The live site&rsquo;s own words and its own picture."),
                           ("my.html", "My calendar", "A sample resident, holding real events."),
                           ("neighborhood.html", "The neighborhood", "Begun from the Black Book: the tables the front desk already keeps.")))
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
.desk + p{{margin-top:12px;margin-bottom:8px}}
.paperf{{height:auto;aspect-ratio:8.5/12.9;border-radius:4px;overflow:hidden;background:#d9d6d0;box-shadow:0 0 0 1px #cfcac2,0 30px 50px -28px rgba(0,0,0,.45)}}
figure.sheetf{{width:400px}}
footer{{padding-top:44px;padding-bottom:60px;color:#6b6761;font-size:15px}}
</style>
</head>
<body>
<header>
  <h1>181residents.com 2.0: the look, built out</h1>
  <p>Limestone and brass, carried through the resident side, and a staff side that looks like software.
  Each phone scrolls. Sample content throughout, and nothing here is published.</p>
</header>
<section><h2>Walk around 2.0</h2>
  <p>The whole of 2.0 in two walks, and every link stays inside its walk.
  <a href="live/index.html">Start on the resident side</a>, or <a href="live-admin/index.html">start on the staff side</a>.
  The events are the real calendar and the neighborhood is the real Black Book. The residents, the notices,
  the requests and the bar&rsquo;s numbers are samples, and the screens stand on Tuesday, January 5.</p>
  <div class="row">{real}</div>
  {desk("index.html", "the dashboard", "live-admin")}
  {desk("edit-next.html", "a real event, in the editor", "live-admin")}
  {desk("neighborhood.html", "the neighborhood, staff side", "live-admin")}
  {desk("residents.html", "the roster", "live-admin")}
  {desk("bar.html", "the happy hour tracker", "live-admin")}</section>
<section><h2>For residents</h2>
  <p>From here down, the first drawings, each screen on its own with sample content throughout.</p>
  <div class="row">{phones("res")}</div></section>
<section><h2>Spaces, services and the directory</h2>
  <p>The next addition. One short request for any room, help chosen from a directory of businesses whose insurance
  is already on file, and a staff side that shows what waits on whom. Every business named here is invented.</p>
  <div class="row">{phones("ask")}</div>
  {desk("requests.html", "the requests list")}
  {desk("request.html", "a request, opened")}
  {desk("directory.html", "the directory, staff side")}</section>
<section><h2>Signing in</h2>
  <p>Three steps, all our own: no outside company, no tracking. The resident code stays as the way in when all else fails.</p>
  <div class="row">{phones("in")}</div></section>
<section><h2>For staff</h2>
  <p>Not in the resident look on purpose: plain, dense and quick, the way working software is.</p>
  {desk("notice.html", "the notice form")}
  {desk("notice-up.html", "a notice that is up")}
  {desk("notices.html", "the notices list")}
  {desk("staff.html", "the staff list")}
  {desk("event.html", "the event editor")}
  {desk("events.html", "the events list")}</section>
<section><h2>On paper</h2>
  <p>One letter page, 8.5 by 11, made from the notice or the event itself. Read standing, a few feet away:
  one title, the day and hours, one sentence, and a square that leads to the page that stays current.</p>
  <div class="row">{"".join(
      f'<figure class="sheetf"><div class="paperf"><iframe src="sheets/{f}" title="{t}" loading="lazy"></iframe></div>'
      f'<figcaption><b>{t}</b><span>{line}</span><a href="sheets/{f}">Open it</a></figcaption></figure>'
      for f, t, line in (("notice.html", "A notice", "Every floor's hour, since paper cannot know who is reading."),
                         ("urgent.html", "An urgent notice", "Told apart by its color and the bar across the top."),
                         ("event.html", "An event", "The photograph leads, and the square leads to the RSVP.")))}</div></section>
<footer>The first three looks are kept at <a href="looks.html">looks.html</a>.
The Building is an example of where the site could grow, not a feature that exists.</footer>
</body>
</html>
"""


BUILD = {"index.html": (home, "home"), "busy.html": (busy, "home"), "card.html": (card, ""),
         "remember.html": (remember, ""), "connect.html": (connect, ""), "welcome.html": (welcome, ""), "calendar.html": (cal, ""), "event.html": (event, "info"),
         "rsvp.html": (rsvp, ""), "my.html": (my, ""), "notes.html": (notes, ""),
         "notices.html": (notices, ""), "notice.html": (notice_page, ""), "hosting.html": (hosting, "info"), "signin.html": (signin, ""),
         "spaces.html": (spaces, ""), "reserve.html": (reserve, ""), "request.html": (request_page, ""),
         "services.html": (services, ""), "directory.html": (directory, "")}

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name, (fn, cls) in BUILD.items():
        with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(page(name, fn(), cls))
    with open(os.path.join(HERE, "index.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(cover())
    print("built the cover and", len(BUILD), "resident screens")
