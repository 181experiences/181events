#!/usr/bin/env python3
"""181residents.com 2.0, on paper. MOCKUPS.

Leo, Dec 23: building notices are emailed and posted in the elevator. If the
site is where a notice or an event is written, it can hand over the sheet
too, so nothing is typed twice. He asked for the layout. Three sheets:

  sheets/notice.html   a planned notice (the yearly fire and life safety test)
  sheets/urgent.html   an urgent one (an elevator out of service)
  sheets/event.html    an event (a community dinner)

Each is one letter page, 8.5 by 11, upright. What shaped the layout:
  It is read standing, a few feet away, in the time an elevator takes. So
  one big title, the day and hours under it, and one sentence. Detail stays
  on the site, and the square at the foot leads there.
  Paper cannot change. A notice on the site takes updates; the sheet does
  not. So the sheet says where the current word is, carries the date it was
  printed, and says when it comes down, so an old one is easy to spot.
  It prints on the office printer with no settings to change: white paper,
  nothing that depends on "print background graphics", and no heavy ink.
  The urgent sheet is told apart by its color and a bar across the top,
  both of which print.
  A signed-in resident sees their own floor's hour on the site. Paper cannot
  know who is reading, so the sheet lists every floor.
  The building's logo closes every sheet, at the bottom (Leo, Dec 23: Scott
  loves the branded logo, the building with "181 Fremont Residences", and it
  goes on the bottom). It is the building's own drawing, read out of the
  brand folder's Illustrator file by make_logo.py into img/logo-181.svg,
  shape for shape, and set large enough that its three lines of words read
  from where a resident stands. It shares the foot of the page with the
  square, so the two things a sheet always carries sit on one line.

Every size is a share of the page's width, so the same sheet shows whole on
a phone, on a desk and on paper. No scripts. Sample content.

Run: python build_sheets.py
"""
import os

from build_blend import qr_svg

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "sheets")

CSS = r"""
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:#d9d6d0;color:#2b2620;font-family:'Hanken Grotesk',-apple-system,'Segoe UI',sans-serif}
.mock{display:flex;gap:6px 18px;flex-wrap:wrap;justify-content:center;background:#1b3a6b;color:#fff;font:600 11.5px/1.3 Arial,sans-serif;letter-spacing:.12em;text-transform:uppercase;padding:7px 12px}
.mock a{color:#cfe0ff;text-decoration:underline;text-underline-offset:3px}
.stage{padding:22px 12px 40px}
.paper{container-type:inline-size;position:relative;width:min(816px,100%);aspect-ratio:8.5/11;margin:0 auto;background:#fff;overflow:hidden;box-shadow:0 1px 2px rgba(0,0,0,.2),0 26px 44px -26px rgba(0,0,0,.55)}
.in{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;text-align:center;padding:6.6cqw 9cqw 5.6cqw}
/* a fine brass line just inside the edge: a border, so it prints */
.in::before{content:"";position:absolute;inset:3.4cqw;border:.14cqw solid #a67c36;pointer-events:none}
.house{font-family:'Marcellus',Georgia,serif;font-size:2.7cqw;letter-spacing:.34em;margin-right:-.34em;color:#2b2620}
.orn{display:flex;align-items:center;justify-content:center;gap:1.4cqw;margin:1.2cqw 0 2.6cqw}
.orn::before,.orn::after{content:"";width:6cqw;border-top:.14cqw solid #a67c36}
.orn i{width:.9cqw;height:.9cqw;border:.45cqw solid #a67c36;transform:rotate(45deg)}
.caps{font-size:1.75cqw;letter-spacing:.3em;margin-right:-.3em;text-transform:uppercase;font-weight:700;color:#8a6838}
h1{margin:2cqw 0 0;font-family:'Marcellus',Georgia,serif;font-weight:400;font-size:7.2cqw;line-height:1.06;color:#2b2620}
.when{margin-top:3cqw;font-size:2.55cqw;letter-spacing:.16em;text-transform:uppercase;font-weight:700;line-height:1.6}
.tag{margin-top:2cqw;padding:.8cqw 1.8cqw .7cqw;border:.2cqw solid #2b2620;font-size:1.6cqw;letter-spacing:.22em;text-transform:uppercase;font-weight:700}
.say{margin:3.6cqw 0 0;max-width:68cqw;font-size:3.05cqw;line-height:1.42;color:#3d362d}
.say.big{font-family:'Marcellus',Georgia,serif;font-size:4.7cqw;line-height:1.25;color:#2b2620;max-width:74cqw}
.hours{margin-top:3.2cqw}
.hours p{margin:.8cqw 0 0;font-size:2.75cqw;color:#2b2620}
.hours b{font-weight:700;color:#8a6838;margin-left:1.6cqw}
.also{margin:2.4cqw 0 0;max-width:66cqw;font-size:2.45cqw;line-height:1.45;color:#6a6055}
.base{margin-top:auto;padding-top:3cqw;width:100%;display:flex;align-items:flex-end;justify-content:space-between;gap:4cqw}
.foot{flex:1;min-width:0;display:flex;align-items:center;gap:3cqw;text-align:left}
.foot svg{flex:none;width:12.5cqw;height:12.5cqw}
.foot b{display:block;font-family:'Marcellus',Georgia,serif;font-weight:400;font-size:3.1cqw;line-height:1.2;color:#2b2620}
.foot span{display:block;margin-top:.8cqw;font-size:2.1cqw;line-height:1.4;color:#6a6055}
.fine{margin-top:3cqw;font-size:1.45cqw;letter-spacing:.2em;text-transform:uppercase;font-weight:600;color:#6a6055;line-height:1.7}
/* the building's logo closes the sheet */
.brand{flex:none}
.brand img{display:block;height:17cqw;width:auto}
.brand.stand{padding:1.3cqw 4.4cqw 1.1cqw;border:.14cqw dashed #a67c36}
.brand.stand span{display:block;margin-top:.4cqw;font-size:1.5cqw;letter-spacing:.42em;margin-right:-.42em;text-transform:uppercase;font-weight:600;color:#6a6055}
.brand.stand em{display:block;margin-top:.7cqw;font-style:normal;font-size:1.2cqw;color:#8a6838}

/* urgent: a bar across the top and its own color. Both are borders and text, so both print. */
.urgent .in{border-top:3.2cqw solid #8a1f25;padding-top:8cqw}
.urgent .in::before{top:3.4cqw;border-color:#8a1f25}
.urgent .caps,.urgent h1{color:#8a1f25}
.urgent .orn::before,.urgent .orn::after,.urgent .orn i{border-color:#8a1f25}
.urgent h1{font-size:9cqw}

/* an event: the photograph leads. A real image, so it prints. */
.event .in{padding:0 0 4.6cqw}
.event .in::before{display:none}
.event .pic{position:relative;width:100%;height:45cqw;flex:none}
.event .pic img{display:block;width:100%;height:100%;object-fit:cover;object-position:50% 62%}
.event .pic::after{content:"";position:absolute;inset:2.4cqw;border:.14cqw solid #e6c98a}
.event .orn{margin:4.6cqw 0 3cqw}
.event h1{font-size:8.6cqw}
.event .base{padding-left:9cqw;padding-right:9cqw}

@page{size:8.5in 11in;margin:0}
@media print{
  body{background:#fff}
  .mock{display:none}
  .stage{padding:0}
  .paper{width:8.5in;box-shadow:none}
}
"""


def sheet(name, title, cls, body):
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} &middot; the printed sheet &middot; mockup</title>
<meta name="robots" content="noindex, nofollow">
<link rel="stylesheet" href="../fonts/fonts.css">
<style>{CSS}</style>
</head>
<body>
<div class="mock"><span>Mockup &middot; the printed sheet &middot; 8.5 by 11</span><a href="notice.html">A notice</a><a href="urgent.html">An urgent one</a><a href="event.html">An event</a><a href="../index.html">All screens</a></div>
<div class="stage"><article class="paper {cls}"><div class="in">{body}</div></article></div>
</body>
</html>
"""


TOP = '<div class="orn"><i></i></div>'
LOGO = next((f for f in ("logo-181.svg", "logo-181.png") if os.path.exists(os.path.join(HERE, "img", f))), None)
BRAND = (f'<div class="brand"><img src="../img/{LOGO}" alt="181 Fremont Residences"></div>' if LOGO else
         '<div class="brand stand"><div class="house">181 FREMONT</div><span>Residences</span><em>The logo goes here</em></div>')


def notice():
    hours = (("Units 70 to 67", "10:00 to 10:45 AM"), ("Units 66 to 62", "10:45 to 11:30 AM"),
             ("Units 61 to 57", "11:30 AM to 12:15 PM"), ("Units 56 to 54, and the Club", "12:15 to 1:00 PM"))
    return f"""
{TOP}
<span class="caps">From the building</span>
<h1>Fire and life safety testing</h1>
<div class="when">Tuesday, January 19<br>10:00 AM to 1:00 PM</div>
<div class="tag">New date &middot; it was January 6</div>
<p class="say">Alarms and strobes, floor by floor from the top down. Each floor has its own 45 minutes.</p>
<div class="hours">{"".join(f"<p>{u}<b>{h}</b></p>" for u, h in hours)}</div>
<p class="also">Coffee at The Residents&rsquo; Club from 10:00 AM to 12:15 PM, away from the noise.</p>
<div class="base"><div class="foot">{qr_svg("https://181residents.com/n/fire-and-life-safety")}
  <div><b>Anything that changes is here first</b><span>Point your camera at the square, or open 181residents.com and choose Notices.</span></div></div>{BRAND}</div>
<div class="fine">Printed January 14 &middot; Comes down January 19</div>
"""


def urgent():
    return f"""
{TOP}
<span class="caps">Happening now</span>
<h1>Elevator K is out of service</h1>
<div class="when">Since 8:40 AM &middot; Tuesday, January 19</div>
<p class="say big">Elevator L and the service elevator are running.</p>
<p class="say">Please allow a few extra minutes.</p>
<div class="base"><div class="foot">{qr_svg("https://181residents.com/n/elevator-k")}
  <div><b>The latest word is here</b><span>This sheet cannot change. The notice on 181residents.com does, the moment there is news.</span></div></div>{BRAND}</div>
<div class="fine">Marcus &middot; Printed 8:45 AM &middot; Comes down when it is back</div>
"""


def event():
    return f"""
<div class="pic"><img src="../img/dining.jpg" alt=""></div>
{TOP}
<span class="caps">Community Dinner</span>
<h1>A Winter Table</h1>
<div class="when">Friday, January 15 &middot; 6:30 PM<br>The Dining Room</div>
<p class="say">One long table, set for the season. Three courses, served family style, with wine poured alongside.</p>
<div class="base"><div class="foot">{qr_svg("https://181residents.com/q/a-winter-table")}
  <div><b>RSVP by Wednesday, January 13</b><span>Point your camera at the square, or open 181residents.com.</span></div></div>{BRAND}</div>
<div class="fine">The Residents&rsquo; Club &middot; Resident Experiences</div>
"""


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name, title, cls, fn in (("notice.html", "A notice", "", notice), ("urgent.html", "An urgent notice", "urgent", urgent),
                                 ("event.html", "An event", "event", event)):
        with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(sheet(name, title, cls, fn()))
    print("built 3 printed sheets")
