#!/usr/bin/env python3
"""Local stand-in for Cloudflare Pages + Functions, so everything can be developed
and tested on this machine before it deploys.

Serves ../site as static files and answers the same routes the Functions do:
  admin api:  /api/status /api/whoami /api/events[...] /api/publish /api/analytics
              /api/residents[...] /api/messages[...] /api/rsvps /api/bookings[...]
  residents:  /signin /signout /my /rsvp/<key> /message /board /board/feed
              /board/ics/<key> /spaces

State lives in dev_*.json files beside this script; delete them to reset.
Roles: /dev/role/owner|staff|desk sets a cookie and reloads the admin as that tier.
Run: python source/dev_server.py  (port 8181, or PORT=...)"""
import json, os, re, sys, subprocess, datetime, random, hmac, hashlib, time, secrets
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs, unquote_plus
import dev_inventory

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.normpath(os.path.join(HERE, "..", "site"))
SEED = os.path.join(SITE, "events_seed.json")
PORT = int(os.environ.get("PORT", sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].isdigit() else "8181"))
DEV_SECRET = b"local-dev-only-secret"
COOKIE = "r181s"
CODE_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"

def store_path(name): return os.path.join(HERE, f"dev_{name}.json")

def load_store(name, default):
    p = store_path(name)
    if not os.path.exists(p):
        save_store(name, default)
    return json.load(open(p, encoding="utf-8"))

def save_store(name, data):
    json.dump(data, open(store_path(name), "w", encoding="utf-8"), indent=1, ensure_ascii=False)

def seed_events():
    rows = json.load(open(SEED, encoding="utf-8"))
    for i, r in enumerate(rows, 1):
        r["id"] = f"dev{i:03d}"
    return rows

def load_events():
    events = load_store("events", None)
    if not events:
        events = seed_events()
        save_store("events", events)
    return events
def today(): return datetime.date.today().isoformat()
def now_iso(): return datetime.datetime.now(datetime.timezone.utc).isoformat()

def make_code(): return "".join(secrets.choice(CODE_ALPHABET) for _ in range(8))
def normalize_code(s): return re.sub(r"[^A-Z0-9]", "", (s or "").upper())
def pretty_code(c): return c[:4] + "-" + c[4:] if len(c) == 8 else c
def label_of(r): return f"{r['name']} · {r['unit']}" if r.get("unit") else r["name"]

MONTHS_S = ["Jan", "Feb", "Mar", "Apr", "May", "June", "July", "Aug", "Sept", "Oct", "Nov", "Dec"]
DOW = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
DOW_S = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
sys.path.insert(0, HERE)
from fields import RSVP_KEYS
# Partner events take no RSVPs here (their host's team keeps the list), so the
# type map leaves them out and every RSVP path treats them as it would a drop-in.
TYPE_OF = {label: key for label, key in RSVP_KEYS.items() if key and key != "partner"}
ASSET_KINDS = ["web-hero", "nixplay-still", "nixplay-video", "elevator-print", "level39-print", "email-header"]
ASSET_DIR = os.path.join(HERE, "dev_assets")

def esc(s):
    return str("" if s is None else s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")

# ---------------------------------------------------------------- templates
def template(name):
    return open(os.path.join(SITE, "_templates", name + ".html"), encoding="utf-8").read()

def fill(tpl, slots):
    return re.sub(r"\{\{(\w+)\}\}", lambda m: str(slots.get(m.group(1), "")), tpl)

def inner(tpl, name):
    m = re.search(f"<!--{name}-->([\\s\\S]*?)<!--/{name}-->", tpl)
    return m.group(1) if m else ""

def cut(tpl, name, replacement):
    return re.sub(f"<!--{name}-->[\\s\\S]*?<!--/{name}-->",
                  lambda m: replacement if replacement is not None else "", tpl, count=1)

# ---------------------------------------------------------------- sessions
def sign(body):
    import base64
    sig = hmac.new(DEV_SECRET, body.encode(), hashlib.sha256).digest()
    return base64.urlsafe_b64encode(sig).decode().rstrip("=")

def issue_session(resident):
    exp = int(time.time()) + 30 * 24 * 3600
    body = f"{resident['id']}.{resident['epoch']}.{exp}"
    return f"{body}.{sign(body)}"

def session_cookie(value):
    age = 30 * 24 * 3600 if value else 0
    return f"{COOKIE}={value}; Max-Age={age}; Path=/; HttpOnly; SameSite=Lax"

def read_cookie(handler, name):
    raw = handler.headers.get("cookie") or ""
    for part in raw.split(";"):
        part = part.strip()
        if part.startswith(name + "="):
            return part[len(name) + 1:]
    return None

def current_resident(handler):
    token = read_cookie(handler, COOKIE)
    if not token: return None
    parts = token.split(".")
    if len(parts) != 4: return None
    rid, epoch, exp, sig = parts
    if not (rid.isdigit() and epoch.isdigit() and exp.isdigit()): return None
    if int(exp) < time.time(): return None
    if sign(f"{rid}.{epoch}.{exp}") != sig: return None
    for r in load_store("residents", []):
        if r["id"] == int(rid) and r["epoch"] == int(epoch) and r["status"] == "Active" \
           and (not r.get("ends") or r["ends"] >= today()):
            r = dict(r); r["label"] = label_of(r)
            return r
    return None

def find_by_code(typed):
    code = normalize_code(typed)
    if len(code) < 6: return None
    for r in load_store("residents", []):
        if r["code"] == code and r["status"] == "Active" and (not r.get("ends") or r["ends"] >= today()):
            r = dict(r); r["label"] = label_of(r)
            return r
    return None

def safe_return(to):
    if isinstance(to, str) and (to == "/my" or re.match(r"^/rsvp/[A-Za-z0-9._-]+$", to)):
        return to
    return "/my"

# ---------------------------------------------------------------- resident data
def ensure_front_desk():
    residents = load_store("residents", [])
    if not residents:
        residents = [dict(id=1, kind="role", unit=None, name="Front Desk",
                          email="concierge@181sf.com", code=make_code(), epoch=1,
                          status="Active", ends=None, created=now_iso())]
        save_store("residents", residents)
    return residents

def tenure_of(v):
    t = (v or "").strip().lower()
    return t if t in ("tenant", "owner") else ""

def shape_resident(r):
    return dict(id=r["id"], kind=r["kind"], unit=r.get("unit") or "", name=r["name"],
                email=r.get("email") or "", code=pretty_code(r["code"]), status=r["status"],
                ends=r.get("ends") or "", created=r["created"], label=label_of(r),
                tenure=r.get("tenure") or "",
                expired=bool(r.get("ends") and r["ends"] < today()))

def live_event(key):
    m = re.match(r"^(\d{4}-\d{2}-\d{2})_([a-z0-9-]+)$", key or "")
    if not m: return None
    for e in load_events():
        if e.get("Date") == m.group(1) and e.get("Slug") == m.group(2) and e.get("Status") == "Live":
            return e
    return None

def seats_taken(key, exclude_rid):
    return sum(r["count"] for r in load_store("rsvps", [])
               if r["event_key"] == key and r["status"] == "Confirmed" and r["resident_id"] != exclude_rid)

def my_rsvp(rid, key):
    for r in load_store("rsvps", []):
        if r["resident_id"] == rid and r["event_key"] == key:
            return r
    return None

def unit_mates(me, key):
    if not me.get("unit"): return []
    residents = {r["id"]: r for r in load_store("residents", [])}
    out = []
    for r in load_store("rsvps", []):
        res = residents.get(r["resident_id"])
        if res and res.get("unit") == me["unit"] and r["resident_id"] != me["id"] \
           and r["event_key"] == key and r["status"] != "Cancelled":
            out.append(dict(r, name=res["name"]))
    return out

# ---------------------------------------------------------------- page rendering
def shell_page(title, content, resident, status=200):
    html = fill(template("shell"), dict(TITLE=esc(title),
        WHO=esc(resident["label"]) if resident else "Residents&rsquo; Club", CONTENT=content))
    return status, html

def done_page(resident, head, sub, href, text, status=200, extra=""):
    tpl = template("done")
    body = fill(cut(tpl, "LINK", inner(tpl, "LINK")),
                dict(HEAD=head, SUB=sub, LINKHREF=href, LINKTEXT=text))
    return shell_page(re.sub(r"&[a-z]+;", "'", head), body + extra, resident, status)

# Mirrors functions/_resident.js feedState and calBox.
def feed_state(me):
    last = (me or {}).get("feed_last")
    if not last: return dict(last="", follows=False, when="")
    d = datetime.datetime.fromisoformat(last)
    loc = d.astimezone()
    when = f"{loc.strftime('%A, %b')} {loc.day} at {loc.hour % 12 or 12}:{loc.minute:02d} {'AM' if loc.hour < 12 else 'PM'}"
    return dict(last=last, when=when,
                follows=(datetime.datetime.now(datetime.timezone.utc) - d).total_seconds() < 4 * 86400)

def cal_box(me, key):
    tpl = template("cal"); on = feed_state(me)["follows"]
    html = cut(cut(tpl, "ON", inner(tpl, "ON") if on else None), "OFF", None if on else inner(tpl, "OFF"))
    token = "" if on else feed_token_of(me)
    return fill(html, dict(KEY=key, FEEDURL=f"http://localhost:{PORT}/calendar/my/{token}",
                           FEEDWEBCAL=f"webcal://localhost:{PORT}/calendar/my/{token}"))

def signin_page(to, error, status=200):
    tpl = template("signin")
    body = cut(tpl, "ERROR", fill(inner(tpl, "ERROR"), dict(ERROR=error)) if error else None)
    body = fill(body, dict(TO=safe_return(to)))
    return shell_page("Sign in", body, None, status)

def when_of(e):
    d = datetime.date.fromisoformat(e["Date"])
    day = f"{DOW[(d.weekday() + 1) % 7]}, {MONTHS_S[d.month - 1]} {d.day}"
    if e.get("Start"):
        day += f"<br>{esc(e['Start'])}" + (f" &ndash; {esc(e['End'])}" if e.get("End") else "")
    return day

def party_max(e):
    """The event's own largest-party call (out of the box three); the contact
    chip stays the doorway for more. Mirrors functions/rsvp/[key].js."""
    try: n = int(e.get("Party") or 0)
    except (TypeError, ValueError): n = 0
    return n if 1 <= n <= 5 else 3

def chips_html(section, rsvp_type, current, pmax=3):
    chip = inner(section, "CHIP")
    out = ""
    for n in range(1, pmax + 1):
        label = str(n) if rsvp_type == "guest" else ("Just me" if n == 1 else f"+{n - 1}")
        out += fill(chip, dict(N=n, LABEL=label, CHECKED="checked" if n == current else ""))
    return out

def mate_line(m):
    if m["status"] == "Waitlist": return f"{esc(m['name'])} &middot; on the waitlist"
    if m["rsvp_type"] == "guest":
        return f"{esc(m['name'])} &middot; " + ("1 guest" if m["count"] == 1 else f"{m['count']} guests")
    return f"{esc(m['name'])} &middot; " + ("going" if m["count"] == 1 else f"party of {m['count']}")

def state_line(r):
    if r["status"] == "Waitlist": return "You&rsquo;re on the waitlist for this one."
    if r["rsvp_type"] == "guest":
        return "You have 1 outside guest registered." if r["count"] == 1 else f"You have {r['count']} outside guests registered."
    if r["rsvp_type"] == "paid":
        return "You have 1 seat held." if r["count"] == 1 else f"You have {r['count']} seats held."
    return "You&rsquo;re confirmed." if r["count"] == 1 else f"You&rsquo;re confirmed, party of {r['count']}."

# "RSVP closes" enforcement, mirroring functions/rsvp/[key].js exactly: a date
# (or legacy "Monday, Aug 31" text), closed from the morning after, after which
# fresh RSVPs become waitlist requests and held parties may shrink but not grow.
MON_NUM = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6, "june": 6,
           "jul": 7, "july": 7, "aug": 8, "sep": 9, "sept": 9, "oct": 10, "nov": 11, "dec": 12}
MON_PRETTY = [None, "Jan", "Feb", "Mar", "Apr", "May", "June", "July", "Aug", "Sept", "Oct", "Nov", "Dec"]

def cutoff_iso(e):
    c = (e.get("Cutoff") or "").strip()
    if not c: return None
    if re.match(r"^\d{4}-\d{2}-\d{2}$", c): return c
    m = re.search(r"([A-Za-z]{3,9})\.?\s+(\d{1,2})(?:st|nd|rd|th)?$", c)
    if not m: return None
    mon = MON_NUM.get(m.group(1).lower()[:4]) or MON_NUM.get(m.group(1).lower()[:3])
    if not mon: return None
    y = int(e["Date"][:4])
    iso = f"{y}-{mon:02d}-{int(m.group(2)):02d}"
    return f"{y - 1}-{mon:02d}-{int(m.group(2)):02d}" if iso > e["Date"] else iso

def rsvp_closed(e):
    if e.get("Closed"):   # the editor's switch: closed right now, by hand
        return True
    c = cutoff_iso(e)
    return bool(c and today() > c)

def closed_line(e, prefix):
    p = cutoff_pretty(e) if cutoff_iso(e) and not e.get("Closed") else ""
    return f"{prefix} closed {p}" if p else f"{prefix} are closed"

def cutoff_pretty(e):
    c = cutoff_iso(e)
    if not c: return e.get("Cutoff") or ""
    d = datetime.date.fromisoformat(c)
    return f"{DOW[(d.weekday() + 1) % 7]}, {MON_PRETTY[d.month]} {d.day}"

DISH_CATS = [("main", "Main"), ("side", "Side"), ("dessert", "Dessert"), ("drink", "Drink")]

def dish_section(section, e, row):
    # Mirrors rsvp/[key].js: the dish question only on potluck events.
    if not e.get("Potluck"):
        return cut(section, "DISH", None)
    d = inner(section, "DISH")
    chip = inner(d, "DCHIP"); cur = (row or {}).get("brings_cat") or ""
    d = cut(d, "DCHIP", "".join(fill(chip, dict(CAT=v, CATLABEL=l, CHECKED="checked" if v == cur else "")) for v, l in DISH_CATS))
    return cut(section, "DISH", d)

def dish_board(key):
    # Public to anyone on the page: dishes only, by kind, no names, no units.
    by = {}
    for r in sorted([r for r in load_store("rsvps", []) if r["event_key"] == key and r["status"] != "Cancelled" and r.get("brings")],
                    key=lambda r: r["created"]):
        by.setdefault(r.get("brings_cat"), []).append(r["brings"])
    return "<br>".join(f"<b>{label}</b> &middot; " + (" &middot; ".join(esc(d) for d in by[k]) if by.get(k) else "<em>nothing yet</em>")
                       for k, label in DISH_CATS)

FG_SLUG = "friendsgiving-happy-hour"
def friendsgiving_page():
    """Mirrors functions/friendsgiving/[[rest]].js: the coded page's template
    with the menu filled from the next Live Friendsgiving's RSVPs."""
    try:
        tpl = template("friendsgiving")
    except FileNotFoundError:
        return (302, "")   # unpublished: the function sends visitors home
    ev = next((e for e in sorted(load_events(), key=lambda x: x.get("Date") or "")
               if e.get("Slug") == FG_SLUG and e.get("Status") == "Live" and (e.get("Date") or "") >= today()), None)
    menu = None
    if ev and ev.get("Potluck"):
        key = f"{ev['Date']}_{ev['Slug']}"
        by = {}
        for r in sorted([r for r in load_store("rsvps", []) if r["event_key"] == key and r["status"] != "Cancelled" and r.get("brings")],
                        key=lambda r: r["created"]):
            by.setdefault(r.get("brings_cat"), []).append(r["brings"])
        rows = []
        for k, label in DISH_CATS:
            dishes = by.get(k) or []
            body = " &middot; ".join(esc(d) for d in dishes) if dishes else "<em>Nothing yet. Yours could be first.</em>"
            rows.append(f'<div class="mkind"><b>{label}{f"<i>{len(dishes)}</i>" if dishes else ""}</b><span>{body}</span></div>')
        menu = "".join(rows)
    html = cut(tpl, "MENU", None) if menu is None else fill(cut(tpl, "MENU", inner(tpl, "MENU")), {"MENU": menu})
    return (200, html)

def rsvp_page(e, key, me):
    rsvp_type = TYPE_OF.get(e["RSVP"])   # None for drop-in events: facts, no forms
    tpl = template("rsvp")
    existing = my_rsvp(me["id"], key) if me else None
    active = existing if existing and existing["status"] != "Cancelled" else None
    cap = int(e["Capacity"]) if e.get("Capacity") else None
    taken = seats_taken(key, me["id"] if me else 0) if cap else 0
    full = bool(cap and taken >= cap)

    where = esc(e.get("Location") or "Level 39, Residents’ Club")
    if e.get("RSVP") == "Partner email" and e.get("Address"):
        where += f'<br><span style="font-size:15px;color:#7a7266">{esc(e["Address"])}</span>'
    body = fill(tpl, dict(EYEBROW=esc(e.get("Category") or "On the calendar"),
        TITLE=esc(e["Title"]), WHEN=when_of(e),
        WHERE=where))
    seats_text = None
    if cap:
        seats_text = (f"{cap} at the table &middot; {esc(e['Price'])} per person" if e.get("Price")
                      else f"{cap} places")
    body = cut(body, "SEATS", fill(inner(tpl, "SEATS"), dict(SEATS=seats_text)) if seats_text else None)
    closed = rsvp_closed(e)
    body = cut(body, "CUTOFF", fill(inner(tpl, "CUTOFF"),
        dict(CUTOFF=esc(cutoff_pretty(e)) + (" &middot; now closed" if closed else ""))) if e.get("Cutoff") else None)
    # Partner-hosted offsite event: mailto CTA, no forms. Mirrors rsvp/[key].js.
    if e["RSVP"] == "Partner email":
        from urllib.parse import quote as _q
        body = cut(cut(cut(cut(cut(body, "ALSO", None), "SIGNIN", None), "EXISTING", None), "FORM", None), "DROPIN", None)
        d = datetime.date.fromisoformat(e["Date"])
        when = f"{DOW[(d.weekday() + 1) % 7]}, {MON_PRETTY[d.month]} {d.day}"
        subject = f'RSVP: {e["Title"]}, {when}'
        mail_body = (f'Hello,\n\nI would like to RSVP for {e["Title"]} on {when}.\n'
                     'I am an owner or resident at 181 Fremont.\n\nName:\nUnit:\nParty size:\n\nThank you.')
        # Cut first, fill once: fill() blanks placeholders it was not given, so
        # a nested section must keep its {{...}} until the single fill at the end.
        section = inner(tpl, "PARTNER")
        section = cut(section, "PBTN", None if closed else inner(section, "PBTN"))
        section = cut(section, "PCLOSED", inner(section, "PCLOSED") if closed else None)
        section = fill(section, dict(
            PHOST=esc(e.get("Host") or "our partner building"),
            PMAILTO=f'mailto:{esc(e.get("Partner") or "")}?subject={_q(subject)}&body={_q(mail_body)}',
            PEMAIL=esc(e.get("Partner") or ""),
            PCLOSEDLINE=f'{esc(closed_line(e, "RSVPs for this one"))}, and the host&rsquo;s team has set the list.'))
        body = cut(body, "PARTNER", section)
        return shell_page(e["Title"], body, me)
    body = cut(body, "PARTNER", None)

    if not rsvp_type:
        body = cut(cut(cut(cut(body, "ALSO", None), "SIGNIN", None), "EXISTING", None), "FORM", None)
        body = cut(body, "DROPIN", inner(tpl, "DROPIN"))
        return shell_page(e["Title"], body, me)
    body = cut(body, "DROPIN", None)

    body = cut(body, "BOARD", fill(inner(tpl, "BOARD"), dict(DISHES=dish_board(key))) if e.get("Potluck") else None)
    mates = unit_mates(me, key) if me else []
    body = cut(body, "ALSO", fill(inner(tpl, "ALSO"), dict(MATES="<br>".join(mate_line(m) for m in mates))) if mates else None)

    if not me:
        body = cut(cut(body, "EXISTING", None), "FORM", None)
        body = cut(body, "SIGNIN", fill(inner(tpl, "SIGNIN"), dict(TO=f"/rsvp/{key}")))
        return shell_page(e["Title"], body, None)

    body = cut(body, "SIGNIN", None)
    if active:
        ex = inner(tpl, "EXISTING")
        section = cut(ex, "CHIP", chips_html(ex, rsvp_type, active["count"], party_max(e)))
        section = dish_section(section, e, active)
        body = cut(body, "FORM", None)
        body = cut(body, "EXISTING", fill(section, dict(KEY=key, STATE=state_line(active),
            NAMES=esc(active.get("names") or ""), BRINGS=esc(active.get("brings") or ""),
            COUNTLABEL="Outside guests" if rsvp_type == "guest" else "Your party")))
        body = cut(body, "CAL", cal_box(me, key) if active["status"] == "Confirmed" else None)
        return shell_page(e["Title"], body, me)

    section = inner(tpl, "FORM")
    for name, keep in [("STANDARD", rsvp_type == "standard" and not closed),
                       ("GUEST", rsvp_type == "guest" and not closed),
                       ("PAID", rsvp_type == "paid" and not closed),
                       ("FULLNOTE", full and not closed and rsvp_type != "guest")]:
        section = cut(section, name, inner(section, name) if keep else None)
    section = cut(section, "CLOSEDNOTE",
                  fill(inner(section, "CLOSEDNOTE"), dict(CLOSEDLINE=esc(closed_line(e, "RSVPs for this one")))) if closed else None)
    section = cut(section, "CHIP", chips_html(section, rsvp_type, 1, party_max(e)))
    section = dish_section(section, e, None)
    if closed or (full and rsvp_type != "guest"): btn = "Join the Waitlist"
    elif rsvp_type == "guest": btn = "Register Guests"
    elif rsvp_type == "paid": btn = (f"{esc(e['Price'])} &middot; " if e.get("Price") else "") + "Request Seats"
    else: btn = "Confirm RSVP"
    body = cut(cut(body, "EXISTING", None), "FORM", fill(section, dict(KEY=key, BRINGS="",
        COUNTLABEL="Outside guests" if rsvp_type == "guest" else "Your party", BTNTEXT=btn)))
    return shell_page(e["Title"], body, me)

def feed_token_of(me):
    if me.get("feed_token"):
        return me["feed_token"]
    token = "".join(secrets.choice(CODE_ALPHABET.lower()) for _ in range(20))
    residents = load_store("residents", [])
    for r in residents:
        if r["id"] == me["id"] and not r.get("feed_token"):
            r["feed_token"] = token
    save_store("residents", residents)
    me["feed_token"] = token
    return token

def my_page(me):
    rows = [r for r in load_store("rsvps", [])
            if r["resident_id"] == me["id"] and r["status"] != "Cancelled" and r["event_date"] >= today()]
    rows.sort(key=lambda r: r["event_date"])
    tpl = template("my")
    if rows:
        rendered = ""
        for r in rows:
            d = datetime.date.fromisoformat(r["event_date"])
            if r["status"] == "Waitlist": tag, tagc = "On the waitlist", ""
            elif r["rsvp_type"] == "guest":
                tag, tagc = ("1 guest registered" if r["count"] == 1 else f"{r['count']} guests registered"), "open"
            elif r["rsvp_type"] == "paid":
                tag, tagc = ("1 seat held" if r["count"] == 1 else f"{r['count']} seats held"), "open"
            else:
                tag, tagc = ("You&rsquo;re going" if r["count"] == 1 else f"You&rsquo;re going &middot; party of {r['count']}"), "open"
            meta = f"{MONTHS_S[d.month - 1]} {d.day}"
            if r.get("names"): meta += f" &middot; with {esc(r['names'])}"
            if r.get("brings"): meta += f" &middot; bringing {esc(r['brings'])}"
            rendered += fill(inner(tpl, "ROW"), dict(KEY=r["event_key"], DAY=d.day,
                DOW=DOW_S[(d.weekday() + 1) % 7], TITLE=esc(r["event_title"]), META=meta,
                TAG=tag, TAGCLASS=tagc))
        body = cut(cut(tpl, "EMPTY", None), "ROWS", cut(inner(tpl, "ROWS"), "ROW", rendered))
    else:
        body = cut(cut(tpl, "ROWS", None), "EMPTY", inner(tpl, "EMPTY"))
    token = feed_token_of(me)
    st = feed_state(me)
    body = cut(body, "FOLLOWING", fill(inner(tpl, "FOLLOWING"), dict(FOLLOWLINE=
        f"Your calendar is following this page. It last checked in {st['when']}." if st["follows"] else
        f"Your calendar last checked in {st['when']} and has not been back since. If entries there look out of date, remove the subscription and add it again from the box above.")) if st["last"] else None)
    return shell_page("My RSVPs", fill(body, dict(
        LABEL=esc(me["label"]),
        FEEDURL=f"http://localhost:{PORT}/calendar/my/{token}",
        FEEDWEBCAL=f"webcal://localhost:{PORT}/calendar/my/{token}")), me)

def board_rows():
    return sorted([e for e in load_events()
                   if e.get("Category") == "Board Meeting" and e.get("Status") == "Live" and e.get("Date", "") >= today()],
                  key=lambda e: (e["Date"], e.get("Start24") or ""))

# ---------------------------------------------------------------- neighbor notes
# Mirrors functions/notes.js: signed notes, three-day fade, raised hands, the
# admin's resting switch, two per person, plain words only.
NOTES_KEEP_DAYS = 3

def notes_board_open():
    try:
        raw = json.load(open(os.path.join(HERE, "settings_live.json"), encoding="utf-8"))
        return str(raw.get("notes_open", "1")) not in ("0", "False", "false")
    except Exception:
        return True

def notes_cutoff():
    return (datetime.datetime.now(datetime.timezone.utc)
            - datetime.timedelta(days=NOTES_KEEP_DAYS)).isoformat()

def sweep_notes():
    # Nothing is deleted any more (mirrors functions/notes.js): a note leaves
    # the board by fading or by a deleted_at stamp, and its record stays for
    # the admin's Past notes archive.
    cutoff = notes_cutoff()
    return [n for n in load_store("notes", [])
            if n["created"] >= cutoff and not n.get("deleted_at")]

def note_age(created):
    days = (datetime.datetime.now(datetime.timezone.utc)
            - datetime.datetime.fromisoformat(created)).days
    return "today" if days <= 0 else ("yesterday" if days == 1 else f"{days} days ago")

def notes_page(me):
    tpl = template("notes")
    body = tpl
    if not me:
        for name in ("CLOSED", "FORM", "NOTE", "EMPTY", "FOOT"):
            body = cut(body, name, None)
        body = cut(body, "SIGNIN", fill(inner(tpl, "SIGNIN"), dict(TO="/notes")))
        return shell_page("Neighbor Notes", body, None)
    body = cut(body, "SIGNIN", None)
    if not notes_board_open():
        for name in ("FORM", "NOTE", "EMPTY", "FOOT"):
            body = cut(body, name, None)
        body = cut(body, "CLOSED", inner(tpl, "CLOSED"))
        return shell_page("Neighbor Notes", body, me)
    body = cut(body, "CLOSED", None)
    notes = sorted(sweep_notes(), key=lambda n: n["created"], reverse=True)
    hands = load_store("hands", [])
    residents = {r["id"]: r for r in load_store("residents", [])}
    note_tpl = inner(tpl, "NOTE")
    rendered = ""
    for i, n in enumerate(notes):
        mine = n["resident_id"] == me["id"]
        nh = [h for h in hands if h["note_id"] == n["id"]]
        raised = any(h["resident_id"] == me["id"] for h in nh)
        author = residents.get(n["resident_id"], dict(name="?", unit=""))
        s = fill(note_tpl, dict(TILT=f"t{i % 3 + 1}", BODY=esc(n["body"]),
                                WHO=esc(label_of(author)), AGE=note_age(n["created"]), ID=str(n["id"])))
        names = ", ".join(esc(label_of(residents.get(h["resident_id"], dict(name="?", unit="")))) for h in nh)
        asking = n.get("asks", True)
        s = cut(s, "HANDS", fill(inner(note_tpl, "HANDS"), dict(NAMES=names, ID=str(n["id"]))) if asking and nh else None)
        s = cut(s, "HAND", inner(note_tpl, "HAND") if asking and not mine and not raised else None)
        s = cut(s, "UNHAND", inner(note_tpl, "UNHAND") if asking and not mine and raised else None)
        s = cut(s, "REMOVE", inner(note_tpl, "REMOVE") if mine else None)
        rendered += fill(s, dict(ID=str(n["id"])))
    body = cut(body, "FORM", fill(inner(tpl, "FORM"), dict(WHO=esc(label_of(me)))))
    body = cut(body, "NOTE", rendered)
    body = cut(body, "EMPTY", None if notes else inner(tpl, "EMPTY"))
    body = cut(body, "FOOT", inner(tpl, "FOOT"))
    return shell_page("Neighbor Notes", body, me)

def board_page(me):
    rows = board_rows()
    tpl = template("board")
    if rows:
        rendered = ""
        for e in rows:
            d = datetime.date.fromisoformat(e["Date"])
            meta = f"{DOW[(d.weekday() + 1) % 7]}, {MONTHS_S[d.month - 1]} {d.day}"
            if e.get("Start"):
                meta += f" &middot; {esc(e['Start'])}" + (f" &ndash; {esc(e['End'])}" if e.get("End") else "")
            meta += f" &middot; {esc(e.get('Location') or 'Level 39')}"
            rendered += fill(inner(tpl, "ROW"), dict(DAY=d.day, DOW=DOW_S[(d.weekday() + 1) % 7],
                TITLE=esc(e["Title"]), META=meta, ICS=f"/board/ics/{e['Date']}_{e.get('Slug') or 'board-meeting'}"))
        body = cut(cut(tpl, "EMPTY", None), "ROWS", cut(inner(tpl, "ROWS"), "ROW", rendered))
    else:
        body = cut(cut(tpl, "ROWS", None), "EMPTY", inner(tpl, "EMPTY"))
    return shell_page("Board Meetings", body, me)

def dev_notify(subject, lines):
    # Mirrors _lib.notifyStaff: in dev the "email" is a line in the server log,
    # so the whole pipeline is visible without any mail machinery.
    body = " | ".join(l for l in (lines if isinstance(lines, list) else [lines]) if l)
    print(f"[notify] {subject} :: {body}", flush=True)

# The private-event registration page, mirroring functions/register/[token].js.
def guest_heads(bid):
    rows = [g for g in load_store("guests", [])
            if g["booking_id"] == bid and g.get("status") != "Waitlist"]
    return sum(2 if g.get("plus_one") else 1 for g in rows)

def reg_state(b):
    if not b.get("reg_open"):
        return ("Registration for this event is closed. If you are expected, the front desk will have you "
                "on the list; otherwise, kindly check with your host.")
    if b["date"] < today():
        return "This event has passed."
    return None

def reg_full(b):
    # A full list waitlists rather than closes, mirroring functions/register.
    return bool(b.get("guest_cap") and guest_heads(b["id"]) >= int(b["guest_cap"]))

def reg_paragraphs(text):
    """Typed text -> paragraphs with line breaks, mirroring the functions side."""
    out = ""
    for p in (text or "").replace("\r", "").split("\n\n"):
        p = p.strip()
        if p:
            out += "<p>" + esc(p).replace("\n", "<br>") + "</p>"
    return out

def reg_hero_stem(b):
    stem = b.get("reg_slug") or b.get("reg_token")
    row = next((a for a in load_store("assets", [])
                if a["stem"] == stem and a["kind"] == "web-hero" and a.get("filename")), None)
    return stem if row and os.path.exists(os.path.join(ASSET_DIR, f"{stem}__web-hero")) else None

def clean_source(v):
    # Mirrors functions/register: the ?from= building tag on invitation links.
    return re.sub(r"^-+|-+$", "", re.sub(r"[^a-z0-9]+", "-", str(v or "").lower().strip()))[:40]

def register_page(b, mine=None, src=""):
    tpl = template("register")
    d = datetime.date.fromisoformat(b["date"])
    when = f"{DOW[(d.weekday() + 1) % 7]}, {MONTHS_S[d.month - 1]} {d.day}"
    if b.get("start"):
        when += f"<br>{esc(b['start'])}" + (f" &ndash; {esc(b['end_time'])}" if b.get("end_time") else "")
    body = fill(tpl, dict(EYEBROW="By invitation",
                          EVENT=esc(b.get("event_name") or "A private event"), WHEN=when,
                          WHERE=esc(b.get("space") or "Level 39, Residents’ Club")))
    hs = reg_hero_stem(b)
    body = cut(body, "HERO", fill(inner(tpl, "HERO"), dict(HEROSTEM=esc(hs))) if hs else None)
    body = cut(body, "DETAILS", fill(inner(tpl, "DETAILS"), dict(DETAILS=reg_paragraphs(b.get("details"))))
               if b.get("details") else None)
    body = cut(body, "HOST", fill(inner(tpl, "HOST"), dict(HOST=esc(b["host"]))) if b.get("host") else None)
    body = cut(body, "ICS", fill(inner(tpl, "ICS"), dict(ICSKEY=esc(b.get("reg_slug") or b["reg_token"])))
               if b["date"] >= today() else None)
    body = cut(body, "WAITNOTE", inner(tpl, "WAITNOTE") if not reg_state(b) and reg_full(b) and not mine else None)
    mine_html = None
    if mine:
        state = ("on the waitlist; if seats open, you&rsquo;ll hear at " + esc(mine.get("email") or "your email")) \
            if mine.get("status") == "Waitlist" else ("on the list" + (", party of two" if mine.get("plus_one") else ""))
        mine_html = fill(inner(tpl, "MINE"), dict(
            MINENAME=esc(mine["name"]) + (" and " + esc(mine["plus_one"]) if mine.get("plus_one") else ""),
            MINESTATE=state, MINEWHEN=esc((mine.get("created") or "")[:10])))
    body = cut(body, "MINE", mine_html)
    state = reg_state(b)
    if state:
        body = cut(cut(body, "FORM", None), "CLOSED", fill(inner(tpl, "CLOSED"), dict(CLOSEDMSG=state)))
    else:
        body = cut(cut(body, "CLOSED", None), "FORM", fill(inner(tpl, "FORM"), dict(TOKEN=esc(b["reg_token"]), SRC=esc(src))))
    return shell_page(b.get("event_name") or "Private event", body, None)

def spaces_page(me):
    rows = sorted([b for b in load_store("bookings", []) if b["date"] >= today()],
                  key=lambda b: (b["date"], b.get("start24") or ""))
    tpl = template("spaces")
    if rows:
        rendered = ""
        for b in rows:
            d = datetime.date.fromisoformat(b["date"])
            meta = f"{DOW[(d.weekday() + 1) % 7]}, {MONTHS_S[d.month - 1]} {d.day}"
            meta += (f" &middot; {esc(b['start'])}" + (f" &ndash; {esc(b['end_time'])}" if b.get("end_time") else "")) if b.get("start") else " &middot; all day"
            rendered += fill(inner(tpl, "ROW"), dict(DAY=d.day, DOW=DOW_S[(d.weekday() + 1) % 7],
                SPACE=esc(b["space"]), META=meta))
        body = cut(cut(tpl, "EMPTY", None), "ROWS", cut(inner(tpl, "ROWS"), "ROW", rendered))
    else:
        body = cut(cut(tpl, "ROWS", None), "EMPTY", inner(tpl, "EMPTY"))
    return shell_page("Level 39 Spaces", body, me)

def to24(t):
    m = re.match(r"(\d{1,2})(?::(\d{2}))?\s*(AM|PM)?", (t or "").strip(), re.I)
    if not m or not m.group(1): return "0000"
    h = int(m.group(1))
    if m.group(3):
        h = h % 12 + (12 if m.group(3).upper() == "PM" else 0)
    if h > 23: return "0000"
    return f"{h:02d}" + (m.group(2) or "00")

def dev_loc_line(e):
    # Mirrors calendar/feed.js: a partner event files itself at the venue.
    if e.get("RSVP") == "Partner email":
        return f"LOCATION:{e.get('Address') or e.get('Location') or 'Level 39'}"
    return f"LOCATION:181 Fremont - {e.get('Location') or 'Level 39'}"

def board_ics(rows, name):
    out = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//181 Fremont//Board Meetings//EN", f"X-WR-CALNAME:{name}"]
    for e in rows:
        d = e["Date"].replace("-", "")
        start = e.get("Start24") or to24(e.get("Start"))
        end = to24(e.get("End")) if e.get("End") else start
        out += ["BEGIN:VEVENT", f"UID:181fremont-board-{e['id']}@181residents.com",
                f"DTSTAMP:{d}T000000Z", f"DTSTART:{d}T{start}00", f"DTEND:{d}T{end}00",
                f"SUMMARY:{e['Title']}", f"LOCATION:181 Fremont - {e.get('Location') or 'Level 39'}",
                "END:VEVENT"]
    return "\r\n".join(out) + "\r\nEND:VCALENDAR\r\n"

# ---------------------------------------------------------------- misc
# The calendar window dials live in settings_live.json, the same file the real
# build reads, so the local rebuild honors them exactly as production does.
WINDOW_DEFAULTS = {"detail_weeks": 8, "horizon_months": 4}
def load_window():
    out = dict(WINDOW_DEFAULTS)
    try:
        raw = json.load(open(os.path.join(HERE, "settings_live.json"), encoding="utf-8"))
        out.update({k: int(raw[k]) for k in out if k in raw})
    except Exception:
        pass
    out["detail_weeks"] = min(12, max(1, out["detail_weeks"]))
    out["horizon_months"] = min(4, max(1, out["horizon_months"]))
    return out

def detail_end():
    win = load_window()
    return (datetime.date.today() + datetime.timedelta(days=win["detail_weeks"] * 7)).isoformat()

# Locations and hosts ride in the same settings file; the build ignores them,
# the admin's event editor offers them.
LIST_DEFAULTS = {
    "locations": ["Level 39, Residents’ Club", "Level 7 Terrace", "Lobby", "Fitness Center"],
    "hosts": ["Resident Experiences", "181 Fremont Residences Association", "The Board",
              "Leo Ramirez", "Leigh Anne", "Carley-Ann", "Scott"],
}

def clean_list(v, key):
    if not isinstance(v, list):
        return list(LIST_DEFAULTS[key])
    out = []
    for item in v:
        s = str(item or "").strip()[:80]
        if s and s not in out:
            out.append(s)
        if len(out) >= 60:
            break
    return out

def clean_emails(v):
    out = []
    for item in (v if isinstance(v, list) else []):
        e = str(item or "").strip().lower()[:120]
        if "@" in e and "." in e.split("@")[-1] and e not in out:
            out.append(e)
    return out[:25]

def inventory_recipients():
    try:
        raw = json.load(open(os.path.join(HERE, "settings_live.json"), encoding="utf-8"))
        return clean_emails(raw.get("inv_recipients"))
    except Exception:
        return []

def load_all_settings():
    out = dict(load_window(), **{k: list(v) for k, v in LIST_DEFAULTS.items()})
    out["notes_open"] = notes_board_open()
    out["inv_recipients"] = inventory_recipients()
    try:
        _raw = json.load(open(os.path.join(HERE, "settings_live.json"), encoding="utf-8"))
        out["coded"] = {k[5:]: v for k, v in _raw.items() if k.startswith("page_") and v in ("Published", "Unpublished", "Archived")}
    except Exception:
        out["coded"] = {}
    try:
        raw = json.load(open(os.path.join(HERE, "settings_live.json"), encoding="utf-8"))
        for k in LIST_DEFAULTS:
            if isinstance(raw.get(k), list) and raw[k]:
                out[k] = clean_list(raw[k], k)
    except Exception:
        pass
    return out

def log_history(role, event_id, action, changes=None, snapshot=None):
    rows = load_store("history", [])
    rows.append(dict(id=max([h["id"] for h in rows] or [0]) + 1, event_id=event_id,
                     at=now_iso(), who=f"{role}@local.dev", action=action,
                     changes=changes, snapshot=snapshot))
    save_store("history", rows)

RESIDENT_LOG_FIELDS = ("name", "unit", "email", "ends", "tenure", "status")
def resident_diff(before, after):
    out = {}
    for f in RESIDENT_LOG_FIELDS:
        o, n = ((before or {}).get(f) or ""), ((after or {}).get(f) or "")
        if o != n: out[f] = [o, n]
    return out

def log_change(role, kind, ref_id, label, action, changes=None):
    # Mirrors functions/_lib.js logChange: one append-only row per roster write.
    rows = load_store("changelog", [])
    rows.append(dict(id=max([h["id"] for h in rows] or [0]) + 1, kind=kind, ref_id=ref_id,
                     label=label or "", at=now_iso(), who=f"{role}@local.dev", action=action,
                     changes=changes if changes else None))
    save_store("changelog", rows)

# ---- the team list; mirrors functions/api/team.js and adminRole in functions/_lib.js.
# The dev identities are <role>@local.dev, chosen by /dev/role/<role>. owner@ and
# spare@ stand in for OWNER_EMAILS (the spare keys). dev_team_group.json stands in
# for the Cloudflare Access group; dev_team_cfmode.json ("ok", "unset", "fail")
# chooses how the stand-in lock answers.
TEAM_ROLES = ("owner", "staff", "desk")
DEV_SPARE = ["owner@local.dev", "spare@local.dev"]
def team_mail(v):
    s = re.sub(r"\s+", " ", str(v or "")).strip().lower()[:120]
    return s if re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", s) else ""
def team_guess(email):
    return re.sub(r"\b[a-z]", lambda m: m.group(0).upper(), re.sub(r"[._-]+", " ", email.split("@")[0]).strip())
def team_sorted():
    return sorted(load_store("team", []), key=lambda t: (TEAM_ROLES.index(t["role"]) if t["role"] in TEAM_ROLES else 9, (t.get("name") or "").lower()))
def team_admitted():
    retired = load_store("team_retired", [])
    out = [t["email"] for t in load_store("team", [])]
    return out + [e for e in DEV_SPARE if e not in retired and e not in out]
def team_cf(want=None):
    mode = load_store("team_cfmode", "ok")
    if mode == "unset": return {"set": False}
    if mode == "fail": return {"set": True, "ok": False, "error": "Cloudflare refused the key (403)"}
    has = load_store("team_group", ["owner@local.dev", "staff@local.dev", "desk@local.dev", "former.colleague@local.dev"])
    if want is not None and sorted(has) != sorted(want):
        if not want: return {"set": True, "ok": False, "emails": has, "error": "The list is empty, so the lock was left alone"}
        has = list(want); save_store("team_group", has)
    return {"set": True, "ok": True, "emails": has}
def team_view(me, cf=None, note=None):
    team, retired = team_sorted(), load_store("team_retired", [])
    on, want = bool(team), team_admitted()
    cf = cf or team_cf(); at = cf.get("emails") or []
    out = {"on": on, "me": me, "team": team, "roles": list(TEAM_ROLES),
           "spare": [dict(email=e, retired=e in retired, listed=any(t["email"] == e for t in team)) for e in DEV_SPARE],
           "cf": {"set": bool(cf.get("set")), "ok": bool(cf.get("ok")), "error": cf.get("error") or "",
                  "extra": [e for e in at if e not in want] if on and cf.get("ok") else [],
                  "missing": [e for e in want if e not in at] if on and cf.get("ok") else []}}
    if not on:
        skip, sug = set([me] + DEV_SPARE), {}
        def offer(e, role, why):
            e = team_mail(e)
            if e and e not in skip and e not in sug: sug[e] = dict(email=e, name=team_guess(e), role=role, **{"from": why})
        offer("desk@local.dev", "desk", "desk")
        for e in at: offer(e, "staff", "lock")
        for h in load_store("changelog", []) + load_store("history", []): offer(h.get("who"), "staff", "seen")
        out["suggest"] = list(sug.values())
    out["log"] = [dict(label=h["label"], at=h["at"], who=h["who"], action=h["action"], changes=h.get("changes"))
                  for h in reversed(load_store("changelog", [])) if h["kind"] == "team"][:25]
    if note: out["note"] = note
    return out

# ---- the Black Book keeping itself; mirrors functions/api/guide/sites.js
def guide_read_page(html):
    ld = " ".join(re.findall(r"<script[^>]*application/ld\+json[^>]*>[\s\S]*?</script>", html, re.I))
    ld = re.sub(r"<[^>]+>", " ", ld)
    tel = " ".join(re.findall(r"""href=["']tel:[^"']+""", html, re.I))
    text = re.sub(r"<script[\s\S]*?</script>", " ", html, flags=re.I)
    text = re.sub(r"<style[\s\S]*?</style>", " ", text, flags=re.I)
    text = re.sub(r"<[^>]+>", " ", text) + " " + ld + " " + tel
    text = re.sub(r"\s+", " ", text.replace("&nbsp;", " ").replace("&#160;", " ").replace("&amp;", "&"))
    phones = {re.sub(r"\D", "", m)[-10:] for m in re.findall(r"(?:\+?1[\s.\-]?)?\(?\b\d{3}\)?[\s.\-]?\d{3}[\s.\-]\d{4}\b", text)}
    phones |= {re.sub(r"\D", "", m)[-10:] for m in re.findall(r"\d[\d\s.\-()]{8,}\d", tel)}
    times = {re.sub(r"[\s.]", "", m.lower()) for m in re.findall(r"\b\d{1,2}(?::\d{2})?\s?(?:a\.?m\.?|p\.?m\.?)(?![a-z])", text, re.I)}
    times |= set(re.findall(r'"(?:opens|closes)"\s*:\s*"(\d{1,2}:\d{2})', ld))
    for m in re.findall(r'"openingHours"\s*:\s*(\[[^\]]*\]|"[^"]*")', ld): times |= set(re.findall(r"\d{1,2}:\d{2}", m))
    closing = bool(re.search(r"permanently closed|closed permanently|closed for good|we have closed|has closed its doors|closing our doors|our (?:last|final) (?:day|night|service)|final (?:day|night) of service", text, re.I))
    return phones, times, closing

def guide_look(url):
    import urllib.request, urllib.error
    try:
        rq = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; site-check/1.0)", "Accept": "text/html,*/*"})
        with urllib.request.urlopen(rq, timeout=9) as r:
            return ("ok",) + guide_read_page(r.read(700000).decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        return ("blocked" if e.code in (401, 403, 406, 429, 451, 503) else "down", set(), set(), False)
    except Exception:
        return ("down", set(), set(), False)

def guide_raise(props, place, field, was, now, run, at):
    for o in props:
        if o["place"] == place and o["field"] == field and o["status"] == "open":
            o["status"] = "superseded"; o["settled_at"] = at
    props.append(dict(id=max([o["id"] for o in props] or [0]) + 1, place=place, field=field, was=was, now=now,
                      run=run, at=at, status="open", settled_at=None, settled_by=None))

def feed_agent(ua):
    ua = ua or ""
    if re.search(r"Google-Calendar-Importer", ua, re.I): return "Google"
    if re.search(r"Microsoft|Outlook|MSOffice|Exchange", ua, re.I): return "Outlook"
    if re.search(r"dataaccessd|CalendarAgent|iOS|iPhone|iPad|macOS|Mac OS X|CFNetwork|^Calendar", ua, re.I) and not re.search("Mozilla", ua, re.I): return "Apple"
    if re.search("Mozilla", ua, re.I): return "Browser"
    return "Other"

def log_feed_hit(feed, ua):
    # Mirrors functions/_lib.js logFeedHit: one count per fetch, by app family and day.
    rows = load_store("feedhits", [])
    key = (today(), feed, feed_agent(ua))
    row = next((r for r in rows if (r["day"], r["feed"], r["agent"]) == key), None)
    if not row:
        row = dict(day=key[0], feed=feed, agent=key[2], n=0, last=None); rows.append(row)
    row["n"] += 1; row["last"] = now_iso()
    save_store("feedhits", rows)

ICS_HEAD_EXTRA = ["CALSCALE:GREGORIAN", "METHOD:PUBLISH"]
ICS_REFRESH = ["REFRESH-INTERVAL;VALUE=DURATION:PT1H", "X-PUBLISHED-TTL:PT1H"]

def field_changes(before, after):
    from fields import FIELDS
    out = {}
    for f in FIELDS:
        o, n = (before or {}).get(f), after.get(f)
        if o != n:
            out[f] = [o, n]
    return out

def rebuild():
    events = load_events()
    live = [dict(e, _id=e["id"]) for e in events]
    json.dump(live, open(os.path.join(HERE, "events_live.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    # Published builder pages travel with the build, mirroring publish.py.
    pages = [p for p in load_store("pages", []) if p.get("status") == "Published"]
    json.dump(pages, open(os.path.join(HERE, "pages_live.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    # The hero shelf travels with the build, mirroring publish.py.
    stems = sorted({a["stem"] for a in load_store("assets", [])
                    if a.get("kind") == "web-hero" and a.get("filename")})
    json.dump(stems, open(os.path.join(HERE, "assets_live.json"), "w", encoding="utf-8"))
    subprocess.run([sys.executable, os.path.join(HERE, "build_site.py")], check=True)

# Mirrors functions/api/pages: slug hygiene and the addresses a page may not take.
RESERVED_SLUGS = {"admin", "api", "rsvp", "register", "signin", "signout", "my", "message",
                  "board", "spaces", "notes", "calendar", "ics", "fonts", "hero", "e", "q",
                  "index.html", "manifest.webmanifest", "admin.webmanifest",
                  "_templates", "cdn-cgi", "pages", "gala", "friendsgiving", "hosting", "bar"}

def clean_slug(v):
    return re.sub(r"^-+|-+$", "", re.sub(r"[^a-z0-9]+", "-", str(v or "").lower().strip()))[:60]

def clean_blocks(v):
    lst = v
    if isinstance(lst, str):
        try: lst = json.loads(lst)
        except ValueError: lst = []
    if not isinstance(lst, list): lst = []
    out = []
    for b in lst[:40]:
        if not isinstance(b, dict) or not isinstance(b.get("kind"), str):
            continue
        keep = {"kind": b["kind"][:20]}
        for k in ("heading", "when", "body", "sub", "title", "lines", "ours", "label", "url", "stem"):
            if k in b:
                keep[k] = str(b[k] if b[k] is not None else "")[:4000]
        out.append(keep)
    return json.dumps(out)

def sample_analytics(days):
    rnd = random.Random(181)
    t = datetime.date.today()
    by_day = []
    for i in range(days):
        d = t - datetime.timedelta(days=days - 1 - i)
        base = 9 if d.weekday() in (1, 3) else 5
        views = base + rnd.randint(0, 7)
        by_day.append({"date": d.isoformat(), "views": views, "visits": max(1, views - rnd.randint(1, 3))})
    visits = sum(d["visits"] for d in by_day)
    src = [("Weekly email", "/q/email/", .44), ("QR, Lobby", "/q/lobby/", .16), ("QR, Coffee Bar", "/q/coffee/", .11),
           ("QR, Fitness Center", "/q/fitness/", .08), ("QR, Leo's Office", "/q/office/", .05),
           ("Direct or saved to home screen", "/", .16)]
    return {"configured": False, "sample": True, "days": days, "since": by_day[0]["date"], "until": by_day[-1]["date"],
            "pageviews": sum(d["views"] for d in by_day), "visits": visits, "byDay": by_day,
            "bySource": [{"label": l, "path": p, "visits": round(visits * f)} for l, p, f in src],
            "byDevice": [{"device": "mobile", "views": 61}, {"device": "tablet", "views": 24}, {"device": "desktop", "views": 15}],
            "byPath": [], "byReferer": []}

ATTEMPTS = []  # (ip, ts) in memory; the real thing keeps these in D1

def too_many_attempts(ip):
    cutoff = time.time() - 600
    ATTEMPTS[:] = [(i, ts) for i, ts in ATTEMPTS if ts >= cutoff]
    return sum(1 for i, _ in ATTEMPTS if i == ip) >= 15

# ---------------------------------------------------------------- handler
class H(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=SITE, **kw)

    def log_message(self, fmt, *args):
        if args and ("/api/" in str(args[0]) or any(p in str(args[0]) for p in ("/signin", "/my", "/rsvp", "/message", "/board", "/spaces"))):
            super().log_message(fmt, *args)

    def _json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("content-type", "application/json; charset=utf-8")
        self.send_header("cache-control", "no-store")
        self.send_header("content-length", str(len(body)))
        self.end_headers(); self.wfile.write(body)

    def _html(self, pair, cookie=None):
        status, html = pair
        body = html.encode("utf-8")
        self.send_response(status)
        self.send_header("content-type", "text/html; charset=utf-8")
        self.send_header("cache-control", "no-store")
        if cookie: self.send_header("set-cookie", cookie)
        self.send_header("content-length", str(len(body)))
        self.end_headers(); self.wfile.write(body)

    def _redirect(self, url, cookie=None, status=303):
        self.send_response(status)
        self.send_header("location", url)
        if cookie: self.send_header("set-cookie", cookie)
        self.send_header("content-length", "0")
        self.end_headers()

    def _text(self, body, ctype, status=200, extra=None):
        b = body.encode("utf-8")
        self.send_response(status)
        self.send_header("content-type", ctype)
        for k, v in (extra or {}).items(): self.send_header(k, v)
        self.send_header("content-length", str(len(b)))
        self.end_headers(); self.wfile.write(b)

    def _body_json(self):
        n = int(self.headers.get("content-length") or 0)
        return json.loads(self.rfile.read(n) or b"{}")

    def _body_form(self):
        n = int(self.headers.get("content-length") or 0)
        raw = self.rfile.read(n).decode("utf-8")
        out = {}
        for pair in raw.split("&"):
            if "=" in pair:
                k, v = pair.split("=", 1)
                out[unquote_plus(k)] = unquote_plus(v)
        return out

    def _cookie_role(self):
        return read_cookie(self, "dev_role") or os.environ.get("DEV_ROLE", "owner")
    def _me(self):
        return f"{self._cookie_role()}@local.dev"
    def _role(self):
        # Mirrors adminRole: once the team list holds anyone, it alone decides.
        r, team = self._cookie_role(), load_store("team", [])
        if not team: return r
        if self._me() in DEV_SPARE and self._me() not in load_store("team_retired", []): return "owner"
        row = next((t for t in team if t["email"] == self._me()), None)
        return row["role"] if row and row["role"] in TEAM_ROLES else "none"

    def end_headers(self):
        self.send_header("cache-control", "no-store")
        super().end_headers()

    # The Happy Hour log has no Python twin: dev_bar.mjs runs the real Functions
    # files under Node against source/dev_bar.sqlite.
    def _bar(self, p, method):
        if not re.match(r"^(/api)?/bar(/|$)", p.path): return False
        body = self.rfile.read(int(self.headers.get("content-length") or 0)).decode("utf-8") if method != "GET" else ""
        r = subprocess.run(["node", os.path.join(HERE, "dev_bar.mjs")], capture_output=True, timeout=20, input=json.dumps(
            dict(method=method, path=self.path, role=self._role(), body=body, residents=load_store("residents", []))).encode("utf-8"))
        if r.returncode:
            print(r.stderr.decode("utf-8", "replace"), flush=True)
            self._json({"error": "The local happy hour log stopped; see the server window."}, 500); return True
        out = json.loads(r.stdout)
        self._text(out["body"], out["type"], out["status"]); return True

    # ------------------------------------------------------------ GET
    def do_GET(self):
        p = urlparse(self.path)
        q = parse_qs(p.query)
        me = current_resident(self)

        if self._bar(p, "GET"): return
        if p.path.startswith("/dev/role/"):
            role = p.path.rsplit("/", 1)[1]
            return self._redirect("/admin.html", cookie=f"dev_role={role}; Path=/")
        if p.path == "/admin":   # Pages serves pretty URLs; this plain server does not
            return self._redirect("/admin.html", status=302)

        # ---- admin api
        if p.path == "/api/status":
            return self._json({"db": True, "publish": True, "email": False, "analytics": False,
                               "signin": True, "roles": True, "mode": "local"})
        if p.path == "/api/whoami":
            return self._json({"role": self._role(), "email": self._me()})
        if p.path.startswith("/api/") and self._role() == "none": return self._json({"error": "This part of the admin is not available to this account."}, 403)
        if p.path == "/api/team":   # Mirrors functions/api/team.js GET.
            if self._role() != "owner": return self._json({"error": "forbidden"}, 403)
            return self._json(team_view(self._me()))
        if p.path == "/cdn-cgi/access/logout":   # Access sign-out is a live-site feature
            return self._redirect("/admin.html", status=302)
        if p.path == "/api/events":
            return self._json({"events": load_events()})   # reading is open to every tier
        if p.path == "/api/settings":
            if self._role() == "desk": return self._json({"error": "forbidden"}, 403)
            return self._json(load_all_settings())
        if p.path == "/api/history":
            if self._role() == "desk": return self._json({"error": "forbidden"}, 403)
            eid = (q.get("event") or [""])[0]
            rows = [h for h in load_store("history", []) if str(h["event_id"]) == str(eid)]
            rows.sort(key=lambda h: h["id"], reverse=True)
            return self._json({"history": rows[:100]})
        if p.path == "/api/notes":
            residents = {r["id"]: r for r in load_store("residents", [])}
            hands = load_store("hands", [])
            everything = sorted(load_store("notes", []), key=lambda n: n["created"], reverse=True)
            cutoff = notes_cutoff()
            def note_shape(n):
                return dict(
                    id=n["id"], body=n["body"], created=n["created"],
                    who=label_of(residents.get(n["resident_id"], dict(name="?", unit=""))),
                    hands=[label_of(residents.get(h["resident_id"], dict(name="?", unit="")))
                           for h in hands if h["note_id"] == n["id"]],
                    deleted_at=n.get("deleted_at"), deleted_by=n.get("deleted_by"),
                    restored_at=n.get("restored_at"), restored_by=n.get("restored_by"))
            return self._json({"open": notes_board_open(),
                "notes": [note_shape(n) for n in everything
                          if n["created"] >= cutoff and not n.get("deleted_at")],
                "past": [note_shape(n) for n in everything
                         if n["created"] < cutoff or n.get("deleted_at")]})
        if p.path == "/api/analytics":
            days = max(1, min(90, int((q.get("days") or ["30"])[0])))
            return self._json(sample_analytics(days))
        if p.path == "/api/guide/check":
            # Mirrors functions/api/guide/check.js GET: what a check is compared against.
            if self._role() == "desk": return self._json({"error": "forbidden"}, 403)
            w = next((r for r in reversed(load_store("guide_runs", [])) if r["kind"] == "weekly"), None)
            return self._json({"sys": load_store("guide_sys", {}),
                               "names": [a["place"]["name"] for a in load_store("guide_added", [])],
                               "weekly": dict(at=w["at"], run=w.get("note") or "") if w else None})
        if p.path == "/api/guide":
            log = [dict(place=h["label"], at=h["at"], who=h["who"], action=h["action"], changes=h.get("changes"))
                   for h in reversed(load_store("changelog", [])) if h["kind"] == "guide"][:2000]
            runs = load_store("guide_runs", [])
            last = lambda kind: next((dict(at=r["at"], by=r.get("by") or "", checked=r.get("checked") or 0, found=r.get("found") or 0, note=r.get("note") or "")
                                      for r in reversed(runs) if r["kind"] == kind and r.get("note") != "running"), None)
            return self._json({"notes": load_store("guide", {}), "log": log,
                               "added": [a["place"] for a in load_store("guide_added", []) if not a.get("removed")],
                               "sys": load_store("guide_sys", {}),
                               "props": [dict(id=o["id"], place=o["place"], field=o["field"], was=o.get("was") or "", now=o.get("now") or "",
                                              run=o.get("run") or "", at=o.get("at") or "")
                                         for o in load_store("guide_props", []) if o["status"] == "open"],
                               "runs": {"weekly": last("weekly"), "site": last("site")},
                               "sites": {k: dict(at=v.get("checked_at") or "", status=v.get("status") or "")
                                         for k, v in load_store("guide_sites", {}).items()}})
        if p.path == "/api/feeds":
            if self._role() == "desk": return self._json({"error": "forbidden"}, 403)
            since = (datetime.date.today() - datetime.timedelta(days=13)).isoformat()
            agg = {}
            for r in load_store("feedhits", []):
                if r["day"] < since: continue
                a = agg.setdefault((r["feed"], r["agent"]), dict(feed=r["feed"], agent=r["agent"], total=0, today=0, last=""))
                a["total"] += r["n"]; a["last"] = max(a["last"], r.get("last") or "")
                if r["day"] == today(): a["today"] += r["n"]
            return self._json({"since": since, "rows": sorted(agg.values(), key=lambda a: (a["feed"], -a["total"]))})
        if p.path == "/api/residents/history":
            if self._role() == "desk": return self._json({"error": "forbidden"}, 403)
            person = (q.get("person") or [""])[0]
            rows = [h for h in load_store("changelog", []) if h["kind"] == "resident"
                    and (not person or str(h["ref_id"]) == person)]
            rows.sort(key=lambda h: h["id"], reverse=True)
            return self._json({"log": [dict(id=h["id"], person=h["ref_id"], label=h["label"], at=h["at"],
                                            who=h["who"], action=h["action"], changes=h["changes"]) for h in rows[:1000]]})
        if p.path == "/api/residents":
            return self._json({"residents": [shape_resident(r) for r in ensure_front_desk()]})
        if p.path == "/api/rsvps":
            residents = {r["id"]: r for r in load_store("residents", [])}
            rows = []
            for r in load_store("rsvps", []):
                if r["status"] == "Cancelled": continue
                res = residents.get(r["resident_id"], {})
                rows.append(dict(r, name=res.get("name", "?"), unit=res.get("unit") or "",
                                 email=res.get("email") or ""))
            rows.sort(key=lambda r: (r["event_date"], r["event_key"], r["created"]))
            return self._json({"rsvps": rows})
        if p.path == "/api/messages":
            full = self._role() == "owner"
            out = []
            for m in load_store("messages", []):
                out.append(dict(id=m["id"], unit=m.get("unit") or "", sender=m.get("sender") or "",
                                topic=m.get("topic") or "", state=m["state"], replied=m.get("replied") or "",
                                created=m["created"], name=m.get("name", "") if full else "",
                                email=m.get("email", "") if full else "",
                                body=m["body"] if full else None))
            # New first, then newest first: the same order the SQL gives production.
            out.sort(key=lambda m: m["created"], reverse=True)
            out.sort(key=lambda m: m["state"] != "New")
            return self._json({"role": self._role(), "messages": out})
        if p.path == "/api/bookings":
            guests = load_store("guests", [])
            out = []
            for b in load_store("bookings", []):
                mine = [g for g in guests if g["booking_id"] == b["id"]]
                out.append(dict(b, guest_parties=len(mine),
                                guest_heads=sum(2 if g.get("plus_one") else 1 for g in mine),
                                guest_arrived=sum(1 for g in mine if g.get("arrived"))))
            return self._json({"bookings": out})
        if p.path == "/api/guests":
            bid = int((q.get("booking") or ["0"])[0] or 0)
            return self._json({"guests": [g for g in load_store("guests", []) if g["booking_id"] == bid]})
        if p.path.startswith("/api/inventory"):
            return dev_inventory.handle(self, "GET", p, dict(load_store=load_store, save_store=save_store,
                                        notify=dev_notify, now_iso=now_iso, recipients=inventory_recipients))
        if p.path == "/api/pages":
            rows = load_store("pages", [])
            rows = sorted(rows, key=lambda r: (r.get("updated") or "", r.get("id") or 0), reverse=True)
            return self._json({"pages": rows})
        if p.path.startswith("/e/"):
            slug = p.path[len("/e/"):].lower()
            live = [e for e in load_events() if e.get("Status") == "Live" and e.get("Slug") == slug]
            ahead = sorted([e for e in live if e["Date"] >= today()], key=lambda e: e["Date"])
            pick = ahead[0] if ahead else (sorted(live, key=lambda e: e["Date"])[-1] if live else None)
            return self._redirect(f"/rsvp/{pick['Date']}_{pick['Slug']}" if pick else "/")
        if p.path.startswith("/register/") and p.path.endswith(".ics"):
            key = p.path[len("/register/"):-4].lower()
            b = next((x for x in load_store("bookings", [])
                      if x.get("reg_token") == key or x.get("reg_slug") == key), None)
            if not b: return self._text("Not here.", "text/plain", 404)
            d2 = b["date"].replace("-", "")
            start = b.get("start24") or "1800"
            end = to24(b.get("end_time")) if b.get("end_time") else f"{(int(start[:2]) + 1) % 24:02d}{start[2:]}"
            out = "\r\n".join(["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//181 Fremont//Private Events//EN",
                "BEGIN:VEVENT", f"UID:181fremont-reg-{b['id']}@181residents.com",
                f"DTSTART:{d2}T{start}00", f"DTEND:{d2}T{end}00",
                f"SUMMARY:{b.get('event_name') or 'Private event'}",
                f"LOCATION:181 Fremont - {b.get('space') or 'Level 39'}",
                "END:VEVENT", "END:VCALENDAR"]) + "\r\n"
            return self._text(out, "text/calendar; charset=utf-8")
        if p.path.startswith("/register/"):
            token = p.path[len("/register/"):].lower()
            b = next((x for x in load_store("bookings", [])
                      if x.get("reg_token") == token or x.get("reg_slug") == token), None)
            if b:
                # The returning guest's own confirmation, from the dev cookie.
                m = re.search(r"(?:^|;\s*)r181g=(\d+)\.(\d+)\.dev", self.headers.get("Cookie") or "")
                mine_g = None
                if m and int(m.group(1)) == b["id"]:
                    mine_g = next((g for g in load_store("guests", [])
                                   if g["id"] == int(m.group(2)) and g["booking_id"] == b["id"]), None)
                return self._html(register_page(b, mine_g, clean_source((q.get("from") or [""])[0])))
            if not b:
                tpl = template("done")
                body = fill(cut(cut(tpl, "LINK", inner(tpl, "LINK")), "ICON", None), dict(
                    HEAD="That page isn&rsquo;t here",
                    SUB="The address may have been mistyped, or the invitation withdrawn. Kindly check with whoever sent it.",
                    LINKHREF="/", LINKTEXT="181 Fremont"))
                return self._html(shell_page("Not found", body, None, 404))
        if p.path.startswith("/hero/"):
            # The public window into the asset shelf, mirroring functions/hero/[stem].js:
            # exactly one kind serves here, the picture the event's page wears.
            stem = p.path.rsplit("/", 1)[1]
            fp = os.path.join(ASSET_DIR, f"{stem}__web-hero")
            row = next((a for a in load_store("assets", [])
                        if a["stem"] == stem and a["kind"] == "web-hero" and a.get("filename")), None)
            if not re.match(r"^[A-Za-z0-9._-]+$", stem) or not row or not os.path.exists(fp):
                return self._text("Not here.", "text/plain", 404)
            data = open(fp, "rb").read()
            self.send_response(200)
            self.send_header("content-type", row.get("type") or "image/jpeg")
            self.send_header("content-length", str(len(data)))
            self.end_headers(); self.wfile.write(data)
            return
        if p.path == "/api/assets":
            if self._role() == "desk": return self._json({"error": "forbidden"}, 403)
            return self._json({"storage": True, "assets": load_store("assets", [])})
        if p.path.startswith("/api/assets/"):
            parts = p.path.split("/")
            if len(parts) == 5 and parts[4] in ASSET_KINDS:
                fp = os.path.join(ASSET_DIR, f"{parts[3]}__{parts[4]}")
                row = next((a for a in load_store("assets", [])
                            if a["stem"] == parts[3] and a["kind"] == parts[4] and a.get("uploaded")), None)
                if not row or not os.path.exists(fp):
                    return self._json({"error": "Nothing uploaded here yet."}, 404)
                data = open(fp, "rb").read()
                self.send_response(200)
                self.send_header("content-type", row.get("type") or "application/octet-stream")
                self.send_header("content-disposition", f'attachment; filename="{row.get("filename") or "file"}"')
                self.send_header("content-length", str(len(data)))
                self.end_headers(); self.wfile.write(data)
                return
            return self._json({"error": "Bad asset address"}, 400)
        if p.path.startswith("/api/"):
            return self._json({"error": "not found"}, 404)

        # ---- resident pages
        if p.path == "/signin":
            if me: return self._redirect(safe_return((q.get("to") or [None])[0]))
            return self._html(signin_page((q.get("to") or [None])[0], None))
        if p.path == "/signout":
            return self._redirect("/")
        if p.path == "/my":
            if not me: return self._redirect("/signin?to=/my")
            return self._html(my_page(me), cookie=session_cookie(issue_session(me)))
        if p.path == "/message":
            return self._redirect("/")
        if p.path == "/notes":
            return self._html(notes_page(me))
        if p.path == "/board":
            return self._html(board_page(me))
        if p.path.startswith("/calendar/my/"):
            token = p.path.rsplit("/", 1)[1]
            me2 = next((r for r in load_store("residents", [])
                        if r.get("feed_token") == token and r["status"] == "Active"
                        and (not r.get("ends") or r["ends"] >= today())), None)
            out = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//181 Fremont//My RSVPs//EN"] + ICS_HEAD_EXTRA + [
                   "X-WR-CALNAME:My 181 Fremont RSVPs"] + ICS_REFRESH
            if me2:
                log_feed_hit("my", self.headers.get("User-Agent"))
                agent = feed_agent(self.headers.get("User-Agent"))
                if agent in ("Google", "Outlook", "Apple"):
                    everyone = load_store("residents", [])
                    for r in everyone:
                        if r["id"] == me2["id"]: r["feed_last"] = now_iso(); r["feed_agent"] = agent
                    save_store("residents", everyone)
                by_key = {f"{e['Date']}_{e.get('Slug')}": e for e in load_events() if e.get("Status") == "Live"}
                for r in sorted(load_store("rsvps", []), key=lambda r: r["event_date"]):
                    e = by_key.get(r["event_key"])
                    if not e or r["resident_id"] != me2["id"] or r["status"] != "Confirmed" or r["event_date"] < today():
                        continue
                    d = e["Date"].replace("-", "")
                    start = e.get("Start24") or to24(e.get("Start"))
                    end = to24(e.get("End")) if e.get("End") else start
                    party = f" (party of {r['count']})" if r["count"] > 1 else ""
                    out += ["BEGIN:VEVENT", f"UID:181fremont-{e.get('Slug') or 'event'}-{d}@181residents.com",
                            f"DTSTAMP:{d}T000000Z", f"DTSTART:{d}T{start}00", f"DTEND:{d}T{end}00",
                            f"SUMMARY:{e['Title']}{party}", dev_loc_line(e),
                            "END:VEVENT"]
                # Mirrors functions/calendar/my/[token].js: cancelled RSVPs, events
                # taken down, and dates held while Live ride along as cancellations.
                mine = [r for r in load_store("rsvps", []) if r["resident_id"] == me2["id"] and r["event_date"] >= today()]
                live_pairs = {r["event_key"] for r in mine if r["status"] == "Confirmed" and r["event_key"] in by_key}
                all_events = {f"{e['Date']}_{e.get('Slug')}": e for e in load_events()}
                cancelled = {}
                def cancel(date, slug, start24, title):
                    if not date or date < today() or f"{date}_{slug}" in live_pairs: return
                    uid = f"181fremont-{slug or 'event'}-{date.replace('-', '')}@181residents.com"
                    cancelled.setdefault(uid, (date.replace("-", ""), start24 or "0000", title or ""))
                ids = set()
                for r in mine:
                    e = all_events.get(r["event_key"])
                    if e: ids.add(e["id"])
                    if r["status"] == "Cancelled" or not e or e.get("Status") != "Live":
                        kd, _, ks = r["event_key"].partition("_")
                        cancel(kd, ks, (e or {}).get("Start24"), r.get("event_title"))
                for h in load_store("history", []):
                    s = h.get("snapshot") or {}
                    if h.get("event_id") in ids and s.get("Status") == "Live":
                        cancel(s.get("Date"), s.get("Slug"), s.get("Start24") or to24(s.get("Start")), s.get("Title"))
                for uid, (d, start, title) in cancelled.items():
                    out += ["BEGIN:VEVENT", f"UID:{uid}", f"DTSTAMP:{d}T000000Z", "SEQUENCE:1000", "STATUS:CANCELLED",
                            f"DTSTART:{d}T{start}00", f"SUMMARY:Cancelled: {title}", "END:VEVENT"]
            return self._text("\r\n".join(out) + "\r\n" + "END:VCALENDAR", "text/calendar; charset=utf-8")
        if p.path == "/calendar/feed":
            rows = sorted([e for e in load_events()
                           if e.get("Status") == "Live" and e.get("Category") != "Board Meeting"
                           and today() <= e.get("Date", "")
                           and (e.get("Date", "") <= detail_end() or e.get("Announce"))
                           and not e.get("Teaser")],
                          key=lambda e: (e["Date"], e.get("Start24") or ""))
            log_feed_hit("calendar", self.headers.get("User-Agent"))
            out = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//181 Fremont//Resident Events//EN"] + ICS_HEAD_EXTRA + [
                   "X-WR-CALNAME:181 Fremont Resident Events"] + ICS_REFRESH
            for e in rows:
                d = e["Date"].replace("-", "")
                start = e.get("Start24") or to24(e.get("Start"))
                end = to24(e.get("End")) if e.get("End") else start
                out += ["BEGIN:VEVENT", f"UID:181fremont-{e.get('Slug') or 'event'}-{d}@181residents.com",
                        f"DTSTAMP:{d}T000000Z", f"DTSTART:{d}T{start}00", f"DTEND:{d}T{end}00",
                        f"SUMMARY:{e['Title']}", dev_loc_line(e),
                        f"URL:https://181residents.com/rsvp/{e['Date']}_{e.get('Slug') or ''}", "END:VEVENT"]
            # Removed and moved events ride along as cancellations, mirroring
            # functions/calendar/feed.js cancelledEntries: non-Live rows plus
            # the (date, slug) pairs the change history remembers.
            live_pairs = {f"{e['Date']}_{e.get('Slug') or 'event'}" for e in load_events()
                          if e.get("Status") == "Live" and e.get("Date", "") >= today()}
            cancelled = {}
            def cancel(date, slug, start24, title):
                if not date or date < today() or f"{date}_{slug or 'event'}" in live_pairs: return
                uid = f"181fremont-{slug or 'event'}-{date.replace('-', '')}@181residents.com"
                cancelled.setdefault(uid, (date.replace("-", ""), start24 or "0000", title or ""))
            for e in load_events():
                if e.get("Status") in ("Unpublished", "Archived", "Cancelled") and e.get("Category") != "Board Meeting":
                    cancel(e.get("Date"), e.get("Slug"), e.get("Start24") or to24(e.get("Start")), e.get("Title"))
            for h in load_store("history", []):
                s = h.get("snapshot") or {}
                if s and s.get("Category") != "Board Meeting" and s.get("Status") == "Live":
                    cancel(s.get("Date"), s.get("Slug"), s.get("Start24") or to24(s.get("Start")), s.get("Title"))
            for uid, (d, start, title) in cancelled.items():
                out += ["BEGIN:VEVENT", f"UID:{uid}", f"DTSTAMP:{d}T000000Z", "SEQUENCE:1000", "STATUS:CANCELLED",
                        f"DTSTART:{d}T{start}00", f"SUMMARY:Cancelled: {title}", "END:VEVENT"]
            return self._text("\r\n".join(out) + "\r\nEND:VCALENDAR\r\n", "text/calendar; charset=utf-8")
        if p.path == "/board/feed":
            log_feed_hit("board", self.headers.get("User-Agent"))
            return self._text(board_ics(board_rows(), "181 Fremont Board Meetings"),
                              "text/calendar; charset=utf-8")
        if p.path.startswith("/board/ics/"):
            key = p.path.rsplit("/", 1)[1]
            m = re.match(r"^(\d{4}-\d{2}-\d{2})_([a-z0-9-]+)$", key)
            row = None
            if m:
                for e in load_events():
                    if e.get("Category") == "Board Meeting" and e.get("Status") == "Live" \
                       and e["Date"] == m.group(1) and e.get("Slug") == m.group(2):
                        row = e; break
            if not row: return self._text("Not found", "text/plain", 404)
            return self._text(board_ics([row], "181 Fremont Board Meeting"),
                              "text/calendar; charset=utf-8",
                              extra={"content-disposition": f'attachment; filename="{key}.ics"'})
        if p.path in ("/friendsgiving", "/friendsgiving/"):
            return self._html(friendsgiving_page())
        if p.path == "/spaces":
            return self._html(spaces_page(me))
        if p.path.startswith("/rsvp/"):
            key = p.path[len("/rsvp/"):]
            e = live_event(key)
            if not e:
                return self._html(done_page(me, "That event isn&rsquo;t on the calendar",
                    "It may have moved, or the address was mistyped. The calendar has everything that is on.",
                    "/", "Back to the calendar", 404))
            if e["Date"] < today():
                return self._html(done_page(me, "That date has passed",
                    "This event has already happened. The calendar has what&rsquo;s coming next.",
                    "/", "Back to the calendar"))
            if e.get("Teaser") or (e["Date"] > detail_end() and not e.get("Announce")):
                return self._html(done_page(me, e["Title"],
                    "This one is still coming together. The full details arrive right here, and RSVP opens with them.",
                    "/", "Back to the calendar"))
            return self._html(rsvp_page(e, key, me), cookie=session_cookie(issue_session(me)) if me else None)
        return super().do_GET()

    # ------------------------------------------------------------ POST
    def do_POST(self):
        p = urlparse(self.path)
        if self._bar(p, "POST"): return
        me = current_resident(self)
        ip = self.client_address[0]

        # ---- admin api
        # An address off the team list reads and writes nothing, as on the live site.
        if p.path.startswith("/api/") and self._role() == "none": return self._json({"error": "This part of the admin is not available to this account."}, 403)
        # The team list. Mirrors functions/api/team.js.
        if p.path == "/api/team":
            if self._role() != "owner": return self._json({"error": "forbidden"}, 403)
            b = self._body_json(); me = self._me(); at = now_iso(); act = b.get("action")
            team, retired = load_store("team", []), load_store("team_retired", [])
            owners = sum(1 for t in team if t["role"] == "owner")
            email = team_mail(b.get("email")); row = next((t for t in team if t["email"] == email), None)
            clip = lambda v, n: re.sub(r"\s+", " ", str(v or "")).strip()[:n]
            refuse = lambda msg: self._json({"error": msg}, 400)
            log = lambda label, action, changes=None: log_change(self._cookie_role(), "team", None, label, action, changes)
            if act == "start":
                if team: return refuse("The list is already in use.")
                people = {}
                for q in (b.get("people") or [])[:60]:
                    e = team_mail((q or {}).get("email"))
                    if e and e not in people:
                        people[e] = dict(email=e, name=clip(q.get("name"), 80) or team_guess(e), role=q.get("role") if q.get("role") in TEAM_ROLES else "staff")
                people[me] = dict(email=me, name=(people.get(me) or {}).get("name") or team_guess(me), role="owner")
                rows = [dict(q, added_at=at, added_by=me) for q in people.values()]
                save_store("team", rows)
                for q in rows: log(q["name"], "Added", {"email": ["", q["email"]], "role": ["", q["role"]]})
                return self._json(team_view(me, team_cf(team_admitted()), "The list is in use. From here it alone decides who is staff."))
            if not team: return refuse("Start the list first.")
            if act == "sync": return self._json(team_view(me, team_cf(team_admitted())))
            if act == "add":
                if not email: return refuse("That is not an email address.")
                if row: return refuse(f"{row.get('name') or email} is already on the list.")
                name, role = clip(b.get("name"), 80), b.get("role")
                if not name: return refuse("Give the person a name.")
                if role not in TEAM_ROLES: return refuse("Choose what they are: owner, staff, or front desk.")
                team.append(dict(email=email, name=name, role=role, added_at=at, added_by=me)); save_store("team", team)
                log(name, "Added", {"email": ["", email], "role": ["", role]})
                return self._json(team_view(me, team_cf(team_admitted()), f"{name} is on the list."))
            if act == "set":
                if not row: return refuse("That address is not on the list.")
                name = clip(b["name"], 80) if "name" in b else row["name"]; role = str(b["role"]) if "role" in b else row["role"]
                if not name: return refuse("Give the person a name.")
                if role not in TEAM_ROLES: return refuse("Choose owner, staff, or front desk.")
                if role != row["role"]:
                    if email == me: return refuse("You cannot change your own role. Another owner can.")
                    if row["role"] == "owner" and owners - 1 < 2: return refuse("There are always two owners. Name another owner first.")
                changes = {}
                if name != row["name"]: changes["name"] = [row["name"] or "", name]
                if role != row["role"]: changes["role"] = [row["role"], role]
                if not changes: return self._json(team_view(me))
                row["name"], row["role"] = name, role; save_store("team", team)
                log(name, "Changed", changes)
                return self._json(team_view(me, None, "Saved."))
            if act == "remove":
                if not row: return refuse("That address is not on the list.")
                if email == me: return refuse("You cannot remove yourself. Another owner can.")
                if row["role"] == "owner" and owners - 1 < 2: return refuse("There are always two owners. Name another owner first.")
                save_store("team", [t for t in team if t["email"] != email])
                changes = {"email": [email, ""], "role": [row["role"], ""]}
                note = f"{row.get('name') or email} is removed, and is shut out on their next click."
                sp = os.path.join(HERE, "settings_live.json")
                try: stored = json.load(open(sp, encoding="utf-8"))
                except Exception: stored = {}
                if email in clean_emails(stored.get("inv_recipients")):
                    stored["inv_recipients"] = [e for e in clean_emails(stored.get("inv_recipients")) if e != email]
                    json.dump(stored, open(sp, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
                    changes["inventory_reports"] = ["on the list", "taken off"]; note += " Taken off the inventory report list."
                if email in DEV_SPARE and email not in retired:
                    save_store("team_retired", retired + [email]); changes["spare_key"] = ["in use", "retired"]; note += " Their spare key is retired."
                log(row.get("name") or email, "Removed", changes)
                if row.get("name") and any(str(h).strip().lower() == row["name"].strip().lower() for h in load_all_settings().get("hosts", [])):
                    note += f' "{row["name"]}" is still offered as a host on events: take the name off Hosts, above, if it should go.'
                return self._json(team_view(me, team_cf(team_admitted()), note))
            if act == "retire":
                if email not in DEV_SPARE: return refuse("That address is not a spare key.")
                off = bool(b.get("off"))
                if off and email == me: return refuse("You are signed in with that key. Another owner can retire it.")
                if off == (email in retired): return self._json(team_view(me))
                save_store("team_retired", retired + [email] if off else [e for e in retired if e != email])
                log(email, "Spare key retired" if off else "Spare key restored")
                return self._json(team_view(me, team_cf(team_admitted()), "Retired. That address no longer opens the site by itself." if off else "Restored."))
            return refuse("Nothing to do.")
        # The Black Book: a weekly check is brought in. Mirrors functions/api/guide/check.js.
        if p.path == "/api/guide/check":
            if self._role() == "desk": return self._json({"error": "forbidden"}, 403)
            b = self._body_json(); at = now_iso(); run = str(b.get("run") or at[:10])[:40]
            limit = dict(description=700, desk_note=400, hours_note=300, book_url=400, website=300)
            fields = ["name", "cuisines", "neighborhood", "address", "phone", "website", "email", "book_how", "book_url",
                      "price", "michelin", "description", "hours_note", "desk_note"] + ["hours_" + d for d in "mon tue wed thu fri sat sun".split()]
            ok_id = lambda s: bool(re.fullmatch(r"[a-z0-9-]{1,80}", s or ""))
            sysl = load_store("guide_sys", {}); auto = 0
            for a in (b.get("auto") or [])[:400]:
                if ok_id(a.get("place")) and a.get("field") in ("ratings", "auto_updated"):
                    sysl.setdefault(a["place"], {})[a["field"]] = dict(v=str(a.get("v") or "")[:400], at=at); auto += 1
            save_store("guide_sys", sysl)
            props = load_store("guide_props", []); raised = known = 0
            def raise_(place, field, was, now):
                nonlocal raised, known
                prev = next((o for o in reversed(props) if o["place"] == place and o["field"] == field and o["status"] in ("open", "kept")), None)
                if prev and prev["now"] == now: known += 1; return
                guide_raise(props, place, field, was, now, run, at); raised += 1
            for f in (b.get("findings") or [])[:1500]:
                if ok_id(f.get("place")) and f.get("field") in fields:
                    n = limit.get(f["field"], 200)
                    raise_(f["place"], f["field"], str(f.get("was") or "").strip()[:n], str(f.get("now") or "").strip()[:n])
            for a in (b.get("adds") or [])[:40]:
                name = str(a.get("name") or "").strip()[:120]
                slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:60]
                if slug: raise_("new-" + slug, "_add", "", json.dumps(a.get("record") or {}, ensure_ascii=False)[:6000])
            save_store("guide_props", props)
            runs = load_store("guide_runs", [])
            runs.append(dict(kind="weekly", at=at, by=f"{self._role()}@local.dev", checked=int(b.get("checked") or 0), found=raised, note=run))
            save_store("guide_runs", runs)
            return self._json({"ok": True, "raised": raised, "known": known, "auto": auto})
        # The Black Book looks at the websites itself. Mirrors functions/api/guide/sites.js.
        if p.path == "/api/guide/sites":
            b = self._body_json(); at = now_iso(); runs = load_store("guide_runs", [])
            if b.get("start"):
                since = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(minutes=20)).isoformat()
                if any(r["kind"] == "site" and r.get("note") == "running" and r["at"] > since for r in runs):
                    return self._json({"busy": True})
                runs = [r for r in runs if not (r["kind"] == "site" and r.get("note") == "running")]
                runs.append(dict(kind="site", at=at, by=f"{self._role()}@local.dev", note="running")); save_store("guide_runs", runs)
                return self._json({"run": at})
            run = str(b.get("run") or "")
            if not re.match(r"\d{4}-\d{2}-\d{2}T", run): return self._json({"error": "No look is under way."}, 400)
            if b.get("finish"):
                sites = load_store("guide_sites", {}); props = load_store("guide_props", [])
                checked = sum(1 for v in sites.values() if (v.get("checked_at") or "") >= run)
                found = sum(1 for o in props if o.get("run") == run)
                for r in runs:
                    if r["kind"] == "site" and r.get("note") == "running": r.update(note=None, at=at, checked=checked, found=found)
                save_store("guide_runs", runs)
                return self._json({"ok": True, "checked": checked, "found": found})
            from concurrent.futures import ThreadPoolExecutor
            places = []
            for pl in (b.get("places") or [])[:6]:
                urls = [u for u in dict.fromkeys(pl.get("urls") or []) if re.match(r"https?://[^/\s]+\.[^/\s]+", str(u))][:3]
                if re.fullmatch(r"[a-z0-9-]{1,80}", str(pl.get("id") or "")) and urls:
                    places.append(dict(id=pl["id"], phone=re.sub(r"\D", "", str(pl.get("phone") or ""))[-10:], urls=urls))
            with ThreadPoolExecutor(max_workers=12) as ex:
                read = [(pl, list(ex.map(guide_look, pl["urls"]))) for pl in places]
            sites = load_store("guide_sites", {}); props = load_store("guide_props", [])   # after the slow part, never before
            for pl, pages in read:
                was = sites.get(pl["id"]); ok = [x for x in pages if x[0] == "ok"]
                state = "ok" if ok else "blocked" if any(x[0] == "blocked" for x in pages) else "down"
                row = dict(was or dict(print="", phone_seen=None, closing=0, fails=0))
                if state == "ok":
                    phones = set().union(*[x[1] for x in ok]); times = set().union(*[x[2] for x in ok]); shut = any(x[3] for x in ok)
                    now = (",".join(sorted(phones)) + "|" + ",".join(sorted(times)))[:1500]
                    seen = (1 if pl["phone"] in phones else 0) if pl["phone"] else None
                    if was and was.get("status"):
                        if len(was.get("print") or "") > 1 and len(now) > 1 and now != was["print"]:
                            op, ot = was["print"].split("|", 1); np_, nt = now.split("|", 1)
                            guide_raise(props, pl["id"], "_page", "", "The phone numbers and the times shown on its website changed." if op != np_ and ot != nt
                                        else "A phone number shown on its website changed." if op != np_ else "The times shown on its website changed.", run, at)
                        if was.get("phone_seen") == 1 and seen == 0 and phones:
                            guide_raise(props, pl["id"], "_phone", "", "The phone number on this card was on its website and no longer is.", run, at)
                        if shut and not was.get("closing"):
                            guide_raise(props, pl["id"], "_closing", "", "Its website now speaks of closing.", run, at)
                    row.update(print=now, phone_seen=seen, closing=1 if shut else 0, fails=0)
                elif state == "down":
                    row["fails"] = (row.get("fails") or 0) + 1
                    if row["fails"] == 2: guide_raise(props, pl["id"], "_down", "", "Its website did not answer on two looks running.", run, at)
                row.update(checked_at=at, status=state); sites[pl["id"]] = row
            save_store("guide_sites", sites); save_store("guide_props", props)
            return self._json({"ok": True, "looked": len(places)})
        # The Black Book: the team adds a place. Mirrors functions/api/guide.js.
        if p.path == "/api/guide":
            b = self._body_json(); limit = dict(description=700, desk_note=400, hours_note=300, book_url=400, website=300)
            days = "mon tue wed thu fri sat sun".split()
            names = ["name", "cuisines", "neighborhood", "address", "phone", "website", "email", "book_how", "book_url",
                     "price", "michelin", "description", "hours_note", "desk_note", "latlon"] + ["hours_" + d for d in days]
            f = {k: str((b.get("fields") or {}).get(k) or "").strip()[:limit.get(k, 200)] for k in names}
            if not f["name"]: return self._json({"error": "A place needs a name."}, 400)
            if not f["address"]: return self._json({"error": "A place needs an address."}, 400)
            m = re.fullmatch(r"\s*(-?\d{1,3}(?:\.\d+)?)\s*,\s*(-?\d{1,3}(?:\.\d+)?)\s*", f["latlon"])
            if not m or not (37.2 < float(m[1]) < 38.2 and -123.2 < float(m[2]) < -121.8):
                return self._json({"error": "Set the place on the map first."}, 400)
            by, at = f"{self._role()}@local.dev", now_iso()
            rows = load_store("guide_added", [])
            slug = "t-" + (re.sub(r"[^a-z0-9]+", "-", f["name"].lower()).strip("-")[:60] or "place")
            pid, n = slug, 2
            while any(a["place"]["id"] == pid for a in rows): pid, n = f"{slug}-{n}", n + 1
            place = dict(id=pid, name=f["name"], kind="Restaurant", team=True, added_at=at, added_by=by,
                cuisines=[c.strip() for c in f["cuisines"].split(",") if c.strip()], neighborhood=f["neighborhood"],
                address=f["address"], lat=round(float(m[1]), 6), lon=round(float(m[2]), 6),
                hours={d: (f["hours_" + d] or None) for d in days} if any(f["hours_" + d] for d in days) else None,
                hours_note=f["hours_note"] or None, phone=f["phone"] or None, website=f["website"] or None, email=f["email"] or None,
                book=dict(how=f["book_how"] or None, url=f["book_url"] or None), price=f["price"] or None, michelin=f["michelin"] or None,
                good_for=[], description=f["description"], desk_note=f["desk_note"] or None)
            rows.append(dict(place=place)); save_store("guide_added", rows)
            changes = {k: ["", v] for k, v in f.items() if v and k != "latlon"}
            log_change(self._role(), "guide", None, pid, "Added by the team", changes)
            logged = [dict(place=pid, at=at, who=by, action="Added by the team", changes=changes)]
            note = None
            if b.get("verify"):
                notes = load_store("guide", {})
                note = dict(connected=False, contact="", phone="", note="", updated="", updated_by="", verified_at=at, verified_by=by, edits={})
                notes[pid] = note; save_store("guide", notes)
                log_change(self._role(), "guide", None, pid, "Verified by phone", None)
                logged.append(dict(place=pid, at=at, who=by, action="Verified by phone", changes=None))
            return self._json({"ok": True, "place": place, "note": note, "logged": logged}, 201)
        if p.path == "/api/events":
            if self._role() == "desk": return self._json({"error": "forbidden"}, 403)
            events = load_events(); body = self._body_json()
            body["id"] = f"dev{len(events) + 1:03d}"
            events.append(body); save_store("events", events)
            log_history(self._role(), body["id"], "Created", field_changes(None, body), dict(body))
            return self._json(body, 201)
        if p.path == "/api/publish":
            if self._role() == "desk": return self._json({"error": "forbidden"}, 403)
            try:
                rebuild()
                return self._json({"ok": True, "status": 200, "note": "Rebuilt locally. Reload the calendar."})
            except subprocess.CalledProcessError as ex:
                return self._json({"ok": False, "error": str(ex)}, 500)
        if p.path == "/api/residents/upload":
            # Mirrors functions/api/residents/upload.js: the ticked differences
            # from a BuildingLink Excel file, each with its change log line.
            residents, body, role = ensure_front_desk(), self._body_json(), self._role()
            norm = lambda v: " ".join(str(v or "").split())
            by_id = {r["id"]: r for r in residents if r.get("kind") != "role"}
            taken = {(r.get("unit") or "", norm(r["name"]).lower()) for r in by_id.values()}
            n = dict(add=0, set=0, restore=0, disable=0)
            for c in body.get("changes") or []:
                do = c.get("do")
                if do == "add":
                    unit, name = norm(c.get("unit")).upper(), norm(c.get("name"))
                    if not unit or not name or (unit, name.lower()) in taken: continue
                    taken.add((unit, name.lower()))
                    row = dict(id=max([r["id"] for r in residents] or [0]) + 1, kind="resident", unit=unit, name=name,
                               email=norm(c.get("email")), code=make_code(), tenure=tenure_of(c.get("tenure")) or None,
                               epoch=1, status="Active", ends=None, created=now_iso())
                    residents.append(row)
                    log_change(role, "resident", row["id"], label_of(row), "Added from an upload", resident_diff(None, row))
                    n["add"] += 1; continue
                row = by_id.get(c.get("id"))
                if not row: continue
                was = dict(row)
                if do == "disable": row["status"] = "Disabled"
                elif do == "restore": row["status"] = "Active"
                elif do == "set":
                    if "email" in c: row["email"] = norm(c["email"])
                    if tenure_of(c.get("tenure")): row["tenure"] = tenure_of(c["tenure"])
                    if norm(c.get("name")): row["name"] = norm(c["name"])
                    if norm(c.get("unit")): row["unit"] = norm(c["unit"]).upper()
                else: continue
                diff = resident_diff(was, row)
                if not diff: continue
                if "status" in diff: row["epoch"] = row.get("epoch", 1) + 1
                log_change(role, "resident", row["id"], label_of(row),
                           dict(disable="Disabled", restore="Restored", set="Updated")[do] + " from an upload", diff)
                n[do] += 1
            if not any(n.values()): return self._json({"error": "Those changes are already on the roster."}, 409)
            save_store("residents", residents)
            said = ", ".join(f"{n[k]} {w}" for k, w in (("add", "added"), ("set", "updated"), ("restore", "restored"), ("disable", "disabled")) if n[k])
            log_change(role, "resident", None, f"{body.get('file') or 'Excel file'}: {body.get('read') or 0} people read, {said}", "Excel upload")
            return self._json({**n, "summary": said + "."})
        if p.path == "/api/residents":
            residents = ensure_front_desk()
            body = self._body_json()
            made = []
            nid = max([r["id"] for r in residents] or [0])
            updated, skipped, disabled = [], 0, 0
            if isinstance(body.get("bulk"), str):
                # A bulk paste is a sync, mirroring functions/api/residents/index.js:
                # unit + name already listed -> skipped, code untouched; a blank
                # email or standing on the existing row is filled from the paste.
                def key_of(unit, name):
                    return f"{(unit or '').upper()}|{' '.join((name or '').split()).lower()}"
                have = {key_of(r.get("unit"), r.get("name")): r
                        for r in residents if r.get("kind") != "role"}
                seen, any_line = set(), False
                for line in body["bulk"].splitlines():
                    parts = [s.strip() for s in line.split(",")]
                    if len(parts) >= 2 and parts[0] and parts[1]:
                        any_line = True
                        k = key_of(parts[0], parts[1])
                        if k in seen: continue
                        seen.add(k)
                        ex = have.get(k)
                        if ex:
                            skipped += 1
                            if ex.get("status") != "Active": disabled += 1
                            touched = False
                            email = parts[2] if len(parts) > 2 else ""
                            tenure = tenure_of(parts[3] if len(parts) > 3 else "")
                            if email and not ex.get("email"): ex["email"] = email; touched = True
                            if tenure and not ex.get("tenure"): ex["tenure"] = tenure; touched = True
                            if touched:
                                updated.append(ex)
                                log_change(self._role(), "resident", ex["id"], label_of(ex), "Filled from a paste",
                                           {k: ["", ex[k]] for k in ("email", "tenure") if ex.get(k) and k in ("email", "tenure")})
                            continue
                        nid += 1
                        made.append(dict(id=nid, kind="resident", unit=parts[0].upper(), name=parts[1],
                                         email=parts[2] if len(parts) > 2 else "", code=make_code(),
                                         tenure=tenure_of(parts[3] if len(parts) > 3 else "") or None,
                                         epoch=1, status="Active", ends=None, created=now_iso()))
                if not any_line:
                    return self._json({"error": "No lines matched. Each line: unit, name, email, owner or tenant (the last two optional)."}, 400)
            else:
                kind = "role" if body.get("kind") == "role" else "resident"
                name = (body.get("name") or "").strip()
                unit = "" if kind == "role" else (body.get("unit") or "").strip().upper()
                if not name: return self._json({"error": "A name is needed."}, 400)
                if kind == "resident" and not unit: return self._json({"error": "A unit is needed for a resident."}, 400)
                nid += 1
                made.append(dict(id=nid, kind=kind, unit=unit or None, name=name,
                                 email=(body.get("email") or "").strip(), code=make_code(),
                                 tenure=tenure_of(body.get("tenure")) or None,
                                 epoch=1, status="Active", ends=(body.get("ends") or "").strip() or None,
                                 created=now_iso()))
            residents += made; save_store("residents", residents)
            for r in made:
                log_change(self._role(), "resident", r["id"], label_of(r),
                           "Added from a paste" if isinstance(body.get("bulk"), str) else "Added", resident_diff(None, r))
            return self._json({"residents": [shape_resident(r) for r in made],
                               "updated": [shape_resident(r) for r in updated],
                               "skipped": skipped, "disabled": disabled}, 201)
        if p.path == "/api/rsvps":
            body = self._body_json()
            residents = load_store("residents", [])
            resident = next((r for r in residents if r["id"] == int(body.get("resident_id") or 0)
                             and r["status"] == "Active"), None)
            if not resident: return self._json({"error": "No such active person."}, 400)
            key = str(body.get("event_key") or "")
            e = live_event(key)
            if not e: return self._json({"error": "That event is not on the live calendar."}, 400)
            if e.get("RSVP") == "Partner email":
                return self._json({"error": f"RSVPs for {e['Title']} go to the host's team by email ({e.get('Partner') or 'see the event page'}), not through this site."}, 400)
            if e.get("RSVP") not in TYPE_OF:
                return self._json({"error": f"{label_of(resident)} is always welcome: {e['Title']} is drop-in, no RSVP needed."}, 400)
            rsvp_type = TYPE_OF[e["RSVP"]]
            # Staff seat up to six, the fulfillment of the contact chip.
            try: count = max(1, min(6, int(body.get("count") or 1)))
            except ValueError: count = 1
            names = str(body.get("names") or "").strip()[:120]
            brings = str(body.get("brings") or "").strip()[:80] if e.get("Potluck") else ""
            cat_in = str(body.get("brings_cat") or "").strip().lower()
            brings_cat = cat_in if brings and cat_in in dict(DISH_CATS) else ""
            rsvps = load_store("rsvps", [])
            cap = int(e["Capacity"]) if e.get("Capacity") else None
            status = "Confirmed"
            if cap and rsvp_type != "guest":
                waiting = sum(1 for r in rsvps if r["event_key"] == key
                              and r["status"] == "Waitlist" and r["resident_id"] != resident["id"])
                if seats_taken(key, resident["id"]) + count > cap or waiting:
                    status = "Waitlist"
            mine = next((r for r in rsvps if r["resident_id"] == resident["id"] and r["event_key"] == key), None)
            if mine:
                if mine["status"] == "Cancelled": mine["created"] = now_iso()
                mine.update(rsvp_type=rsvp_type, count=count, names=names, status=status,
                            brings_cat=brings_cat or None, brings=brings or None,
                            updated=now_iso(), updated_by=f"{self._role()}@local.dev")
                row = mine
            else:
                row = dict(id=max([r["id"] for r in rsvps] or [0]) + 1, resident_id=resident["id"],
                           event_key=key, event_date=e["Date"], event_title=e["Title"],
                           rsvp_type=rsvp_type, count=count, names=names, status=status,
                           brings_cat=brings_cat or None, brings=brings or None,
                           created=now_iso(), updated=now_iso(), updated_by=f"{self._role()}@local.dev")
                rsvps.append(row)
            save_store("rsvps", rsvps)
            dev_notify(f"RSVP (staff) · {label_of(resident)} · {e['Title']}",
                       [f"{self._role()}@local.dev entered an RSVP: {e['Title']}, {e['Date']}.",
                        f"Party of {count} · standing {status}."])
            return self._json({"rsvp": dict(row, name=resident["name"], unit=resident.get("unit") or "",
                                            email=resident.get("email") or "")}, 201)
        if p.path == "/api/bookings":
            b = self._body_json()
            space = (b.get("space") or "").strip(); date = (b.get("date") or "").strip()
            if not space or not re.match(r"^\d{4}-\d{2}-\d{2}$", date):
                return self._json({"error": "A space and a date are needed."}, 400)
            bookings = load_store("bookings", [])
            cap = None
            if b.get("guest_cap"):
                try: cap = max(1, min(1000, int(b["guest_cap"])))
                except (TypeError, ValueError): cap = None
            slug = re.sub(r"^-+|-+$", "", re.sub(r"[^a-z0-9]+", "-", (b.get("reg_slug") or "").lower().strip()))[:60]
            if slug:
                if len(slug) < 3: return self._json({"error": "A custom address needs at least three characters."}, 400)
                if any(x.get("reg_slug") == slug for x in bookings):
                    return self._json({"error": f"The address /register/{slug} is already taken by another reservation."}, 400)
            row = dict(id=max([x["id"] for x in bookings] or [0]) + 1, space=space, date=date,
                       start=(b.get("start") or "").strip(), end_time=(b.get("end") or "").strip(),
                       start24=to24(b.get("start")), note=(b.get("note") or "").strip(), created=now_iso(),
                       event_name=(b.get("event_name") or "").strip() or None,
                       host=(b.get("host") or "").strip() or None,
                       details=(b.get("details") or "").strip()[:4000] or None,
                       reg_token="".join(secrets.choice("abcdefghjkmnpqrstuvwxyz23456789") for _ in range(20)),
                       reg_open=0, guest_cap=cap, reg_slug=slug or None,
                       event_key=(b.get("event_key") or "").strip() or None)
            bookings.append(row); save_store("bookings", bookings)
            return self._json({"booking": dict(row, guest_parties=0, guest_heads=0, guest_arrived=0)}, 201)
        if p.path.startswith("/api/inventory"):
            return dev_inventory.handle(self, "POST", p, dict(load_store=load_store, save_store=save_store,
                                        notify=dev_notify, now_iso=now_iso, recipients=inventory_recipients))
        if p.path == "/api/pages":
            if self._role() == "desk": return self._json({"error": "forbidden"}, 403)
            b = self._body_json()
            title = (str(b.get("title") or "")).strip()[:120]
            slug = clean_slug(b.get("slug") or title)
            if not title: return self._json({"error": "Give the page a title."}, 400)
            if len(slug) < 3: return self._json({"error": "The address needs at least three characters."}, 400)
            if slug in RESERVED_SLUGS:
                return self._json({"error": f"/{slug} already belongs to the site itself; pick another address."}, 400)
            pages = load_store("pages", [])
            if any(x.get("slug") == slug for x in pages):
                return self._json({"error": f"The address /{slug} is already taken by another page."}, 400)
            row = dict(id=max([x["id"] for x in pages] or [0]) + 1, title=title, slug=slug,
                       eyebrow=(str(b.get("eyebrow") or "")).strip()[:160] or None,
                       lede=(str(b.get("lede") or "")).strip()[:600] or None,
                       blocks=clean_blocks(b.get("blocks")), status="Draft", draft_json=None,
                       created=now_iso(), updated=now_iso(), updated_by=f"{self._role()}@local.dev")
            pages.append(row); save_store("pages", pages)
            return self._json({"page": row}, 201)
        if p.path == "/api/guests":
            b = self._body_json()
            name = (b.get("name") or "").strip()[:80]
            bid = int(b.get("booking_id") or 0)
            if not name or not bid: return self._json({"error": "A booking and a name are needed."}, 400)
            guests = load_store("guests", [])
            who = f"{self._role()}@local.dev"
            row = dict(id=max([g["id"] for g in guests] or [0]) + 1, booking_id=bid, name=name,
                       plus_one=(b.get("plus_one") or "").strip()[:80] or None,
                       created=now_iso(), arrived=None, updated=now_iso(), updated_by=who)
            guests.append(row); save_store("guests", guests)
            bk = next((x for x in load_store("bookings", []) if x["id"] == bid), None)
            ev_name = (bk or {}).get("event_name") or "private event"
            dev_notify(f"Guest added (staff) · {name}{' +1' if row['plus_one'] else ''} · {ev_name}",
                       [f"{who} added a guest at the desk: {ev_name}, {(bk or {}).get('date') or ''}.",
                        f"{name}{' and ' + row['plus_one'] if row['plus_one'] else ''}."])
            return self._json({"guest": row}, 201)
        if p.path.startswith("/api/"):
            return self._json({"error": "not found"}, 404)
        if p.path.startswith("/register/"):
            token = p.path[len("/register/"):].lower()
            b = next((x for x in load_store("bookings", [])
                      if x.get("reg_token") == token or x.get("reg_slug") == token), None)
            if not b: return self._redirect("/")
            form = self._body_form()
            name = (form.get("name") or "").strip()[:80]
            email = (form.get("email") or "").strip()[:120]
            plus = (form.get("plus") or "").strip()[:80]
            source = clean_source(form.get("from")) or None
            if reg_state(b) or not name or not re.match(r".+@.+\..+", email):
                return self._redirect(f"/register/{token}")
            wanting = 2 if plus else 1
            waitlisted = bool(b.get("guest_cap") and guest_heads(b["id"]) + wanting > int(b["guest_cap"]))
            cookie = None
            if not (form.get("website") or "").strip():   # the honeypot stays empty for people
                guests = load_store("guests", [])
                gid = max([g["id"] for g in guests] or [0]) + 1
                guests.append(dict(id=gid, booking_id=b["id"],
                                   name=name, plus_one=plus or None, created=now_iso(), arrived=None,
                                   email=email, status="Waitlist" if waitlisted else None,
                                   updated=now_iso(), updated_by="guest", source=source))
                save_store("guests", guests)
                cookie = f"r181g={b['id']}.{gid}.dev; Max-Age=10368000; Path=/register; HttpOnly; SameSite=Lax"
                dev_notify(f"Guest registration · {name}{' +1' if plus else ''} · {b.get('event_name') or 'private event'}",
                           [f"{name}{' and ' + plus if plus else ''} registered, {b['date']}.", f"Email: {email}",
                            "Standing: WAITLIST." if waitlisted else "Standing: confirmed."])
            from urllib.parse import quote as _q
            self_body = (f"{name}{' and ' + plus if plus else ''}, {'on the waitlist' if waitlisted else 'registered'} "
                         f"for {b.get('event_name') or 'a private event'} on {b['date']}.\n\nOn the day, come to the 181 Fremont "
                         "lobby and give the event name.\n\nPlans changed? Write to the front desk at concierge@181sf.com.")
            self_link = (f'<br><br><a href="mailto:{esc(email)}?subject='
                         f'{_q("Your registration: " + (b.get("event_name") or "private event"))}&body={_q(self_body)}"'
                         ' style="font-weight:600">Email yourself this confirmation</a>, and coming back to the'
                         " invitation page any time will show it too.")
            tpl = template("done")
            if waitlisted:
                body = fill(cut(tpl, "LINK", None), dict(
                    HEAD="You&rsquo;re on the waitlist",
                    SUB=f"{esc(name)}{' and ' + esc(plus) if plus else ''}, on the waitlist for {esc(b.get('event_name') or 'the event')}. "
                        f"The list is full at the moment; if seats open, you&rsquo;ll hear at {esc(email)}." + self_link))
                return self._html(shell_page("On the waitlist", body, None), cookie=cookie)
            body = fill(cut(tpl, "LINK", None), dict(
                HEAD="You&rsquo;re on the list",
                SUB=f"{esc(name)}{' and ' + esc(plus) if plus else ''}, registered for {esc(b.get('event_name') or 'the event')}. "
                    "On the day, come to the 181 Fremont lobby and give the event name; the front desk will be expecting you." + self_link))
            return self._html(shell_page("Registered", body, None), cookie=cookie)

        # ---- resident forms
        if p.path == "/signin":
            form = self._body_form()
            to = form.get("to")
            if too_many_attempts(ip):
                return self._html(signin_page(to, "Quite a few tries in a row. Please pause a few minutes, then try again.", 429))
            resident = find_by_code(form.get("code"))
            if not resident:
                ATTEMPTS.append((ip, time.time()))
                return self._html(signin_page(to, "That code didn&rsquo;t match. Check the card, or ask the front desk for a fresh one."))
            return self._redirect(safe_return(to), cookie=session_cookie(issue_session(resident)))
        if p.path == "/signout":
            return self._redirect("/", cookie=session_cookie(""))
        if p.path == "/notes":
            # Mirrors functions/notes.js POST: pin, hand, unhand, remove.
            if not me or not notes_board_open(): return self._redirect("/notes")
            form = self._body_form()
            kind = form.get("kind") or ""
            sweep_notes()
            if kind == "post":
                body = " ".join((form.get("body") or "").split())[:240]
                if not body: return self._redirect("/notes")
                if re.search(r"(https?://|www\.)", body, re.I):
                    return self._html(done_page(me, "Plain words only",
                        "Notes keep to plain words, no links, so the board stays what it is. Say it in a sentence and pin it again.",
                        "/notes", "Back to the board"))
                notes = load_store("notes", [])
                _cut = notes_cutoff()
                if sum(1 for n in notes if n["resident_id"] == me["id"]
                       and n["created"] >= _cut and not n.get("deleted_at")) >= 2:
                    return self._html(done_page(me, "Two notes at a time",
                        "The board keeps to two notes per person, so everyone&rsquo;s fits. Take one of yours down and pin the new one.",
                        "/notes", "Back to the board"))
                notes.append(dict(id=max([n["id"] for n in notes] or [0]) + 1,
                                  resident_id=me["id"], body=body, created=now_iso(),
                                  asks=bool(form.get("asks"))))
                save_store("notes", notes)
                return self._redirect("/notes")
            try: nid = int(form.get("note") or "")
            except ValueError: return self._redirect("/notes")
            notes = load_store("notes", [])
            note = next((n for n in notes if n["id"] == nid), None)
            if not note: return self._redirect("/notes")
            hands = load_store("hands", [])
            if kind == "hand" and note["resident_id"] != me["id"] and note.get("asks", True) \
                    and not note.get("deleted_at") and note["created"] >= notes_cutoff():
                if not any(h["note_id"] == nid and h["resident_id"] == me["id"] for h in hands):
                    hands.append(dict(id=max([h["id"] for h in hands] or [0]) + 1,
                                      note_id=nid, resident_id=me["id"], created=now_iso()))
                    save_store("hands", hands)
            elif kind == "unhand":
                save_store("hands", [h for h in hands if not (h["note_id"] == nid and h["resident_id"] == me["id"])])
            elif kind == "remove" and note["resident_id"] == me["id"]:
                note["deleted_at"] = now_iso(); note["deleted_by"] = "resident"
                save_store("notes", notes)
            return self._redirect("/notes")
        if p.path == "/message":
            form = self._body_form()
            topics = ["Share an idea", "Plan an event with us", "Something else"]
            fields = dict(topic=form.get("Topic") if form.get("Topic") in topics else topics[2],
                          body=(form.get("Message") or "").strip()[:4000],
                          name=(form.get("Name") or "").strip()[:80],
                          email=(form.get("Email") or "").strip()[:120])
            if not fields["body"]: return self._redirect("/")
            cookie = None
            if not me:
                typed = form.get("code")
                tpl = template("msgstep")
                def step(error):
                    b = cut(tpl, "ERROR", fill(inner(tpl, "ERROR"), dict(ERROR=error)) if error else None)
                    b = fill(b, dict(TOPIC=esc(fields["topic"]), BODY=esc(fields["body"]),
                                     NAME=esc(fields["name"]), EMAIL=esc(fields["email"])))
                    return shell_page("One more step", b, None)
                if not typed: return self._html(step(None))
                if too_many_attempts(ip):
                    return self._html(step("Quite a few tries in a row. Please pause a few minutes, then try again."))
                found = find_by_code(typed)
                if not found:
                    ATTEMPTS.append((ip, time.time()))
                    return self._html(step("That code didn&rsquo;t match. Check the card, or ask the front desk for a fresh one."))
                me = found; cookie = session_cookie(issue_session(found))
            msgs = load_store("messages", [])
            msgs.append(dict(id=max([m["id"] for m in msgs] or [0]) + 1, resident_id=me["id"],
                             unit=me.get("unit") or "", sender=label_of(me), topic=fields["topic"],
                             body=fields["body"], name=fields["name"], email=fields["email"],
                             state="New", replied=None, created=now_iso()))
            save_store("messages", msgs)
            return self._html(done_page(me, "Received",
                "Your note is with Resident Experiences, and we will get back to you within one business day.",
                "/", "Back to the calendar"), cookie=cookie)
        if p.path.startswith("/rsvp/"):
            key = p.path[len("/rsvp/"):]
            e = live_event(key)
            if not e or e["RSVP"] not in TYPE_OF: return self._redirect("/")
            if not me: return self._redirect(f"/rsvp/{key}")
            if e["Date"] < today(): return self._redirect(f"/rsvp/{key}")
            if e.get("Teaser") or (e["Date"] > detail_end() and not e.get("Announce")): return self._redirect(f"/rsvp/{key}")
            rsvp_type = TYPE_OF[e["RSVP"]]
            form = self._body_form()
            rsvps = load_store("rsvps", [])
            mine = next((r for r in rsvps if r["resident_id"] == me["id"] and r["event_key"] == key), None)
            if form.get("action") == "cancel":
                if mine:
                    mine["status"] = "Cancelled"; mine["updated"] = now_iso(); mine["updated_by"] = "resident"; save_store("rsvps", rsvps)
                    dev_notify(f"RSVP cancelled · {label_of(me)} · {e['Title']}",
                               [f"{label_of(me)} cancelled on the site: {e['Title']}, {e['Date']}."])
                return self._html(done_page(me, "Cancelled",
                    "You&rsquo;re off the list for this one, and always welcome to change your mind while there&rsquo;s room.",
                    "/my", "My RSVPs"))
            if (form.get("count") or "") == "contact":
                return self._html(done_page(me, "Let&rsquo;s arrange it together",
                    "For a larger party, send us a note from the Message page, or a word at the front desk does it. Nothing is booked or changed yet.",
                    "/message", "Message Resident Experiences"))
            try: count = max(1, min(party_max(e), int(form.get("count"))))
            except (TypeError, ValueError):
                # No chip chosen keeps the party as it stands, so a staff-seated
                # party above three never quietly shrinks on an untouched save.
                count = mine["count"] if mine and mine["status"] != "Cancelled" else 1
            names = (form.get("names") or "").strip()[:120]
            cat_in = (form.get("brings_cat") or "").strip().lower()
            brings_cat = cat_in if e.get("Potluck") and cat_in in dict(DISH_CATS) else None
            brings = (form.get("brings") or "").strip()[:80] if e.get("Potluck") else ""
            cap = int(e["Capacity"]) if e.get("Capacity") else None
            # Mirrors the Cloudflare rules exactly: a confirmed party never
            # forfeits seats by editing, growing must fit or nothing changes,
            # the queue is honored while anyone waits, and after the close date
            # fresh RSVPs become waitlist requests for staff to answer.
            held = mine if mine and mine["status"] == "Confirmed" else None
            closed = rsvp_closed(e)
            if closed and held and count > held["count"]:
                n = held["count"]
                return self._html(done_page(me, "RSVPs have closed",
                    f"Your {'seat stands' if n == 1 else str(n) + ' seats stand'} exactly as they were. {closed_line(e, 'RSVPs')}, so a larger party takes a word to Resident Experiences: send us a Message or ask the front desk, and we&rsquo;ll try.",
                    "/my", "My RSVPs"))
            status = "Confirmed"
            if closed and not held:
                status = "Waitlist"
            if cap and rsvp_type != "guest":
                if held and count <= held["count"]:
                    status = "Confirmed"
                elif held:
                    if seats_taken(key, me["id"]) + count > cap:
                        seats = "your seat" if held["count"] == 1 else f"your {held['count']} seats"
                        return self._html(done_page(me, "Not enough room to grow",
                            f"There isn&rsquo;t space for the larger party at the moment, so nothing has changed: you still hold {seats}. "
                            "Ask Resident Experiences about the difference; sometimes room opens up.",
                            "/my", "My RSVPs"))
                else:
                    waiting = sum(1 for r in rsvps if r["event_key"] == key
                                  and r["status"] == "Waitlist" and r["resident_id"] != me["id"])
                    if seats_taken(key, me["id"]) + count > cap or waiting:
                        status = "Waitlist"
            if mine:
                if mine["status"] == "Cancelled":
                    mine["created"] = now_iso()   # a revived RSVP queues from now
                mine.update(rsvp_type=rsvp_type, count=count, names=names, status=status,
                            brings_cat=brings_cat, brings=brings or None,
                            updated=now_iso(), updated_by="resident")
            else:
                rsvps.append(dict(id=max([r["id"] for r in rsvps] or [0]) + 1, resident_id=me["id"],
                                  event_key=key, event_date=e["Date"], event_title=e["Title"],
                                  rsvp_type=rsvp_type, count=count, names=names, status=status,
                                  brings_cat=brings_cat, brings=brings or None,
                                  created=now_iso(), updated=now_iso(), updated_by="resident"))
            if status == "Confirmed" and cap and rsvp_type != "guest":
                total = sum(r["count"] for r in rsvps if r["event_key"] == key and r["status"] == "Confirmed")
                if total > cap:   # two racers can pass the check; step back onto the waitlist
                    row = mine or rsvps[-1]
                    row["status"] = status = "Waitlist"
            save_store("rsvps", rsvps)
            dev_notify(f"RSVP · {label_of(me)} · {e['Title']}",
                       [f"{label_of(me)} RSVPed on the site: {e['Title']}, {e['Date']}.",
                        f"Party of {count}." if rsvp_type != "guest" else f"Outside guests: {count}.",
                        f"Standing: {status}."])
            if status == "Waitlist":
                if closed:
                    return self._html(done_page(me, "Your request is in",
                        f"{closed_line(e, 'RSVPs')}, so this went to Resident Experiences as a request rather than a booking. We&rsquo;ll reach out with a yes or a no.",
                        "/my", "My RSVPs"))
                return self._html(done_page(me, "You&rsquo;re on the waitlist",
                    "Every seat is spoken for at the moment. You hold a place in the order requests arrived, and Resident Experiences will reach out if one opens.",
                    "/my", "My RSVPs"))
            if rsvp_type == "guest":
                sub = "Your guest is registered. We&rsquo;ll pour and plate for one more." if count == 1 \
                    else f"Your {count} guests are registered. We&rsquo;ll pour and plate for them."
            elif rsvp_type == "paid":
                sub = "Your seats are requested. Resident Experiences confirms them in the order requests arrive, and payment is arranged with your confirmation."
            else:
                sub = "You&rsquo;re on the list, and it now appears under My RSVPs, where you can change or cancel anytime."
            return self._html(done_page(me, "Request received" if rsvp_type == "paid" else "You&rsquo;re in",
                                        sub, "/my", "My RSVPs", 200, cal_box(me, key)))
        return self._json({"error": "not found"}, 404)

    # ------------------------------------------------------------ PUT
    def do_PUT(self):
        p = urlparse(self.path)
        parts = p.path.split("/")
        if p.path.startswith("/api/") and self._role() == "none": return self._json({"error": "This part of the admin is not available to this account."}, 403)
        # The Black Book: four acts on one place, mirroring functions/api/guide/[id].js.
        if p.path.startswith("/api/guide/"):
            pid = p.path.rsplit("/", 1)[1].lower()
            if not re.fullmatch(r"[a-z0-9-]{1,80}", pid): return self._json({"error": "Unknown place."}, 400)
            b = self._body_json()
            fields = ["name", "cuisines", "neighborhood", "address", "phone", "website", "email", "book_how", "book_url",
                      "price", "michelin", "description", "hours_note", "desk_note", "latlon"] + ["hours_" + d for d in "mon tue wed thu fri sat sun".split()]
            limit = dict(description=700, desk_note=400, hours_note=300, book_url=400, website=300)
            clip = lambda v, n: str("" if v is None else v).strip()[:n]
            by, at = f"{self._role()}@local.dev", now_iso()
            notes = load_store("guide", {})
            row = dict(connected=False, contact="", phone="", note="", updated="", updated_by="", verified_at="", verified_by="", edits={}, removed="", removed_by="")
            row.update(notes.get(pid) or {})
            logs = []
            act = b.get("action")
            props = load_store("guide_props", [])
            def seen():
                for o in props:
                    if o["place"] == pid and o["status"] == "open" and o["field"].startswith("_") and o["field"] != "_add":
                        o.update(status="seen", settled_at=at, settled_by=by)
                save_store("guide_props", props)
            if act == "seen":
                seen(); logs.append(("Website notice seen", None))
            elif act == "restore":
                if not row.get("removed"): return self._json({"error": "That place is in the book."}, 400)
                row["removed"] = ""; row["removed_by"] = ""; logs.append(("Restored to the book", None))
            elif act == "settle":
                waiting = [o for o in props if o["place"] == pid and o["status"] == "open" and (not o["field"].startswith("_") or o["field"] == "_add")]
                if not waiting: return self._json({"error": "Nothing is waiting on that place."}, 400)
                sysl = load_store("guide_sys", {}); ch = {}
                for o in waiting:
                    if b.get("take") and o["field"] != "_add":
                        sysl.setdefault(pid, {})[o["field"]] = dict(v=o.get("now") or "", at=at); row["edits"].pop(o["field"], None)
                    o.update(status="taken" if b.get("take") else "kept", settled_at=at, settled_by=by)
                    if o["field"] != "_add": ch[o["field"]] = [o.get("was") or "", o.get("now") or ""]
                save_store("guide_sys", sysl); save_store("guide_props", props)
                if any(o["field"] == "_add" for o in waiting): return self._json({"ok": True})
                logs.append(("Took what the weekly check found" if b.get("take") else "Kept the card over the weekly check", ch))
                if b.get("take"): row["updated"] = at; row["updated_by"] = by
            if act in ("seen", "restore", "settle"):
                pass
            elif act == "connection":
                nxt = dict(connected=bool(b.get("connected")), contact=clip(b.get("contact"), 80), phone=clip(b.get("phone"), 40), note=clip(b.get("note"), 240))
                if not nxt["connected"]: nxt["contact"] = nxt["phone"] = ""
                say = lambda r: ("Yes" if r["connected"] else "No") + (", " + r["contact"] if r["contact"] else "") + (", " + r["phone"] if r["phone"] else "")
                ch = {}
                if say(row) != say(nxt): ch["connection"] = [say(row), say(nxt)]
                if row["note"] != nxt["note"]: ch["connection_note"] = [row["note"], nxt["note"]]
                row.update(nxt)
                if ch: logs.append(("Connection saved", ch))
            elif act == "edit":
                ch = {}
                for f in fields:
                    e = (b.get("edits") or {}).get(f)
                    if not e: continue
                    v, base = clip(e.get("v"), limit.get(f, 200)), clip(e.get("base"), limit.get(f, 200))
                    if f == "latlon" and not re.fullmatch(r"-?\d{1,3}\.\d+,-?\d{1,3}\.\d+", v): continue
                    before = row["edits"][f]["v"] if f in row["edits"] else base
                    if v == before: continue
                    if v == base: row["edits"].pop(f, None)
                    else: row["edits"][f] = dict(v=v, base=base)
                    ch[f] = [before, v]
                if ch: logs.append(("Edited", ch)); row["updated"] = at; row["updated_by"] = by
                if b.get("verify"): row["verified_at"] = at; row["verified_by"] = by; logs.append(("Verified by phone", None)); seen()
                if not logs: return self._json({"ok": True, "note": row if pid in notes else None, "unchanged": True})
            elif act == "verify":
                row["verified_at"] = at; row["verified_by"] = by; logs.append(("Verified by phone", None)); seen()
            elif act == "resolve":
                f = str(b.get("field") or ""); e = row["edits"].get(f)
                if f not in fields or not e: return self._json({"error": "Nothing to settle on that field."}, 400)
                base = clip(b.get("base"), limit.get(f, 200))
                if b.get("take"): row["edits"].pop(f); logs.append(("Took the weekly check's value", {f: [e["v"], base]}))
                else: e["base"] = base; logs.append(("Kept the team's entry over the weekly check", {f: [base, e["v"]]}))
            else:
                return self._json({"error": "Unknown action."}, 400)
            notes[pid] = row; save_store("guide", notes)
            for action, changes in logs: log_change(self._role(), "guide", None, pid, action, changes)
            return self._json({"ok": True, "note": row,
                               "logged": [dict(place=pid, at=at, who=by, action=a, changes=c) for a, c in logs]})
        if p.path == "/api/settings":
            if self._role() == "desk": return self._json({"error": "forbidden"}, 403)
            body = self._body_json()
            # Only the keys sent are written, so saving one list never
            # disturbs the window dials, and the other way round.
            try:
                stored = json.load(open(os.path.join(HERE, "settings_live.json"), encoding="utf-8"))
            except Exception:
                stored = {}
            if "detail_weeks" in body:
                stored["detail_weeks"] = min(12, max(1, int(body.get("detail_weeks") or 8)))
            if "horizon_months" in body:
                stored["horizon_months"] = min(4, max(1, int(body.get("horizon_months") or 4)))
            for k in LIST_DEFAULTS:
                if k in body:
                    stored[k] = clean_list(body[k], k)
            if "notes_open" in body:
                stored["notes_open"] = "1" if body["notes_open"] else "0"
            if "inv_recipients" in body:
                stored["inv_recipients"] = clean_emails(body["inv_recipients"])
            if isinstance(body.get("coded"), dict):
                for slug, st in body["coded"].items():
                    if re.match(r"^[a-z0-9-]{3,40}$", str(slug)) and st in ("Published", "Unpublished", "Archived"):
                        stored["page_" + slug] = st
            json.dump(stored, open(os.path.join(HERE, "settings_live.json"), "w", encoding="utf-8"),
                      ensure_ascii=False)
            return self._json(load_all_settings())
        if p.path.startswith("/api/assets/") and len(parts) == 5 and parts[4] in ASSET_KINDS:
            if self._role() == "desk": return self._json({"error": "forbidden"}, 403)
            os.makedirs(ASSET_DIR, exist_ok=True)
            n = int(self.headers.get("content-length") or 0)
            data = self.rfile.read(n)
            open(os.path.join(ASSET_DIR, f"{parts[3]}__{parts[4]}"), "wb").write(data)
            from urllib.parse import unquote
            filename = unquote(self.headers.get("x-filename") or "file")[:160]
            rows = load_store("assets", [])
            row = next((a for a in rows if a["stem"] == parts[3] and a["kind"] == parts[4]), None)
            if not row:
                row = dict(id=max([a.get("id", 0) for a in rows] or [0]) + 1, stem=parts[3], kind=parts[4], canva=None)
                rows.append(row)
            row.update(filename=filename, size=n, type=self.headers.get("content-type") or "application/octet-stream",
                       uploaded=now_iso())
            save_store("assets", rows)
            return self._json({"asset": row}, 201)
        return self._json({"error": "not found"}, 404)

    # ------------------------------------------------------------ PATCH
    def do_PATCH(self):
        p = urlparse(self.path)
        if self._bar(p, "PATCH"): return
        if p.path.startswith("/api/") and self._role() == "none": return self._json({"error": "This part of the admin is not available to this account."}, 403)
        if p.path.startswith("/api/events/"):
            if self._role() == "desk": return self._json({"error": "forbidden"}, 403)
            rid = p.path.rsplit("/", 1)[1]; events = load_events(); body = self._body_json()
            for e in events:
                if e["id"] == rid:
                    # {__draft: {...}} stores a working copy beside the row; the
                    # published fields and the resident site stay untouched.
                    if "__draft" in body:
                        e["Draft"] = body["__draft"] or None
                        save_store("events", events)
                        log_history(self._role(), rid, "Draft saved" if e["Draft"] else "Draft discarded")
                        return self._json(e)
                    before = dict(e)
                    old_key = f"{e.get('Date')}_{e.get('Slug')}"; old_title = e.get("Title")
                    # One event, one entry a day; mirrors functions/api/events/[id].js.
                    to_date, to_slug = body.get("Date", e.get("Date")), body.get("Slug", e.get("Slug"))
                    back = e.get("Status") == "Archived" and (body.get("Status", e.get("Status")) or "Draft") != "Archived"
                    if to_date and to_slug and (to_date != e.get("Date") or to_slug != e.get("Slug") or back) and any(
                            x["id"] != rid and x.get("Date") == to_date and x.get("Slug") == to_slug and (x.get("Status") or "Draft") != "Archived" for x in events):
                        return self._json({"error": "That day is already on the calendar for this event, so this copy stays in the Archive." if back
                                           else "That day already holds this event. Open that date to change it, or remove this one instead."}, 409)
                    e.update({k: v for k, v in body.items() if k != "id"})
                    e["Draft"] = None   # publishing or saving fields IS the apply
                    save_store("events", events)
                    new_key = f"{e.get('Date')}_{e.get('Slug')}"
                    if old_key != new_key or old_title != e.get("Title"):
                        rsvps = load_store("rsvps", [])
                        for r in rsvps:
                            if r["event_key"] == old_key:
                                r.update(event_key=new_key, event_date=e["Date"], event_title=e["Title"])
                        save_store("rsvps", rsvps)
                        # A tied Spaces reservation follows the move, as the
                        # functions runtime does, so its guest list stays true.
                        bks = load_store("bookings", [])
                        moved_bk = False
                        for b in bks:
                            if b.get("event_key") == old_key:
                                b["event_key"] = new_key; b["date"] = e["Date"]; moved_bk = True
                        if moved_bk: save_store("bookings", bks)
                    ch = field_changes(before, e)
                    if ch:
                        action = (f"Status: {before.get('Status') or 'Draft'} → {e.get('Status')}"
                                  if "Status" in ch else "Edited")
                        log_history(self._role(), rid, action, ch, {k: v for k, v in e.items() if k != "Draft"})
                    return self._json(e)
            return self._json({"error": "no such event"}, 404)
        if p.path.startswith("/api/residents/"):
            rid = p.path.rsplit("/", 1)[1]; body = self._body_json()
            residents = load_store("residents", [])
            for r in residents:
                if str(r["id"]) == rid:
                    before = dict(r)
                    if body.get("rotate"): r["code"] = make_code(); r["epoch"] += 1
                    if body.get("status") in ("Active", "Disabled"): r["status"] = body["status"]; r["epoch"] += 1
                    for f in ("name", "unit", "email", "ends"):
                        if f in body:
                            v = (str(body[f] or "")).strip()
                            r[f] = (v.upper() or None) if f == "unit" else (v or None)
                    if "tenure" in body:
                        r["tenure"] = tenure_of(body["tenure"]) or None
                    save_store("residents", residents)
                    changes = resident_diff(before, r)
                    action = ("Code rotated" if body.get("rotate") else "Disabled" if body.get("status") == "Disabled"
                              else "Restored" if body.get("status") == "Active" else "Edited")
                    if action != "Edited" or changes:
                        log_change(self._role(), "resident", r["id"], label_of(r), action, changes)
                    return self._json(shape_resident(r))
            return self._json({"error": "No such person"}, 404)
        parts = p.path.split("/")
        if p.path.startswith("/api/assets/") and len(parts) == 5 and parts[4] in ASSET_KINDS:
            body = self._body_json()
            url = str(body.get("canva") or "").strip()[:400]
            if url and not url.startswith("https://"):
                return self._json({"error": "A Canva link starts with https://"}, 400)
            rows = load_store("assets", [])
            row = next((a for a in rows if a["stem"] == parts[3] and a["kind"] == parts[4]), None)
            if not row:
                row = dict(id=max([a["id"] for a in rows] or [0]) + 1, stem=parts[3], kind=parts[4],
                           filename=None, size=None, type=None, uploaded=None)
                rows.append(row)
            row["canva"] = url or None
            save_store("assets", rows)
            return self._json({"asset": row})
        if p.path.startswith("/api/rsvps/"):
            rid = p.path.rsplit("/", 1)[1]; body = self._body_json()
            rsvps = load_store("rsvps", [])
            for r in rsvps:
                if str(r["id"]) == rid:
                    if "status" in body:
                        if body["status"] not in ("Confirmed", "Waitlist", "Cancelled"):
                            return self._json({"error": "Bad status"}, 400)
                        r["status"] = body["status"]
                    if "count" in body:
                        try: n = int(body["count"])
                        except (TypeError, ValueError): n = 0
                        if n < 1 or n > 6: return self._json({"error": "Party size runs 1 to 6."}, 400)
                        r["count"] = n
                    if "names" in body:
                        r["names"] = str(body["names"] or "").strip()[:120]
                    if "brings" in body or "brings_cat" in body:
                        brings = str(body.get("brings") or "").strip()[:80]
                        cat_in = str(body.get("brings_cat") or "").strip().lower()
                        r["brings_cat"] = cat_in if brings and cat_in in dict(DISH_CATS) else None
                        r["brings"] = brings or None
                    if "arrived" in body:
                        # Attendance mark, mirroring functions/api/rsvps/[id].js:
                        # None clears, 0-6 records how many of the party came.
                        if body["arrived"] is None:
                            r["arrived"] = None; r["arrived_at"] = None
                        else:
                            try: n = int(body["arrived"])
                            except (TypeError, ValueError): n = -1
                            if n < 0 or n > 6: return self._json({"error": "Arrived runs 0 to 6."}, 400)
                            r["arrived"] = n; r["arrived_at"] = now_iso()
                    if "door_note" in body:
                        r["door_note"] = str(body["door_note"] or "").strip()[:160]
                    r["updated"] = now_iso()
                    r["updated_by"] = f"{self._role()}@local.dev"
                    save_store("rsvps", rsvps)
                    # Door work stays quiet; real changes to the booking notify.
                    if any(k in body for k in ("status", "count", "names")):
                        dev_notify(f"RSVP {'cancelled' if r['status'] == 'Cancelled' else 'changed'} (staff) · {r['event_title']}",
                                   [f"{self._role()}@local.dev changed the RSVP: {r['event_title']}, {r['event_date']}.",
                                    f"Now: party of {r['count']} · standing {r['status']}."])
                    return self._json({"id": r["id"], "status": r["status"], "count": r["count"],
                                       "names": r.get("names") or "",
                                       "brings_cat": r.get("brings_cat") or "", "brings": r.get("brings") or "",
                                       "arrived": r.get("arrived"), "arrived_at": r.get("arrived_at") or "",
                                       "door_note": r.get("door_note") or ""})
            return self._json({"error": "No such RSVP"}, 404)
        if p.path.startswith("/api/inventory"):
            return dev_inventory.handle(self, "PATCH", p, dict(load_store=load_store, save_store=save_store,
                                        notify=dev_notify, now_iso=now_iso, recipients=inventory_recipients))
        if p.path.startswith("/api/pages/"):
            if self._role() == "desk": return self._json({"error": "forbidden"}, 403)
            pid = p.path.rsplit("/", 1)[1]; body = self._body_json()
            pages = load_store("pages", [])
            for pg in pages:
                if str(pg["id"]) == pid:
                    if "__draft" in body:
                        pg["draft_json"] = json.dumps(body["__draft"])[:60000] if body["__draft"] else None
                        pg["updated"] = now_iso(); pg["updated_by"] = f"{self._role()}@local.dev"
                        save_store("pages", pages)
                        return self._json({"page": pg})
                    if "title" in body:
                        t = (str(body["title"] or "")).strip()[:120]
                        if not t: return self._json({"error": "Give the page a title."}, 400)
                        pg["title"] = t
                    if "slug" in body:
                        slug = clean_slug(body["slug"])
                        if len(slug) < 3: return self._json({"error": "The address needs at least three characters."}, 400)
                        if slug in RESERVED_SLUGS:
                            return self._json({"error": f"/{slug} already belongs to the site itself; pick another address."}, 400)
                        if any(x.get("slug") == slug and x["id"] != pg["id"] for x in pages):
                            return self._json({"error": f"The address /{slug} is already taken by another page."}, 400)
                        pg["slug"] = slug
                    if "eyebrow" in body: pg["eyebrow"] = (str(body["eyebrow"] or "")).strip()[:160] or None
                    if "lede" in body: pg["lede"] = (str(body["lede"] or "")).strip()[:600] or None
                    if "blocks" in body: pg["blocks"] = clean_blocks(body["blocks"])
                    if "status" in body:
                        if body["status"] not in ("Draft", "Published", "Unpublished", "Archived"):
                            return self._json({"error": "Bad status"}, 400)
                        pg["status"] = body["status"]
                    pg["draft_json"] = None
                    pg["updated"] = now_iso(); pg["updated_by"] = f"{self._role()}@local.dev"
                    save_store("pages", pages)
                    return self._json({"page": pg})
            return self._json({"error": "No such page"}, 404)
        if p.path.startswith("/api/bookings/"):
            bid = p.path.rsplit("/", 1)[1]; body = self._body_json()
            bookings = load_store("bookings", [])
            for b in bookings:
                if str(b["id"]) == bid:
                    if "space" in body:
                        v = (str(body["space"] or "")).strip()
                        if not v: return self._json({"error": "A space is needed."}, 400)
                        b["space"] = v
                    if "date" in body:
                        v = (str(body["date"] or "")).strip()
                        if not re.match(r"^\d{4}-\d{2}-\d{2}$", v):
                            return self._json({"error": "Dates read as YYYY-MM-DD."}, 400)
                        b["date"] = v
                    if "start" in body:
                        v = (str(body["start"] or "")).strip()
                        b["start"] = v; b["start24"] = to24(v)
                    if "end" in body: b["end_time"] = (str(body["end"] or "")).strip()
                    if "reg_open" in body: b["reg_open"] = 1 if body["reg_open"] else 0
                    for f in ("event_name", "host", "note", "details", "event_key"):
                        if f in body: b[f] = (str(body[f] or "")).strip() or None
                    if "guest_cap" in body:
                        try: b["guest_cap"] = max(1, min(1000, int(body["guest_cap"]))) if body["guest_cap"] else None
                        except (TypeError, ValueError): b["guest_cap"] = None
                    if "reg_slug" in body:
                        slug = re.sub(r"^-+|-+$", "", re.sub(r"[^a-z0-9]+", "-", (str(body["reg_slug"] or "")).lower().strip()))[:60]
                        if slug:
                            if len(slug) < 3: return self._json({"error": "A custom address needs at least three characters."}, 400)
                            if any(x.get("reg_slug") == slug and x["id"] != b["id"] for x in bookings):
                                return self._json({"error": f"The address /register/{slug} is already taken by another reservation."}, 400)
                        b["reg_slug"] = slug or None
                    save_store("bookings", bookings)
                    return self._json({"booking": b})
            return self._json({"error": "No such reservation"}, 404)
        if p.path.startswith("/api/notes/"):
            # Restore a taken-down note; it keeps its original fade date.
            nid = p.path.rsplit("/", 1)[1]; body = self._body_json()
            if not body.get("restore"): return self._json({"error": "Nothing to change"}, 400)
            notes = load_store("notes", [])
            for n in notes:
                if str(n["id"]) == nid and n.get("deleted_at"):
                    n["deleted_at"] = None; n["deleted_by"] = None
                    n["restored_at"] = now_iso(); n["restored_by"] = f"{self._role()}@local.dev"
                    save_store("notes", notes)
                    return self._json({"ok": True})
            return self._json({"error": "No such note, or it is not down."}, 404)
        if p.path.startswith("/api/guests/"):
            gid = p.path.rsplit("/", 1)[1]; body = self._body_json()
            guests = load_store("guests", [])
            for g in guests:
                if str(g["id"]) == gid:
                    # Mirrors functions/api/guests/[id].js: arrived plus the
                    # desk's corrections to name, plus one, and email.
                    if not any(k in body for k in ("arrived", "name", "plus_one", "email")):
                        return self._json({"error": "Nothing to change"}, 400)
                    if "arrived" in body:
                        g["arrived"] = now_iso() if body["arrived"] else None
                    if "name" in body:
                        name = str(body["name"] or "").strip()[:80]
                        if not name: return self._json({"error": "A name is needed."}, 400)
                        g["name"] = name
                    if "plus_one" in body:
                        g["plus_one"] = str(body["plus_one"] or "").strip()[:80] or None
                    if "email" in body:
                        g["email"] = str(body["email"] or "").strip()[:120] or None
                    g["updated"] = now_iso()
                    g["updated_by"] = f"{self._role()}@local.dev"
                    save_store("guests", guests)
                    # Door work stays quiet; corrections to the registration notify.
                    if any(k in body for k in ("name", "plus_one", "email")):
                        bk = next((x for x in load_store("bookings", []) if x["id"] == g["booking_id"]), None)
                        ev_name = (bk or {}).get("event_name") or "private event"
                        dev_notify(f"Guest changed (staff) · {g['name']} · {ev_name}",
                                   [f"{g['updated_by']} changed a registration: {ev_name}, {(bk or {}).get('date') or ''}.",
                                    f"Now: {g['name']}{' and ' + g['plus_one'] if g.get('plus_one') else ', no plus one'}"
                                    f"{' · ' + g['email'] if g.get('email') else ''}."])
                    return self._json({"guest": g})
            return self._json({"error": "No such registration"}, 404)
        if p.path.startswith("/api/messages/"):
            if self._role() != "owner": return self._json({"error": "forbidden"}, 403)
            mid = p.path.rsplit("/", 1)[1]; body = self._body_json()
            msgs = load_store("messages", [])
            for m in msgs:
                if str(m["id"]) == mid and body.get("state") in ("New", "Replied", "Archived"):
                    m["state"] = body["state"]
                    if body["state"] == "Replied": m["replied"] = now_iso()
                    save_store("messages", msgs)
                    return self._json({"id": m["id"], "state": m["state"], "replied": m.get("replied") or ""})
            return self._json({"error": "No such message"}, 404)
        return self._json({"error": "not found"}, 404)

    # ------------------------------------------------------------ DELETE
    def do_DELETE(self):
        p = urlparse(self.path)
        parts = p.path.split("/")
        if p.path.startswith("/api/") and self._role() == "none": return self._json({"error": "This part of the admin is not available to this account."}, 403)
        # The Black Book: a place the team added leaves the book; the row stays.
        if p.path.startswith("/api/guide/"):
            pid = p.path.rsplit("/", 1)[1].lower()
            if not re.fullmatch(r"[a-z0-9-]{1,80}", pid): return self._json({"error": "Unknown place."}, 400)
            if pid.startswith("t-"):
                rows = load_store("guide_added", [])
                row = next((a for a in rows if a["place"]["id"] == pid and not a.get("removed")), None)
                if not row: return self._json({"error": "That place is not in the book."}, 400)
                row["removed"] = now_iso(); row["removed_by"] = f"{self._role()}@local.dev"
                save_store("guide_added", rows); name = row["place"]["name"]
            else:
                try: name = str(self._body_json().get("name") or pid)[:120]
                except Exception: name = pid
                notes = load_store("guide", {})
                note = dict(connected=False, contact="", phone="", note="", updated="", updated_by="", verified_at="", verified_by="", edits={})
                note.update(notes.get(pid) or {}); note["removed"] = now_iso(); note["removed_by"] = f"{self._role()}@local.dev"
                notes[pid] = note; save_store("guide", notes)
            log_change(self._role(), "guide", None, pid, "Removed from the book", {"name": [name, ""]})
            return self._json({"ok": True})
        if p.path.startswith("/api/assets/") and len(parts) == 5 and parts[4] in ASSET_KINDS:
            fp = os.path.join(ASSET_DIR, f"{parts[3]}__{parts[4]}")
            if os.path.exists(fp): os.remove(fp)
            rows = load_store("assets", [])
            row = next((a for a in rows if a["stem"] == parts[3] and a["kind"] == parts[4]), None)
            if row:
                if row.get("canva"):
                    row.update(filename=None, size=None, type=None, uploaded=None)
                else:
                    rows.remove(row); row = None
            save_store("assets", rows)
            return self._json({"asset": row})
        if p.path.startswith("/api/notes/"):
            # Any tier takes a note down, the desk included; the record stays.
            nid = p.path.rsplit("/", 1)[1]
            notes = load_store("notes", [])
            for n in notes:
                if str(n["id"]) == nid and not n.get("deleted_at"):
                    n["deleted_at"] = now_iso(); n["deleted_by"] = f"{self._role()}@local.dev"
                    save_store("notes", notes)
                    return self._json({"ok": True})
            return self._json({"error": "No such note, or it is already down."}, 404)
        if p.path.startswith("/api/events/"):
            # Drafts only, mirroring functions/api/events/[id].js: nothing ever
            # published deletes; that road is Unpublish then Archive.
            if self._role() == "desk": return self._json({"error": "forbidden"}, 403)
            eid = p.path.rsplit("/", 1)[1]
            evs = load_events()
            row = next((e for e in evs if str(e.get("id")) == eid), None)
            if not row: return self._json({"error": "No such event"}, 404)
            if (row.get("Status") or "Draft") != "Draft":
                return self._json({"error": "Only drafts delete. Unpublish first, and the Archive keeps its history."}, 400)
            evs.remove(row)
            save_store("events", evs)
            save_store("history", [h for h in load_store("history", []) if str(h.get("event_id")) != eid])
            return self._json({"ok": True})
        if p.path.startswith("/api/residents/"):
            rid = p.path.rsplit("/", 1)[1]
            residents = load_store("residents", [])
            kept = [r for r in residents if str(r["id"]) != rid]
            if len(kept) == len(residents): return self._json({"error": "No such person"}, 404)
            gone = next(r for r in residents if str(r["id"]) == rid)
            save_store("residents", kept)
            save_store("rsvps", [r for r in load_store("rsvps", []) if str(r["resident_id"]) != rid])
            log_change(self._role(), "resident", gone["id"], label_of(gone), "Deleted")
            return self._json({"ok": True})
        if p.path.startswith("/api/bookings/"):
            bid = p.path.rsplit("/", 1)[1]
            bookings = load_store("bookings", [])
            kept = [b for b in bookings if str(b["id"]) != bid]
            if len(kept) == len(bookings): return self._json({"error": "No such reservation"}, 404)
            save_store("bookings", kept)
            save_store("guests", [g for g in load_store("guests", []) if str(g["booking_id"]) != bid])
            return self._json({"ok": True})
        if p.path.startswith("/api/pages/"):
            if self._role() == "desk": return self._json({"error": "forbidden"}, 403)
            pid = p.path.rsplit("/", 1)[1]
            pages = load_store("pages", [])
            gone = next((x for x in pages if str(x["id"]) == pid), None)
            if not gone: return self._json({"error": "No such page"}, 404)
            if (gone.get("status") or "Draft") != "Draft":
                return self._json({"error": "Only drafts delete. A published page is unpublished first, then archived, so its record stays."}, 400)
            save_store("pages", [x for x in pages if str(x["id"]) != pid])
            return self._json({"ok": True})
        if p.path.startswith("/api/guests/"):
            gid = p.path.rsplit("/", 1)[1]
            guests = load_store("guests", [])
            gone = next((g for g in guests if str(g["id"]) == gid), None)
            if not gone: return self._json({"error": "No such registration"}, 404)
            save_store("guests", [g for g in guests if str(g["id"]) != gid])
            bk = next((x for x in load_store("bookings", []) if x["id"] == gone["booking_id"]), None)
            ev_name = (bk or {}).get("event_name") or "private event"
            dev_notify(f"Guest removed (staff) · {gone['name']} · {ev_name}",
                       [f"{self._role()}@local.dev removed a registration: {ev_name}, {(bk or {}).get('date') or ''}.",
                        f"Removed: {gone['name']}{' and ' + gone['plus_one'] if gone.get('plus_one') else ''}"
                        f"{' · ' + gone['email'] if gone.get('email') else ''}."])
            return self._json({"ok": True})
        return self._json({"error": "not found"}, 404)

if __name__ == "__main__":
    load_events(); ensure_front_desk()
    print(f"181residents dev server on http://localhost:{PORT}  (site: {SITE})")
    print("roles: /dev/role/owner  /dev/role/staff  /dev/role/desk")
    ThreadingHTTPServer(("", PORT), H).serve_forever()
