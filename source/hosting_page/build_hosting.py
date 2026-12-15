#!/usr/bin/env python3
"""Hosting at The Residents' Club: the coded page at /hosting.

Two views from one module, in the house page skin (page_renderer's CSS):

  /hosting           for the resident who is thinking of hosting: how it
                     works, the insurance their vendors owe, fees, dates,
                     planning notes, and the four documents to download.
  /hosting/vendors   for the vendor a resident forwards it to: the full
                     certificate requirements, the wording to hand a broker,
                     and how load-in and access work.

The facts come from four documents kept beside this file in files/, which the
build copies next to the page so every Download button serves the same PDF a
resident would be handed. When a figure or a name changes, change it in the
document AND in the facts below, in the same commit, so the page and the
paper never disagree. The Residence Event Agreement governs; this page says so.

The contact is a position, never a person: change CONTACT when the mailbox or
the line changes hands.

Run: python build_hosting.py -> index.html and vendors.html beside this file.
"""
import html, os, sys
from urllib.parse import quote

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import page_renderer  # the house page skin

e = html.escape

# ------------------------------------------------------------------ the facts
BASE = "https://181residents.com"
PAGE_URL = BASE + "/hosting"
VENDOR_URL = BASE + "/hosting/vendors"
CONTACT = {"role": "Resident Experience Manager", "email": "leonardo@181sf.com",
           "phone": "(415) 426-7830", "tel": "+14154267830"}

DOCS = {
    "insurance": ("181-Fremont_Vendor-Insurance-Requirements.pdf", "Vendor Insurance Requirements",
                  "One page. What every vendor&rsquo;s certificate must show."),
    "loadin": ("181-Fremont_Load-In-and-Loading-Dock.pdf", "Load-In, Loading Dock and Access",
               "Two pages. Arrival, the freight elevator, the dock, and how the room is returned."),
    "agreement": ("181-Fremont_Residence-Event-Agreement.pdf", "Residence Event Agreement",
                  "Two pages. The terms, the fees, and the signature page."),
    "planning": ("181-Fremont_Planning-Your-Event.pdf", "Planning Your Event",
                 "One page. The kitchen, cleaning, arrivals and music, in practice."),
}
FILES = [d[0] for d in DOCS.values()]
# The pictures, kept in img/ and copied beside the page. Each has a smaller
# copy for phones, named in the srcset below.
PICS = {
    "bar": (1000, 751, 640, "The South Lounge Bar: a curved marble bar, red velvet stools and the city beyond the terrace doors."),
    "dining": (751, 1000, 520, "The Dining Room: a long wooden table set with twelve chairs, under a lit ceiling."),
    "lounge": (1000, 750, 640, "A lounge in The Residents' Club: sofas and armchairs beside a pale stone wall."),
    "tower": (1600, 1066, 900, "181 Fremont at dusk, with the Bay Bridge lit behind it."),
}
IMAGES = [f for k, v in PICS.items() for f in (f"{k}.jpg", f"{k}-{v[2]}.jpg")]

COVERAGES = [
    ("General liability", "$1,000,000 per occurrence plus $1,000,000 excess, or $2,000,000 combined single limit"),
    ("Workers&rsquo; compensation", "$1,000,000, statutory"),
    ("Automobile liability", "Required where a vehicle is used for load-in or load-out"),
    ("Host liquor liability", "Required of any food service vendor serving alcohol"),
    ("Fidelity bond", "Required of janitorial vendors"),
]
HOLDER = ("181 Fremont Residences Association", "181 Fremont Street, San Francisco, California 94105")
INSUREDS = [
    "181 Fremont Residences Association",
    "181 Fremont Street LLC",
    "181 Fremont Office LLC",
    "181 Fremont Street Master Association",
    "Paul Holdings Inc., dba Jay Paul Company, Four Embarcadero Center, Suite 3620, San Francisco, CA 94111",
    "Action Property Management, 320 Commerce, Suite 200, Irvine, CA 92602",
]
FORMS = [
    ("General liability", "CG 20 10 11 85 or equivalent"),
    ("Automobile liability", "CL CA 99 09 08 95"),
]
PRIMARY = "Policies must be primary and non-contributory, not excess or contributing."
RETURNED = [
    "The endorsement form numbers are missing. This is the most frequent cause by far.",
    "Fewer than all six additional named insureds appear.",
    "The policy is written as excess or contributing rather than primary.",
]

# The wording a vendor hands to a broker, as plain text, so it can be copied
# whole into an email. Built from the same facts the page shows.
BROKER_TEXT = "\n".join([
    "CERTIFICATE OF INSURANCE: 181 FREMONT RESIDENCES",
    "",
    "CERTIFICATE HOLDER",
    HOLDER[0],
    HOLDER[1],
    "",
    "ADDITIONAL NAMED INSUREDS (all six must appear)",
    *INSUREDS,
    "",
    "ENDORSEMENT FORMS (the form numbers must appear on the certificate)",
    *[f"{k}: {v}" for k, v in FORMS],
    PRIMARY,
    "",
    "MINIMUM COVERAGES",
    *[f"{html.unescape(k)}: {v[0].lower() + v[1:] if v.startswith('Required') else v}" for k, v in COVERAGES],
    "",
    f"Send the certificate to the {CONTACT['role']}, {CONTACT['email']}, {CONTACT['phone']}.",
    "Due at least seven days before the event, or fourteen days for events of fifty or more guests.",
])


def mailto(to, subject, body):
    return f"mailto:{to}?subject={quote(subject)}&body={quote(body)}"


FORWARD_MAIL = mailto("", "181 Fremont: insurance and access for my event", "\n".join([
    "Hello,",
    "",
    "Thank you for working my event at 181 Fremont. The building needs a certificate of insurance from you before the date, and the wording it asks for is specific. Everything you need is on this page:",
    "",
    VENDOR_URL,
    "",
    f"The {CONTACT['role']} is glad to answer questions and to check the wording before your carrier issues it: {CONTACT['email']}, {CONTACT['phone']}.",
    "",
    "Thank you,",
]))
VENDOR_INTRO_MAIL = mailto(CONTACT["email"], "Hosting at The Residents' Club: my vendor", "\n".join([
    "Hello,",
    "",
    "I am planning an event at The Residents' Club. Here is my vendor, so you can work with them directly on their certificate:",
    "",
    "Event date:",
    "Vendor company:",
    "Contact name:",
    "Email:",
    "Cell:",
    "",
    "Thank you,",
]))
DATE_MAIL = mailto(CONTACT["email"], "Hosting at The Residents' Club: a date", "\n".join([
    "Hello,",
    "",
    "I would like to ask about reserving the Dining Room and South Lounge Bar.",
    "",
    "Date:",
    "Occasion:",
    "Guests, roughly:",
    "",
    "Thank you,",
]))
COI_MAIL = mailto(CONTACT["email"], "Certificate of insurance for an event at 181 Fremont", "\n".join([
    "Hello,",
    "",
    "Attached is our certificate of insurance.",
    "",
    "Vendor company:",
    "Resident hosting:",
    "Event date:",
    "",
    "Thank you,",
]))

# ------------------------------------------------------------------ the skin
CSS = page_renderer.CSS + r"""
  h3{font-family:'Marcellus',Georgia,serif;font-weight:400;color:var(--ink);font-size:clamp(20px,5vw,23px);margin:30px 0 8px}
  h2.sec.first{border-top:none;padding-top:0;margin-top:0}

  /* pictures: wider than the text column, edge to edge on a phone */
  .bleed{margin-left:calc(50% - min(500px, 50vw - 20px));margin-right:calc(50% - min(500px, 50vw - 20px))}
  figure.pic{margin-top:0;margin-bottom:30px}
  figure.pic img{display:block;width:100%;height:auto;aspect-ratio:16/9;object-fit:cover;border-radius:var(--radius);background:var(--line)}
  figure.pic.tall img{aspect-ratio:3/2}
  figure.pic.band{margin-top:46px;margin-bottom:0}
  figure.pic.band img{aspect-ratio:21/9}
  figcaption{font-size:12px;letter-spacing:.2em;text-transform:uppercase;color:var(--stone);font-weight:600;margin-top:10px}
  @media(max-width:600px){
    .bleed{margin-left:-20px;margin-right:-20px}
    figure.pic img{border-radius:0;aspect-ratio:4/3}
    figure.pic.band img{aspect-ratio:16/9}
    figcaption{padding:0 20px}
  }

  /* the figures at a glance */
  .glance{display:grid;grid-template-columns:repeat(4,1fr);margin:0 0 30px;border-top:1px solid var(--line);border-bottom:1px solid var(--line)}
  .glance div{padding:18px 14px 16px;border-left:1px solid var(--line)}
  .glance div:first-child{border-left:none;padding-left:0}
  .glance b{display:block;font-family:'Marcellus',Georgia,serif;font-weight:400;color:var(--ink);font-size:clamp(24px,5.4vw,30px);line-height:1.15}
  .glance span{display:block;font-size:14.5px;line-height:1.4;color:var(--ink-soft);margin-top:4px}
  @media(max-width:600px){
    .glance{grid-template-columns:1fr 1fr}
    .glance div{padding-left:14px}
    .glance div:nth-child(odd){border-left:none;padding-left:0}
    .glance div:nth-child(n+3){border-top:1px solid var(--line)}
  }

  .jump{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 34px}
  .jump a{display:inline-flex;align-items:center;min-height:44px;padding:0 16px;border:1px solid var(--line);
    border-radius:999px;background:var(--paper-2);color:var(--ink);text-decoration:none;font-size:15px;font-weight:600}
  .jump a:hover{border-color:var(--ink)}

  /* steps beside a picture */
  .split{display:grid;grid-template-columns:1fr 320px;gap:36px;align-items:stretch;margin-top:46px;padding-top:36px;border-top:1px solid var(--line)}
  .split h2.sec{border-top:none;padding-top:0;margin-top:0}
  .split figure{margin:0;display:flex;flex-direction:column}
  .split figure img{display:block;width:100%;flex:1;min-height:0;height:100%;object-fit:cover;border-radius:var(--radius);background:var(--line)}
  @media(max-width:820px){
    .split{grid-template-columns:1fr;gap:26px}
    .split figure img{flex:none;height:auto;aspect-ratio:4/3;object-position:50% 62%}
  }
  @media(max-width:600px){
    .split{margin-left:0;margin-right:0}
    .split figure{margin:0 -20px}
    .split figure img{border-radius:0}
  }
  .steps{list-style:none;margin:0 0 8px;padding:0;counter-reset:s}
  .steps li{position:relative;counter-increment:s;padding:14px 0 14px 58px;border-top:1px solid var(--line);color:var(--ink-soft)}
  .steps li:first-child{border-top:none}
  .steps li::before{content:counter(s);position:absolute;left:0;top:14px;width:40px;height:40px;border-radius:50%;
    border:1px solid var(--red);color:var(--red);font-family:'Marcellus',Georgia,serif;font-size:20px;
    display:flex;align-items:center;justify-content:center}
  .steps b{display:block;color:var(--ink);font-weight:600}

  /* three facts with a mark each */
  .trio{display:grid;grid-template-columns:repeat(3,1fr);gap:26px;margin:26px 0 24px}
  .trio svg{width:30px;height:30px;color:var(--red);display:block;margin-bottom:10px}
  .trio .lab,.send .lab,.check .lab,.day .lab{font-size:12.5px;letter-spacing:.18em;text-transform:uppercase;color:var(--stone);font-weight:600}
  .trio p{margin:4px 0 0;font-size:17px;line-height:1.5;color:var(--ink-body)}
  @media(max-width:600px){
    .trio{grid-template-columns:1fr;gap:0;border-top:1px solid var(--line)}
    .trio div{position:relative;padding:14px 0 14px 46px;border-bottom:1px solid var(--line)}
    .trio svg{position:absolute;left:0;top:16px;margin:0}
  }
  .flag{border-left:4px solid var(--red);padding:4px 0 4px 16px;margin:0 0 24px;color:var(--ink)}

  .kv{margin:0 0 22px;border-top:1px solid var(--line)}
  .kv div{display:grid;grid-template-columns:minmax(120px,34%) 1fr;gap:4px 18px;padding:12px 0;border-bottom:1px solid var(--line)}
  .kv .k{color:var(--stone);font-size:16px;font-weight:600}
  .kv .v{color:var(--ink-body)}
  .kv .v b{color:var(--ink);font-weight:600}
  .kv.money div{grid-template-columns:1fr auto}
  .kv.money .k{color:var(--ink-body);font-weight:400;font-size:inherit}
  .kv.money .v{text-align:right;white-space:nowrap}
  @media(max-width:520px){.kv:not(.money) div{grid-template-columns:1fr}}

  .btnrow{display:flex;flex-wrap:wrap;gap:10px;margin:16px 0 6px}
  .btn{display:inline-flex;align-items:center;gap:8px;min-height:48px;padding:0 20px;border-radius:var(--radius);
    background:var(--ink);color:var(--paper-2);border:1px solid var(--ink);text-decoration:none;font-size:15px;
    font-weight:600;letter-spacing:.02em;font-family:inherit;cursor:pointer}
  .btn:hover{background:#000}
  .btn.ghost{background:var(--paper-2);color:var(--ink);border-color:var(--line)}
  .btn.ghost:hover{border-color:var(--ink);background:var(--paper-2)}
  .btn svg{width:18px;height:18px;flex:none}
  button.btn[data-copy]{display:none}
  .js button.btn[data-copy]{display:inline-flex}

  .card{background:var(--paper-2);border:1px solid var(--line);border-left:4px solid var(--red);border-radius:var(--radius);
    padding:clamp(18px,4.5vw,26px) clamp(18px,4.5vw,28px);margin:0 0 22px}
  .card h3{margin-top:0}
  .card p{margin:0 0 10px}
  .card .btnrow:last-child{margin-bottom:0}
  .send{background:var(--paper-2);border:1px solid var(--line);border-radius:var(--radius);padding:16px 18px;margin:0 0 22px}
  .send .url{display:block;font-weight:600;color:var(--ink);font-size:clamp(17px,4.6vw,20px);word-break:break-all;margin:4px 0 0}

  .checks{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:0 0 14px}
  .check{background:var(--paper-2);border:1px solid var(--line);border-top:4px solid var(--red);border-radius:var(--radius);padding:16px 18px}
  .check .amt,.day .amt{font-family:'Marcellus',Georgia,serif;color:var(--ink);font-size:clamp(26px,7vw,34px);line-height:1.2;margin:4px 0}
  .check p,.day p{margin:0;font-size:16.5px;line-height:1.5;color:var(--ink-soft)}
  @media(max-width:420px){.checks{grid-template-columns:1fr}}

  .days{display:grid;grid-template-columns:repeat(3,1fr);gap:0;margin:0 0 16px;border-top:1px solid var(--line);border-bottom:1px solid var(--line)}
  .day{padding:18px 18px 18px 18px;border-left:1px solid var(--line)}
  .day:first-child{border-left:none;padding-left:0}
  .day .amt{font-size:clamp(24px,5.4vw,28px)}
  @media(max-width:600px){
    .days{grid-template-columns:1fr}
    .day{border-left:none;padding-left:0;border-top:1px solid var(--line)}
    .day:first-child{border-top:none}
  }

  .doc{display:flex;align-items:center;justify-content:space-between;gap:14px;flex-wrap:wrap;padding:14px 0;border-top:1px solid var(--line)}
  .doc:first-of-type{border-top:none}
  .doc .dn{flex:1 1 240px}
  .doc .dn b{display:block;color:var(--ink);font-weight:600}
  .doc .who{display:block;font-size:12px;letter-spacing:.14em;text-transform:uppercase;font-weight:600;color:var(--stone)}
  .names{list-style:none;margin:0 0 8px;padding:0;counter-reset:n}
  .names li{counter-increment:n;position:relative;padding:9px 0 9px 34px;border-top:1px solid var(--line);color:var(--ink)}
  .names li:first-child{border-top:none}
  .names li::before{content:counter(n);position:absolute;left:0;top:9px;color:var(--red);font-weight:600}
  pre.broker{white-space:pre-wrap;word-break:break-word;background:var(--paper-2);border:1px solid var(--line);border-radius:var(--radius);
    padding:14px 16px;margin:0 0 6px;font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:14px;line-height:1.55;color:var(--ink)}
  .note{font-size:16.5px;color:var(--ink-soft)}
  .govern{font-size:16px;color:var(--stone);border-top:1px solid var(--line);margin-top:40px;padding-top:18px}
  .contact{font-size:clamp(19px,4.8vw,22px)}
  .contact b{display:block;font-size:12.5px;letter-spacing:.18em;text-transform:uppercase;color:var(--stone);font-weight:600;margin-bottom:4px}
  .mocknote{background:#1b3a6b;color:#fff;text-align:center;font-family:Arial,sans-serif;font-size:12px;letter-spacing:.14em;text-transform:uppercase;padding:7px;margin:0 -20px}
  @media print{
    .jump,.btnrow,.back,button.btn,figure{display:none !important}
    body{background:#fff;font-size:12pt}
    details{border:none}
    details>*{display:block !important}
  }
"""

# One small script, the same shape as the calendar's: Copy buttons appear
# only where scripting runs, and without it the text is there to select.
COPY_JS = ('<script>document.documentElement.className+=" js";document.addEventListener("click",function(ev){'
           'var b=ev.target.closest("[data-copy]");if(!b)return;var u=document.getElementById(b.getAttribute("data-copy"));if(!u)return;'
           'var t=u.textContent.trim(),was=b.getAttribute("data-label");'
           'function say(w){b.lastChild.nodeValue=w;setTimeout(function(){b.lastChild.nodeValue=was},2200)}'
           'function fall(){var r=document.createRange();r.selectNodeContents(u);var s=getSelection();s.removeAllRanges();s.addRange(r);say("Selected")}'
           'if(navigator.clipboard){navigator.clipboard.writeText(t).then(function(){say("Copied")},fall)}else{fall()}});</script>')

_SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{d}</svg>'
ICON_DL = _SVG.format(w=1.7, d='<path d="M12 4v11M7.5 11l4.5 4.5 4.5-4.5M5 20h14"/>')
ICON_COPY = _SVG.format(w=1.7, d='<rect x="9" y="9" width="12" height="12" rx="2"/><path d="M5 15V5a2 2 0 0 1 2-2h10"/>')
ICON_MAIL = _SVG.format(w=1.7, d='<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3.5 7l8.5 6.5L20.5 7"/>')
# Line marks for the three insurance facts: a cloche, a calendar, a clock.
ART_WHO = _SVG.format(w=1.3, d='<path d="M3 18h18M5 18a7 7 0 0 1 14 0M12 8.5V11"/><circle cx="12" cy="7" r="1.5"/>')
ART_WHEN = _SVG.format(w=1.3, d='<rect x="3.5" y="5" width="17" height="15" rx="1.5"/><path d="M3.5 9.5h17M8 3v4M16 3v4M8.5 14.5l2.5 2.5 4.5-5"/>')
ART_LONG = _SVG.format(w=1.3, d='<circle cx="12" cy="12" r="8.5"/><path d="M12 7v5l3.5 2"/>')


def pic(key, caption="", cls="", sizes="(max-width:1040px) 100vw, 1000px", lazy=True):
    w, h, small, alt = PICS[key]
    cap = f"<figcaption>{caption}</figcaption>" if caption else ""
    lz = ' loading="lazy"' if lazy else ""
    return (f'<figure class="pic bleed {cls}"><img src="/hosting/img/{key}.jpg" '
            f'srcset="/hosting/img/{key}-{small}.jpg {small}w, /hosting/img/{key}.jpg {w}w" sizes="{sizes}" '
            f'width="{w}" height="{h}" alt="{e(alt)}"{lz}>{cap}</figure>')


def dl(key, label=None, ghost=False):
    f = DOCS[key][0]
    return (f'<a class="btn{" ghost" if ghost else ""}" href="/hosting/{f}" download="{f}">'
            f'{ICON_DL}{label or "Download"}</a>')


def copy_btn(target, label, ghost=True):
    return (f'<button class="btn{" ghost" if ghost else ""}" type="button" data-copy="{target}" '
            f'data-label="{e(label)}">{ICON_COPY}{e(label)}</button>')


def mail_btn(href, label, ghost=True):
    return f'<a class="btn{" ghost" if ghost else ""}" href="{e(href)}">{ICON_MAIL}{label}</a>'


def kv(rows, cls=""):
    return f'<div class="kv {cls}">' + "".join(
        f'<div><span class="k">{k}</span><span class="v">{v}</span></div>' for k, v in rows) + "</div>"


def fold(title, inner):
    return (f'<details><summary><span class="dy">{title}</span><span class="chev">&rsaquo;</span></summary>'
            f'<div class="dbody">{inner}</div></details>')


def facts(items):
    return '<ul class="facts">' + "".join(f"<li>{i}</li>" for i in items) + "</ul>"


def doc_row(key, who):
    f, title, _ = DOCS[key]
    return (f'<div class="doc"><div class="dn"><span class="who">{who}</span><b>{title}</b></div>'
            f'{dl(key, ghost=True)}</div>')


def contact_block():
    return (f'<h2 class="sec" id="contact">Questions</h2>'
            f'<p class="contact"><b>{CONTACT["role"]}</b>'
            f'<a href="mailto:{CONTACT["email"]}">{CONTACT["email"]}</a><br>'
            f'<a href="tel:{CONTACT["tel"]}">{CONTACT["phone"]}</a></p>')


def requirements_html():
    """The certificate requirements in full, shared by both views."""
    return (
        '<h3>Minimum coverages</h3>'
        + kv([(k, v) for k, v in COVERAGES])
        + '<h3>Certificate holder</h3>'
        + f'<p><b style="color:var(--ink);font-weight:600">{HOLDER[0]}</b><br>{HOLDER[1]}</p>'
        + '<h3>Additional named insureds</h3>'
        + '<p class="note">All six must appear.</p>'
        + '<ol class="names">' + "".join(f"<li>{e(n)}</li>" for n in INSUREDS) + "</ol>"
        + '<h3>Endorsement forms</h3>'
        + '<p class="note">The form numbers themselves must appear on the certificate.</p>'
        + kv([(k, f"<b>{v}</b>") for k, v in FORMS])
        + f'<p>{PRIMARY}</p>'
    )


def shell(title, body, mock):
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{title} &middot; 181 Fremont</title>
<meta name="robots" content="noindex, nofollow">
<link rel="icon" href="/favicon-32.png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="stylesheet" href="/fonts/fonts.css">
<style>{CSS}</style>
</head>
<body>
{'<div class="mocknote">Mockup &middot; nothing here is published</div>' if mock else ''}
<div class="wrap">
{body}
</div>
{COPY_JS}
</body>
</html>
"""


# ------------------------------------------------------------------ /hosting
def resident_body():
    return f"""
<a class="back" href="/">&larr; Back to the calendar</a>
{pic("bar", "The South Lounge Bar", lazy=False)}

<div class="eyebrow">The Residents&rsquo; Club</div>
<h1>Hosting at The Residents&rsquo; Club</h1>
<div class="tick"></div>
<p class="lede">Reserve the Dining Room and South Lounge Bar, bring in whoever you like to cook and pour, and we
handle the room around you.</p>

<div class="glance">
  <div><b>50 guests</b><span>comfortably. The room holds 100.</span></div>
  <div><b>5 days</b><span>a week: Monday, Wednesday, Friday, Saturday, Sunday.</span></div>
  <div><b>8 to 10</b><span>8:00 AM to 10:00 PM.</span></div>
  <div><b>7 days</b><span>ahead, everything is in.</span></div>
</div>

<div class="split bleed" id="how">
  <div>
    <h2 class="sec">How it works</h2>
    <ol class="steps">
      <li><b>Ask about your date.</b>Tuesdays and Thursdays are usually held for Happy Hour.</li>
      <li><b>Send us your vendors.</b>We settle their insurance with them directly.</li>
      <li><b>Sign, and bring two checks.</b>That reserves the date.</li>
      <li><b>Send your guest list.</b>Names only, 24 hours ahead.</li>
    </ol>
    <div class="btnrow">{mail_btn(DATE_MAIL, "Ask about a date", ghost=False)}</div>
  </div>
  <figure><img src="/hosting/img/dining.jpg" srcset="/hosting/img/dining-520.jpg 520w, /hosting/img/dining.jpg 751w"
    sizes="(max-width:820px) 100vw, 320px" width="751" height="1000" alt="{e(PICS["dining"][3])}" loading="lazy">
    <figcaption>The Dining Room</figcaption></figure>
</div>

<h2 class="sec" id="insurance">Vendor insurance</h2>
<div class="card">
  <h3>You carry nothing yourself.</h3>
  <p>Anyone working your event carries their own insurance and sends us a certificate first.
  No certificate on file, no access.</p>
  <div class="btnrow">{mail_btn(VENDOR_INTRO_MAIL, "Send us your vendor", ghost=False)}</div>
</div>
<div class="trio">
  <div>{ART_WHO}<span class="lab">Who</span><p>Chefs, caterers, bartenders, florists, musicians, photographers, rental companies.</p></div>
  <div>{ART_WHEN}<span class="lab">When</span><p>Seven days before. Fourteen for fifty or more guests.</p></div>
  <div>{ART_LONG}<span class="lab">How long</span><p>Same day from an established caterer. A week or two from an independent chef.</p></div>
</div>
<p class="flag">The detail that gets missed: the certificate must carry specific endorsement form numbers.</p>

<div class="send">
  <span class="lab">Send this to your vendor</span>
  <span class="url" id="vendor-url">{VENDOR_URL.replace("https://", "")}</span>
  <div class="btnrow">{copy_btn("vendor-url", "Copy the address")}{mail_btn(FORWARD_MAIL, "Email it")}{dl("insurance", "Requirements PDF", ghost=True)}</div>
</div>
{fold("What the certificate must show", requirements_html()
      + '<h3>Why certificates come back</h3>' + facts(RETURNED)
      + f'<div class="btnrow">{dl("insurance", "Download the requirements")}</div>')}

{pic("lounge", cls="band")}

<h2 class="sec first" id="fees" style="margin-top:36px">Fees</h2>
<div class="checks">
  <div class="check"><span class="lab">Check one</span><div class="amt">$1,500</div><p>Damage deposit, returned after the event.</p></div>
  <div class="check"><span class="lab">Check two</span><div class="amt">$350</div><p>Cleaning fee, for the standard reset.</p></div>
</div>
<p class="note">From your own account, payable to 181 Fremont Residences, left with the Concierge.</p>
<h3>Optional</h3>
{kv([
    ("An evening past 10:00 PM", "<b>$250</b>"),
    ("An attendant during the event", "<b>$51 an hour</b>, 4-hour minimum"),
    ("Overnight cleanup", "<b>$204</b>"),
    ("Terrace windows washed", "<b>$1,750</b>"),
], "money")}
{fold("Fifty guests or more", kv([
    ("Request the date", "<b>30 days</b> ahead"),
    ("Everything in", "<b>14 days</b> ahead"),
    ("Damage deposit", "<b>$3,000</b>"),
    ("Security, three guards", "about <b>$660</b>"),
    ("Janitorial, two people", "about <b>$408</b>"),
    ("Marble and floor care", "<b>$500</b>"),
], "money") + '<p class="note">Security and janitorial are billed hourly with a four-hour minimum. Rates can change.</p>')}

<h2 class="sec" id="dates">Dates to keep</h2>
<div class="days">
  <div class="day"><span class="lab">Before</span><div class="amt">7 days</div><p>Agreement, both checks, vendor certificates, vehicle details.</p></div>
  <div class="day"><span class="lab">Before</span><div class="amt">24 hours</div><p>Your guest list and your vendors&rsquo; staff list.</p></div>
  <div class="day"><span class="lab">The day</span><div class="amt">2 hours</div><p>Vendors arrive up to two hours before, and leave within two hours after.</p></div>
</div>
<p class="note">You sign a short inspection before your vendors arrive and again after they leave.
Your deposit is released on that basis.</p>

<h2 class="sec" id="planning">Planning notes</h2>
{fold("The kitchen", '<p>A residential kitchen: right for finishing and plating, not for cooking a full menu from raw.</p>' + facts([
    "Ask us what equipment is here before the menu is set.",
    "China and flatware are finite.",
    "Glassware is plentiful but unmatched. Most hosts rent for a seated dinner.",
    "Caterers usually bring their own serving pieces.",
]))}
{fold("Cleaning", facts([
    "The fee covers the standard reset.",
    "Your caterer cleans up and takes all refuse away.",
    "A buffet or a carving station is worth an attendant.",
    "Breakage and stained linens are replaced at cost.",
]))}
{fold("Guests and arrivals", facts([
    "Everyone going up is on a list.",
    "A late addition is fine if you tell us.",
    "One person of yours on arrivals keeps a welcome from becoming a queue.",
]))}
{fold("Music", facts([
    "Music plays through the house system, which our team runs.",
    "Send a playlist ahead. Spotify is easiest.",
    "No personal speakers.",
    "Live music or a DJ is arranged in advance.",
]))}
{fold("Parking and the loading dock", facts([
    "The dock is booked ahead, vehicle by vehicle.",
    "Spaces are limited. Offsite parking is the reliable answer.",
    "Vendors use the freight elevator.",
]))}
{fold("Wine and spirits", facts([
    "You provide the alcohol. Nothing is sold or charged to a guest.",
    "Doors stay closed, and sound stays in the room.",
]))}

<h2 class="sec" id="documents">Documents</h2>
{doc_row("agreement", "For you &middot; 2 pages")}
{doc_row("planning", "For you &middot; 1 page")}
{doc_row("insurance", "For your vendors &middot; 1 page")}
{doc_row("loadin", "For your vendors &middot; 2 pages")}
<p class="note" style="margin-top:10px">The agreement is the standard one. Yours is prepared with your date.</p>

{contact_block()}

<p class="govern">A guide only. The Residence Event Agreement governs.</p>

<footer>The Residents&rsquo; Club &middot; 181 Fremont Residences</footer>
"""


# ------------------------------------------------------------------ /hosting/vendors
def vendor_body():
    return f"""
<div style="height:26px"></div>
{pic("tower", "181 Fremont Street, San Francisco", lazy=False)}

<div class="eyebrow">For vendors</div>
<h1>Working an event at The Residents&rsquo; Club</h1>
<div class="tick"></div>
<p class="lede">Two things get you through the door: a certificate of insurance on file, and your names on the list.</p>

<nav class="jump" aria-label="On this page">
  <a href="#insurance">Insurance</a>
  <a href="#broker">For your broker</a>
  <a href="#before">Before the event</a>
  <a href="#access">Load-in</a>
  <a href="#documents">Documents</a>
</nav>

<h2 class="sec first" id="insurance">Certificate of insurance</h2>
<div class="card">
  <h3>No certificate on file, no access.</h3>
  <p>Due <b style="color:var(--ink);font-weight:600">seven days before the event</b>, fourteen for fifty or more
  guests. Send it as soon as it is issued.</p>
  <div class="btnrow">{mail_btn(COI_MAIL, "Email your certificate", ghost=False)}{dl("insurance", "Requirements PDF", ghost=True)}</div>
</div>
<p class="note">Required of every company or individual working the event. Anyone working alongside you must be
covered by your policy.</p>

{requirements_html()}

<h3>Why certificates come back</h3>
{facts(RETURNED)}
<p class="note">Ask before your carrier issues it. Confirming the wording is quicker than a reissue.</p>

<h2 class="sec" id="broker">For your broker</h2>
<p class="sd">The exact wording, ready to paste into an email.</p>
<pre class="broker" id="broker-text">{e(BROKER_TEXT)}</pre>
<div class="btnrow">{copy_btn("broker-text", "Copy the wording", ghost=False)}</div>

<h2 class="sec" id="before">Before the event</h2>
{facts([
    "Your company name.",
    "Your certificate of insurance.",
    "The make, model and license plate of any vehicle using the loading dock.",
    "The name of everyone working, as it appears on their identification.",
])}

<h2 class="sec" id="access">Load-in and access</h2>
{kv([
    ("Hours", "Arrive up to <b>two hours before</b> the event. Out within <b>two hours after</b>. The Club runs 8:00 AM to 10:00 PM."),
    ("Arriving", "Check in with the lobby concierge and sign in. You are escorted up the first time."),
    ("Elevator", "<b>Freight elevator only</b>, for people and equipment. It is shared, so allow time."),
    ("Loading dock", "Booked ahead, vehicle by vehicle. Unannounced vehicles are turned away."),
    ("Parking", "Limited, and never promised on the day. Offsite parking is the reliable answer."),
])}
{fold("The kitchen", f'<p>The {CONTACT["role"]} hands the kitchen over before the event and takes it back after. '
      'Ask that office what equipment is here. A walkthrough beforehand is encouraged.</p>')}
{fold("Cleaning and refuse", facts([
    "Bring your own cleaning supplies, and enough staff to set up and break down.",
    "Clean the space and take all refuse with you. Nothing goes in house bins.",
    "The building&rsquo;s janitorial team resets the room afterwards. They do not clear, wash or pack down.",
]))}
{fold("On the floor", facts([
    "The floor is inspected before you arrive and after you leave.",
    "The resident provides all alcohol. Nothing is sold or charged to a guest.",
    "Entry doors stay closed, and sound stays in the room.",
    "Music plays through the house system. No personal speakers.",
    "Live music, a DJ or a microphone needs written approval in advance.",
]))}

<h2 class="sec" id="documents">Documents</h2>
{doc_row("insurance", "1 page")}
{doc_row("loadin", "2 pages")}

{contact_block()}

<p class="govern">A guide only. The Residence Event Agreement between the resident and the Association governs.</p>

<footer>The Residents&rsquo; Club &middot; 181 Fremont Residences</footer>
"""


def render(live=False):
    return shell("Hosting at The Residents&rsquo; Club", resident_body(), not live)


def render_vendors(live=False):
    return shell("For vendors: working an event at The Residents&rsquo; Club", vendor_body(), not live)


# Extra pages the build writes under the slug, beside index.html.
PAGES = {"vendors/index.html": render_vendors}

if __name__ == "__main__":
    for name, fn in (("index.html", render), ("vendors.html", render_vendors)):
        with open(os.path.join(HERE, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(fn(False))
    print("built index.html and vendors.html;", len(FILES), "documents,", len(IMAGES), "pictures")
