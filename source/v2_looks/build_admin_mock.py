#!/usr/bin/env python3
"""181residents.com 2.0, the staff side. MOCKUPS.

Leo, Dec 23: the back end should look more like software, it need not share
the resident look, and the event form is too clunky. Six screens:

  admin/events.html   the events list
  admin/event.html    the event editor
  admin/notices.html  the notices list
  admin/notice.html   the notice form
  admin/notice-up.html  a notice that is up: updates, a new date, each floor's hour
  admin/staff.html    the staff list, under Settings

The staff list. Leo, Dec 23: access to this side must be managed from within
the site, ready for the day he leaves. The live site already has this list
(Settings, Team, since Nov 28: owner, staff, desk, two owners always) but it
was never started. His rulings for 2.0, drawn here:
  Three levels, each holding everything the one below it holds: Staff (sees
  events and the calendar, and looks after residents and RSVPs), Leader
  (also creates, edits and removes events, and posts and takes down
  notices), Admin (also keeps this list and the settings). Desk is gone; it
  was redundant. Any leader may be asked to edit or take down an event when
  someone is away, which is why the navigation has to be plain.
  First names. It is a small team on a first-name basis, so the list holds
  names, not positions, and a notice is signed either with the poster's own
  name or as "The 181 Fremont Residences Team", their choice on the form.
Sample names throughout; nobody here is a real person.

Spaces, services and the directory. Leo, Dec 23: the next addition is an
elegant way to request spaces and services, and a directory of approved
businesses with a certificate of insurance on file. Three more screens:
  admin/requests.html   what residents have asked for, and who each waits on
  admin/request.html    one request: the day in the building, who is coming
                        in to help, what is still owed, and the answer
  admin/directory.html  the businesses and their certificates
The directory looks after itself, so it never rests on one person: a
listing steps back from residents the day its certificate runs out and
returns the day the new one is added. Requests take the place of typing a
reservation into 181 Spaces by hand, though that stays possible. Every
business named is invented. Not ruled yet, drawn as a proposal.

Notices, ruled Dec 23: any leader may post one, so it has its own short form
and its own page. A notice is planned or urgent, may come down on its own,
and one at a time may be featured on the home screen (an urgent one takes
that place without asking). The form shows the notice as residents will see
it, and says what else is up that day so the poster knows where it will sit.
Any leader may take any notice down, so nothing waits on whoever wrote it.

Leo's own notices, Dec 23: the thirteen emails the building posted from August
to December. Drawn here from them. The form stays short, and what only some
notices need waits behind switches: more than one day, an hour for each
floor, a longer word, a letter, an event to point to. "What still works" has
its own line, because every real notice said it in bold. A third kind, a
word from the team, for a courtesy reminder (the Holiday Fund stays off the
site, Leo, Dec 23: a matter of personal choice). A notice
that is up takes updates and can be moved to a new date, so one story stays
one notice instead of three emails' worth. All clear says it is back, then
takes the notice down. And since the email and the elevator posting still
go out the way they do now, the notice hands over the same words for the
email and a printed sheet for the elevator, so nothing is typed twice.

What changed in the editor, against the live one: the fields are the same,
but they are grouped by the question they answer (what, when, RSVP, the
words, options) instead of running in one long column; long rows of pills
became a menu or a short switch; the grey help paragraphs went behind an "i"
by each label; Save and Publish stay in reach at the top; and a rail on the
right shows the event as residents will see it and what is still missing.

System fonts, so it reads as a tool. No scripts: the "i" notes are plain
HTML. Sample content. Nothing here is published.

Run: python build_admin_mock.py
"""
import os

from build_blend import qr_svg

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "admin")

NAV = [("Dashboard", "#"), ("Events", "events.html"), ("Calendar", "#"), ("Notices", "notices.html"),
       ("Residents", "#"), ("Services", "requests.html"), ("Operations", "#"), ("Developer", "#"), ("Settings", "staff.html")]

CSS = r"""
*{box-sizing:border-box}
:root{--bg:#f4f5f7;--panel:#fff;--line:#e2e5ea;--line-2:#cfd4dc;--text:#1b2330;--mute:#647084;--side:#141a22;--side-2:#1f2732;
  --accent:#2c5c8f;--accent-soft:#e8f0f8;--ok:#1d7a4c;--ok-soft:#e6f4ec;--warn:#946200;--warn-soft:#fbf1d9;--danger:#b3261e}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--text);font:14px/1.45 "Segoe UI",system-ui,-apple-system,Roboto,"Helvetica Neue",Arial,sans-serif}
a{color:var(--accent);text-decoration:none}
button,input,select,textarea{font:inherit;color:inherit}
.mock{display:flex;gap:6px 18px;flex-wrap:wrap;justify-content:center;background:#1b3a6b;color:#fff;font:600 11.5px/1.3 Arial,sans-serif;letter-spacing:.12em;text-transform:uppercase;padding:7px 12px}
.mock a{color:#cfe0ff;text-decoration:underline;text-underline-offset:3px}
.app{display:grid;grid-template-columns:224px minmax(0,1fr);min-height:calc(100vh - 30px)}

/* the side */
.side{background:var(--side);color:#c9d1dc;padding:18px 12px;display:flex;flex-direction:column;gap:2px}
.brand{padding:4px 10px 18px}
.brand b{display:block;color:#fff;font-size:15px;font-weight:600;letter-spacing:.02em}
.brand span{font-size:12px;color:#8a96a8}
.side a{display:flex;align-items:center;justify-content:space-between;min-height:40px;padding:0 10px;border-radius:6px;color:#c9d1dc;font-weight:500}
.side a.on{background:var(--side-2);color:#fff;box-shadow:inset 3px 0 0 #7fb0e0}
.side a em{font-style:normal;font-size:10.5px;font-weight:600;letter-spacing:.06em;text-transform:uppercase;color:#141a22;background:#9cc3ea;border-radius:10px;padding:1px 7px}
.side .who{margin-top:auto;padding:14px 10px 2px;border-top:1px solid #2a3340;font-size:12.5px;color:#8a96a8}
.side .who b{display:block;color:#dfe5ec;font-weight:500}

/* the top of the work area */
.main{min-width:0}
.bar{position:sticky;top:0;z-index:5;display:flex;align-items:center;gap:12px;flex-wrap:wrap;padding:12px 24px;background:rgba(255,255,255,.96);border-bottom:1px solid var(--line)}
.crumb{color:var(--mute)}
.crumb b{color:var(--text);font-weight:600}
.grow{flex:1}
.chip{display:inline-flex;align-items:center;gap:6px;height:24px;padding:0 9px;border-radius:12px;font-size:12px;font-weight:600}
.chip::before{content:"";width:6px;height:6px;border-radius:50%;background:currentColor}
.chip.draft{background:var(--warn-soft);color:var(--warn)}
.chip.live{background:var(--ok-soft);color:var(--ok)}
.chip.soon{background:var(--accent-soft);color:var(--accent)}
.chip.urgent{background:#fbe9e7;color:var(--danger)}
.chip.plain{background:#eef0f3;color:#4a5567}
.chip.plain::before{display:none}
.b{display:inline-flex;align-items:center;justify-content:center;min-height:40px;padding:0 16px;border-radius:6px;border:1px solid var(--line-2);background:#fff;font-weight:600;color:var(--text);cursor:pointer}
.b.pri{background:var(--accent);border-color:var(--accent);color:#fff}
.b.quiet{border-color:transparent;color:var(--mute)}
.body{padding:22px 24px 60px;max-width:1240px}

/* the list */
.h{display:flex;align-items:center;gap:12px;flex-wrap:wrap;margin-bottom:16px}
.h h1{margin:0;font-size:22px;font-weight:600}
.tabs{display:flex;gap:4px;border-bottom:1px solid var(--line);margin-bottom:0}
.tabs a{display:inline-flex;align-items:center;gap:7px;min-height:40px;padding:0 12px;color:var(--mute);font-weight:600;border-bottom:2px solid transparent;margin-bottom:-1px}
.tabs a.on{color:var(--text);border-color:var(--accent)}
.tabs a span{font-weight:500;color:var(--mute)}
.search{min-height:40px;width:260px;max-width:100%;padding:0 12px;border:1px solid var(--line-2);border-radius:6px;background:#fff}
.tablewrap{background:var(--panel);border:1px solid var(--line);border-top:0;border-radius:0 0 8px 8px;overflow-x:auto}
table{width:100%;border-collapse:collapse;min-width:720px}
th{padding:10px 12px;text-align:left;font-size:12px;font-weight:600;color:var(--mute);background:#fafbfc;border-bottom:1px solid var(--line);white-space:nowrap}
td{padding:0 12px;height:52px;border-bottom:1px solid var(--line);white-space:nowrap}
tr:last-child td{border-bottom:0}
tbody tr:hover{background:#f8fafc}
td.t a{color:var(--text);font-weight:600}
td.t small{display:block;font-size:12px;color:var(--mute);font-weight:400}
td.n{font-variant-numeric:tabular-nums}
.meter{display:inline-block;vertical-align:middle;width:64px;height:6px;margin-left:10px;border-radius:3px;background:var(--line);overflow:hidden}
.meter i{display:block;height:100%;background:var(--accent)}

/* the editor */
.cols{display:grid;grid-template-columns:minmax(0,1fr) 340px;gap:20px;align-items:start}
.title{width:100%;margin:0 0 16px;padding:6px 0;border:0;border-bottom:1px solid transparent;background:none;font-size:26px;font-weight:600}
.title:focus{outline:0;border-color:var(--accent)}
.card{background:var(--panel);border:1px solid var(--line);border-radius:8px;margin-bottom:16px}
.card > h2{margin:0;padding:13px 18px;border-bottom:1px solid var(--line);font-size:13px;font-weight:600;letter-spacing:.02em}
.card > h2 span{font-weight:400;color:var(--mute);margin-left:8px}
.f{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:14px 16px;padding:16px 18px 18px}
.c3{grid-column:span 3}.c4{grid-column:span 4}.c6{grid-column:span 6}.c8{grid-column:span 8}.c12{grid-column:span 12}
.lab{display:flex;align-items:center;gap:6px;margin-bottom:6px;font-size:12.5px;font-weight:600;color:#3b4656}
.in{display:block;width:100%;min-height:40px;padding:0 11px;border:1px solid var(--line-2);border-radius:6px;background:#fff}
select.in{appearance:auto}
textarea.in{min-height:150px;padding:10px 11px;resize:vertical;line-height:1.5;border-radius:0 0 6px 6px}
.in:focus{outline:2px solid var(--accent-soft);border-color:var(--accent)}
.seg{display:inline-flex;flex-wrap:wrap;border:1px solid var(--line-2);border-radius:6px;overflow:hidden;background:#fff}
.seg span{display:inline-flex;align-items:center;min-height:38px;padding:0 13px;border-right:1px solid var(--line-2);color:#3b4656;cursor:pointer}
.seg span:last-child{border-right:0}
.seg span.on{background:var(--accent-soft);color:var(--accent);font-weight:600}
.tools{display:flex;gap:2px;padding:5px;border:1px solid var(--line-2);border-bottom:0;border-radius:6px 6px 0 0;background:#fafbfc}
.tools span{display:inline-flex;align-items:center;justify-content:center;min-width:34px;height:30px;padding:0 8px;border-radius:4px;font-weight:600;color:#3b4656}
.tools span:hover{background:#eceff3}
.hint{margin-top:6px;font-size:12.5px;color:var(--mute)}
/* the "i": help waits behind it, never as a grey paragraph under the field */
details.i{position:relative;display:inline-block}
details.i summary{list-style:none;display:inline-flex;align-items:center;justify-content:center;width:18px;height:18px;border-radius:50%;border:1px solid var(--line-2);font:italic 600 11px Georgia,serif;color:var(--mute);cursor:pointer;background:#fff}
details.i summary::-webkit-details-marker{display:none}
details.i[open] summary{background:var(--accent);border-color:var(--accent);color:#fff}
details.i p{position:absolute;z-index:6;left:-8px;top:26px;width:280px;margin:0;padding:11px 13px;border-radius:8px;background:#1b2330;color:#e7ebf0;font-size:12.5px;font-weight:400;line-height:1.5;box-shadow:0 14px 28px -12px rgba(10,20,35,.5)}
.opts{padding:4px 18px 8px}
.opt{display:flex;align-items:center;gap:12px;min-height:48px;border-bottom:1px solid var(--line)}
.opt:last-child{border-bottom:0}
.opt .name{font-weight:500}
.sw{flex:none;position:relative;width:36px;height:20px;border-radius:10px;background:#c4cad3}
.sw::after{content:"";position:absolute;top:2px;left:2px;width:16px;height:16px;border-radius:50%;background:#fff;box-shadow:0 1px 2px rgba(0,0,0,.3)}
.sw.on{background:var(--accent)}
.sw.on::after{left:18px}

/* the rail */
.rail{position:sticky;top:78px}
.rail .card > h2{font-size:12px;text-transform:uppercase;letter-spacing:.08em;color:var(--mute)}
.pv{margin:14px;border-radius:6px;overflow:hidden;background:#ece6da;color:#2b2620;box-shadow:0 0 0 1px #d9d2c4}
.pv img{display:block;width:100%;aspect-ratio:16/9;object-fit:cover}
.pv div{padding:16px 16px 18px;text-align:center}
.pv small{display:block;font-size:10px;letter-spacing:.24em;text-transform:uppercase;font-weight:600;color:#8a6838}
.pv b{display:block;margin:6px 0 6px;font:400 24px/1.1 'Marcellus',Georgia,serif;color:#4a4136}
.pv em{display:block;font-style:normal;font-size:10.5px;letter-spacing:.16em;text-transform:uppercase;font-weight:600;color:#6a6055;line-height:1.9}
.pv i{display:inline-block;margin-top:12px;padding:9px 22px;font-style:normal;font-size:11px;letter-spacing:.2em;text-transform:uppercase;font-weight:700;color:#201708;background:linear-gradient(180deg,#ecd292,#cba55c 45%,#a67c36)}
.check{list-style:none;margin:0;padding:6px 18px 12px}
.check li{display:flex;align-items:center;gap:10px;min-height:34px}
.check li::before{content:"";flex:none;width:16px;height:16px;border-radius:50%;border:1.5px solid var(--line-2)}
.check li.ok::before{border-color:var(--ok);background:var(--ok) url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3E%3Cpath d='M4.2 8.3l2.4 2.4 5-5.2' fill='none' stroke='%23fff' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E") center/16px}
.check li.no{color:var(--warn);font-weight:600}
.check li.no::before{border-color:var(--warn)}
.kit{padding:14px 18px 16px;font-size:13px;color:var(--mute)}
.kit code{display:block;margin-bottom:8px;padding:8px 10px;border-radius:6px;background:#f1f3f6;color:#2b3442;font:12.5px ui-monospace,Consolas,monospace}

/* staff */
.state{display:flex;gap:10px 22px;flex-wrap:wrap;align-items:center;margin:0 0 16px;padding:12px 16px;border:1px solid var(--line);border-radius:8px;background:var(--panel)}
.state span{display:inline-flex;align-items:center;gap:8px}
.two{display:grid;grid-template-columns:minmax(0,3fr) minmax(0,2fr);gap:20px;margin-top:20px;align-items:start}
.two .card{margin:0}
@media(max-width:900px){.two{grid-template-columns:1fr}}
.levels{margin:0;padding:6px 18px 14px}
.levels p{margin:0;padding:8px 0;font-size:13.5px}
.levels b{font-weight:600}
td .lnk{margin-left:14px;font-weight:600;font-size:13px}
td .lnk.rm{color:var(--danger)}

/* notices */
.b.danger{background:var(--danger);border-color:var(--danger);color:#fff}
.b.sm{min-height:32px;padding:0 11px;font-size:13px}
.count{margin-top:6px;font-size:12.5px;color:var(--mute);text-align:right}
textarea.in.short{min-height:84px;border-radius:6px}
.kind{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}
@media(max-width:760px){.kind{grid-template-columns:1fr}}
.kind label{display:block;padding:13px 14px;border:1px solid var(--line-2);border-radius:8px;background:#fff;cursor:pointer}
.kind b{display:block;font-weight:600}
.kind span{display:block;margin-top:2px;font-size:12.5px;color:var(--mute)}
.kind label.on{border-color:var(--accent);box-shadow:0 0 0 2px var(--accent-soft)}
.kind label.on.u{border-color:var(--danger);box-shadow:0 0 0 2px #fbe9e7}
.kind label.on.u b{color:var(--danger)}
.pvn{margin:14px;padding:20px 18px 20px;text-align:center;color:#f6e3da;background:linear-gradient(180deg,#7d1b21,#5c1217);box-shadow:inset 0 0 0 5px #6b161b,inset 0 0 0 6px rgba(255,226,208,.45)}
.pvn small{display:block;font-size:10px;letter-spacing:.22em;text-transform:uppercase;font-weight:600;color:#ffd9c6}
.pvn b{display:block;margin:7px 0 6px;font:400 21px/1.2 'Marcellus',Georgia,serif;color:#fff}
.pvn p{margin:0;font-size:13px;line-height:1.5}
.pvn em{display:block;margin-top:9px;font-style:normal;font-size:10px;letter-spacing:.18em;text-transform:uppercase;font-weight:600;color:#f0c9b8}
.pvl{margin:0 14px 14px;padding:9px 12px;text-align:center;font-size:12.5px;color:#fff;background:#6b151a;border-radius:4px}
.cap{margin:12px 14px -6px;font-size:12px;color:var(--mute)}
.cap.two{margin:0 14px 8px}
.today{list-style:none;margin:0;padding:8px 18px 14px}
.today li{display:flex;justify-content:space-between;gap:12px;padding:7px 0;font-size:13.5px}
.today li span{flex:none;color:var(--mute);font-size:12.5px}
.today li.me{font-weight:600}
.note{padding:0 18px 16px;font-size:12.5px;color:var(--mute)}
/* services: requests and the directory */
.seg a{display:inline-flex;align-items:center;min-height:38px;padding:0 13px;border-right:1px solid var(--line-2);color:#3b4656}
.seg a:last-child{border-right:0}
.seg a.on{background:var(--accent-soft);color:var(--accent);font-weight:600}
td.t b{font-weight:600}
/* a closed note takes no room, so it cannot widen a narrow screen */
details.i:not([open]) p{display:none}
.cols > *{min-width:0}

/* a notice that is up */
.log{list-style:none;margin:0;padding:0 18px 12px}
.log li{display:flex;justify-content:space-between;gap:14px;padding:9px 0;border-top:1px solid var(--line);font-size:13.5px}
.log li span{flex:none;color:var(--mute);font-size:12.5px}
.card table{min-width:0}
.card td{height:44px}
.card td input{width:100%;min-height:32px;padding:0 8px;border:1px solid var(--line-2);border-radius:5px;background:#fff}
.rowline{display:flex;align-items:center;gap:12px;flex-wrap:wrap;padding:14px 18px 16px}
.rowline b{font-weight:600}
.rowline small{display:block;font-size:12.5px;color:var(--mute);font-weight:400}
.pvd{margin:14px;padding:20px 18px;text-align:center;color:#e2d7c4;background:#17130f;box-shadow:inset 0 0 0 5px #17130f,inset 0 0 0 6px rgba(215,180,110,.55)}
.pvd small{display:block;font-size:10px;letter-spacing:.22em;text-transform:uppercase;font-weight:600;color:#cba55c}
.pvd b{display:block;margin:7px 0 6px;font:400 22px/1.2 'Marcellus',Georgia,serif;color:#f1e8d8}
.pvd p{margin:0;font-size:13px;line-height:1.5}
.say{display:grid;gap:8px;padding:14px 18px 6px}
.paper{margin:8px 18px 16px;padding:18px 16px 16px;text-align:center;background:#fff;color:#2b2620;box-shadow:0 0 0 1px var(--line-2),0 10px 18px -12px rgba(10,20,35,.4)}
.paper small{display:block;font:400 11px 'Marcellus',Georgia,serif;letter-spacing:.22em;color:#8a6838}
.paper b{display:block;margin:10px 0 4px;font:400 19px/1.2 'Marcellus',Georgia,serif}
.paper em{display:block;font-style:normal;font-size:11px;letter-spacing:.14em;text-transform:uppercase;font-weight:600;color:#6a6055}
.paper p{margin:10px 0 0;font-size:11.5px;line-height:1.5;color:#3d362d;text-align:left}
.paper .sq{display:flex;align-items:center;gap:12px;margin-top:12px;text-align:left;font-size:11.5px;color:#3d362d}
.paper .sq svg{flex:none;width:62px;height:62px}

@media(max-width:1000px){.cols{grid-template-columns:1fr}.rail{position:static}}
@media(max-width:760px){
  .app{grid-template-columns:1fr}
  .side{flex-direction:row;overflow-x:auto;padding:8px;gap:4px}
  .brand,.side .who{display:none}
  .side a{flex:none}
  .side a.on{box-shadow:inset 0 -3px 0 #7fb0e0}
  .bar,.body{padding-left:14px;padding-right:14px}
  .c3,.c4{grid-column:span 6}.c6,.c8{grid-column:span 12}
}
"""


def shell(title, here, bar, body, who="Elena"):
    nav = "".join(
        f'<a href="{h}"{" class=\"on\"" if t == here else ""}>{t}{"<em>new</em>" if t in ("Notices", "Services") else ""}</a>'
        for t, h in NAV)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} &middot; 181 Fremont admin &middot; mockup</title>
<meta name="robots" content="noindex, nofollow">
<link rel="stylesheet" href="../fonts/fonts.css">
<style>{CSS}</style>
</head>
<body>
<div class="mock"><span>Mockup &middot; staff side &middot; sample content</span><a href="notices.html">Notices</a><a href="notice.html">Notice form</a><a href="notice-up.html">A notice, up</a><a href="events.html">Events</a><a href="event.html">Event editor</a><a href="staff.html">Staff</a><a href="requests.html">Requests</a><a href="request.html">A request</a><a href="directory.html">Directory</a><a href="../index.html">All screens</a></div>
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


def i(text):
    return f'<details class="i"><summary>i</summary><p>{text}</p></details>'


def events():
    rows = [
        ("Wed, Jan 6", "7:00 AM", "Caf&eacute; 181", "Weekly, Wednesdays", "Morning Offering", "", "live", "Live"),
        ("Thu, Jan 7", "5:30 PM", "Happy Hour", "Weekly, Tuesdays and Thursdays", "Happy Hour", "", "live", "Live"),
        ("Tue, Jan 12", "4:30 PM", "Book Club", "Monthly", "Enrichment Experience", "11 / 16", "live", "Live"),
        ("Fri, Jan 15", "6:30 PM", "A Winter Table", "", "Community Dinner", "15 / 24", "live", "Live"),
        ("Sat, Jan 23", "3:00 PM", "The Dumpling Table", "2 waiting", "Culinary Experience", "12 / 12", "live", "Live"),
        ("Sat, Feb 6", "6:00 PM", "Lunar New Year", "Details held", "Signature Event", "", "soon", "Coming soon"),
        ("Thu, Feb 11", "6:30 PM", "A Valentine Table", "", "Community Dinner", "0 / 24", "draft", "Draft"),
    ]
    trs = ""
    for date, time, title, sub, cat, seats, cls, state in rows:
        meter = ""
        if seats:
            a, b = (int(x) for x in seats.split(" / "))
            meter = f'{seats}<span class="meter"><i style="width:{round(100 * a / b)}%"></i></span>'
        trs += (f'<tr><td class="n">{date}</td><td class="n">{time}</td>'
                f'<td class="t"><a href="event.html">{title}</a>{"<small>" + sub + "</small>" if sub else ""}</td>'
                f'<td>{cat}</td><td class="n">{meter or "<span style=\"color:var(--mute)\">No RSVP</span>"}</td>'
                f'<td><span class="chip {cls}">{state}</span></td></tr>')
    bar = '<span class="crumb"><b>Events</b></span><span class="grow"></span><a class="b quiet" href="../blend/calendar.html">View the calendar</a>'
    body = f"""
<div class="h"><h1>Events</h1><span class="grow"></span>
  <input class="search" type="search" placeholder="Find an event" inputmode="search">
  <a class="b pri" href="event.html">New event</a></div>
<div class="tabs"><a class="on" href="#">Upcoming <span>7</span></a><a href="#">Drafts <span>1</span></a><a href="#">Past</a></div>
<div class="tablewrap"><table>
<thead><tr><th>Date</th><th>Time</th><th>Event</th><th>Category</th><th>RSVPs</th><th>Status</th></tr></thead>
<tbody>{trs}</tbody></table></div>
"""
    return shell("Events", "Events", bar, body)


def event():
    cats = ["Morning Offering", "Happy Hour", "Community Dinner", "Culinary Experience", "Enrichment Experience", "Signature Event", "Board Meeting"]
    cat = "".join(f'<option{" selected" if c == "Community Dinner" else ""}>{c}</option>' for c in cats)
    bar = ('<span class="crumb"><a href="events.html">Events</a> / <b>A Winter Table</b></span><span class="chip draft">Draft</span>'
           '<span class="grow"></span><span class="crumb">Saved 2 minutes ago</span>'
           '<button class="b">Save draft</button><button class="b pri">Publish</button>')
    opts = [
        ("Feature on the calendar", False, "The featured event. Its row on the calendar wears a quiet highlight so it stands out."),
        ("Coming soon: show the date and title, hold the details", False, "For an event still taking shape. RSVP and Add to my calendar stay closed until this is off, so plans can change without anyone rebooking."),
        ("Potluck: ask each party what they are bringing", False, "Adds one question to the RSVP, and shows what is already coming."),
        ("Also take outside guests", False, "Residents RSVP as usual, and saving also reserves the room with its own registration page for invited guests."),
        ("Announce ahead of the calendar window", False, "Steps this one event out of the window, so it can be announced early."),
        ("Count in engagement reporting", True, "Off lists the event without counting it in the Dashboard figures."),
    ]
    rows = "".join(f'<div class="opt"><span class="sw{" on" if on else ""}"></span><span class="name">{n}</span>{i(h)}</div>' for n, on, h in opts)
    body = f"""
<div class="cols">
<div>
  <input class="title" value="A Winter Table" aria-label="Event title" autocapitalize="words">

  <div class="card"><h2>What and where</h2><div class="f">
    <div class="c6"><label class="lab">Category {i("Sets the label residents see above the title, and how the event is counted.")}</label><select class="in">{cat}</select></div>
    <div class="c6"><label class="lab">Location</label><select class="in"><option>The Dining Room</option><option>The Residents&rsquo; Club</option><option>South Lounge</option></select></div>
    <div class="c6"><label class="lab">Hosted by {i("Shown to residents when it is someone other than Resident Experiences.")}</label><select class="in"><option>Resident Experiences</option></select></div>
  </div></div>

  <div class="card"><h2>When</h2><div class="f">
    <div class="c4"><label class="lab">Date</label><input class="in" type="date" value="2027-01-15"></div>
    <div class="c4"><label class="lab">Starts</label><input class="in" value="6:30 PM" inputmode="text" autocapitalize="characters"></div>
    <div class="c4"><label class="lab">Ends</label><input class="in" value="8:30 PM" inputmode="text" autocapitalize="characters"></div>
    <div class="c12"><label class="lab">Repeats {i("A weekly or monthly event runs to the end of the calendar. The line residents see writes itself.")}</label>
      <div class="seg"><span class="on">Does not repeat</span><span>Weekly</span><span>Monthly</span></div></div>
  </div></div>

  <div class="card"><h2>RSVP</h2><div class="f">
    <div class="c12"><label class="lab">How residents RSVP {i("Seat holds a place for each person against the capacity. Guest count only asks how many. Partner email sends the request to another building.")}</label>
      <div class="seg"><span>None</span><span>Guest count only</span><span class="on">Seat</span><span>Paid seat</span><span>Partner email</span></div></div>
    <div class="c3"><label class="lab">Capacity</label><input class="in" value="24" inputmode="numeric"></div>
    <div class="c4"><label class="lab">Largest party {i("The most seats one resident may book.")}</label><select class="in"><option>Just myself</option><option selected>Myself +1</option><option>Myself +2</option><option>Myself +3</option><option>Myself +4</option></select></div>
    <div class="c4"><label class="lab">RSVPs close</label><input class="in" type="date" value="2027-01-13"></div>
  </div></div>

  <div class="card"><h2>The words <span>Shown exactly as typed</span></h2><div class="f">
    <div class="c12"><div class="tools"><span>B</span><span><i>I</i></span><span><u>U</u></span><span>Link</span><span>List</span></div>
    <textarea class="in" autocapitalize="sentences">One long table, set for the season. Three courses from the kitchen, served family style, with wine poured alongside. Come as you are, and sit next to someone new.</textarea>
    <div class="hint">The first paragraph travels with Add to my calendar.</div></div>
  </div></div>

  <div class="card"><h2>Options</h2><div class="opts">{rows}</div></div>

  <div style="display:flex;gap:10px;flex-wrap:wrap"><button class="b quiet" style="color:var(--danger)">Cancel this date</button><button class="b quiet">Archive</button></div>
</div>

<aside class="rail">
  <div class="card"><h2>As residents will see it</h2>
    <div class="pv"><img src="../img/dining.jpg" alt=""><div><small>Community Dinner</small><b>A Winter Table</b>
      <em>Friday, January 15<br>6:30 PM &middot; The Dining Room<br>24 seats</em><i>RSVP</i></div></div></div>
  <div class="card"><h2>Before you publish</h2><ul class="check">
    <li class="ok">Title, date and time</li><li class="ok">Location</li><li class="ok">RSVP and capacity</li>
    <li class="ok">Description</li><li class="no">No photograph in the kit yet</li></ul></div>
  <div class="card"><h2>Asset kit</h2><div class="kit"><code>2027-01-15_a-winter-table</code>
    Every file in the kit carries this name. <a href="#">Add files</a></div></div>
  <div class="card"><h2>On paper {i("One letter page for the elevator or the lobby frame, made from this event: its photograph, title, day and place, and a square that leads to the RSVP. Nothing is typed twice.")}</h2>
    <div class="say" style="padding-bottom:16px"><a class="b" href="../sheets/event.html">Print the sheet</a></div></div>
</aside>
</div>
"""
    return shell("A Winter Table", "Events", bar, body)


# ------------------------------------------------------------------ services: requests and the directory
def serv_seg(on):
    tabs = (("Requests", "requests.html"), ("The directory", "directory.html"), ("Black Book", "#"))
    return '<div class="seg">' + "".join(f'<a href="{h}"{" class=\"on\"" if t == on else ""}>{t}</a>' for t, h in tabs) + '</div>'


def requests():
    # day, hours, what, who, waits on, small, chip, state, action, link
    rows = [
        ("Thu, Jan 21", "9:00 to 11:00 AM", "Loading dock", "Unit 62B, a furniture delivery", "A leader", "approval", "draft", "Requested", "Approve", "#"),
        ("Fri, Jan 22", "10:00 AM to noon", "Board Room", "Unit 58A, 4 people", "A leader", "approval", "draft", "Requested", "Approve", "#"),
        ("Sat, Feb 13", "6:00 to 10:00 PM", "Dining Room and South Lounge Bar", "Unit 61B, 12 guests, 2 coming in to help", "A leader", "approval", "draft", "Requested", "Open", "request.html"),
        ("Sun, Jan 24", "6:00 to 9:00 PM", "Dining Room", "Unit 66A, 8 guests, 1 coming in to help", "A business", "certificate, asked Jan 15", "live", "Approved", "Open", "request.html"),
        ("Sat, Jan 30", "5:00 to 9:00 PM", "Dining Room", "Unit 60D, 10 guests", "The resident", "agreement and checks, by Jan 23", "live", "Approved", "Open", "request.html"),
        ("Wed, Jan 20", "2:00 to 5:00 PM", "Board Room", "Unit 57C, 6 people", "Nobody", "", "live", "Approved", "Open", "request.html"),
    ]
    trs = "".join(
        f'<tr><td class="t n">{day}<small>{hrs}</small></td><td class="t"><a href="{href}">{what}</a><small>{who}</small></td>'
        f'<td class="t">{"<b>A leader</b>" if waits == "A leader" else waits}{"<small>" + small + "</small>" if small else ""}</td>'
        f'<td><span class="chip {cls}">{state}</span></td>'
        f'<td style="text-align:right"><a class="b sm{" pri" if act == "Approve" else ""}" href="{href}">{act}</a></td></tr>'
        for day, hrs, what, who, waits, small, cls, state, act, href in rows)
    bar = '<span class="crumb">Services / <b>Requests</b></span><span class="grow"></span><a class="b quiet" href="../blend/spaces.html">View the spaces page</a>'
    body = f"""
<div class="h"><h1>Requests</h1>{i("What residents ask for: a room, a private occasion, or a service. Every request stays Requested until a leader approves it. Staff see the list, so anyone can tell a resident where things stand. Once approved, every resident sees the room and its hours as spoken for, and nothing else about it.")}
  <span class="grow"></span>{serv_seg("Requests")}<a class="b pri" href="#">Add one by hand</a></div>
<div class="state"><span><span class="chip draft">3 wait on a leader</span></span>
  <span><span class="chip soon">2 wait on someone else</span>{i("Nothing for you to do. They are listed so you can answer when a resident asks where things stand.")}</span></div>
<div class="tabs"><a class="on" href="#">Open <span>6</span></a><a href="#">Past</a><a href="#">Declined or let go</a></div>
<div class="tablewrap"><table>
<thead><tr><th>When</th><th>Request</th><th>Waits on</th><th>Status</th><th></th></tr></thead>
<tbody>{trs}</tbody></table></div>
"""
    return shell("Requests", "Services", bar, body, who="Priya")


def request_one():
    bar = ('<span class="crumb">Services / Requests / <b>Unit 61B, Sat, Feb 13</b></span><span class="chip draft">Requested</span>'
           '<span class="grow"></span><a class="b quiet" href="#">Decline</a><a class="b" href="#">Ask a question</a><a class="b pri" href="#">Approve</a>')
    body = f"""
<div class="cols">
<div>
<input class="title" value="Dining Room and South Lounge Bar" aria-label="The rooms" readonly>
<div class="card"><h2>The request <span>received Jan 19, 4:12 PM</span></h2>
  <ul class="today">
    <li>Saturday, February 13<span>6:00 PM to 10:00 PM</span></li>
    <li>Unit 61B<span>12 guests</span></li>
  </ul>
  <div class="note">&ldquo;A birthday dinner. We would like the doors to the terrace open if the evening is mild.&rdquo;</div></div>
<div class="card"><h2>That day in the building {i("Read from the calendar, the notices and the other requests, so a clash shows before you answer.")}</h2>
  <ul class="check">
    <li class="ok">The Dining Room is free all day</li>
    <li class="ok">The South Lounge Bar is free all day</li>
    <li class="ok">Nothing on the calendar at The Residents&rsquo; Club</li>
    <li class="ok">No notice touches the elevators or the dock</li>
  </ul></div>
<div class="card"><h2>Coming in to help {i("A business already in the directory is cleared by itself. A new one clears the moment its certificate is added there.")}</h2>
  <div style="overflow-x:auto"><table>
    <thead><tr><th>Business</th><th>Kind</th><th>Certificate</th><th></th></tr></thead>
    <tbody>
      <tr><td class="t"><a href="directory.html">Alder &amp; Rye Kitchen</a></td><td>Private chef</td><td>On file through Aug 31, 2027</td><td style="text-align:right"><span class="chip live">Cleared</span></td></tr>
      <tr><td class="t"><a href="directory.html">Fogline Bar Service</a></td><td>Bartenders</td><td>None on file</td><td style="text-align:right"><a class="b sm" href="#">Write to them</a></td></tr>
    </tbody></table></div></div>
<div class="card"><h2>Before the day <span>everything in by Sat, Feb 6</span></h2>
  <ul class="check">
    <li>Agreement, signed</li>
    <li>Deposit check, $1,500</li>
    <li>Cleaning fee check, $350</li>
    <li class="no">Certificates: 1 of 2</li>
    <li>Vehicle details, for the dock</li>
    <li>Guest list, by Fri, Feb 12</li>
  </ul></div>
</div>
<aside class="rail">
  <div class="card"><h2>Your answer</h2>
    <div class="say"><label class="lab" for="w">A word to the resident, optional</label>
      <textarea class="in short" id="w" autocapitalize="sentences" placeholder="The terrace doors are yours, weather allowing."></textarea>
      <a class="b pri" href="#">Approve</a><a class="b" href="#">Copy the words for the email</a></div>
    <div class="note" style="padding-top:8px">Approving tells the resident on the site at once. The email goes as well, with the same words.</div></div>
  <div class="card"><h2>What the resident sees, once approved</h2>
    <div class="pvd"><small>Before the evening</small><b>The agreement and two checks</b><p>By Saturday, February 6, if you would. The checks may be left at the front desk.</p></div></div>
  <div class="card"><h2>What the neighbors see</h2>
    <ul class="today"><li>Dining Room and South Lounge Bar<span>Spoken for</span></li><li>Sat, Feb 13<span>6:00 to 10:00 PM</span></li></ul>
    <div class="note">Never the unit, the occasion or the guests.</div></div>
  <div class="card"><h2>On the day {i("The guest page works as it does today: the lobby welcomes from that list, and the address goes to the resident to pass along.")}</h2>
    <div class="opts"><div class="opt"><span class="sw on"></span><span class="name">A page where guests give their names</span></div></div></div>
</aside>
</div>
"""
    return shell("A request", "Services", bar, body, who="Priya")


def directory():
    # business, contact, kind, certificate runs out, small, the three checks, chip, state, action
    rows = [
        ("Marlowe Strings", "(415) 555-0171", "Music", "Jan 12, 2027", "a week ago", "3 of 3", "urgent", "Stepped back", "Ask for the renewal"),
        ("Kestrel Strength", "(415) 555-0163", "Personal trainer", "Feb 9, 2027", "in 21 days", "3 of 3", "draft", "Listed", "Ask for the renewal"),
        ("Fogline Bar Service", "(415) 555-0155", "Bartenders", "None on file", "asked Jan 19", "", "draft", "Waiting", "Add the certificate"),
        ("Halcyon Rentals", "(415) 555-0190", "Rentals", "Nov 15, 2027", "", "2 of 3", "draft", "Not cleared", "Open"),
        ("Juniper Lane Catering", "(415) 555-0117", "Caterer", "Apr 30, 2027", "", "3 of 3", "live", "Listed", "Open"),
        ("Tidewater Florals", "(415) 555-0128", "Florist", "Jun 30, 2027", "", "3 of 3", "live", "Listed", "Open"),
        ("Alder &amp; Rye Kitchen", "(415) 555-0142", "Private chef", "Aug 31, 2027", "", "3 of 3", "live", "Listed", "Open"),
    ]
    trs = "".join(
        f'<tr><td class="t"><a href="#">{name}</a><small>{tel}</small></td><td>{kind}</td>'
        f'<td class="t n">{out}{"<small>" + small + "</small>" if small else ""}</td>'
        f'<td class="n">{checks or "<span style=\"color:var(--mute)\">Not yet</span>"}</td>'
        f'<td><span class="chip {cls}">{state}</span></td>'
        f'<td style="text-align:right"><a class="b sm" href="#">{act}</a></td></tr>'
        for name, tel, kind, out, small, checks, cls, state, act in rows)
    bar = '<span class="crumb">Services / <b>The directory</b></span><span class="grow"></span><a class="b quiet" href="../blend/directory.html">View it as a resident</a>'
    body = f"""
<div class="h"><h1>The directory</h1>{i("Businesses cleared to work in the building, each with a certificate of insurance on file. Residents see the ones marked Listed. Leaders add a business and its certificate, and staff can read the list. It looks after itself: a listing steps back the day its certificate runs out, and returns the day the new one is added.")}
  <span class="grow"></span>{serv_seg("The directory")}</div>
<div class="state"><span><span class="chip live">4 listed</span></span>
  <span><span class="chip draft">1 runs out within 30 days</span>{i("It shows here and on the Dashboard thirty days ahead, so the renewal is asked for in good time.")}</span>
  <span><span class="chip urgent">1 stepped back</span>{i("Its certificate has run out. Residents no longer see it, and it cannot be chosen for a request, until the new certificate is added.")}</span></div>
<div class="tablewrap" style="border-top:1px solid var(--line);border-radius:8px"><table>
  <thead><tr><th>Business</th><th>Kind</th><th>Certificate runs out</th><th>The three checks {i("The endorsement form numbers appear. All six additional insureds are named. The policy is written as primary. The same three as on the requirements page.")}</th><th>Residents see it</th><th></th></tr></thead>
  <tbody>{trs}</tbody></table></div>
<div class="two">
  <div class="card"><h2>Add a business</h2><div class="f">
    <div class="c6"><label class="lab" for="bn">Name</label><input class="in" id="bn" autocapitalize="words" placeholder="As residents will read it"></div>
    <div class="c6"><label class="lab" for="bk">Kind</label><select class="in" id="bk"><option>Private chef</option><option>Caterer</option><option>Bartenders</option><option>Personal trainer</option><option>Florist</option><option>Music</option><option>Photography</option><option>Rentals</option></select></div>
    <div class="c6"><label class="lab" for="be">Email</label><input class="in" id="be" type="email" inputmode="email" autocapitalize="none" spellcheck="false" placeholder="name@business.com"></div>
    <div class="c6"><label class="lab" for="bp">Telephone</label><input class="in" id="bp" type="tel" inputmode="tel" placeholder="(415) 555-0100"></div>
    <div class="c12"><label class="lab" for="bl">One line for residents</label><input class="in" id="bl" autocapitalize="sentences" placeholder="What they do, in a sentence"></div>
    <div class="c6"><label class="lab">The certificate {i("The PDF their broker sent. It is kept on our own site, with who added it and when.")}</label><a class="b" href="#">Choose the PDF</a></div>
    <div class="c6"><label class="lab" for="bd">It runs out on</label><input class="in" id="bd" type="date"></div>
    <div class="c12"><div class="opts" style="padding:0">
      <div class="opt"><span class="sw"></span><span class="name">The endorsement form numbers appear</span></div>
      <div class="opt"><span class="sw"></span><span class="name">All six additional insureds are named</span></div>
      <div class="opt"><span class="sw"></span><span class="name">The policy is written as primary</span></div></div></div>
    <div class="c12"><button class="b pri">Add to the directory</button></div>
  </div></div>
  <div class="card"><h2>Kestrel Strength, as residents see it</h2>
    <div class="pv"><div><small>Personal trainer</small><b>Kestrel Strength</b><em>Insurance on file through<br>February 2027</em></div></div>
    <div class="note">On Feb 9 this listing steps back by itself unless the renewal is in.</div></div>
</div>
"""
    return shell("The directory", "Services", bar, body, who="Priya")


def staff():
    # first name, signs in as, level, chip, last here
    rows = [
        ("Elena", "elena@181sf.com", "Admin", "soon", "Today"),
        ("Graham", "graham@181sf.com", "Admin", "soon", "Yesterday"),
        ("Marcus", "marcus@181sf.com", "Leader", "plain", "Today"),
        ("Priya", "priya@181sf.com", "Leader", "plain", "Jan 14"),
        ("Tomas", "tomas@181sf.com", "Staff", "plain", "Today"),
        ("Front Desk", "concierge@181sf.com", "Staff", "plain", "Today"),
    ]
    trs = "".join(
        f'<tr><td class="t"><a href="#">{name}</a></td><td>{mail}</td><td><span class="chip {cls}">{lvl}</span></td>'
        f'<td class="n">{last}</td><td style="text-align:right"><a class="lnk" href="#">Change</a><a class="lnk rm" href="#">Remove</a></td></tr>'
        for name, mail, lvl, cls, last in rows)
    bar = '<span class="crumb">Settings / <b>Staff</b></span><span class="grow"></span><span class="crumb">Only admins see this page</span>'
    body = f"""
<div class="h"><h1>Staff</h1>{i("Who may sign in to this side of the site, and as what. Adding or removing someone here is all it takes, and a removal holds on their next click.")}</div>
<div class="state"><span><span class="chip live">2 admins</span>The site always keeps two, so it never rests on one person. {i("The last two admins cannot be removed or stepped down, and nobody can change their own level.")}</span>
  <span><span class="chip live">The door is in step</span>{i("A lock stands in front of this side of the site. It follows this list on its own, so nobody has to open another system when staff change.")}</span></div>
<div class="tablewrap" style="border-top:1px solid var(--line);border-radius:8px"><table style="min-width:560px">
  <thead><tr><th>Name</th><th>Signs in as</th><th>Level</th><th>Last here</th><th></th></tr></thead>
  <tbody>{trs}</tbody></table></div>
<div class="two">
  <div class="card"><h2>Add someone</h2><div class="f">
    <div class="c6"><label class="lab">First name {i("How they may sign a notice, if they choose to sign it themselves.")}</label><input class="in" placeholder="First name" autocapitalize="words"></div>
    <div class="c6"><label class="lab">Work email</label><input class="in" type="email" inputmode="email" autocapitalize="none" spellcheck="false" placeholder="name@181sf.com"></div>
    <div class="c12"><label class="lab">Level</label><div class="seg"><span>Staff</span><span class="on">Leader</span><span>Admin</span></div></div>
    <div class="c12"><button class="b pri">Add to the list</button></div>
  </div></div>
  <div class="card"><h2>Each level holds the one before it</h2><div class="levels">
    <p><b>Staff.</b> Sees events and the calendar. Looks after residents and RSVPs.</p>
    <p><b>Leader.</b> All of that, and creates, edits and removes events and notices, approves requests, and keeps the directory.</p>
    <p><b>Admin.</b> All of that, and this list and the settings.</p></div></div>
</div>
"""
    return shell("Staff", "Settings", bar, body)


def notices():
    # title, sub, chip, kind, shows, comes down, home screen, posted by, what a leader can do from the list
    rows = [
        ("Elevator K is out of service", "up since 8:40 AM, 1 update", "urgent", "Urgent", "Now", "By hand", "On top", "Marcus", ("Update", "All clear")),
        ("Parking ramp closed for cleaning", "", "plain", "Planned", "Today, 7:00 AM to noon", "At noon", "One line", "Priya", ("Take down",)),
        ("Fire and life safety testing", "new date, 2 updates", "plain", "Planned", "Today, 10:00 AM to 1:00 PM", "At 1:00 PM", "One line", "Graham", ("Update",)),
        ("Elevator fire service testing", "", "plain", "Planned", "Tonight, 3:00 to 5:00 AM", "At 5:00 AM", "From this evening", "Graham", ("Take down",)),
        ("Exterior inspection", "three days, letter attached", "plain", "Planned", "Jan 25 to Jan 27", "Jan 27", "Featured, from Jan 24", "Priya", ("Take down",)),
        ("Gas off for two hours", "", "plain", "Planned", "Jan 28, 10:00 AM to noon", "By hand", "One line", "Priya", ("Take down",)),
        ("Tissues and napkins at the Club", "", "soon", "A word", "Notices page", "By hand", "Not shown", "Graham", ("Take down",)),
    ]
    trs = "".join(
        f'<tr><td class="t"><a href="{"notice-up.html" if "safety" in t else "notice.html"}">{t}</a><small>{by}{", " + sub if sub else ""}</small></td>'
        f'<td><span class="chip {cls}">{kind}</span></td><td>{shows}</td><td>{down}</td><td>{home}</td>'
        f'<td style="text-align:right">{"".join(f"""<a class="b sm" style="margin-left:6px" href="{"notice-up.html" if a == "Update" else "#"}">{a}</a>""" for a in acts)}</td></tr>'
        for t, sub, cls, kind, shows, down, home, by, acts in rows)
    bar = '<span class="crumb"><b>Notices</b></span><span class="grow"></span><a class="b quiet" href="../blend/busy.html">View the home screen</a>'
    body = f"""
<div class="h"><h1>Notices</h1>{i("What the building tells residents: an elevator out, a test, a closure, a word from the team. Each dated one shows on its day in the calendar and on the Notices page. The home screen holds one at a time. Update adds a line to a notice that is up. All clear says it is back in service, and the notice comes down by itself an hour later.")}<span class="grow"></span>
  <a class="b pri" href="notice.html">New notice</a></div>
<div class="tabs"><a class="on" href="#">Up now and coming <span>7</span></a><a href="#">Come down <span>31</span></a></div>
<div class="tablewrap"><table>
<thead><tr><th>Notice</th><th>Kind</th><th>Shows</th><th>Comes down</th><th>Home screen</th><th></th></tr></thead>
<tbody>{trs}</tbody></table></div>
"""
    return shell("Notices", "Notices", bar, body)


def notice():
    bar = ('<span class="crumb"><a href="notices.html">Notices</a> / <b>New notice</b></span>'
           '<span class="grow"></span><span class="crumb">Posting as Marcus</span>'
           '<button class="b">Save for later</button><button class="b danger">Post now</button>')
    body = f"""
<div class="cols">
<div>
  <input class="title" value="Elevator K is out of service" aria-label="Notice title" autocapitalize="sentences">

  <div class="card"><h2>What residents should know <span>Two sentences at most</span></h2><div class="f">
    <div class="c12"><label class="lab">What still works {i("The first thing a resident asks. It leads the notice, so say it plainly: which elevator is running, what stays on, which entrance is open.")}</label>
      <input class="in" value="Elevator L and the service elevator are running." autocapitalize="sentences"></div>
    <div class="c12"><label class="lab">Anything else</label><textarea class="in short" autocapitalize="sentences">Please allow a few extra minutes.</textarea>
      <div class="count">33 of 160</div></div>
  </div></div>

  <div class="card"><h2>Kind</h2><div class="f">
    <div class="c12"><div class="kind">
      <label><b>Planned</b><span>Known ahead: a test, an inspection, a closure.</span></label>
      <label class="on u"><b>Urgent</b><span>Happening now, and residents need to know.</span></label>
      <label><b>A word from the team</b><span>A courtesy reminder, or a thank you.</span></label></div></div>
  </div></div>

  <div class="card"><h2>When</h2><div class="f">
    <div class="c12"><label class="lab">Starts</label><div class="seg"><span class="on">Now</span><span>At a set time</span></div></div>
    <div class="c12"><label class="lab">Comes down {i("On its own: the notice leaves every screen at the hour you set, with nobody needing to remember. By hand: it stays until a leader takes it down. Any leader can, not only the one who posted it.")}</label>
      <div class="seg"><span>On its own</span><span class="on">By hand, when it is fixed</span></div></div>
    <div class="c12"><div class="opt" style="border:0;min-height:0"><span class="sw on"></span><span class="name">Ask me again every four hours while it is still up</span>{i("An urgent notice with no end is the one most likely to be forgotten. The site asks its poster, then every leader, whether it still stands.")}</div></div>
  </div></div>

  <div class="card"><h2>Only when a notice needs it <span>All off for a simple one</span></h2><div class="opts">
    <div class="opt"><span class="sw"></span><span class="name">It runs more than one day</span>{i("A first and a last day, with a short line for each day if they differ: east side Monday, south Tuesday. The calendar marks every day and the list says it once.")}</div>
    <div class="opt"><span class="sw"></span><span class="name">Each floor has its own hour</span>{i("Enter the hours by unit number. A signed-in resident then sees their own hour first, and everyone else&rsquo;s behind a fold.")}</div>
    <div class="opt"><span class="sw"></span><span class="name">There is more to say</span>{i("Longer words, each under its own heading, folded away beneath the notice: what to expect, coming into homes, why it moved.")}</div>
    <div class="opt"><span class="sw"></span><span class="name">Attach a letter</span>{i("One document, kept on our own site, for a letter from counsel or a form.")}</div>
    <div class="opt"><span class="sw"></span><span class="name">Point to an event</span>{i("For a day when the Club is the quiet place to be: the notice shows the event beneath it.")}</div>
  </div></div>

  <div class="card"><h2>Signed</h2><div class="f">
    <div class="c12"><div class="seg"><span class="on">Marcus</span><span>The 181 Fremont Residences Team</span></div></div>
  </div></div>

  <div class="card"><h2>Where it shows</h2><div class="opts">
    <div class="opt"><span class="sw on"></span><span class="name">The calendar and the Notices page</span>{i("Always. Every notice sits on its day, and the Notices page is the whole record.")}</div>
    <div class="opt"><span class="sw on"></span><span class="name">The top of the home screen, and a line on every page</span>{i("An urgent notice takes the top of the home screen without asking, in its own color. For a planned notice this is a switch, Feature on the home screen, and the home screen features one at a time.")}</div>
  </div></div>
</div>

<aside class="rail">
  <div class="card"><h2>As residents will see it</h2>
    <p class="cap">On the home screen</p>
    <div class="pvn"><small>Happening now</small><b>Elevator K is out of service</b>
      <p>Elevator L and the service elevator are running. Please allow a few extra minutes.</p><em>Since 8:40 AM &middot; Marcus</em></div>
    <p class="cap two">Across every other page</p>
    <div class="pvl"><b>Elevator K is out of service.</b> Elevator L is running.</div></div>
  <div class="card"><h2>Also up today</h2><ul class="today">
    <li class="me">This notice<span>Top of the home screen</span></li>
    <li>Parking ramp closed for cleaning<span>One line</span></li>
    <li>Fire and life safety testing<span>One line</span></li></ul>
    <p class="note">The home screen shows one notice in full, and two more as a line each. Past that it says &ldquo;and more&rdquo;.</p></div>
</aside>
</div>
"""
    return shell("New notice", "Notices", bar, body, who="Marcus")


def notice_up():
    bar = ('<span class="crumb"><a href="notices.html">Notices</a> / <b>Fire and life safety testing</b></span>'
           '<span class="chip live">Up</span><span class="chip plain">New date</span>'
           '<span class="grow"></span><a class="b" href="notice.html">Edit the words</a><button class="b">Take down</button>')
    floors = (("70 to 67", "10:00 AM", "10:45 AM"), ("66 to 62", "10:45 AM", "11:30 AM"),
              ("61 to 57", "11:30 AM", "12:15 PM"), ("56 to 54, and the Club", "12:15 PM", "1:00 PM"))
    trs = "".join(f'<tr><td><input value="{u}" aria-label="Units"></td><td><input value="{a}" inputmode="numeric" aria-label="From"></td>'
                  f'<td><input value="{b}" inputmode="numeric" aria-label="To"></td></tr>' for u, a, b in floors)
    body = f"""
<div class="cols">
<div>
  <div class="card"><h2>Updates <span>One notice, kept current. Residents read the newest first.</span></h2><div class="f">
    <div class="c12"><textarea class="in short" autocapitalize="sentences" placeholder="What has changed, in a sentence"></textarea></div>
    <div class="c12" style="display:flex;justify-content:flex-end"><button class="b pri">Add the update</button></div></div>
    <ul class="log">
      <li>Each floor&rsquo;s hour is in.<span>Jan 14 &middot; Graham</span></li>
      <li>New date: Tuesday, January 19.<span>Jan 8 &middot; Graham</span></li>
      <li>Posted for Wednesday, January 6.<span>Dec 18 &middot; Graham</span></li></ul></div>

  <div class="card"><h2>The date <span>Moved once</span></h2><div class="f">
    <div class="c4"><label class="lab">Day</label><input class="in" value="Tue, Jan 19, 2027"></div>
    <div class="c4"><label class="lab">From</label><input class="in" value="10:00 AM" inputmode="numeric"></div>
    <div class="c4"><label class="lab">To</label><input class="in" value="1:00 PM" inputmode="numeric"></div>
    <div class="c12" style="display:flex;align-items:center;gap:8px"><button class="b">Move it to a new date</button>{i("The notice says New date, with the old one beside it, and leaves the old day. Anyone who saved it to their own calendar sees it move there too. Nothing is posted twice.")}</div>
  </div></div>

  <div class="card"><h2>Each floor&rsquo;s hour {i("By unit number. A resident who is signed in sees their own hour at the top of the notice and on the home screen. The whole list waits behind a fold.")}</h2>
    <table><thead><tr><th>Units</th><th>From</th><th>To</th></tr></thead><tbody>{trs}</tbody></table>
    <div class="rowline"><a class="b sm" href="#">Add a row</a></div></div>

  <div class="card"><h2>A quiet place meanwhile</h2>
    <div class="rowline"><span><b>Coffee at The Residents&rsquo; Club</b><small>Tue, Jan 19 &middot; 10:00 AM to 12:15 PM</small></span><span class="grow"></span><a class="b sm" href="event.html">Open the event</a><a class="b sm" href="#">Change</a></div></div>

  <div class="card"><h2>The letter</h2>
    <div class="rowline"><span><b>Fire and life safety testing, January 19</b><small>One page &middot; kept on our own site</small></span><span class="grow"></span><a class="b sm" href="#">Replace</a><a class="b sm" href="#">Remove</a></div></div>
</div>

<aside class="rail">
  <div class="card"><h2>As a resident will see it</h2>
    <div class="pvd"><small>Your home &middot; Unit 61B</small><b>11:30 AM to 12:15 PM</b>
      <p>Alarms and strobes for the whole 45 minutes. Being out for that hour is the easy way through it.</p></div>
    <p class="note">Each resident sees their own floor&rsquo;s hour. <a href="../blend/notice.html">Open the notice</a></p></div>
  <div class="card"><h2>Say it once {i("The email and the elevator posting go out the way they do now. These carry the same words as the notice, so nothing is typed twice, and the sheet&rsquo;s square leads to the notice, which stays current after the paper is up.")}</h2>
    <div class="say"><a class="b" href="#">Copy the words for the email</a><a class="b" href="../sheets/notice.html">Print the sheet for the elevator</a></div>
    <div class="paper"><small>181 FREMONT</small><b>Fire and life safety testing</b><em>Tuesday, January 19<br>10:00 AM to 1:00 PM</em>
      <p>Alarms and strobes, floor by floor from the top down. Each floor has its own 45 minutes.</p>
      <div class="sq">{qr_svg("https://181residents.com/n/fire-and-life-safety")}<span>Your own floor&rsquo;s hour, and anything that changes, is here.</span><img src="../img/logo-181.svg" alt="181 Fremont Residences" style="flex:none;height:62px;margin-left:auto"></div></div></div>
</aside>
</div>
"""
    return shell("Fire and life safety testing", "Notices", bar, body, who="Graham")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name, fn in (("events.html", events), ("event.html", event), ("notices.html", notices), ("notice.html", notice), ("notice-up.html", notice_up), ("staff.html", staff),
                     ("requests.html", requests), ("request.html", request_one), ("directory.html", directory)):
        with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(fn())
    print("built 9 staff screens")
