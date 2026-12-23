#!/usr/bin/env python3
"""Read the real calendar off the live site, for the 2.0 mockups. Nothing is sent but the request.

The home page of 181residents.com carries every event it shows (last month's and the
months ahead) as plain HTML, open to anyone. This reads that page and writes
live_events.json beside this file, which build_live.py draws in the 2.0 look.

It reads only what any visitor's browser reads: no sign-in, no resident, no RSVP.
The practice copy the local server keeps (source/events_live.json) is NOT the live
calendar, which is why this exists.

Run: python pull_live.py            then: python build_live.py
"""
import datetime, html, io, json, os, re, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = "https://181residents.com"
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def unmask(m):
    """Cloudflare hides an email address in the page; this is the same sum its own script does."""
    h = m.group(1)
    k = int(h[:2], 16)
    return "".join(chr(int(h[i:i + 2], 16) ^ k) for i in range(2, len(h), 2))


def text(s):
    s = re.sub(r'<a[^>]*data-cfemail="([0-9a-f]+)"[^>]*>.*?</a>', unmask, s, flags=re.S)
    return html.unescape(re.sub(r"<[^>]+>", "", s)).strip()


def lines(s):
    return [text(x) for x in re.split(r"<br ?/?>", s) if text(x)]


def read(page, today):
    out = []
    for n, s in re.findall(r'<section class="screen" id="scr-ev(\d+)">(.*?)</section>', page, re.S):
        facts = {text(a): lines(b) for a, b in re.findall(r"<dt>(.*?)</dt><dd>(.*?)</dd>", s, re.S)}
        eyebrow = text(re.search(r'class="e-eyebrow">(.*?)</div>', s, re.S).group(1))
        title = text(re.search(r'class="e-title">(.*?)</h1>', s, re.S).group(1))
        dow, md = facts["When"][0].split(", ")
        mon, day = md.split(" ")
        month = MONTHS.index(mon) + 1
        # the page gives no year: the month nearest today is the one meant
        date = min((datetime.date(y, month, int(day)) for y in (today.year - 1, today.year, today.year + 1)),
                   key=lambda d: abs((d - today).days))
        assert date.strftime("%A") == dow, (title, facts["When"], date)
        start, end = [t.strip() for t in re.split(r"\s[\u2013-]\s", facts["When"][1])]
        hero = re.search(r"class=\"ehero[^\"]*\" style=\"background-image:url\('([^']+)'\)", s)
        copy = re.search(r'class="e-copy">(.*?)</div>', s, re.S)
        rsvp = re.search(r'href="(/rsvp/[^"]+)">(.*?)</a>', s)
        guest = re.search(r'class="gq">(.*?)</div><div class="gh">(.*?)</div>', s, re.S)
        slug = rsvp.group(1).split("_", 1)[1] if rsvp else re.sub(r"[^a-z0-9]+", "-", title.lower().replace("\u00e9", "e").replace("&", "and")).strip("-")
        out.append({
            "date": date.isoformat(), "start": start, "end": end, "title": title,
            "category": eyebrow.split(" \u00b7 ")[0], "past": "Past event" in eyebrow,
            "where": facts.get("Where", [""])[0], "repeats": (facts.get("Repeats") or [""])[0],
            "host": (facts.get("Hosted by") or [""])[0], "capacity": (facts.get("Capacity") or [""])[0],
            "rsvp_by": (facts.get("RSVP by") or [""])[0],
            "copy": [lines(p) for p in re.findall(r"<p>(.*?)</p>", copy.group(1), re.S)] if copy else [],
            "rsvp": text(rsvp.group(2)) if rsvp else "", "guests": [text(guest.group(1)), text(guest.group(2))] if guest else [],
            "hero": hero.group(1) if hero else "", "key": f"{date.isoformat()}_{slug}",
        })
    out.sort(key=lambda e: (e["date"], datetime.datetime.strptime(e["start"], "%I:%M %p")))
    return out


if __name__ == "__main__":
    if len(sys.argv) > 1:                       # a saved copy of the page, for working offline
        page = io.open(sys.argv[1], encoding="utf-8").read()
    else:
        with urllib.request.urlopen(urllib.request.Request(SITE + "/", headers={"User-Agent": "calendar-reader"})) as r:
            page = r.read().decode("utf-8")
    today = datetime.date.today()
    events = read(page, today)
    with open(os.path.join(HERE, "live_events.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump({"read": today.isoformat(), "site": SITE, "events": events}, f, ensure_ascii=False, indent=1)
    print("read", len(events), "events,", events[0]["date"], "to", events[-1]["date"])
