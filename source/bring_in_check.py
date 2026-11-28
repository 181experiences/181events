# Brings a weekly check into the Black Book with nobody at the keyboard.
#
#   python bring_in_check.py <guide_places.proposed.json> [--site URL] [--dry]
#
# It does exactly what "Bring in a weekly check" does in the admin: compares
# the check's file with the system's reading of the book and hands the site
# the difference (POST /api/guide/check). Ratings and checked-on dates apply
# at once; everything a resident could be told waits on its card for a person
# to settle; a place the book lacks waits as a suggestion. Nothing about the
# site's code changes, and nothing is ever decided here.
#
# The live site sits behind the sign-in, so this needs the Black Book's own
# service key (see DEPLOY.md, "The check delivers itself"). The key is read
# from the environment (BLACKBOOK_ACCESS_ID, BLACKBOOK_ACCESS_SECRET) or from
# the file  <home>/.181residents/blackbook-key.json  {"id": "...", "secret": "..."}.
# With no key on this computer it says so and stops: the file can still be
# brought in by hand from the admin.
import json, os, sys, urllib.request, urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]

def flat(p):
    """One place as the flat fields the book compares; mirrors gdFlat in admin_app.js."""
    b = p.get("book") or {}
    f = {"name": p.get("name") or "", "cuisines": ", ".join(p.get("cuisines") or []), "neighborhood": p.get("neighborhood") or "",
         "price": p.get("price") or "", "michelin": p.get("michelin") or "", "address": p.get("address") or "",
         "hours_note": p.get("hours_note") or "", "phone": p.get("phone") or "", "website": p.get("website") or "",
         "email": p.get("email") or "", "book_how": b.get("how") or "", "book_url": b.get("url") or "",
         "description": p.get("description") or "", "desk_note": p.get("desk_note") or ""}
    for d in DAYS: f["hours_" + d] = ((p.get("hours") or {}).get(d)) or ""
    return f

def plain(s):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", str(s or "")) if not unicodedata.combining(c)).lower()

def key():
    i, s = os.environ.get("BLACKBOOK_ACCESS_ID"), os.environ.get("BLACKBOOK_ACCESS_SECRET")
    if i and s: return i, s
    path = os.path.join(os.path.expanduser("~"), ".181residents", "blackbook-key.json")
    try:
        k = json.load(open(path, encoding="utf-8"))
        if k.get("id") and k.get("secret"): return k["id"], k["secret"]
    except Exception: pass
    return None

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k): return None      # a redirect here is the sign-in page: the key was not accepted

def call(site, path, k, body=None):
    headers = {"User-Agent": "blackbook-check/1.0", "Accept": "application/json"}
    if k: headers["CF-Access-Client-Id"], headers["CF-Access-Client-Secret"] = k
    data = None
    if body is not None: data = json.dumps(body).encode("utf-8"); headers["Content-Type"] = "application/json"
    rq = urllib.request.Request(site.rstrip("/") + path, data=data, headers=headers, method="POST" if data else "GET")
    try:
        with urllib.request.build_opener(NoRedirect).open(rq, timeout=60) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        if e.code in (301, 302, 303, 307): raise SystemExit("The site sent this to its sign-in page: the service key was not accepted. Nothing was brought in.")
        try: msg = json.loads(e.read().decode("utf-8")).get("error")
        except Exception: msg = None
        raise SystemExit(f"The site refused it ({e.code}): {msg or 'no reason given'}. Nothing was brought in.")

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dry = "--dry" in sys.argv
    site = sys.argv[sys.argv.index("--site") + 1] if "--site" in sys.argv else "https://181residents.com"
    if "--site" in sys.argv: args = [a for a in args if a != site]
    if len(args) != 1: raise SystemExit(__doc__ or "usage: python bring_in_check.py <guide_places.proposed.json> [--site URL] [--dry]")
    local = site.startswith("http://localhost") or site.startswith("http://127.0.0.1")
    k = key()
    if not k and not local:
        print("No service key on this computer, so the check was not delivered. Bring the file in by hand: admin, Services, Black Book, Bring in a weekly check.")
        return 0
    check = json.load(open(args[0], encoding="utf-8"))
    places = [q for q in (check.get("places") or []) if q and q.get("id")]
    if not places: raise SystemExit("That file is not a weekly check: it holds no list of places.")
    base = {p["id"]: p for p in json.load(open(os.path.join(HERE, "guide_places.json"), encoding="utf-8"))["places"]}

    book = call(site, "/api/guide/check", k)                 # the system's reading, and the names the team added
    sysl, known = book.get("sys") or {}, {plain(n) for n in book.get("names") or []} | {plain(p["name"]) for p in base.values()}

    def reading(b0):
        s = sysl.get(b0["id"]) or {}
        fresh = lambda f: f in s and (not b0.get("auto_updated") or str(s[f].get("at") or "")[:10] >= b0["auto_updated"])
        b = dict(b0)
        if fresh("ratings"):
            try: b["ratings"] = json.loads(s["ratings"]["v"])
            except Exception: pass
        if fresh("auto_updated"): b["auto_updated"] = s["auto_updated"]["v"]
        f = flat(b)
        for name in f:
            if fresh(name): f[name] = s[name]["v"]
        return b, f

    findings, auto, adds, touched, refreshed, newest, ours = [], [], [], set(), set(), "", ""
    for q in places:
        newest = max(newest, q.get("auto_updated") or "")
        b0 = base.get(q["id"])
        if not b0:
            if q.get("name") and plain(q["name"]) not in known:
                adds.append({"name": q["name"], "record": {n: q.get(n) for n in ("name", "cuisines", "neighborhood", "address", "hours", "hours_note",
                             "phone", "website", "email", "book", "price", "michelin", "description", "desk_note")}})
            continue
        b, f = reading(b0); now = flat(q)
        ours = max(ours, b.get("auto_updated") or "")
        for name in now:
            if now[name] != f[name]: findings.append({"place": q["id"], "field": name, "was": f[name], "now": now[name]}); touched.add(q["id"])
        if q.get("ratings") and q["ratings"] != (b.get("ratings") or None):
            auto.append({"place": q["id"], "field": "ratings", "v": json.dumps(q["ratings"], separators=(",", ":"))}); refreshed.add(q["id"])
        if q.get("auto_updated") and q["auto_updated"] != b.get("auto_updated"):
            auto.append({"place": q["id"], "field": "auto_updated", "v": q["auto_updated"]}); refreshed.add(q["id"])
    if newest and ours and newest < ours:
        raise SystemExit(f"This check ({newest}) is older than the book ({ours}). Bringing it in would walk the book backwards, so nothing was done.")

    print(f"{len(places)} places read. {len(findings)} findings on {len(touched)} places to wait on the cards; "
          f"ratings and dates to refresh on {len(refreshed)}; {len(adds)} places to suggest.")
    if dry: print("Dry run: nothing was sent."); return 0
    res = call(site, "/api/guide/check", k, {"run": newest or check.get("auto_updated") or "", "checked": len(places),
                                             "auto": auto, "findings": findings, "adds": adds})
    print(f"Brought in. {res.get('raised', 0)} now wait on the cards for someone to settle, {res.get('known', 0)} were already known, "
          f"{res.get('auto', 0)} ratings and dates applied.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
