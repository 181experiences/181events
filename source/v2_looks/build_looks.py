#!/usr/bin/env python3
"""181residents.com, version 2.0: three looks to choose between. MOCKUPS.

The same two screens in each look, so the choice is about the look and nothing
else: the home screen (the site as the residents' go-to, not only the Club's
calendar) and one information page (Hosting), drawn the welcoming way the
Friendsgiving and Gala pages are: a photograph, a headline, a few facts, one
paragraph, a button, and the detail behind a click.

  blend/       Leo's pick: limestone, with marble and brass, and a building notice
  limestone/   light and warm, from the pale stone wall in the lounge
  steel/       dusk and brushed metal, with the tower's diagonal lines
  brass/       dark marble and brass, from the bar

Everything is made here: the surfaces come from make_textures.py, the fonts
and the four photographs are the site's own, and no page runs a script.
Sample content throughout. Nothing here is published.

Run: python build_looks.py -> index.html and the three folders beside it.
"""
import html, os

HERE = os.path.dirname(os.path.abspath(__file__))
e = html.escape

LOOKS = [
    ("blend", "Limestone and brass", "The blend. Limestone&rsquo;s light ground and pale slabs, with the brass line, the picture doors and the dark marble of the bar. A notice from the building lands at the top."),
    ("limestone", "Limestone", "Light and warm. Honed stone underfoot, pale marble for anything you can press, bronze for the fine lines."),
    ("steel", "Steel", "Dusk and brushed metal. The tower&rsquo;s diagonal braces run through the page, and the light is the lit crown."),
    ("brass", "Marble and brass", "Dark and warm, taken from the bar: black marble, brass, and the pictures doing the welcoming."),
]

# ------------------------------------------------------------------ the content, shared
EVENTS = [
    ("Wed", "6", "January", "7:00 AM", "Caf&eacute; 181", "Coffee and pastries in the South Lounge."),
    ("Thu", "7", "January", "5:30 PM", "Happy Hour", "The full bar, and the terrace doors open if the evening allows."),
    ("Tue", "12", "January", "4:30 PM", "Book Club", "This month&rsquo;s book, and a glass of something."),
]
DOORS = [
    ("club", "The Residents&rsquo; Club", "The calendar, your RSVPs, and what is on this week.", "bar", "50% 60%"),
    ("hosting", "Hosting", "The Dining Room and South Lounge Bar, for your own occasion.", "dining", "50% 70%"),
    ("building", "The Building", "Amenities, hours, and who to call.", "tower", "64% 40%"),
    ("around", "The Neighborhood", "Where we send residents to eat, and what is nearby.", "tower", "8% 62%"),
    ("notes", "Neighbor Notes", "Pin a note, and see who is in.", "lounge", "82% 50%"),
    ("us", "Resident Experiences", "Write to us. We answer within one business day.", "lounge", "20% 60%"),
]
HOW = ("Tell us the date you have in mind. Introduce us to your vendors, and we arrange their insurance with them "
       "directly. Sign the agreement, and with two checks the date is yours. Then share your guest list a day ahead, "
       "so the lobby can welcome each guest by name.")
INSURANCE = ("Each vendor sends us a certificate of insurance before the day, and with it they are cleared to come up. "
             "Introduce us, and we arrange it with them directly.")
FOLDS = [
    ("Fees and timing", "A $1,500 deposit, returned after the event, and a $350 cleaning fee. We ask for everything seven days ahead, or fourteen for fifty guests or more."),
    ("The kitchen", "A residential kitchen, ideal for finishing and plating. A full menu is best prepared ahead, and we are glad to tell you what equipment is here."),
    ("Guests and arrivals", "The lobby welcomes your guests by name, from your list. Late additions are no trouble. Just let us know."),
    ("Music", "Music plays through the house system, which our team runs for you. Send a playlist ahead. Live music or a DJ is welcome when arranged in advance."),
    ("Parking and the loading dock", "We reserve the dock ahead for each vehicle. Parking here is limited, so offsite parking is the surest choice."),
    ("Documents", "The agreement, the planning notes, and two pages to pass to your vendors."),
]
CONTACT = ("Resident Experience Manager", "leonardo@181sf.com", "(415) 426-7830")


def page(look, title, css, body, here):
    names = {k: n for k, n, _ in LOOKS}
    order = [k for k, _, _ in LOOKS]
    nxt = order[(order.index(look) + 1) % len(order)]
    other = ("hosting.html", "The hosting page") if here == "home" else ("index.html", "The home screen")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{title} &middot; {names[look]} &middot; mockup</title>
<meta name="robots" content="noindex, nofollow">
<link rel="stylesheet" href="../fonts/fonts.css">
<style>
*{{box-sizing:border-box}}
html{{-webkit-text-size-adjust:100%}}
body{{margin:0;font-family:'Hanken Grotesk',-apple-system,'Segoe UI',sans-serif;font-size:18px;line-height:1.6}}
img{{display:block;max-width:100%}}
a{{color:inherit}}
summary{{list-style:none;cursor:pointer}}
summary::-webkit-details-marker{{display:none}}
.mock{{display:flex;gap:6px 18px;flex-wrap:wrap;align-items:center;justify-content:center;background:#1b3a6b;color:#fff;
  font:600 11.5px/1.3 Arial,sans-serif;letter-spacing:.12em;text-transform:uppercase;padding:8px 12px;
  padding-top:max(8px,env(safe-area-inset-top))}}
.mock a{{color:#cfe0ff;text-underline-offset:3px}}
{css}
</style>
</head>
<body class="{here}">
<div class="mock"><span>Mockup &middot; {names[look]} &middot; sample content</span><a href="{other[0]}">{other[1]}</a><a href="../{nxt}/{'index.html' if here == 'home' else 'hosting.html'}">Next look: {names[nxt]}</a><a href="../index.html">All looks</a></div>
{body}
</body>
</html>
"""


# ================================================================== 1. LIMESTONE
LIME_CSS = r"""
:root{--ink:#2b2620;--soft:#6a6055;--bronze:#8a6838;--bronze-2:#a98450;--stone:#ece6da}
body{background:#e9e2d5 url(../tex/limestone.jpg) 0 0/640px;color:var(--ink)}
h1,h2,h3,.serif{font-family:'Marcellus',Georgia,serif;font-weight:400}
/* cut into the stone: a darker letter with a lit lower edge */
.cut{color:#4a4136;text-shadow:0 1px 0 rgba(255,255,255,.75)}
.caps{font-size:12px;letter-spacing:.24em;text-transform:uppercase;font-weight:600;color:var(--bronze)}
.wrap{max-width:1040px;margin:0 auto;padding:0 22px}
.top{position:absolute;left:0;right:0;z-index:2;display:flex;justify-content:space-between;align-items:baseline;padding:18px 22px;color:#fff}
.top .wm{font-family:'Marcellus',serif;font-size:21px;letter-spacing:.2em}
.top a{font-size:13px;letter-spacing:.14em;text-transform:uppercase;text-decoration:none;font-weight:600}
.hero{position:relative;height:min(68vh,620px);min-height:440px;overflow:hidden}
.hero img{width:100%;height:100%;object-fit:cover}
.hero::after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(20,16,10,.42) 0,rgba(20,16,10,0) 30%,rgba(20,16,10,0) 44%,rgba(24,18,10,.6) 70%,rgba(24,18,10,.86) 100%)}
.hero .say{position:absolute;left:0;right:0;bottom:0;z-index:1;padding:0 22px 34px;color:#fff;max-width:1040px;margin:0 auto}
.hero h1{font-size:clamp(40px,9vw,64px);line-height:1.05;margin:0 0 8px}
.hero p{margin:0;font-size:clamp(17px,4.2vw,20px);max-width:26em;color:#f1ebe0}
section{padding:46px 0 8px}
.lead{text-align:center;margin:0 0 26px}
.lead h2{font-size:clamp(27px,6vw,36px);margin:8px 0 0;line-height:1.15}
.lead::after{content:"";display:block;width:46px;height:2px;margin:16px auto 0;background:linear-gradient(90deg,var(--bronze),var(--bronze-2),var(--bronze))}
/* the week: three lines, the date carved beside each */
.week{max-width:620px;margin:0 auto}
.week a{display:grid;grid-template-columns:74px 1fr;gap:18px;align-items:center;padding:13px 0;text-decoration:none}
.week .d{text-align:center}
.week .d b{display:block;font-family:'Marcellus',serif;font-weight:400;font-size:38px;line-height:1}
.week .d span{font-size:11px;letter-spacing:.2em;text-transform:uppercase;font-weight:600;color:var(--soft)}
.week h3{font-size:23px;margin:0;line-height:1.2}
.week p{margin:2px 0 0;font-size:16px;color:var(--soft)}
.week .when{color:var(--bronze);font-weight:600}
.more{display:block;text-align:center;margin:18px 0 0;font-size:13px;letter-spacing:.18em;text-transform:uppercase;font-weight:600;color:var(--bronze);text-decoration:none}
/* the doors: slabs of pale marble resting on the stone */
.doors{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.door{position:relative;display:block;text-decoration:none;border-radius:3px;overflow:hidden;
  background:#f4f2ee url(../tex/marble-pale.jpg) var(--p,0 0)/760px;
  box-shadow:inset 0 1px 0 #fff,inset 0 0 0 1px rgba(255,255,255,.5),0 1px 1px rgba(70,52,24,.18),0 14px 26px -16px rgba(70,52,24,.55)}
.door .t{padding:18px 16px 20px}
.door h3{font-size:clamp(19px,4.8vw,24px);margin:0;line-height:1.2}
.door h3::after{content:"";display:block;width:26px;height:1.5px;background:var(--bronze-2);margin:10px 0 9px}
.door p{margin:0;font-size:15px;line-height:1.45;color:var(--soft)}
.door.pic{grid-column:1 / -1}
.door.pic img{width:100%;aspect-ratio:16/9;object-fit:cover}
@media(min-width:760px){
  .doors{grid-template-columns:repeat(4,1fr);gap:18px}
  .door.pic{grid-column:span 2}
  .door .t{padding:22px 22px 26px}
}
footer{text-align:center;padding:54px 22px 46px;font-family:'Marcellus',serif;letter-spacing:.2em;font-size:15px}
footer small{display:block;font-family:'Hanken Grotesk',sans-serif;letter-spacing:.2em;font-size:11px;text-transform:uppercase;color:var(--soft);margin-top:6px;font-weight:600}

/* the information page */
.info .hero{height:min(58vh,560px);min-height:360px}
.info .hero::after{background:linear-gradient(180deg,rgba(20,16,10,.42) 0,rgba(20,16,10,0) 30%)}
.intro{text-align:center;max-width:680px;margin:0 auto;padding:40px 22px 0}
.intro h1{font-size:clamp(34px,8vw,52px);line-height:1.08;margin:10px 0 0}
.intro .rule{width:46px;height:2px;margin:20px auto;background:linear-gradient(90deg,var(--bronze),var(--bronze-2),var(--bronze))}
.intro .facts{font-size:12.5px;letter-spacing:.2em;text-transform:uppercase;font-weight:600;color:var(--soft);line-height:2}
.intro p.l{font-size:clamp(18px,4.6vw,21px);margin:20px 0 0;color:#3d362d}
.btns{display:flex;gap:12px;flex-wrap:wrap;justify-content:center;margin:28px 0 0}
.btn{display:inline-flex;align-items:center;min-height:52px;padding:0 26px;border-radius:2px;text-decoration:none;
  font-size:13px;letter-spacing:.18em;text-transform:uppercase;font-weight:600;color:#fff;
  background:linear-gradient(180deg,#a17c47,#7d5d2f);box-shadow:inset 0 1px 0 rgba(255,255,255,.35),0 8px 16px -10px rgba(70,52,24,.7)}
.btn.q{background:none;color:var(--bronze);box-shadow:inset 0 0 0 1.5px var(--bronze-2)}
.prose{max-width:620px;margin:0 auto;padding:0 22px}
.prose h2{font-size:clamp(25px,5.6vw,31px);margin:44px 0 10px;line-height:1.2}
.prose p{margin:0 0 14px;color:#3d362d}
figure.set{margin:40px auto 0;max-width:760px;padding:0 22px}
figure.set img{width:100%;aspect-ratio:4/3;object-fit:cover;object-position:50% 64%;border-radius:2px;box-shadow:0 0 0 10px rgba(255,255,255,.55),0 22px 36px -22px rgba(70,52,24,.7)}
figcaption{text-align:center;margin-top:22px;font-size:11.5px;letter-spacing:.22em;text-transform:uppercase;font-weight:600;color:var(--soft)}
.folds{max-width:620px;margin:0 auto;padding:0 22px;display:grid;gap:10px}
details{border-radius:3px;background:#f4f2ee url(../tex/marble-pale.jpg) var(--p,0 0)/760px;
  box-shadow:inset 0 1px 0 #fff,0 1px 1px rgba(70,52,24,.18),0 12px 22px -16px rgba(70,52,24,.5)}
summary{display:flex;justify-content:space-between;align-items:center;gap:14px;min-height:60px;padding:0 18px;font-family:'Marcellus',serif;font-size:20px}
summary::after{content:"+";font-family:'Hanken Grotesk',sans-serif;font-size:24px;font-weight:300;color:var(--bronze)}
details[open] summary::after{content:"\2212"}
details p{margin:0;padding:0 18px 18px;font-size:16.5px;color:#3d362d}
.ask{text-align:center;padding:44px 22px 0}
.ask a{display:block;text-decoration:none;font-family:'Marcellus',serif;font-size:clamp(20px,5vw,24px)}
"""


def lime_home():
    week = "".join(
        f'<a href="#"><div class="d cut"><b>{d}</b><span>{dow}</span></div>'
        f'<div><h3 class="cut">{t}</h3><p><span class="when">{tm}</span> &middot; {s}</p></div></a>'
        for dow, d, mo, tm, t, s in EVENTS)
    pos = ["0 0", "-300px -180px", "-120px -520px", "-460px -80px", "-220px -360px", "-520px -600px"]
    doors = ""
    for i, (k, t, s, img, op) in enumerate(DOORS):
        href = "hosting.html" if k == "hosting" else "#"
        if i < 2:
            doors += (f'<a class="door pic" href="{href}" style="--p:{pos[i]}"><img src="../img/{img}.jpg" alt="" style="object-position:{op}">'
                      f'<div class="t"><h3 class="cut">{t}</h3><p>{s}</p></div></a>')
        else:
            doors += f'<a class="door" href="{href}" style="--p:{pos[i]}"><div class="t"><h3 class="cut">{t}</h3><p>{s}</p></div></a>'
    return f"""
<header class="top"><span class="wm">181 FREMONT</span><a href="#">My RSVPs</a></header>
<div class="hero"><img src="../img/lounge.jpg" alt="" style="object-position:62% 50%">
  <div class="say"><h1>Welcome home.</h1><p>The Club, the building and the neighborhood, in one place.</p></div></div>
<div class="wrap">
<section>
  <div class="lead"><span class="caps">This week</span><h2 class="cut">At The Residents&rsquo; Club</h2></div>
  <div class="week">{week}</div>
  <a class="more" href="#">The full calendar</a>
</section>
<section>
  <div class="lead"><span class="caps">181 Fremont</span><h2 class="cut">Everything else</h2></div>
  <div class="doors">{doors}</div>
</section>
</div>
<footer class="cut">181 FREMONT<small>The Residents&rsquo; Club &middot; Resident Experiences</small></footer>
"""


def lime_info():
    pos = ["0 0", "-300px -180px", "-120px -520px", "-460px -80px", "-220px -360px", "-520px -600px"]
    folds = "".join(f'<details style="--p:{pos[i]}"><summary class="cut">{t}</summary><p>{b}</p></details>' for i, (t, b) in enumerate(FOLDS))
    return f"""
<header class="top"><span class="wm">181 FREMONT</span><a href="index.html">Home</a></header>
<div class="hero"><img src="../img/bar.jpg" alt="" style="object-position:50% 58%"></div>
<div class="intro">
  <span class="caps">The Residents&rsquo; Club</span>
  <h1 class="cut">Hosting at The Residents&rsquo; Club</h1>
  <div class="rule"></div>
  <div class="facts">Fifty guests, comfortably<br>Five days a week &middot; 8:00 AM to 10:00 PM</div>
  <p class="l">Reserve the Dining Room and South Lounge Bar, bring in whoever you like to cook and pour, and we take care of the room around you.</p>
  <div class="btns"><a class="btn" href="#">Ask about a date</a><a class="btn q" href="#">Introduce your vendor</a></div>
</div>
<div class="prose">
  <h2 class="cut">How it works</h2>
  <p>{HOW}</p>
</div>
<figure class="set"><img src="../img/dining.jpg" alt=""><figcaption>The Dining Room</figcaption></figure>
<div class="prose">
  <h2 class="cut">Leave the insurance to us</h2>
  <p>{INSURANCE}</p>
  <h2 class="cut">Good to know</h2>
</div>
<div class="folds">{folds}</div>
<div class="ask"><span class="caps">{CONTACT[0]}</span><a class="cut" href="#">{CONTACT[1]}</a><a class="cut" href="#">{CONTACT[2]}</a></div>
<footer class="cut">181 FREMONT<small>The Residents&rsquo; Club &middot; Resident Experiences</small></footer>
"""


# ================================================================== 2. STEEL
# The braces: long lines leaning the way the tower's do, crossing in tall diamonds.
GRID = ("url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='220' height='520' viewBox='0 0 220 520'%3E"
        "%3Cpath d='M0 520L220 0M0 0l220 520' fill='none' stroke='%23aebccb' stroke-opacity='.11' stroke-width='1'/%3E%3C/svg%3E\")")
STEEL_CSS = r"""
:root{--night:#0c1117;--plate:#161d26;--text:#e8edf2;--mute:#93a1b0;--lit:#f0c27a;--edge:#c9d2dc}
body{background:var(--night) GRID 50% 0;color:var(--text)}
h1,h2,h3{font-weight:300;letter-spacing:.16em;text-transform:uppercase;margin:0}
.caps{font-size:11.5px;letter-spacing:.3em;text-transform:uppercase;font-weight:600;color:var(--lit)}
.wrap{max-width:1040px;margin:0 auto;padding:0 22px}
.top{position:absolute;left:0;right:0;z-index:3;display:flex;justify-content:space-between;align-items:center;padding:18px 22px}
.top .wm{font-weight:300;font-size:19px;letter-spacing:.34em}
.top .wm b{font-weight:600}
.top a{font-size:12px;letter-spacing:.22em;text-transform:uppercase;text-decoration:none;font-weight:600}
/* the picture ends on the tower's own angle */
.hero{position:relative;height:min(84vh,760px);min-height:520px;clip-path:polygon(0 0,100% 0,100% calc(100% - 9vw),0 100%);overflow:hidden}
.hero img{width:100%;height:100%;object-fit:cover}
.hero::after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(8,12,18,.6) 0,rgba(8,12,18,0) 26%,rgba(8,12,18,0) 46%,rgba(8,12,18,.9) 100%)}
.hero .say{position:absolute;left:0;right:0;bottom:calc(9vw + 26px);z-index:1;padding:0 22px;max-width:1040px;margin:0 auto}
.hero h1{font-size:clamp(30px,8.4vw,58px);line-height:1.12;letter-spacing:.2em}
.hero p{margin:14px 0 0;font-size:clamp(16.5px,4.2vw,19px);color:#cfd8e2;max-width:24em}
.bar{display:block;width:64px;height:3px;margin:0 0 18px;background:linear-gradient(90deg,#fff,#8e99a6 40%,#e9eef3 60%,#7d8996);transform:skewX(-24deg)}
section{padding:38px 0 10px}
.lead{margin:0 0 20px}
.lead h2{font-size:clamp(21px,5.2vw,28px);margin-top:10px}
/* the week: time in the crown's light, the name in steel */
.week a{display:block;text-decoration:none;padding:14px 0 14px 22px;position:relative}
.week a::before{content:"";position:absolute;left:0;top:14px;bottom:14px;width:2px;background:linear-gradient(180deg,#e9eef3,#6f7b89);transform:skewX(-14deg)}
.week .when{font-size:12px;letter-spacing:.22em;text-transform:uppercase;font-weight:600;color:var(--lit)}
.week h3{font-size:21px;letter-spacing:.12em;margin:3px 0 2px}
.week p{margin:0;font-size:16px;color:var(--mute)}
.more{display:inline-block;margin:14px 0 0 22px;font-size:12px;letter-spacing:.24em;text-transform:uppercase;font-weight:600;color:var(--edge);text-decoration:none}
.more::after{content:" \2197"}
/* the doors: brushed plates, each cut on the slant */
.doors{display:grid;gap:12px}
.door{position:relative;display:grid;grid-template-columns:1fr;text-decoration:none;min-height:96px;overflow:hidden;
  clip-path:polygon(0 0,100% 0,calc(100% - 26px) 100%,0 100%);
  background:linear-gradient(100deg,rgba(255,255,255,.07) 0,rgba(255,255,255,0) 26%,rgba(255,255,255,.12) 52%,rgba(255,255,255,0) 70%),url(../tex/steel-dark.jpg) var(--p,0 0)/900px;
  box-shadow:inset 0 1px 0 rgba(255,255,255,.28),inset 0 -1px 0 rgba(0,0,0,.6)}
.door .t{padding:17px 44px 18px 20px;align-self:center}
.door h3{font-size:17.5px;letter-spacing:.2em;font-weight:400}
.door p{margin:5px 0 0;font-size:15px;line-height:1.45;color:var(--mute)}
.door.pic{min-height:0}
.door.pic img{width:100%;aspect-ratio:16/8;object-fit:cover;filter:saturate(.82) contrast(1.04)}
.door.pic .t{padding-top:15px}
@media(min-width:760px){
  .doors{grid-template-columns:1fr 1fr;gap:16px 20px}
  .week{display:grid;grid-template-columns:repeat(3,1fr);gap:20px}
}
footer{padding:60px 22px 46px;font-size:12px;letter-spacing:.3em;text-transform:uppercase;color:var(--mute);max-width:1040px;margin:0 auto}
footer b{display:block;color:var(--text);font-weight:300;font-size:19px;letter-spacing:.34em;margin-bottom:8px}

/* the information page */
.info .hero{height:min(62vh,600px);min-height:400px}
.info .hero::after{background:linear-gradient(180deg,rgba(8,12,18,.6) 0,rgba(8,12,18,0) 30%,rgba(8,12,18,0) 60%,rgba(8,12,18,.55) 100%)}
.intro{max-width:720px;margin:0 auto;padding:8px 22px 0}
.intro h1{font-size:clamp(27px,7vw,44px);line-height:1.2;letter-spacing:.18em;margin-top:12px}
.intro .facts{margin:20px 0 0;font-size:12px;letter-spacing:.2em;text-transform:uppercase;font-weight:600;color:var(--mute);line-height:2}
.intro .facts i{font-style:normal;color:var(--lit);padding:0 8px}
.intro p.l{font-size:clamp(18px,4.6vw,21px);margin:20px 0 0;color:#d6dee7;font-weight:300}
.btns{display:flex;gap:12px;flex-wrap:wrap;margin:28px 0 0}
/* the button is the bright plate: brushed steel that catches the light */
.btn{display:inline-flex;align-items:center;min-height:54px;padding:0 40px 0 24px;text-decoration:none;color:#10161d;
  font-size:12.5px;letter-spacing:.24em;text-transform:uppercase;font-weight:700;
  clip-path:polygon(0 0,100% 0,calc(100% - 20px) 100%,0 100%);
  background:linear-gradient(100deg,rgba(255,255,255,0) 20%,rgba(255,255,255,.7) 46%,rgba(255,255,255,0) 62%),url(../tex/steel.jpg) 0 0/700px}
.btn.q{color:var(--text);background:linear-gradient(100deg,rgba(255,255,255,.07) 0,rgba(255,255,255,0) 30%,rgba(255,255,255,.12) 56%,rgba(255,255,255,0) 74%),url(../tex/steel-dark.jpg) 0 0/900px;box-shadow:inset 0 1px 0 rgba(255,255,255,.28)}
.prose{max-width:720px;margin:0 auto;padding:0 22px}
.prose h2{font-size:clamp(19px,4.8vw,24px);margin:46px 0 12px}
.prose h2::before{content:"";display:block;width:44px;height:2px;margin-bottom:16px;background:linear-gradient(90deg,#fff,#7d8996);transform:skewX(-24deg)}
.prose p{margin:0 0 14px;color:#c9d2dc}
figure.set{margin:42px 0 0;position:relative}
figure.set img{width:100%;aspect-ratio:16/10;object-fit:cover;object-position:50% 66%;clip-path:polygon(0 9vw,100% 0,100% calc(100% - 9vw),0 100%);filter:saturate(.85)}
figcaption{max-width:720px;margin:14px auto 0;padding:0 22px;font-size:11.5px;letter-spacing:.3em;text-transform:uppercase;font-weight:600;color:var(--mute)}
@media(min-width:900px){figure.set img{aspect-ratio:21/9;clip-path:polygon(0 80px,100% 0,100% calc(100% - 80px),0 100%)}figcaption{margin-top:14px}}
.folds{max-width:720px;margin:0 auto;padding:0 22px;display:grid;gap:10px}
details{clip-path:polygon(0 0,100% 0,calc(100% - 22px) 100%,0 100%);
  background:linear-gradient(100deg,rgba(255,255,255,.06) 0,rgba(255,255,255,0) 26%,rgba(255,255,255,.1) 52%,rgba(255,255,255,0) 70%),url(../tex/steel-dark.jpg) var(--p,0 0)/900px;
  box-shadow:inset 0 1px 0 rgba(255,255,255,.26)}
summary{display:flex;justify-content:space-between;align-items:center;gap:14px;min-height:60px;padding:0 44px 0 20px;font-size:15.5px;letter-spacing:.2em;text-transform:uppercase}
summary::after{content:"+";font-size:24px;font-weight:300;color:var(--lit)}
details[open] summary::after{content:"\2212"}
details p{margin:0;padding:0 44px 20px 20px;font-size:16.5px;color:#c9d2dc}
.ask{max-width:720px;margin:0 auto;padding:46px 22px 0}
.ask a{display:block;text-decoration:none;font-weight:300;font-size:clamp(19px,4.8vw,23px);letter-spacing:.04em;margin-top:4px}
""".replace("GRID", GRID)


def steel_home():
    week = "".join(
        f'<a href="#"><span class="when">{dow} {mo} {d} &middot; {tm}</span><h3>{t}</h3><p>{s}</p></a>'
        for dow, d, mo, tm, t, s in EVENTS)
    doors = ""
    for i, (k, t, s, img, op) in enumerate(DOORS):
        href = "hosting.html" if k == "hosting" else "#"
        pic = f'<img src="../img/{img}.jpg" alt="" style="object-position:{op}">' if i < 2 else ""
        doors += (f'<a class="door{" pic" if i < 2 else ""}" href="{href}" style="--p:0 {-i * 83}px">{pic}'
                  f'<div class="t"><h3>{t}</h3><p>{s}</p></div></a>')
    return f"""
<header class="top"><span class="wm"><b>181</b> FREMONT</span><a href="#">My RSVPs</a></header>
<div class="hero"><img src="../img/tower.jpg" alt="" style="object-position:66% 30%">
  <div class="say"><span class="bar"></span><h1>Welcome<br>home</h1><p>The Club, the building and the neighborhood, in one place.</p></div></div>
<div class="wrap">
<section>
  <div class="lead"><span class="caps">This week</span><h2>At The Residents&rsquo; Club</h2></div>
  <div class="week">{week}</div>
  <a class="more" href="#">The full calendar</a>
</section>
<section>
  <div class="lead"><span class="caps">181 Fremont</span><h2>Everything else</h2></div>
  <div class="doors">{doors}</div>
</section>
</div>
<footer><b>181 FREMONT</b>The Residents&rsquo; Club &middot; Resident Experiences</footer>
"""


def steel_info():
    folds = "".join(f'<details style="--p:0 {-i * 83}px"><summary>{t}</summary><p>{b}</p></details>' for i, (t, b) in enumerate(FOLDS))
    return f"""
<header class="top"><span class="wm"><b>181</b> FREMONT</span><a href="index.html">Home</a></header>
<div class="hero"><img src="../img/bar.jpg" alt="" style="object-position:50% 58%"></div>
<div class="intro">
  <span class="bar"></span><span class="caps">The Residents&rsquo; Club</span>
  <h1>Hosting at The Residents&rsquo; Club</h1>
  <div class="facts">Fifty guests, comfortably<i>/</i>Five days a week<i>/</i>8:00 AM to 10:00 PM</div>
  <p class="l">Reserve the Dining Room and South Lounge Bar, bring in whoever you like to cook and pour, and we take care of the room around you.</p>
  <div class="btns"><a class="btn" href="#">Ask about a date</a><a class="btn q" href="#">Introduce your vendor</a></div>
</div>
<div class="prose">
  <h2>How it works</h2>
  <p>{HOW}</p>
</div>
<figure class="set"><img src="../img/dining.jpg" alt=""><figcaption>The Dining Room</figcaption></figure>
<div class="prose">
  <h2>Leave the insurance to us</h2>
  <p>{INSURANCE}</p>
  <h2>Good to know</h2>
</div>
<div class="folds">{folds}</div>
<div class="ask"><span class="caps">{CONTACT[0]}</span><a href="#">{CONTACT[1]}</a><a href="#">{CONTACT[2]}</a></div>
<footer><b>181 FREMONT</b>The Residents&rsquo; Club &middot; Resident Experiences</footer>
"""


# ================================================================== 3. MARBLE AND BRASS
BRASS_CSS = r"""
:root{--cream:#f1e8d8;--mute:#b8ab96;--brass:#cba55c;--brass-hi:#ecd292;--brass-lo:#a67c36}
body{background:#0e0d0e url(../tex/marble-dark.jpg) 50% 0/1100px;color:var(--cream)}
h1,h2,h3{font-family:'Marcellus',Georgia,serif;font-weight:400;margin:0}
.caps{font-size:12px;letter-spacing:.28em;text-transform:uppercase;font-weight:600;color:var(--brass)}
.wrap{max-width:1040px;margin:0 auto;padding:0 22px}
.top{position:absolute;left:0;right:0;z-index:3;display:flex;justify-content:space-between;align-items:baseline;padding:30px 34px}
.top .wm{font-family:'Marcellus',serif;font-size:20px;letter-spacing:.22em}
.top a{font-size:12.5px;letter-spacing:.2em;text-transform:uppercase;text-decoration:none;font-weight:600;color:var(--brass-hi)}
.hero{position:relative;height:min(78vh,700px);min-height:500px;overflow:hidden}
.hero img{width:100%;height:100%;object-fit:cover}
.hero::before{content:"";position:absolute;inset:0;z-index:1;background:linear-gradient(180deg,rgba(10,8,8,.62) 0,rgba(10,8,8,0) 28%,rgba(10,8,8,0) 44%,rgba(12,10,10,.86) 88%,#0e0d0e 100%)}
/* a line of brass let into the picture */
.hero::after{content:"";position:absolute;inset:14px;z-index:2;border:1px solid rgba(215,180,110,.62);pointer-events:none}
.hero .say{position:absolute;left:0;right:0;bottom:44px;z-index:2;text-align:center;padding:0 34px}
.hero h1{font-size:clamp(42px,10vw,68px);line-height:1.05}
.hero p{margin:12px auto 0;font-size:clamp(17px,4.2vw,20px);max-width:24em;color:#e4d9c6}
.orn{display:flex;align-items:center;justify-content:center;gap:12px;margin:0 0 14px}
.orn::before,.orn::after{content:"";width:46px;height:1px;background:linear-gradient(90deg,transparent,var(--brass))}
.orn::after{transform:scaleX(-1)}
.orn i{width:7px;height:7px;background:var(--brass);transform:rotate(45deg)}
section{padding:40px 0 10px}
.lead{text-align:center;margin:0 0 22px}
.lead h2{font-size:clamp(28px,6.4vw,38px);margin-top:8px;line-height:1.15}
/* the week, set like a card on the bar */
.week{max-width:520px;margin:0 auto;text-align:center}
.week a{display:block;text-decoration:none;padding:15px 0}
.week a + a::before{content:"";display:block;width:6px;height:6px;margin:0 auto 26px;background:var(--brass);transform:rotate(45deg);opacity:.8}
.week .when{font-size:12px;letter-spacing:.24em;text-transform:uppercase;font-weight:600;color:var(--brass)}
.week h3{font-size:27px;margin:4px 0 2px}
.week p{margin:0;font-size:16.5px;color:var(--mute)}
.more{display:block;width:max-content;margin:22px auto 0;padding:0 0 5px;font-size:12.5px;letter-spacing:.22em;text-transform:uppercase;font-weight:600;color:var(--brass-hi);text-decoration:none;border-bottom:1px solid var(--brass-lo)}
/* the doors are pictures, lettered in cream */
.doors{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.door{position:relative;display:block;text-decoration:none;overflow:hidden;aspect-ratio:4/5;background:#1a1716}
.door:nth-child(-n+2){grid-column:1 / -1;aspect-ratio:16/10}
.door img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;filter:saturate(.9) brightness(.9)}
.door::before{content:"";position:absolute;inset:0;z-index:1;background:linear-gradient(180deg,rgba(10,8,8,0) 30%,rgba(10,8,8,.9) 100%)}
.door::after{content:"";position:absolute;inset:8px;z-index:2;border:1px solid rgba(215,180,110,.5)}
.door .t{position:absolute;left:0;right:0;bottom:0;z-index:2;padding:0 20px 22px}
.door h3{font-size:clamp(19px,5vw,27px);line-height:1.15}
.door p{margin:6px 0 0;font-size:14.5px;line-height:1.4;color:#ddd1bc}
.door:nth-child(n+3) p{display:none}
@media(min-width:760px){
  .doors{grid-template-columns:repeat(4,1fr);gap:14px}
  .door:nth-child(-n+2){grid-column:span 2;aspect-ratio:16/9}
  .door:nth-child(n+3) p{display:block}
  .door{aspect-ratio:4/5}
}
footer{text-align:center;padding:58px 22px 46px;font-family:'Marcellus',serif;letter-spacing:.22em;font-size:16px}
footer small{display:block;font-family:'Hanken Grotesk',sans-serif;letter-spacing:.22em;font-size:11px;text-transform:uppercase;color:var(--mute);margin-top:8px;font-weight:600}

/* the information page */
.info .hero{height:min(64vh,620px);min-height:420px}
.intro{text-align:center;max-width:680px;margin:0 auto;padding:6px 22px 0}
.intro h1{font-size:clamp(35px,8.4vw,54px);line-height:1.08;margin:8px 0 0}
.intro .facts{margin:18px 0 0;font-size:12.5px;letter-spacing:.2em;text-transform:uppercase;font-weight:600;color:var(--mute);line-height:2}
.intro p.l{font-family:Georgia,'Times New Roman',serif;font-size:clamp(18.5px,4.8vw,22px);line-height:1.55;margin:20px 0 0;color:#e9dfcd}
.btns{display:flex;gap:12px;flex-wrap:wrap;justify-content:center;margin:28px 0 0}
.btn{display:inline-flex;align-items:center;min-height:54px;padding:0 28px;text-decoration:none;color:#201708;
  font-size:13px;letter-spacing:.2em;text-transform:uppercase;font-weight:700;
  background:linear-gradient(180deg,var(--brass-hi),var(--brass) 45%,var(--brass-lo));box-shadow:inset 0 1px 0 rgba(255,255,255,.55),0 10px 22px -12px #000}
.btn.q{background:none;color:var(--brass-hi);box-shadow:inset 0 0 0 1px var(--brass)}
.prose{max-width:620px;margin:0 auto;padding:0 22px;text-align:center}
.prose h2{font-size:clamp(26px,6vw,33px);margin:14px 0 12px;line-height:1.2}
.prose .orn{margin-top:50px}
.prose p{font-family:Georgia,'Times New Roman',serif;margin:0 0 14px;color:#e2d7c4;text-align:left}
figure.set{margin:42px auto 0;max-width:820px;padding:0 22px}
figure.set div{position:relative}
figure.set div::after{content:"";position:absolute;inset:10px;border:1px solid rgba(215,180,110,.55)}
figure.set img{width:100%;aspect-ratio:4/3;object-fit:cover;object-position:50% 64%;filter:saturate(.92) brightness(.95)}
figcaption{text-align:center;margin-top:14px;font-size:11.5px;letter-spacing:.26em;text-transform:uppercase;font-weight:600;color:var(--mute)}
.folds{max-width:620px;margin:0 auto;padding:0 22px}
.folds{display:grid;gap:10px}
details{background:rgba(241,232,216,.06);box-shadow:inset 0 1px 0 rgba(236,210,146,.22)}
summary{display:flex;justify-content:space-between;align-items:center;gap:14px;min-height:62px;padding:0 18px;font-family:'Marcellus',serif;font-size:21px}
summary::after{content:"+";font-family:'Hanken Grotesk',sans-serif;font-size:24px;font-weight:300;color:var(--brass)}
details[open] summary::after{content:"\2212"}
details p{font-family:Georgia,'Times New Roman',serif;margin:0;padding:0 18px 20px;font-size:17px;color:#e2d7c4}
.ask{text-align:center;padding:46px 22px 0}
.ask a{display:block;text-decoration:none;font-family:'Marcellus',serif;font-size:clamp(20px,5vw,25px);margin-top:4px}
"""


def brass_home():
    week = "".join(
        f'<a href="#"><span class="when">{dow}, {mo} {d} &middot; {tm}</span><h3>{t}</h3><p>{s}</p></a>'
        for dow, d, mo, tm, t, s in EVENTS)
    doors = "".join(
        f'<a class="door" href="{"hosting.html" if k == "hosting" else "#"}"><img src="../img/{img}.jpg" alt="" style="object-position:{op}">'
        f'<div class="t"><h3>{t}</h3><p>{s}</p></div></a>' for k, t, s, img, op in DOORS)
    return f"""
<header class="top"><span class="wm">181 FREMONT</span><a href="#">My RSVPs</a></header>
<div class="hero"><img src="../img/bar.jpg" alt="" style="object-position:58% 50%">
  <div class="say"><div class="orn"><i></i></div><h1>Welcome home</h1><p>The Club, the building and the neighborhood, in one place.</p></div></div>
<div class="wrap">
<section>
  <div class="lead"><span class="caps">This week</span><h2>At The Residents&rsquo; Club</h2></div>
  <div class="week">{week}</div>
  <a class="more" href="#">The full calendar</a>
</section>
<section>
  <div class="lead"><div class="orn"><i></i></div><span class="caps">181 Fremont</span><h2>Everything else</h2></div>
  <div class="doors">{doors}</div>
</section>
</div>
<footer>181 FREMONT<small>The Residents&rsquo; Club &middot; Resident Experiences</small></footer>
"""


def brass_info():
    folds = "".join(f'<details><summary>{t}</summary><p>{b}</p></details>' for t, b in FOLDS)
    return f"""
<header class="top"><span class="wm">181 FREMONT</span><a href="index.html">Home</a></header>
<div class="hero"><img src="../img/bar.jpg" alt="" style="object-position:50% 58%"></div>
<div class="intro">
  <div class="orn"><i></i></div>
  <span class="caps">The Residents&rsquo; Club</span>
  <h1>Hosting at The Residents&rsquo; Club</h1>
  <div class="facts">Fifty guests, comfortably<br>Five days a week &middot; 8:00 AM to 10:00 PM</div>
  <p class="l">Reserve the Dining Room and South Lounge Bar, bring in whoever you like to cook and pour, and we take care of the room around you.</p>
  <div class="btns"><a class="btn" href="#">Ask about a date</a><a class="btn q" href="#">Introduce your vendor</a></div>
</div>
<div class="prose">
  <div class="orn"><i></i></div><h2>How it works</h2>
  <p>{HOW}</p>
</div>
<figure class="set"><div><img src="../img/dining.jpg" alt=""></div><figcaption>The Dining Room</figcaption></figure>
<div class="prose">
  <div class="orn"><i></i></div><h2>Leave the insurance to us</h2>
  <p>{INSURANCE}</p>
  <div class="orn"><i></i></div><h2 style="margin-bottom:20px">Good to know</h2>
</div>
<div class="folds">{folds}</div>
<div class="ask"><span class="caps">{CONTACT[0]}</span><a href="#">{CONTACT[1]}</a><a href="#">{CONTACT[2]}</a></div>
<footer>181 FREMONT<small>The Residents&rsquo; Club &middot; Resident Experiences</small></footer>
"""


# ================================================================== THE BLEND: LIMESTONE AND BRASS
# Leo's pick, Dec 23: Limestone's light ground and pale slabs, with what Marble
# and brass brought: the brass line let into the pictures, pictures as doors,
# and dark marble kept for the few things that must stand out. The first of
# those is a notice from the building, which lands on the home screen above
# the week and again on its day in the week.
NOTICE = ("From the building", "Elevator service on Thursday",
          "One residential elevator is out for maintenance on Thursday, January 7, from 9:00 AM to 1:00 PM. The others run as usual.")
NOTICE_ROW = ("Thu", "7", "January", "9:00 AM to 1:00 PM", "Elevator service", "One elevator out for maintenance.")

BLEND_CSS = r"""
:root{--ink:#2b2620;--soft:#6a6055;--bronze:#8a6838;--brass:#cba55c;--brass-hi:#ecd292;--brass-lo:#a67c36;--cream:#f1e8d8}
body{background:#e9e2d5 url(../tex/limestone.jpg) 0 0/640px;color:var(--ink)}
h1,h2,h3{font-family:'Marcellus',Georgia,serif;font-weight:400;margin:0}
.cut{color:#4a4136;text-shadow:0 1px 0 rgba(255,255,255,.75)}
.caps{font-size:12px;letter-spacing:.26em;text-transform:uppercase;font-weight:600;color:var(--bronze)}
.wrap{max-width:1040px;margin:0 auto;padding:0 22px}
.top{position:absolute;left:0;right:0;z-index:3;display:flex;justify-content:space-between;align-items:baseline;padding:30px 34px;color:#fff}
.top .wm{font-family:'Marcellus',serif;font-size:20px;letter-spacing:.22em}
.top a{font-size:12.5px;letter-spacing:.2em;text-transform:uppercase;text-decoration:none;font-weight:600;color:var(--brass-hi)}
.hero{position:relative;height:min(76vh,700px);min-height:500px;overflow:hidden}
.hero img{width:100%;height:100%;object-fit:cover}
.hero::before{content:"";position:absolute;inset:0;z-index:1;background:linear-gradient(180deg,rgba(14,11,8,.58) 0,rgba(14,11,8,0) 28%,rgba(14,11,8,0) 42%,rgba(16,12,8,.8) 82%,rgba(16,12,8,.9) 100%)}
/* a line of brass let into the picture */
.hero::after{content:"";position:absolute;inset:14px;z-index:2;border:1px solid rgba(222,190,122,.7);pointer-events:none}
.hero .say{position:absolute;left:0;right:0;bottom:84px;z-index:2;text-align:center;padding:0 34px;color:#fff}
.hero h1{font-size:clamp(42px,10vw,68px);line-height:1.05}
.hero p{margin:12px auto 0;font-size:clamp(17px,4.2vw,20px);max-width:24em;color:#efe6d6}
.orn{display:flex;align-items:center;justify-content:center;gap:12px;margin:0 0 14px}
.orn::before,.orn::after{content:"";width:46px;height:1px;background:linear-gradient(90deg,transparent,var(--o,var(--brass-lo)))}
.orn::after{transform:scaleX(-1)}
.orn i{width:7px;height:7px;background:var(--o,var(--brass-lo));transform:rotate(45deg)}
.hero .orn,.dark .orn{--o:var(--brass)}
/* the notice: a slab of dark marble laid across the foot of the picture */
.notice{position:relative;z-index:4;display:block;text-decoration:none;max-width:640px;margin:-52px auto 0;padding:26px 28px 28px;text-align:center;color:var(--cream);
  background:#0e0d0e url(../tex/marble-dark.jpg) 30% 40%/1000px;box-shadow:0 22px 34px -20px rgba(40,28,10,.75),0 2px 3px rgba(40,28,10,.35)}
.notice::after{content:"";position:absolute;inset:7px;border:1px solid rgba(215,180,110,.55);pointer-events:none}
.notice .caps{color:var(--brass)}
.notice h2{font-size:clamp(24px,5.6vw,29px);line-height:1.2;margin:8px 0 8px}
.notice p{margin:0;font-size:16.5px;line-height:1.5;color:#e2d7c4}
section{padding:46px 0 8px}
.lead{text-align:center;margin:0 0 24px}
.lead h2{font-size:clamp(27px,6vw,36px);margin:8px 0 0;line-height:1.15}
/* the week: the date carved beside each line */
.week{max-width:620px;margin:0 auto}
.week a{display:grid;grid-template-columns:74px 1fr;gap:18px;align-items:center;padding:13px 0;text-decoration:none}
.week .d{text-align:center}
.week .d b{display:block;font-family:'Marcellus',serif;font-weight:400;font-size:38px;line-height:1}
.week .d span{font-size:11px;letter-spacing:.2em;text-transform:uppercase;font-weight:600;color:var(--soft)}
.week h3{font-size:23px;line-height:1.2}
.week p{margin:2px 0 0;font-size:16px;color:var(--soft)}
.week .when{color:var(--bronze);font-weight:600}
.week .tag{display:inline-block;margin:0 0 3px;padding:3px 9px 2px;font-size:10.5px;letter-spacing:.2em;text-transform:uppercase;font-weight:700;color:var(--brass-hi);background:#17130f}
.more{display:block;width:max-content;margin:20px auto 0;padding:0 0 5px;font-size:12.5px;letter-spacing:.22em;text-transform:uppercase;font-weight:600;color:var(--bronze);text-decoration:none;border-bottom:1px solid var(--brass-lo)}
/* the doors: two pictures lettered in cream, then four slabs of pale marble */
.doors{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.door{position:relative;display:block;text-decoration:none;overflow:hidden}
.door.pic{grid-column:1 / -1;aspect-ratio:16/10;background:#1a1716;color:var(--cream);box-shadow:0 18px 28px -20px rgba(70,52,24,.8)}
.door.pic img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.door.pic::before{content:"";position:absolute;inset:0;z-index:1;background:linear-gradient(180deg,rgba(14,11,8,0) 34%,rgba(14,11,8,.88) 100%)}
.door.pic::after{content:"";position:absolute;inset:9px;z-index:2;border:1px solid rgba(222,190,122,.6)}
.door.pic .t{position:absolute;left:0;right:0;bottom:0;z-index:2;padding:0 24px 24px}
.door.pic h3{font-size:clamp(23px,5.6vw,29px);line-height:1.15}
.door.pic p{margin:6px 0 0;font-size:15px;line-height:1.4;color:#e6dcc9}
.door.slab{border-radius:3px;background:#f4f2ee url(../tex/marble-pale.jpg) var(--p,0 0)/760px;
  box-shadow:inset 0 1px 0 #fff,inset 0 0 0 1px rgba(255,255,255,.5),0 1px 1px rgba(70,52,24,.18),0 14px 26px -16px rgba(70,52,24,.55)}
.door.slab .t{padding:18px 16px 20px}
.door.slab h3{font-size:clamp(19px,4.8vw,23px);line-height:1.2}
.door.slab h3::after{content:"";display:block;width:26px;height:1.5px;background:var(--brass-lo);margin:10px 0 9px}
.door.slab p{margin:0;font-size:15px;line-height:1.45;color:var(--soft)}
@media(min-width:760px){
  .doors{grid-template-columns:repeat(4,1fr);gap:18px}
  .door.pic{grid-column:span 2;aspect-ratio:16/9}
  .door.slab .t{padding:22px 22px 26px}
}
/* the foot of every page is the dark marble again */
footer{margin-top:58px;text-align:center;padding:46px 22px 46px;color:var(--cream);background:#0e0d0e url(../tex/marble-dark.jpg) 50% 0/1100px}
footer .caps{color:var(--brass)}
footer .wm{font-family:'Marcellus',serif;letter-spacing:.22em;font-size:16px}
footer small{display:block;letter-spacing:.22em;font-size:11px;text-transform:uppercase;color:#b8ab96;margin-top:8px;font-weight:600}
footer .ask{padding:0 0 38px}
footer .ask a{display:block;text-decoration:none;font-family:'Marcellus',serif;font-size:clamp(20px,5vw,25px);margin-top:4px}

/* the information page */
.info .hero{height:min(62vh,600px);min-height:400px}
.info .hero::before{background:linear-gradient(180deg,rgba(14,11,8,.58) 0,rgba(14,11,8,0) 30%)}
.intro{text-align:center;max-width:680px;margin:0 auto;padding:38px 22px 0}
.intro h1{font-size:clamp(34px,8vw,52px);line-height:1.08;margin:10px 0 0}
.intro .facts{margin:18px 0 0;font-size:12.5px;letter-spacing:.2em;text-transform:uppercase;font-weight:600;color:var(--soft);line-height:2}
.intro p.l{font-size:clamp(18px,4.6vw,21px);margin:18px 0 0;color:#3d362d}
.btns{display:flex;gap:12px;flex-wrap:wrap;justify-content:center;margin:28px 0 0}
.btn{display:inline-flex;align-items:center;min-height:54px;padding:0 28px;text-decoration:none;color:#201708;
  font-size:13px;letter-spacing:.2em;text-transform:uppercase;font-weight:700;
  background:linear-gradient(180deg,var(--brass-hi),var(--brass) 45%,var(--brass-lo));box-shadow:inset 0 1px 0 rgba(255,255,255,.6),0 10px 18px -12px rgba(70,52,24,.9)}
.btn.q{background:none;color:var(--bronze);box-shadow:inset 0 0 0 1.5px var(--brass-lo)}
.prose{max-width:620px;margin:0 auto;padding:0 22px}
.prose .orn{margin:46px 0 12px}
.prose h2{font-size:clamp(26px,5.8vw,32px);margin:0 0 12px;line-height:1.2;text-align:center}
.prose p{margin:0 0 14px;color:#3d362d}
figure.set{margin:40px auto 0;max-width:780px;padding:0 22px}
figure.set div{position:relative;box-shadow:0 22px 36px -22px rgba(70,52,24,.8)}
figure.set div::after{content:"";position:absolute;inset:10px;border:1px solid rgba(222,190,122,.62)}
figure.set img{width:100%;aspect-ratio:4/3;object-fit:cover;object-position:50% 64%}
figcaption{text-align:center;margin-top:14px;font-size:11.5px;letter-spacing:.24em;text-transform:uppercase;font-weight:600;color:var(--soft)}
.folds{max-width:620px;margin:8px auto 0;padding:0 22px;display:grid;gap:10px}
details{border-radius:3px;background:#f4f2ee url(../tex/marble-pale.jpg) var(--p,0 0)/760px;
  box-shadow:inset 0 1px 0 #fff,0 1px 1px rgba(70,52,24,.18),0 12px 22px -16px rgba(70,52,24,.5)}
summary{display:flex;justify-content:space-between;align-items:center;gap:14px;min-height:60px;padding:0 18px;font-family:'Marcellus',serif;font-size:20px}
summary::after{content:"+";font-family:'Hanken Grotesk',sans-serif;font-size:24px;font-weight:300;color:var(--brass-lo)}
details[open] summary::after{content:"\2212"}
details p{margin:0;padding:0 18px 18px;font-size:16.5px;color:#3d362d}
"""

BLEND_POS = ["0 0", "-300px -180px", "-120px -520px", "-460px -80px", "-220px -360px", "-520px -600px"]


def blend_home():
    rows = [EVENTS[0], NOTICE_ROW, EVENTS[1], EVENTS[2]]
    week = ""
    for r in rows:
        dow, d, mo, tm, t, s = r
        tag = '<span class="tag">Building notice</span><br>' if r is NOTICE_ROW else ""
        week += (f'<a href="#"><div class="d cut"><b>{d}</b><span>{dow}</span></div>'
                 f'<div>{tag}<h3 class="cut">{t}</h3><p><span class="when">{tm}</span> &middot; {s}</p></div></a>')
    doors = ""
    for i, (k, t, s, img, op) in enumerate(DOORS):
        href = "hosting.html" if k == "hosting" else "#"
        if i < 2:
            doors += (f'<a class="door pic" href="{href}"><img src="../img/{img}.jpg" alt="" style="object-position:{op}">'
                      f'<div class="t"><h3>{t}</h3><p>{s}</p></div></a>')
        else:
            doors += f'<a class="door slab" href="{href}" style="--p:{BLEND_POS[i]}"><div class="t"><h3 class="cut">{t}</h3><p>{s}</p></div></a>'
    return f"""
<header class="top"><span class="wm">181 FREMONT</span><a href="#">My RSVPs</a></header>
<div class="hero"><img src="../img/lounge.jpg" alt="" style="object-position:62% 50%">
  <div class="say"><div class="orn"><i></i></div><h1>Welcome home</h1><p>The Club, the building and the neighborhood, in one place.</p></div></div>
<div class="wrap">
<a class="notice" href="#"><span class="caps">{NOTICE[0]}</span><h2>{NOTICE[1]}</h2><p>{NOTICE[2]}</p></a>
<section>
  <div class="lead"><div class="orn"><i></i></div><span class="caps">This week</span><h2 class="cut">At 181 Fremont</h2></div>
  <div class="week">{week}</div>
  <a class="more" href="#">The full calendar</a>
</section>
<section>
  <div class="lead"><div class="orn"><i></i></div><span class="caps">181 Fremont</span><h2 class="cut">Everything else</h2></div>
  <div class="doors">{doors}</div>
</section>
</div>
<footer class="dark"><div class="orn"><i></i></div><span class="wm">181 FREMONT</span><small>The Residents&rsquo; Club &middot; Resident Experiences</small></footer>
"""


def blend_info():
    folds = "".join(f'<details style="--p:{BLEND_POS[i]}"><summary class="cut">{t}</summary><p>{b}</p></details>' for i, (t, b) in enumerate(FOLDS))
    return f"""
<header class="top"><span class="wm">181 FREMONT</span><a href="index.html">Home</a></header>
<div class="hero"><img src="../img/bar.jpg" alt="" style="object-position:50% 58%"></div>
<div class="intro">
  <div class="orn"><i></i></div>
  <span class="caps">The Residents&rsquo; Club</span>
  <h1 class="cut">Hosting at The Residents&rsquo; Club</h1>
  <div class="facts">Fifty guests, comfortably<br>Five days a week &middot; 8:00 AM to 10:00 PM</div>
  <p class="l">Reserve the Dining Room and South Lounge Bar, bring in whoever you like to cook and pour, and we take care of the room around you.</p>
  <div class="btns"><a class="btn" href="#">Ask about a date</a><a class="btn q" href="#">Introduce your vendor</a></div>
</div>
<div class="prose">
  <div class="orn"><i></i></div><h2 class="cut">How it works</h2>
  <p>{HOW}</p>
</div>
<figure class="set"><div><img src="../img/dining.jpg" alt=""></div><figcaption>The Dining Room</figcaption></figure>
<div class="prose">
  <div class="orn"><i></i></div><h2 class="cut">Leave the insurance to us</h2>
  <p>{INSURANCE}</p>
  <div class="orn"><i></i></div><h2 class="cut">Good to know</h2>
</div>
<div class="folds">{folds}</div>
<footer class="dark"><div class="ask"><div class="orn"><i></i></div><span class="caps">{CONTACT[0]}</span><a href="#">{CONTACT[1]}</a><a href="#">{CONTACT[2]}</a></div>
<span class="wm">181 FREMONT</span><small>The Residents&rsquo; Club &middot; Resident Experiences</small></footer>
"""


# ================================================================== the cover
def cover():
    cols = ""
    for n, (k, name, line) in enumerate(LOOKS):
        if n == 1:
            cols += '<section class="look"><p class="was">The first three, kept for reference</p></section>'
        cols += f"""<section class="look">
  <h2>{name}</h2>
  <p>{line}</p>
  <div class="pair">
    <figure><div class="phone"><iframe src="{k}/index.html" title="{name}: the home screen" loading="lazy"></iframe></div>
      <figcaption>Home screen &middot; <a href="{k}/index.html">open it</a></figcaption></figure>
    <figure><div class="phone"><iframe src="{k}/hosting.html" title="{name}: the hosting page" loading="lazy"></iframe></div>
      <figcaption>Hosting page &middot; <a href="{k}/hosting.html">open it</a></figcaption></figure>
  </div>
</section>"""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>181residents.com 2.0 &middot; the looks</title>
<meta name="robots" content="noindex, nofollow">
<link rel="stylesheet" href="fonts/fonts.css">
<style>
*{{box-sizing:border-box}}
body{{margin:0;background:#f3f1ed;color:#2a2826;font-family:'Hanken Grotesk',-apple-system,'Segoe UI',sans-serif;font-size:17px;line-height:1.55}}
header{{max-width:1180px;margin:0 auto;padding:44px 24px 8px}}
h1{{font-family:'Marcellus',Georgia,serif;font-weight:400;font-size:clamp(30px,5vw,42px);margin:0 0 10px;line-height:1.1}}
header p{{margin:0;max-width:46em;color:#55524d}}
.look{{max-width:1180px;margin:0 auto;padding:40px 24px 10px}}
.look h2{{font-family:'Marcellus',Georgia,serif;font-weight:400;font-size:30px;margin:0 0 4px}}
.look>p{{margin:0 0 20px;max-width:40em;color:#55524d}}
.look>p.was{{margin:30px 0 0;padding-top:34px;border-top:1px solid #d6d2ca;font-size:13px;letter-spacing:.16em;text-transform:uppercase;font-weight:600;max-width:none}}
.pair{{display:flex;gap:28px;flex-wrap:wrap}}
figure{{margin:0}}
.phone{{width:375px;height:740px;border-radius:30px;overflow:hidden;background:#000;box-shadow:0 0 0 9px #1b1b1d,0 0 0 10px #3a3a3e,0 30px 50px -24px rgba(0,0,0,.5)}}
iframe{{width:375px;height:740px;border:0;display:block}}
figcaption{{margin:22px 0 0 6px;font-size:13px;letter-spacing:.14em;text-transform:uppercase;font-weight:600;color:#6b6761}}
figcaption a{{color:#1b3a6b}}
footer{{max-width:1180px;margin:0 auto;padding:44px 24px 60px;color:#6b6761;font-size:15px}}
@media(max-width:440px){{.phone{{width:100%;border-radius:18px}}iframe{{width:100%}}}}
</style>
</head>
<body>
<header>
  <h1>181residents.com 2.0: the blend</h1>
  <p>The same two screens in each: the home screen, and the hosting page drawn the welcoming way the Gala and
  Friendsgiving pages are. Each phone scrolls. Sample content throughout, and nothing here is published.</p>
</header>
{cols}
<footer>The Building and The Neighborhood are examples of where the site could grow, not features that exist.
The four photographs are the ones we have of the building.</footer>
</body>
</html>
"""


BUILD = {
    "blend": (BLEND_CSS, blend_home, blend_info),
    "limestone": (LIME_CSS, lime_home, lime_info),
    "steel": (STEEL_CSS, steel_home, steel_info),
    "brass": (BRASS_CSS, brass_home, brass_info),
}

if __name__ == "__main__":
    for key, (css, home, info) in BUILD.items():
        d = os.path.join(HERE, key)
        os.makedirs(d, exist_ok=True)
        for name, fn, here, title in (("index.html", home, "home", "Home"), ("hosting.html", info, "info", "Hosting")):
            with open(os.path.join(d, name), "w", encoding="utf-8", newline="\n") as f:
                f.write(page(key, title, css, fn(), here))
    with open(os.path.join(HERE, "index.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(cover())
    print("built the cover and", len(BUILD) * 2, "pages")
