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
IMAGES = []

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
  .jump{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 34px}
  .jump a{display:inline-flex;align-items:center;min-height:44px;padding:0 16px;border:1px solid var(--line);
    border-radius:999px;background:var(--paper-2);color:var(--ink);text-decoration:none;font-size:15px;font-weight:600}
  .jump a:hover{border-color:var(--ink)}
  h3{font-family:'Marcellus',Georgia,serif;font-weight:400;color:var(--ink);font-size:clamp(20px,5vw,23px);margin:30px 0 8px}
  .steps{list-style:none;margin:0 0 8px;padding:0;counter-reset:s}
  .steps li{position:relative;counter-increment:s;padding:16px 0 16px 58px;border-top:1px solid var(--line)}
  .steps li:first-child{border-top:none}
  .steps li::before{content:counter(s);position:absolute;left:0;top:16px;width:40px;height:40px;border-radius:50%;
    border:1px solid var(--red);color:var(--red);font-family:'Marcellus',Georgia,serif;font-size:20px;
    display:flex;align-items:center;justify-content:center}
  .steps b{display:block;color:var(--ink);font-weight:600}
  .kv{margin:0 0 22px;border-top:1px solid var(--line)}
  .kv div{display:grid;grid-template-columns:minmax(120px,34%) 1fr;gap:4px 18px;padding:12px 0;border-bottom:1px solid var(--line)}
  .kv dt,.kv .k{color:var(--stone);font-size:16px;font-weight:600}
  .kv .v{color:var(--ink-body)}
  .kv .v b{color:var(--ink);font-weight:600}
  @media(max-width:520px){.kv div{grid-template-columns:1fr}}
  .btnrow{display:flex;flex-wrap:wrap;gap:10px;margin:16px 0 6px}
  .btn{display:inline-flex;align-items:center;gap:8px;min-height:48px;padding:0 20px;border-radius:var(--radius);
    background:var(--ink);color:var(--paper-2);border:1px solid var(--ink);text-decoration:none;font-size:15px;
    font-weight:600;letter-spacing:.02em;font-family:inherit;cursor:pointer}
  .btn:hover{background:#000}
  .btn.ghost{background:var(--paper-2);color:var(--ink);border-color:var(--line)}
  .btn.ghost:hover{border-color:var(--ink);background:var(--paper-2)}
  .wrap p a.btn,.wrap li a.btn{color:var(--paper-2);text-decoration:none}
  .btn svg{width:18px;height:18px;flex:none}
  button.btn[data-copy]{display:none}
  .js button.btn[data-copy]{display:inline-flex}
  .card{background:var(--paper-2);border:1px solid var(--line);border-radius:var(--radius);
    padding:clamp(18px,4.5vw,26px) clamp(18px,4.5vw,28px);margin:0 0 22px}
  .card.red{border-left:4px solid var(--red)}
  .card h3{margin-top:0}
  .card p:last-child,.card .btnrow:last-child{margin-bottom:0}
  .send{background:var(--paper-2);border:1px solid var(--line);border-radius:var(--radius);padding:16px 18px;margin:0 0 22px}
  .send .lab{font-size:12.5px;letter-spacing:.18em;text-transform:uppercase;color:var(--stone);font-weight:600;margin:0 0 6px}
  .send .url{display:block;font-weight:600;color:var(--ink);font-size:clamp(17px,4.6vw,20px);word-break:break-all;margin:0 0 4px}
  .send p{margin:0;font-size:16.5px;color:var(--ink-soft)}
  .checks{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:0 0 18px}
  @media(max-width:560px){.checks{grid-template-columns:1fr}}
  .check{background:var(--paper-2);border:1px solid var(--line);border-top:4px solid var(--red);border-radius:var(--radius);padding:16px 18px}
  .check .lab{font-size:12.5px;letter-spacing:.18em;text-transform:uppercase;color:var(--stone);font-weight:600}
  .check .amt{font-family:'Marcellus',Georgia,serif;color:var(--ink);font-size:clamp(28px,7vw,34px);line-height:1.2;margin:4px 0}
  .check p{margin:0;font-size:16.5px;color:var(--ink-soft)}
  .when{margin:0 0 22px;padding:0;list-style:none;border-left:2px solid var(--line)}
  .when li{position:relative;padding:0 0 20px 22px}
  .when li:last-child{padding-bottom:0}
  .when li::before{content:"";position:absolute;left:-6px;top:.55em;width:10px;height:10px;border-radius:50%;background:var(--red)}
  .when b{display:block;color:var(--ink);font-weight:600}
  .doc{display:flex;align-items:center;justify-content:space-between;gap:14px;flex-wrap:wrap;padding:16px 0;border-top:1px solid var(--line)}
  .doc:first-of-type{border-top:none}
  .doc .dn{flex:1 1 260px}
  .doc .dn b{display:block;color:var(--ink);font-weight:600}
  .doc .dn span{font-size:16.5px;color:var(--ink-soft)}
  .doc .who{display:inline-block;font-size:12px;letter-spacing:.14em;text-transform:uppercase;font-weight:600;color:var(--red);margin-bottom:2px}
  .names{list-style:none;margin:0 0 8px;padding:0;counter-reset:n}
  .names li{counter-increment:n;position:relative;padding:9px 0 9px 34px;border-top:1px solid var(--line);color:var(--ink)}
  .names li:first-child{border-top:none}
  .names li::before{content:counter(n);position:absolute;left:0;top:9px;color:var(--red);font-weight:600}
  pre.broker{white-space:pre-wrap;word-break:break-word;background:var(--paper);border:1px solid var(--line);border-radius:var(--radius);
    padding:14px 16px;margin:0 0 6px;font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:14px;line-height:1.55;color:var(--ink)}
  .note{font-size:16.5px;color:var(--ink-soft)}
  .govern{font-size:16px;color:var(--stone);border-top:1px solid var(--line);margin-top:40px;padding-top:18px}
  .contact b{color:var(--ink);font-weight:600}
  .mocknote{background:#1b3a6b;color:#fff;text-align:center;font-family:Arial,sans-serif;font-size:12px;letter-spacing:.14em;text-transform:uppercase;padding:7px;margin:0 -20px}
  @media print{
    .jump,.btnrow,.back,button.btn{display:none !important}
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

ICON_DL = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 4v11M7.5 11l4.5 4.5 4.5-4.5M5 20h14"/></svg>'
ICON_COPY = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="9" y="9" width="12" height="12" rx="2"/><path d="M5 15V5a2 2 0 0 1 2-2h10"/></svg>'
ICON_MAIL = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3.5 7l8.5 6.5L20.5 7"/></svg>'


def dl(key, label=None, ghost=False):
    f, title, _ = DOCS[key]
    return (f'<a class="btn{" ghost" if ghost else ""}" href="/hosting/{f}" download="{f}">'
            f'{ICON_DL}{label or "Download PDF"}</a>')


def copy_btn(target, label, ghost=True):
    return (f'<button class="btn{" ghost" if ghost else ""}" type="button" data-copy="{target}" '
            f'data-label="{e(label)}">{ICON_COPY}{e(label)}</button>')


def mail_btn(href, label, ghost=True):
    return f'<a class="btn{" ghost" if ghost else ""}" href="{e(href)}">{ICON_MAIL}{label}</a>'


def kv(rows):
    return '<div class="kv">' + "".join(
        f'<div><span class="k">{k}</span><span class="v">{v}</span></div>' for k, v in rows) + "</div>"


def doc_row(key, who):
    f, title, sub = DOCS[key]
    return (f'<div class="doc"><div class="dn"><span class="who">{who}</span><b>{title}</b><span>{sub}</span></div>'
            f'{dl(key, ghost=True)}</div>')


def contact_block(lead):
    return (f'<h2 class="sec" id="contact">Questions</h2>'
            f'<p class="sd">{lead}</p>'
            f'<p class="contact"><b>{CONTACT["role"]}</b><br>'
            f'<a href="mailto:{CONTACT["email"]}">{CONTACT["email"]}</a> &middot; '
            f'<a href="tel:{CONTACT["tel"]}">{CONTACT["phone"]}</a></p>')


def requirements_html():
    """The certificate requirements in full, shared by both views."""
    return (
        '<h3>Minimum coverages</h3>'
        + kv([(k, v) for k, v in COVERAGES])
        + '<h3>Certificate holder</h3>'
        + f'<p><b style="color:var(--ink);font-weight:600">{HOLDER[0]}</b><br>{HOLDER[1]}</p>'
        + '<h3>Additional named insureds</h3>'
        + '<p class="note">All six must appear. A certificate naming fewer is returned.</p>'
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

<div class="eyebrow">The Residents&rsquo; Club</div>
<h1>Hosting at The Residents&rsquo; Club</h1>
<div class="tick"></div>
<p class="lede">The nicest room in the building is available to you. Reserve the Dining Room and South Lounge Bar,
bring in whoever you like to cook and pour, and we handle the room around you.</p>

<nav class="jump" aria-label="On this page">
  <a href="#how">How it works</a>
  <a href="#insurance">Vendor insurance</a>
  <a href="#fees">Fees</a>
  <a href="#dates">Dates to keep</a>
  <a href="#planning">Planning notes</a>
  <a href="#documents">Documents</a>
</nav>

<h2 class="sec" id="how" style="border-top:none;padding-top:0;margin-top:0">How it works</h2>
<p class="sd">Four steps, and only the second ever causes trouble.</p>
<ol class="steps">
  <li><b>Ask about your date.</b>The rooms reserve on Mondays, Wednesdays, Fridays, Saturdays and Sundays, between
    8:00 AM and 10:00 PM. Tuesdays and Thursdays are generally held for our weekly Happy Hour, and exceptions are
    considered case by case. Every reservation is subject to approval.</li>
  <li><b>Send us your vendors, early.</b>As soon as you have a chef, a caterer or a bartender, send us their name
    and contact. We work with them directly on their insurance, which is faster than relaying it through you.</li>
  <li><b>Sign, and bring two checks.</b>Your date is held while you decide. It is reserved once we have your signed
    agreement and both checks.</li>
  <li><b>Lists, then the day.</b>Your guest list reaches us 24 hours ahead. On the day you sign a short inspection
    before your vendors arrive and another after they leave, and your deposit is released on that basis.</li>
</ol>
<div class="btnrow">{mail_btn(DATE_MAIL, "Ask about a date", ghost=False)}</div>

<h2 class="sec" id="insurance">Vendor insurance</h2>
<p class="sd">The one piece worth starting early.</p>
<div class="card red">
  <h3>You carry nothing yourself.</h3>
  <p>Anyone working in the Club on your behalf carries their own insurance and sends us a certificate before the
  date. No certificate on file, no access. It is the most common reason an event runs into trouble late, and none
  of it needs to be your problem.</p>
  <p><b style="color:var(--ink);font-weight:600">The fastest route:</b> send us your vendor&rsquo;s name and contact,
  and we deal with them directly.</p>
  <div class="btnrow">{mail_btn(VENDOR_INTRO_MAIL, "Send us your vendor", ghost=False)}</div>
</div>
{kv([
    ("Who needs one", "Caterers, chefs, bartenders, florists, musicians, photographers, rental and delivery companies, d&eacute;cor, audio and janitorial. Anyone working alongside a vendor is covered by that vendor&rsquo;s policy."),
    ("Who does not", "A restaurant delivering to the lobby, where nobody from their team carries it up or lays it out."),
    ("When it is due", "<b>Seven days before your event.</b> Fourteen days for events of fifty or more guests."),
    ("How long it takes", "The same day from an established caterer. One to two weeks from an independent chef, and longer if they are buying coverage for the first time."),
])}

<h3>For your vendor</h3>
<p class="note">Forward the address, or download the one-page requirements and attach it. Both say the same thing.</p>
<div class="send">
  <div class="lab">One address to send your vendor</div>
  <span class="url" id="vendor-url">{VENDOR_URL.replace("https://", "")}</span>
  <p>The full requirements, the wording for their broker, and how load-in works.</p>
  <div class="btnrow">{copy_btn("vendor-url", "Copy the address")}{mail_btn(FORWARD_MAIL, "Email it to your vendor")}{dl("insurance", "Requirements PDF", ghost=True)}</div>
</div>

<h3>Why certificates come back</h3>
<p class="note">Certificates are often returned for small errors, and correcting one takes days. These are the three
that catch nearly everyone.</p>
<ul class="facts">{"".join(f"<li>{r}</li>" for r in RETURNED)}</ul>

<details>
  <summary><span class="dy">What the certificate must show</span><span class="chev">&rsaquo;</span></summary>
  <div class="dbody">
    {requirements_html()}
    <div class="btnrow">{dl("insurance", "Download the requirements")}<a class="btn ghost" href="/hosting/vendors">Open the vendor page</a></div>
  </div>
</details>

<h2 class="sec" id="fees">Fees</h2>
<p class="sd">Two checks secure the reservation.</p>
<div class="checks">
  <div class="check"><div class="lab">Check one</div><div class="amt">$1,500</div>
    <p>Damage deposit, returned when no damage is incurred. $3,000 for fifty or more guests.</p></div>
  <div class="check"><div class="lab">Check two</div><div class="amt">$350</div>
    <p>Cleaning fee, covering the standard reset of the room. Any additions below are added to this check.</p></div>
</div>
<p class="note">Both checks come from a resident&rsquo;s own account, made out to 181 Fremont Residences, and are left
with the Concierge in the lobby. Checks from outside parties are not accepted.</p>

<h3>If you would like</h3>
{kv([
    ("An evening past 10:00 PM", "<b>$250</b> overnight fee"),
    ("A janitorial attendant during the event", "<b>$51 an hour</b>, four-hour minimum, about $204"),
    ("Overnight cleanup afterwards", "<b>$204</b> flat, for up to four hours"),
    ("The terrace windows washed beforehand", "<b>$1,750</b>"),
])}

<details>
  <summary><span class="dy">Fifty guests or more</span><span class="chev">&rsaquo;</span></summary>
  <div class="dbody">
    <p>The room holds up to 100, and we recommend 50, which keeps the space comfortable to move through. Above 50,
    a few things change.</p>
    {kv([
        ("Request the date", "<b>30 days ahead</b>"),
        ("Everything in", "Documents, insurance, fees and deposits <b>14 days before</b>"),
        ("Damage deposit", "<b>$3,000</b>"),
        ("Security", "Three guards: lobby, elevator and the Club. From $55 an hour each, four-hour minimum, about <b>$660</b>"),
        ("Janitorial", "Two people, during and after. From $51 an hour each, four-hour minimum, about <b>$408</b>"),
        ("Marble and floor care", "<b>$500</b>, after the event"),
    ])}
    <p class="note">Security and janitorial rates are set by the building&rsquo;s providers and can change. Overtime
    and holiday pay may apply.</p>
  </div>
</details>

<h2 class="sec" id="dates">Dates to keep</h2>
<p class="sd">Counted back from your event.</p>
<ul class="when">
  <li><b>30 days before, for fifty or more guests</b>Your reservation request is in.</li>
  <li><b>14 days before, for fifty or more guests</b>Everything below is in a week earlier than usual.</li>
  <li><b>7 days before</b>Your signed agreement, both checks, each vendor&rsquo;s name and certificate of insurance,
    and the make, model and license plate of any vehicle that needs the loading dock.</li>
  <li><b>24 hours before</b>Your guest list, names only, and your vendors&rsquo; staff list, with names as they
    appear on identification.</li>
  <li><b>The day</b>Vendors may arrive two hours before your start time and are out two hours after it ends. You
    sign the inspection before they arrive and again after they leave.</li>
</ul>
<p class="note">Sending things early costs nothing, and a missed date can put the reservation at risk.</p>

<h2 class="sec" id="planning">Planning notes</h2>
<p class="sd">What to expect, in practice.</p>
<details>
  <summary><span class="dy">The kitchen</span><span class="chev">&rsaquo;</span></summary>
  <div class="dbody">
    <p>A residential amenity kitchen, not a commercial one. Good for finishing, plating and holding, not for cooking
    a full menu from raw for a large group.</p>
    <ul class="facts">
      <li>Cooking, refrigeration and warming capacity is modest. Ask us what is here before your caterer builds the menu.</li>
      <li>China and flatware are available and finite. A four-course service for a large party may need more than the Club holds.</li>
      <li>Glassware is plentiful but unmatched, collected over time. Most hosts rent for a seated dinner.</li>
      <li>Serving pieces, platters and chafing equipment are limited. Caterers usually bring their own.</li>
    </ul>
  </div>
</details>
<details>
  <summary><span class="dy">Cleaning and reset</span><span class="chev">&rsaquo;</span></summary>
  <div class="dbody">
    <p>The cleaning fee covers the building&rsquo;s standard reset: restrooms checked partway through, then floors,
    surfaces, furniture returned to configuration and refuse to the compactor.</p>
    <ul class="facts">
      <li>It does not cover an attendant through the event, or the extra work of an unusually messy evening. Both are priced in the Agreement.</li>
      <li>A carving station, a buffet, or anything involving flour, oil or open sauces is worth an attendant.</li>
      <li>Your caterer brings their own cleaning supplies and enough staff to set up and break down, and takes all refuse away.</li>
      <li>Linens are laundered through a service. Items stained beyond normal use are handled as breakage.</li>
      <li>Glass and china break. Significant loss is replaced at cost.</li>
    </ul>
  </div>
</details>
<details>
  <summary><span class="dy">Guests and arrivals</span><span class="chev">&rsaquo;</span></summary>
  <div class="dbody">
    <ul class="facts">
      <li>Your guest list comes to us ahead of the date, names only. Nobody goes up who is not on a list.</li>
      <li>Vendors go on a separate list, names as they appear on identification, with vehicle details if parking or unloading.</li>
      <li>A late addition is fine if you tell us. An unannounced arrival at the desk is what creates a scene.</li>
      <li>Staffing varies by night. If the desk is thin, one person of yours on arrivals is the difference between a welcome and a queue.</li>
    </ul>
  </div>
</details>
<details>
  <summary><span class="dy">Sound and music</span><span class="chev">&rsaquo;</span></summary>
  <div class="dbody">
    <ul class="facts">
      <li>Music plays through the house system, which our team runs. It is closed and proprietary; personal devices do not pair with it.</li>
      <li>Send a playlist ahead of the date and we will have it ready. Spotify is easiest.</li>
      <li>Personal speakers are not used in the Club. They are the one thing a neighbor always notices.</li>
      <li>Live music, a trio, a DJ or anything amplified is arranged in advance so we can settle placement and volume.</li>
    </ul>
  </div>
</details>
<details>
  <summary><span class="dy">Parking and the loading dock</span><span class="chev">&rsaquo;</span></summary>
  <div class="dbody">
    <ul class="facts">
      <li>Dock access is arranged in advance, with each vehicle&rsquo;s make, model and license plate. Unannounced vehicles are turned away.</li>
      <li>Spaces are finite and nothing can be promised on the day. Raise parking when you book, not on the morning of the event. December is the worst month to leave it late.</li>
      <li>Offsite parking within walking distance is the reliable answer.</li>
      <li>Vendors use the freight elevator throughout, for people and for equipment.</li>
    </ul>
  </div>
</details>
<details>
  <summary><span class="dy">Wine, spirits and the doors</span><span class="chev">&rsaquo;</span></summary>
  <div class="dbody">
    <ul class="facts">
      <li>The Association supplies and sells no alcohol. Anything poured is furnished by you as host, and nothing may be sold or charged to a guest.</li>
      <li>Entry doors stay closed during the event, and sound stays within the rooms you reserved.</li>
    </ul>
  </div>
</details>

<h2 class="sec" id="documents">Documents</h2>
<p class="sd">The same four documents you would be handed. Two are yours, two are for your vendors.</p>
{doc_row("agreement", "For you")}
{doc_row("planning", "For you")}
{doc_row("insurance", "Forward to every vendor")}
{doc_row("loadin", "Forward to every vendor")}
<p class="note" style="margin-top:14px">The agreement here is the standard one, with the date left open. We prepare
yours with your date and send it to you to sign.</p>

{contact_block("Send us your vendor&rsquo;s name and contact as soon as you have them, or come find us.")}

<p class="govern">This page is a guide and adds nothing to the Residence Event Agreement, which governs. Where the
two appear to differ, the Agreement controls.</p>

<footer>The Residents&rsquo; Club &middot; 181 Fremont Residences</footer>
"""


# ------------------------------------------------------------------ /hosting/vendors
def vendor_body():
    return f"""
<div class="eyebrow" style="margin-top:34px">For vendors &middot; 181 Fremont Residences</div>
<h1>Working a private event at The Residents&rsquo; Club</h1>
<div class="tick"></div>
<p class="lede">A resident of 181 Fremont has engaged you for an event in the building. Two things get you through
the door: a certificate of insurance on file, and your names on the list.</p>

<nav class="jump" aria-label="On this page">
  <a href="#insurance">Insurance</a>
  <a href="#broker">For your broker</a>
  <a href="#before">Before the event</a>
  <a href="#access">Load-in and access</a>
  <a href="#documents">Documents</a>
  <a href="#contact">Contact</a>
</nav>

<h2 class="sec" id="insurance" style="border-top:none;padding-top:0;margin-top:0">Certificate of insurance</h2>
<p class="sd">Required of every vendor before access is granted.</p>
<div class="card red">
  <h3>No certificate on file, no access.</h3>
  <p>Every vendor working at The Residents&rsquo; Club provides a certificate of insurance before coming onto the
  property. The resident hosting the event is not required to carry this; the obligation sits with each vendor.</p>
  <p><b style="color:var(--ink);font-weight:600">Due at least seven days before the event</b>, or fourteen days
  for events of fifty or more guests. Send it as soon as your carrier issues it, not in the final week.
  Certificates are frequently returned for small errors, and correcting one takes days.</p>
  <div class="btnrow">{mail_btn(COI_MAIL, "Email your certificate", ghost=False)}{dl("insurance", "Requirements PDF", ghost=True)}</div>
</div>
{kv([("Who this applies to", "Any company or individual engaged to work at the event: caterers and chefs, bar service, rentals and delivery, florists, d&eacute;cor, audio, photography and janitorial. Anyone working alongside the vendor must be covered by that vendor&rsquo;s policy.")])}

{requirements_html()}

<h3>The three most common reasons a certificate is returned</h3>
<ul class="facts">{"".join(f"<li>{r}</li>" for r in RETURNED)}</ul>
<p class="note">Questions are welcome before your carrier issues the certificate. Confirming the wording in advance is
far quicker than having a document reissued.</p>

<h2 class="sec" id="broker">For your broker</h2>
<p class="sd">The exact wording, ready to copy into an email to your insurance broker or carrier.</p>
<pre class="broker" id="broker-text">{e(BROKER_TEXT)}</pre>
<div class="btnrow">{copy_btn("broker-text", "Copy the wording", ghost=False)}{dl("insurance", "Requirements PDF", ghost=True)}</div>

<h2 class="sec" id="before">Before the event</h2>
<p class="sd">Due to the {CONTACT["role"]} in advance, together with the resident&rsquo;s signed agreement.</p>
<ul class="facts">
  <li>The name of the vendor company.</li>
  <li>A certificate of insurance meeting the requirements above.</li>
  <li>The make, model and license plate of any vehicle requiring the loading dock.</li>
  <li>The name of everyone who will be working the event, as it appears on their identification. The front desk
    works from the list it is given, and nobody reaches the Club without being on it.</li>
</ul>

<h2 class="sec" id="access">Load-in and access</h2>
<p class="sd">How vendors reach the Club, and the condition the space is returned in.</p>
{kv([
    ("Access window", "Arrive up to <b>two hours before</b> the event and depart no later than <b>two hours after</b> it. The Club operates between 8:00 AM and 10:00 PM. An event extending beyond 10:00 PM carries an overnight fee, charged to the resident."),
    ("Arriving", "Check in with the lobby concierge. Every vendor signs in, and you are escorted up on your first arrival."),
    ("Elevator", "<b>The freight elevator only</b>, throughout the event, for people and for equipment. It is shared with the rest of the building, so allow time at load-in and load-out."),
    ("Loading dock", "Reserved in advance, for parking, against the vehicle&rsquo;s make, model and license plate. Unannounced vehicles are turned away."),
    ("Parking", "Spaces are finite and nothing can be promised on the day. Raise parking at booking, not on the morning of the event. December is the worst month to leave it late. Offsite parking within walking distance is the reliable answer."),
])}

<details>
  <summary><span class="dy">The kitchen</span><span class="chev">&rsaquo;</span></summary>
  <div class="dbody">
    <p>Where the kitchen is included with the reservation, the {CONTACT["role"]} hands it over before the event and
    takes it back afterwards. Ask that office what equipment is available, not the resident. A walkthrough
    beforehand can be arranged on request and is encouraged for any vendor working the space for the first time.</p>
  </div>
</details>
<details>
  <summary><span class="dy">Cleaning, refuse and the janitorial team</span><span class="chev">&rsaquo;</span></summary>
  <div class="dbody">
    <p>Caterers bring cleaning supplies and sufficient staff for proper set up and break down. The space is cleaned
    and all refuse taken away by vendors after the event. Nothing is left in house bins.</p>
    <p>The Association&rsquo;s janitorial team resets the room to standard after the vendor has finished. They are
    not servers, dishwashers or event staff. They do not clear, wash or pack down. They reset a space that has
    already been cleaned.</p>
  </div>
</details>
<details>
  <summary><span class="dy">Inspections</span><span class="chev">&rsaquo;</span></summary>
  <div class="dbody">
    <p>The floor is inspected before and after every event, and the resident signs both. The first inspection is
    carried out before vendors arrive and the second after vendors have departed. The resident&rsquo;s damage
    deposit is released on that basis.</p>
  </div>
</details>
<details>
  <summary><span class="dy">On the floor</span><span class="chev">&rsaquo;</span></summary>
  <div class="dbody">
    <ul class="facts">
      <li>No alcohol is supplied or sold by the Association. Any alcohol is furnished by the resident as host, and nothing may be sold or charged to a guest.</li>
      <li>Entry doors are kept closed during the event, and noise stays within the reserved space.</li>
      <li>Music plays through the house system, which our team operates. Personal speakers are not used.</li>
      <li>Live music, a DJ or a microphone requires written approval in advance.</li>
    </ul>
  </div>
</details>

<h2 class="sec" id="documents">Documents</h2>
<p class="sd">The same requirements on paper, to keep or to pass along.</p>
{doc_row("insurance", "One page")}
{doc_row("loadin", "Two pages")}

{contact_block("Call before you guess. A question answered in advance is always cheaper than one solved on the night.")}
<p class="note">181 Fremont Street, San Francisco, California 94105</p>

<p class="govern">This page is a guide. The Residence Event Agreement between the resident and the Association
governs, and where the two appear to differ, the Agreement controls.</p>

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
    print("built index.html and vendors.html;", len(FILES), "documents")
