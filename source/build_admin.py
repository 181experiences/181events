#!/usr/bin/env python3
"""181 Fremont Resident Experiences admin.
Screens and tabs run on CSS :checked selectors; the data comes from /api/* via admin_app.js,
which is inlined at build time. Staff only, so JavaScript is fine here."""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
APP_JS = open(os.path.join(HERE, "admin_app.js"), encoding="utf-8").read()
# The Happy Hour screen keeps its own script and styles; the script lands inside
# the app's closure so it shares the app's helpers.
assert APP_JS.count("/*__ADMIN_BAR__*/") == 1
APP_JS = APP_JS.replace("/*__ADMIN_BAR__*/", open(os.path.join(HERE, "admin_bar.js"), encoding="utf-8").read())
APP_JS = APP_JS.replace("/*__ADMIN_ROSTER__*/", open(os.path.join(HERE, "admin_roster.js"), encoding="utf-8").read())
BAR_CSS = open(os.path.join(HERE, "admin_bar.css"), encoding="utf-8").read()

CATEGORIES = ["Morning Offering", "Happy Hour", "Community Dinner", "Culinary Experience",
              "Enrichment Experience", "Signature Event", "Board Meeting"]
STATUSES = ["Draft", "Live", "Unpublished", "Archived"]
RSVP_TYPES = ["None", "Guest count only", "Seat", "Paid seat", "Partner email"]

SCREENS = ["dash", "events", "editor", "cal", "pages", "pageedit", "assets", "arch", "res", "spaces", "guide", "inv", "invcount", "invitems", "bar",
           "msgs", "inst", "inst-events", "inst-brand", "inst-email", "inst-screens", "inst-private", "inst-inventory"]
NAV_OF = {"dash": "dash", "events": "events", "editor": "events", "cal": "cal",
          "pages": "pages", "pageedit": "pages", "assets": "assets",
          "res": "res", "spaces": "spaces", "guide": "guide", "inv": "inv", "invcount": "inv", "invitems": "inv", "bar": "bar",
          "msgs": "msgs", "inst": "inst", "inst-inventory": "inst",
          "inst-events": "inst", "inst-brand": "inst", "inst-email": "inst",
          "inst-screens": "inst", "inst-private": "inst"}
# The nav bar. A plain entry is one screen. A group opens on its first screen
# and lists its screens in a second row beneath the bar, so the top row stays
# short and nothing hides in a menu a finger has to hover over.
NAV = [("dash", "Dashboard"), ("events", "Events"), ("cal", "Calendar"),
       ("Residents", [("res", "Roster"), ("msgs", "Messages")]),
       ("Services", [("spaces", "181 Spaces"), ("guide", "Black Book")]),
       ("Operations", [("inv", "Inventory"), ("bar", "Happy Hour")]),
       ("Developer", [("pages", "Pages"), ("assets", "Assets")]),
       ("inst", "Settings")]
GROUP_OF = {k: g.lower() for g, kids in NAV if isinstance(kids, list) for k, _ in kids}


def nav_rows():
    top, subs = "", ""
    for k, v in NAV:
        if isinstance(v, list):
            g = k.lower()
            top += f'<label class="grp g-{g}" for="s-{v[0][0]}">{k}</label>'
            subs += (f'<div class="subnav g-{g}"><div class="inner">'
                     + "".join(f'<label for="s-{sk}">{sv}</label>' for sk, sv in v) + '</div></div>')
        else:
            top += f'<label for="s-{k}">{v}</label>'
    return top, subs


NAV_TOP, NAV_SUBS = nav_rows()

# The starting item list rides the page as JSON, so "Load the starting list"
# needs no extra request and no build-time database access.
INV_CATALOG = open(os.path.join(HERE, "inventory_catalog.json"), encoding="utf-8").read().replace("</", "<\\/")
CODED_PAGES = open(os.path.join(HERE, "coded_pages.json"), encoding="utf-8").read().replace("</", "<\\/")
# The Black Book rides the page the same way: the places (checked facts) and
# our own street drawing, both plain JSON, so the screen needs no map service.
import json as _json
GUIDE_PLACES = _json.dumps(_json.load(open(os.path.join(HERE, "guide_places.json"), encoding="utf-8")),
                           ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
GUIDE_MAP = open(os.path.join(HERE, "guide_map.json"), encoding="utf-8").read().replace("</", "<\\/")

rules = [f'#s-{s}:checked ~ .body #scr-{s}{{display:block}}' for s in SCREENS]
for s, nav in NAV_OF.items():
    g = GROUP_OF.get(nav)
    if g:
        rules.append(f'#s-{s}:checked ~ .chrome .navbar label.g-{g}{{color:var(--ink);border-bottom-color:var(--red)}}')
        rules.append(f'#s-{s}:checked ~ .chrome .subnav.g-{g}{{display:block}}')
        rules.append(f'#s-{s}:checked ~ .chrome .subnav label[for="s-{nav}"]{{color:var(--ink);border-bottom-color:var(--red)}}')
    else:
        rules.append(f'#s-{s}:checked ~ .chrome .navbar label[for="s-{nav}"]{{color:var(--ink);border-bottom-color:var(--red)}}')
for f in ["all", "live", "draft", "unpublished", "archived"]:
    rules.append(f'#f-{f}:checked ~ .wrap .tabs label[for="f-{f}"]{{background:var(--ink);color:var(--paper-2);border-color:var(--ink)}}')
for f in ["live", "draft", "unpublished", "archived"]:
    rules.append(f'#f-{f}:checked ~ .wrap .evlist .erow:not(.{f}){{display:none}}')
GEN_CSS = "\n  ".join(rules)

def picks(name, options):
    return "".join(f'<label class="pick" for="{name}-{i}">{o}</label>' for i, o in enumerate(options))

def radios(name, options, checked=0):
    return "".join(f'<input class="state" type="radio" name="{name}" id="{name}-{i}"{" checked" if i == checked else ""}>'
                   for i in range(len(options)))

TEAM_INFO = 'The people who can sign in to the staff side, kept here instead of in Cloudflare. <b>Owner</b>: everything, including the text of resident messages and this list. <b>Staff</b>: events, residents, services and operations, with message text hidden. <b>Front desk</b>: the dashboard, residents and their codes, RSVPs, spaces, the Black Book and the count. A person who is added signs in with a one-time code sent to that address. A person who is removed is shut out on their next click, their address leaves the inventory report list, and the Cloudflare lock is told to refuse them at the door. Nobody can remove themselves or change their own role, and two owners always remain, so the site never waits on one person. Every change is kept under Recent changes.'

def info(text):
    """A quiet i beside a label; the explanation waits in a popover instead of
    holding a paragraph of open space on the form."""
    return ('<span class="iwrap"><button type="button" class="ib" aria-label="What this does">i</button>'
            f'<span class="ipop">{text}</span></span>')

# ---------------------------------------------------------------- page
HTML = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>181 Fremont Resident Experiences Admin</title>
<link rel="stylesheet" href="/fonts/fonts.css">
<style>
  :root{{
    --ink:#16161a; --ink-body:#3a3a43; --ink-soft:#55555f;
    --paper:#f2efe9; --paper-2:#fffdfa; --line:#ddd6cb; --line-2:#eae3d8;
    --red:#c41f26; --stone:#7a7266; --radius:4px;
    --fd:'Hanken Grotesk',-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;  /* the admin is a tool, not a lobby */
    --fb:'Hanken Grotesk',-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;
  }}
  *{{box-sizing:border-box;-webkit-tap-highlight-color:transparent}}
  html,body{{margin:0;padding:0}}
  body{{background:var(--paper);color:var(--ink-body);font-family:var(--fb);font-size:14px;line-height:1.5;-webkit-font-smoothing:antialiased}}
  h1,h2,h3{{font-family:var(--fd);font-weight:600;margin:0;color:var(--ink);letter-spacing:0}}
  label{{cursor:pointer}}
  code{{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:.86em;background:#eae3d8;padding:2px 6px;border-radius:3px;color:#4a4238}}
  .state{{position:absolute;width:1px;height:1px;opacity:0;pointer-events:none;margin:0}}
  .wrap{{max-width:1240px;margin:0 auto;padding:0 clamp(16px,3vw,28px)}}

  /* ---------- chrome ---------- */
  .topbar{{background:var(--ink);color:#e8e2d8}}
  .topbar .inner{{max-width:1240px;margin:0 auto;padding:9px clamp(18px,4vw,34px);display:flex;align-items:center;justify-content:space-between;gap:16px}}
  .brand{{font-family:var(--fd);font-weight:600;font-size:14px;letter-spacing:.18em;text-transform:uppercase;line-height:1.3}}
  .brand small{{display:block;font-family:var(--fb);font-size:10px;letter-spacing:.24em;color:#a49c90;margin-top:4px}}
  .who{{font-size:13px;color:#a49c90;text-align:right;line-height:1.4}}
  .who strong{{display:block;color:#e8e2d8;font-weight:500;overflow-wrap:anywhere}}
  .whowrap{{display:flex;align-items:center;gap:16px}}
  .signout{{color:#a49c90;font-size:11px;letter-spacing:.1em;text-transform:uppercase;font-weight:600;
    border:1px solid #4a4a52;border-radius:3px;padding:8px 12px;white-space:nowrap}}
  .signout:hover{{color:#e8e2d8;border-color:#a49c90}}
  /* phones: the brand tightens so the identity gets real width, Sign out tucks
     under the email, and the address holds one line, whoever's it is */
  @media(max-width:700px){{
    .topbar .inner{{gap:10px}}
    .brand{{font-size:13px;letter-spacing:.13em}}
    .brand small{{font-size:8.5px;letter-spacing:.09em}}
    .whowrap{{flex-direction:column;align-items:flex-end;gap:7px}}
    .who{{font-size:11px}}
    .who strong{{font-size:12px;white-space:nowrap;overflow-wrap:normal;overflow:hidden;text-overflow:ellipsis;max-width:58vw}}
    .signout{{padding:5px 10px;font-size:10px}}
  }}
  /* Saved as an app, the plumbing report stays out of sight while all is well;
     it reappears the moment something needs attention. */
  @media(display-mode: standalone){{ .mocknote.quiet{{display:none}} }}

  /* the whole chrome (black bar + tabs) rides along; the plumbing strip above scrolls away */
  .chrome{{position:sticky;top:0;z-index:40}}
  .navbar{{background:var(--paper-2);border-bottom:1px solid var(--line)}}
  .navbar .inner{{max-width:1240px;margin:0 auto;padding:0 clamp(18px,4vw,34px);display:flex;gap:2px;overflow-x:auto}}
  .navbar label{{white-space:nowrap;padding:11px 14px;font-size:12px;letter-spacing:.09em;text-transform:uppercase;
    font-weight:500;color:var(--stone);border-bottom:2px solid transparent}}
  .navbar label:hover{{color:var(--ink)}}
  /* a group's own screens, in a quieter row under the bar */
  .subnav{{display:none;background:var(--paper);border-bottom:1px solid var(--line)}}
  .subnav .inner{{max-width:1240px;margin:0 auto;padding:0 clamp(18px,4vw,34px);display:flex;gap:2px;overflow-x:auto}}
  .subnav label{{white-space:nowrap;padding:9px 14px 8px;font-size:11.5px;letter-spacing:.07em;text-transform:uppercase;
    font-weight:500;color:var(--stone);border-bottom:2px solid transparent;cursor:pointer}}
  .subnav label:hover{{color:var(--ink)}}

  .screen{{display:none;padding:22px 0 70px}}
  {GEN_CSS}

  .phead{{display:flex;align-items:flex-end;justify-content:space-between;gap:18px;flex-wrap:wrap;margin-bottom:6px}}
  .phead h1{{font-size:clamp(20px,3vw,26px);line-height:1.15}}
  .psub{{color:var(--stone);font-size:13px;margin:5px 0 16px}}
  .btn{{display:inline-flex;align-items:center;justify-content:center;gap:8px;background:var(--red);color:#fff;
    border:1px solid var(--red);border-radius:var(--radius);padding:9px 16px;font-size:12px;letter-spacing:.1em;
    text-transform:uppercase;font-weight:600;min-height:38px}}
  .btn:hover{{background:#a5171d;border-color:#a5171d}}
  .btn.ghost{{background:transparent;color:var(--ink);border-color:#c9c0b3}}
  .card{{background:var(--paper-2);border:1px solid var(--line);border-radius:var(--radius);padding:16px 18px}}
  .sec{{margin-top:22px}}
  .sec h2{{font-size:16px;margin-bottom:2px}}
  .sec .sd{{font-size:12.5px;color:var(--stone);margin-bottom:10px}}
  .back{{display:inline-block;font-size:15px;color:var(--ink-soft);margin-bottom:16px}}
  .back:hover{{color:var(--red)}}

  /* ---------- kpi tiles ---------- */
  .kpis{{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(196px,1fr))}}
  .kpi{{background:var(--paper-2);border:1px solid var(--line);border-radius:var(--radius);padding:14px 16px}}
  .kpi .k{{font-size:10.5px;letter-spacing:.14em;text-transform:uppercase;color:var(--stone);font-weight:600}}
  .kpi .v{{font-family:var(--fd);font-weight:600;font-size:26px;line-height:1.05;color:var(--ink);margin-top:6px}}
  .kpi .n{{font-size:12px;color:var(--ink-soft);margin-top:4px}}
  .sgrow{{flex:1;min-width:0}}
  /* phones: the five stats become a tight grid of squares, and the card tables
     trade their wide date columns for slim ones that wrap instead of spilling */
  @media(max-width:700px){{
    .kpis{{grid-template-columns:repeat(3,1fr);gap:8px}}
    .kpi{{aspect-ratio:1/1;padding:10px 11px;display:flex;flex-direction:column;justify-content:space-between}}
    .kpi .k{{font-size:9.5px;letter-spacing:.08em}}
    .kpi .v{{font-size:20px;margin-top:4px}}
    .kpi .n{{display:none}}
    .srow{{flex-wrap:wrap;gap:8px 10px}}
    .slab{{flex:0 0 96px;font-size:13px}}
    .sval{{flex:0 0 auto;font-size:13px;margin-left:auto}}
    /* titles keep room to breathe; the time wraps to its own line instead */
    .sgrow{{min-width:150px}}
    .fcard,.card{{padding:12px 14px}}
  }}

  /* ---------- funnels ---------- */
  .fgrid{{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(310px,1fr))}}
  .fcard{{background:var(--paper-2);border:1px solid var(--line);border-radius:var(--radius);padding:20px 22px}}
  .fhead{{font-family:var(--fd);font-weight:600;font-size:14px;color:var(--ink);line-height:1.25;margin-bottom:14px;display:flex;
    justify-content:space-between;gap:12px;align-items:baseline}}
  .fhead span{{font-family:var(--fb);font-size:13px;color:var(--stone);white-space:nowrap}}
  .frow{{display:flex;align-items:center;gap:12px;margin-bottom:9px}}
  .fstage{{flex:0 0 76px;font-size:13px;color:var(--ink-soft)}}
  .ftrack{{flex:1;height:14px;background:#eee8de;border-radius:3px;overflow:hidden}}
  .ffill{{display:block;height:100%;border-radius:0 3px 3px 0}}
  .fval{{flex:0 0 34px;text-align:right;font-size:15px;color:var(--ink);font-weight:500}}
  .nodata{{font-size:14px;color:var(--stone);font-style:italic}}

  .srow{{display:flex;align-items:center;gap:14px;padding:9px 0}}
  .slab{{flex:0 0 168px;font-size:15px;color:var(--ink-body)}}
  #bulk-report{{scroll-margin-top:180px}}
  .ruhead{{margin:0 0 4px;font-size:20px;overflow-wrap:anywhere}}
  .rupart{{border:0;margin:22px 0 0;padding:0;min-width:0}}
  .rupart legend{{font-weight:600;color:var(--ink);padding:0;margin-bottom:2px}}
  .rurow{{display:flex;gap:12px;align-items:flex-start;padding:9px 0;min-height:40px;cursor:pointer}}
  .rurow input{{width:20px;height:20px;margin:1px 0 0;flex:none;accent-color:var(--red)}}
  .rurow b{{font-weight:600;color:var(--ink);font-size:15px}}
  .rurow small{{display:block;font-size:13.5px;color:var(--ink-soft);overflow-wrap:anywhere}}
  .ruacts{{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-top:20px}}
  .strack{{flex:1;height:12px;background:#eee8de;border-radius:3px;overflow:hidden}}
  .sfill{{display:block;height:100%;background:var(--ink);border-radius:0 3px 3px 0}}
  .sval{{flex:0 0 auto;min-width:44px;text-align:right;font-size:15px;font-weight:500;color:var(--ink)}}

  /* ---------- events table ---------- */
  .tabs{{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:16px}}
  .tabs label{{border:1px solid var(--line);border-radius:100px;padding:5px 13px;font-size:11.5px;letter-spacing:.08em;
    text-transform:uppercase;font-weight:600;color:var(--stone);background:var(--paper-2);min-height:30px;display:flex;align-items:center}}
  .emptynote{{display:none;background:var(--paper-2);border:1px dashed var(--line);border-radius:var(--radius);
    padding:22px;margin-bottom:12px;font-size:15px;color:var(--stone);line-height:1.5}}
  #f-unpublished:checked ~ .wrap .emptynote{{display:block}}
  .evlist{{background:var(--paper-2);border:1px solid var(--line);border-radius:var(--radius);overflow:hidden}}
  .erow{{display:grid;gap:12px;grid-template-columns:2.4fr .7fr .8fr .8fr 1.2fr;align-items:center;
    padding:11px 16px;border-top:1px solid var(--line-2)}}
  .erow:first-child{{border-top:none}}
  .et{{display:block;font-family:var(--fd);font-weight:600;font-size:14.5px;color:var(--ink);line-height:1.3}}
  .esub{{display:block;font-size:12px;color:var(--stone);margin-top:2px}}
  .lbl{{display:none;font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--stone);margin-right:6px}}
  .ecell{{font-size:13px}}
  .pill{{display:inline-block;font-size:11px;letter-spacing:.14em;text-transform:uppercase;font-weight:600;
    border-radius:100px;padding:5px 12px}}
  .pill.live{{background:#e7f0e8;color:#2c5c37}}
  .pill.draft{{background:#f4ecd9;color:#6d5518}}
  .pill.unpublished{{background:#f0e2e2;color:#8a2b2b}}
  .pill.archived{{background:#eae4da;color:#5c5548}}
  .pill.tenant{{background:#f2e3b3;color:#6b5416}}
  .setchip{{display:inline-flex;align-items:center;gap:8px;border:1px solid var(--line);background:var(--paper);
    border-radius:100px;padding:6px 8px 6px 14px;font-size:13.5px;color:var(--ink)}}
  .setchip .x{{border:none;background:#eae3d8;border-radius:100px;width:22px;height:22px;cursor:pointer;
    color:#6d5f4d;font-size:13px;line-height:1;display:inline-flex;align-items:center;justify-content:center}}
  .setchip .x:hover{{background:var(--red);color:#fff}}
  .badge2{{display:inline-block;font-size:10px;letter-spacing:.14em;text-transform:uppercase;font-weight:600;
    border:1px solid var(--line);border-radius:100px;padding:3px 9px;color:var(--stone);vertical-align:middle;
    margin-left:6px;font-family:var(--fb)}}
  .badge2.pay{{background:var(--ink);border-color:var(--ink);color:var(--paper-2)}}
  .badge2.ext{{background:#efe9e0;border-color:#efe9e0;color:#6d6355}}
  .eact{{display:flex;gap:8px;justify-content:flex-end}}
  .mini{{border:1px solid var(--line);border-radius:3px;padding:5px 10px;font-size:11px;letter-spacing:.07em;
    text-transform:uppercase;font-weight:600;color:var(--ink);min-height:30px;display:inline-flex;align-items:center;background:var(--paper-2)}}
  .mini:hover{{border-color:var(--red);color:var(--red)}}
  .mini.ghost{{color:var(--stone)}}
  @media(max-width:820px){{
    .erow{{grid-template-columns:1fr;gap:8px}}
    .lbl{{display:inline}}
    .eact{{justify-content:flex-start;margin-top:6px}}
  }}

  /* ---------- editor form ---------- */
  .form{{display:grid;gap:12px 16px;grid-template-columns:1fr 1fr 1fr}}
  @media(max-width:1000px){{.form{{grid-template-columns:1fr 1fr}}}}
  .f-full{{grid-column:1/-1}}
  .field label.fl{{display:block;font-size:10.5px;letter-spacing:.12em;text-transform:uppercase;color:var(--stone);
    margin-bottom:5px;font-weight:600}}
  .inp{{width:100%;padding:8px 11px;font-family:var(--fb);font-size:13.5px;color:var(--ink);background:var(--paper-2);
    border:1px solid var(--line);border-radius:var(--radius);min-height:36px}}
  textarea.inp{{min-height:110px;resize:vertical;line-height:1.5;font-size:13.5px}}
  .inp:disabled{{color:var(--stone);background:transparent;border-style:dashed;cursor:not-allowed}}
  .hint{{font-size:11.5px;color:var(--stone);margin-top:4px;line-height:1.45}}
  /* ---------- info popovers: the form's help, one tap away ---------- */
  .flrow{{display:flex;align-items:center;gap:6px;margin-bottom:5px}}
  .flrow .fl{{margin-bottom:0}}
  .iwrap{{position:relative;display:inline-flex}}
  .ib{{width:18px;height:18px;border-radius:50%;border:1px solid var(--line);background:var(--paper-2);
    color:var(--stone);font:italic 600 11px/1 Georgia,serif;cursor:pointer;padding:0;
    display:inline-flex;align-items:center;justify-content:center;flex:none}}
  .ib:hover{{border-color:var(--red);color:var(--red)}}
  .iwrap.open .ib{{background:var(--ink);border-color:var(--ink);color:var(--paper-2)}}
  .ipop{{display:none;position:absolute;left:0;top:24px;z-index:60;width:320px;max-width:76vw;
    background:var(--paper-2);border:1px solid var(--line);border-radius:6px;
    box-shadow:0 12px 32px rgba(22,22,26,.16);padding:12px 14px;font-size:13px;line-height:1.55;
    color:var(--ink-body);text-transform:none;letter-spacing:0;font-weight:400;text-align:left;white-space:normal}}
  .iwrap.open .ipop{{display:block}}
  .drow{{display:grid;gap:12px 16px;grid-template-columns:repeat(4,1fr)}}
  @media(max-width:1000px){{.drow{{grid-template-columns:1fr 1fr}}}}
  .pickpair{{display:inline-flex;align-items:center;gap:3px}}
  /* ---------- the admin's own calendar grid ---------- */
  .acal{{display:grid;grid-template-columns:repeat(7,1fr);gap:6px;margin-top:14px}}
  .acal .adow{{font-size:10.5px;letter-spacing:.12em;text-transform:uppercase;color:var(--stone);
    font-weight:600;padding:0 2px 4px}}
  .acell{{min-height:96px;background:var(--paper-2);border:1px solid var(--line);border-radius:6px;
    padding:6px;font-size:12px}}
  .acell.out{{background:transparent;border-color:transparent}}
  .acell.tod{{border-color:var(--red)}}
  .acell .adn{{color:var(--stone);font-weight:600;margin-bottom:4px}}
  .acev{{display:block;width:100%;text-align:left;border:1px solid var(--line);background:var(--paper);
    border-left:3px solid var(--red);border-radius:4px;padding:4px 6px;margin:0 0 4px;cursor:pointer;
    font:inherit;font-size:11.5px;line-height:1.35;color:var(--ink)}}
  .acev:hover{{border-color:var(--red)}}
  .acev .at{{color:var(--stone)}}
  .acev.st-draft{{border-style:dashed;border-left-color:var(--stone);color:var(--ink-soft)}}
  .acev.st-unpublished{{border-left-color:var(--stone);opacity:.65}}
  .acev.st-archived{{border-left-color:transparent;opacity:.45}}
  .acev.past{{opacity:.5}}
  .aleg{{display:flex;gap:16px;flex-wrap:wrap;font-size:12px;color:var(--ink-soft);margin-top:12px}}
  .aleg span{{display:inline-flex;align-items:center;gap:6px}}
  .aleg i{{width:12px;height:12px;border-radius:3px;border:1px solid var(--line);display:inline-block;font-style:normal}}
  @media(max-width:820px){{.acell{{min-height:64px}}.acal{{gap:3px}}}}
  .etbtn{{background:none;border:0;padding:0;font:inherit;color:var(--ink);cursor:pointer;text-align:left}}
  .etbtn:hover{{color:var(--red)}}
  .qv{{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:12px 20px;
    background:var(--paper-2);border:1px solid var(--line);border-radius:6px;padding:16px 18px;margin:4px 0 12px}}
  .qv .ql{{display:block;font-size:9.5px;letter-spacing:.14em;text-transform:uppercase;color:var(--stone);
    font-weight:600;margin-bottom:3px}}
  .qv .qd{{font-size:13px;color:var(--ink);line-height:1.45;overflow-wrap:break-word}}
  .qv .qfull{{grid-column:1/-1;white-space:pre-line}}
  .picks{{display:flex;flex-wrap:wrap;gap:6px}}
  .pick{{border:1px solid var(--line);border-radius:100px;padding:5px 12px;font-size:12px;font-weight:500;
    color:var(--ink-body);background:var(--paper-2);min-height:30px;display:inline-flex;align-items:center}}
  .pick:hover{{border-color:var(--red)}}
#ho-0:checked ~ .form label[for="ho-0"]{{background:var(--ink);color:var(--paper-2);border-color:var(--ink)}}
  #ho-1:checked ~ .form label[for="ho-1"]{{background:var(--ink);color:var(--paper-2);border-color:var(--ink)}}
  #ho-2:checked ~ .form label[for="ho-2"]{{background:var(--ink);color:var(--paper-2);border-color:var(--ink)}}
  #ho-3:checked ~ .form label[for="ho-3"]{{background:var(--ink);color:var(--paper-2);border-color:var(--ink)}}
  #co-0:checked ~ .form label[for="co-0"]{{background:var(--ink);color:var(--paper-2);border-color:var(--ink)}}
  #co-1:checked ~ .form label[for="co-1"]{{background:var(--ink);color:var(--paper-2);border-color:var(--ink)}}
  #cat-0:checked ~ .form label[for="cat-0"]{{background:var(--ink);color:var(--paper-2);border-color:var(--ink)}}
  #cat-1:checked ~ .form label[for="cat-1"]{{background:var(--ink);color:var(--paper-2);border-color:var(--ink)}}
  #cat-2:checked ~ .form label[for="cat-2"]{{background:var(--ink);color:var(--paper-2);border-color:var(--ink)}}
  #cat-3:checked ~ .form label[for="cat-3"]{{background:var(--ink);color:var(--paper-2);border-color:var(--ink)}}
  #cat-4:checked ~ .form label[for="cat-4"]{{background:var(--ink);color:var(--paper-2);border-color:var(--ink)}}
  #cat-5:checked ~ .form label[for="cat-5"]{{background:var(--ink);color:var(--paper-2);border-color:var(--ink)}}
  #cat-6:checked ~ .form label[for="cat-6"]{{background:var(--ink);color:var(--paper-2);border-color:var(--ink)}}
  #rep-0:checked ~ .form label[for="rep-0"]{{background:var(--ink);color:var(--paper-2);border-color:var(--ink)}}
  #rep-1:checked ~ .form label[for="rep-1"]{{background:var(--ink);color:var(--paper-2);border-color:var(--ink)}}
  #rep-2:checked ~ .form label[for="rep-2"]{{background:var(--ink);color:var(--paper-2);border-color:var(--ink)}}
  #rt-0:checked ~ .form label[for="rt-0"]{{background:var(--ink);color:var(--paper-2);border-color:var(--ink)}}
  #rt-1:checked ~ .form label[for="rt-1"]{{background:var(--ink);color:var(--paper-2);border-color:var(--ink)}}
  #rt-2:checked ~ .form label[for="rt-2"]{{background:var(--ink);color:var(--paper-2);border-color:var(--ink)}}
  #rt-3:checked ~ .form label[for="rt-3"]{{background:var(--ink);color:var(--paper-2);border-color:var(--ink)}}
  #rt-4:checked ~ .form label[for="rt-4"]{{background:var(--ink);color:var(--paper-2);border-color:var(--ink)}}
  @media(max-width:700px){{ .form{{grid-template-columns:1fr}} }}
  .chips{{display:flex;flex-wrap:wrap;gap:8px}}
  .chip{{display:inline-flex;align-items:center;gap:8px;border:1px solid var(--line);border-radius:100px;
    padding:9px 15px;font-size:13px;font-weight:500}}
  .chip i{{font-style:normal;width:18px;height:18px;border-radius:50%;display:flex;align-items:center;
    justify-content:center;font-size:11px;font-weight:700}}
  .chip.done{{border-color:#bcd3c0;background:#eef5ef;color:#2c5c37}}
  .chip.done i{{background:#2c5c37;color:#fff}}
  .chip.miss{{color:var(--stone);border-style:dashed}}
  .chip.miss i{{background:#e6ded2;color:#6b6255}}

  /* ---------- assets ---------- */
  .aklist{{border:1px solid var(--line);border-radius:var(--radius);background:var(--paper-2);overflow:hidden}}
  .akrow{{display:grid;grid-template-columns:1.1fr 2fr auto;gap:14px;align-items:center;
    padding:14px 18px;border-top:1px solid var(--line-2)}}
  .akrow:first-child{{border-top:none}}
  .akname{{font-size:15px;font-weight:500;color:var(--ink)}}
  .akname em{{display:block;font-style:normal;font-size:12px;color:var(--stone);font-weight:400;margin-top:3px}}
  .akstate{{font-size:13px;color:var(--stone);overflow-wrap:anywhere}}
  .akstate.done{{color:#2c5c37}}
  .akstate.miss{{font-style:italic}}
  .akwhere{{display:block;font-size:12px;color:var(--stone);margin-top:4px;line-height:1.45;max-width:52ch}}
  .akact{{display:flex;gap:8px;justify-content:flex-end}}
  @media(max-width:760px){{ .akrow{{grid-template-columns:1fr;gap:8px}} .akact{{justify-content:flex-start}} }}
  .acard{{background:var(--paper-2);border:1px solid var(--line);border-radius:var(--radius);padding:14px 16px;margin-bottom:8px}}
  .ahead{{display:flex;align-items:center;justify-content:space-between;gap:12px;cursor:pointer;margin-bottom:0}}
  .ahead .chev{{color:var(--stone);font-size:20px;line-height:1;transition:transform .15s;flex:0 0 auto}}
  .acard.open .ahead .chev{{transform:rotate(90deg)}}
  .acard .aklist{{display:none;margin-top:14px}}
  .acard.open .aklist{{display:block}}
  .at{{display:block;font-family:var(--fd);font-weight:600;font-size:15px;color:var(--ink)}}
  .asub{{display:block;font-size:13px;color:var(--stone);margin-top:5px}}

  /* ---------- roles ---------- */
  /* The desk tier (front desk) works the Dashboard, Residents, Services, and
     Operations, and manages RSVPs; the calendar itself stays out of reach. The
     server enforces this on every endpoint; hiding tabs keeps the view honest. */
  body.role-desk .navbar label[for="s-events"],
  body.role-desk .navbar label.g-developer,
  body.role-desk .subnav.g-developer,
  body.role-desk .navbar label[for="s-inst"]{{display:none}}


  /* ---------- the Black Book ---------- */
  .gd{{display:grid;grid-template-columns:minmax(0,5fr) minmax(0,6fr);gap:22px;align-items:start}}
  .gdmap{{position:sticky;top:calc(var(--chrome-h,128px) + 14px);background:#232220;border:1px solid #232220;border-radius:var(--radius);overflow:hidden}}
  .gdmapbar{{display:flex;align-items:center;gap:12px;padding:10px 12px;border-bottom:1px solid #3a3835}}
  .gdtabs{{display:inline-flex;border:1px solid #55524d;border-radius:3px;overflow:hidden;flex:none}}
  .gdtabs button{{appearance:none;background:none;border:0;color:#b9b2a6;font-family:var(--fb);font-size:11px;letter-spacing:.09em;text-transform:uppercase;font-weight:500;padding:6px 11px;cursor:pointer}}
  .gdtabs button.on{{background:#e9e3d8;color:#232220}}
  #gd-mapnote{{color:#d9d2c6;font-size:12.5px;line-height:1.35;min-height:17px}}
  #gd-map{{position:relative;aspect-ratio:1/1;max-height:calc(100vh - var(--chrome-h,128px) - 110px);width:100%}}
  .gdsvg{{display:none;width:100%;height:100%;cursor:grab;user-select:none;-webkit-user-select:none}}
  .gdsvg:active{{cursor:grabbing}}
  .gdsvg text{{pointer-events:none}}
  .gdzoom{{position:absolute;right:10px;bottom:10px;display:flex;flex-direction:column;border:1px solid #55524d;border-radius:4px;overflow:hidden;background:#232220}}
  .gdzoom button{{appearance:none;width:40px;height:40px;background:none;border:0;border-bottom:1px solid #3a3835;color:#e9e3d8;font-family:var(--fb);font-size:19px;line-height:1;cursor:pointer}}
  .gdzoom button:last-child{{border-bottom:0;font-size:15px}}
  .gdzoom button:hover{{background:#34322f}}
  .gdsvg.on{{display:block}}
  .gddot{{cursor:pointer}}
  .gdcredit{{font-size:10px;color:#8d877c;padding:5px 12px 7px;letter-spacing:.03em}}
  #gd-q{{font-size:16px;padding:12px 14px;border-color:var(--ink)}}
  #gd-chips{{margin:10px 0 12px}}
  #gd-chips .chip{{padding:6px 12px;font-size:12.5px;cursor:pointer;user-select:none;background:var(--paper-2)}}
  #gd-chips .chip.done{{border-color:var(--ink);background:var(--ink);color:var(--paper-2)}}
  #gd-count{{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;font-size:13px;color:var(--ink-soft);margin:0 0 12px;min-height:28px}}
  .gdcard{{background:var(--paper-2);border:1px solid var(--line);border-left:3px solid var(--line);border-radius:var(--radius);padding:16px 18px 12px;margin-bottom:12px}}
  .gdcard:hover{{border-color:var(--stone);border-left-color:#e8b23a}}
  .gdcard.on{{border-color:var(--ink);border-left-color:#e8b23a;box-shadow:0 1px 0 var(--ink)}}
  .gdcard .top{{display:flex;gap:14px;align-items:flex-start;justify-content:space-between}}
  .gdcard h3{{font-family:var(--fd);font-size:19px;font-weight:600;color:var(--ink);margin:0;line-height:1.25}}
  .gdcard .dist{{font-size:12px;color:var(--ink-soft);text-align:right;white-space:nowrap;line-height:1.35}}
  .gdcard .tags{{font-size:12.5px;color:var(--stone);margin:3px 0 9px}}
  .gdcard .badges{{display:flex;gap:6px;flex-wrap:wrap;margin:0 0 10px}}
  .gdb{{font-size:10.5px;letter-spacing:.09em;text-transform:uppercase;font-weight:600;padding:3px 8px;border-radius:3px;background:var(--paper);color:var(--ink-soft);border:1px solid var(--line)}}
  .gdb.open{{background:#e7f0e8;color:#2c5c37;border-color:#cfe0d2}}
  .gdb.shut{{background:#f0e2e2;color:#8a2b2b;border-color:#e6cfcf}}
  .gdb.mich{{background:var(--ink);color:var(--paper-2);border-color:var(--ink)}}
  .gdcard p.desc{{margin:0 0 12px;color:var(--ink-body);font-size:13.5px;line-height:1.5}}
  .gdfacts{{display:grid;grid-template-columns:122px minmax(0,1fr);gap:6px 12px;font-size:13px;margin:0 0 10px}}
  .gdfacts dt{{font-size:10.5px;letter-spacing:.1em;text-transform:uppercase;color:var(--stone);padding-top:2px}}
  .gdfacts dd{{margin:0;color:var(--ink);overflow-wrap:anywhere}}
  .gdfacts a{{color:var(--ink);text-decoration:underline;text-decoration-color:#c9c0b3;text-underline-offset:2px}}
  .gdsub{{font-size:12px;color:var(--ink-soft);margin-top:2px}}
  .gdweek{{margin-top:3px}}
  .gdweek summary{{cursor:pointer;color:var(--stone);font-size:12px}}
  .gdweek table{{border-collapse:collapse;margin-top:4px;font-size:12.5px}}
  .gdweek td{{padding:1px 14px 1px 0;vertical-align:top}}
  .gdweek tr.today td{{font-weight:600}}
  .gdlink{{appearance:none;background:none;border:0;padding:0 0 0 6px;font-family:var(--fb);font-size:12px;color:var(--stone);text-decoration:underline;cursor:pointer}}
  .gdnote{{font-size:12.5px;background:#fbf3df;border:1px solid #ecdcae;color:#5e4a12;border-radius:3px;padding:7px 10px;margin:0 0 10px;line-height:1.45}}
  .gdfoot{{display:flex;gap:8px;align-items:center;flex-wrap:wrap;border-top:1px solid var(--line-2);padding-top:10px}}
  .gdprov{{font-size:12px;color:var(--ink-soft);line-height:1.6;margin:2px 0 10px}}
  .gdrate{{font-size:11.5px;color:var(--stone);align-self:center;margin-left:4px;letter-spacing:.01em}}
  #gd-upkeep{{font-size:12px;color:var(--ink-soft);margin:-8px 0 16px;line-height:1.7}}
  #gd-upkeep .warn{{color:#8a2b2b;font-weight:600}}
  #gd-upkeep .gdlink{{padding-left:12px}}
  .chip.wait{{border-style:dashed}}
  .gdnote .pl{{margin-top:5px}}
  .gdnote .pl i{{font-style:normal;font-size:10.5px;letter-spacing:.08em;text-transform:uppercase;opacity:.75;margin-right:5px}}
  .gdsug{{margin-bottom:12px}}
  .gdgone{{border-top:1px solid var(--line);margin-top:18px;padding-top:12px}}
  .gdgone .hh{{font-size:10.5px;letter-spacing:.1em;text-transform:uppercase;color:var(--stone);margin-bottom:6px}}
  .gdgone .g{{display:flex;align-items:center;justify-content:space-between;gap:12px;font-size:13px;padding:6px 0;border-bottom:1px solid var(--line-2)}}
  .gdpos{{display:flex;align-items:center;gap:12px;flex-wrap:wrap;font-size:13px;color:var(--ink-soft)}}
  .gdmap.placing{{border-color:#e8b23a;box-shadow:0 0 0 2px #e8b23a}}
  .gdmap.placing .gdsvg,.gdmap.placing .gddot{{cursor:crosshair}}
  #gd-count .acts{{display:inline-flex;gap:8px;flex-wrap:wrap}}
  .gdprov b{{color:var(--ink);font-weight:600}}
  .gdnote.alt{{background:#eef1f6;border-color:#cfd6e2;color:#2f3b52}}
  .gdnote .acts{{display:flex;gap:8px;margin-top:7px}}
  .gdhist{{margin-top:12px;border-top:1px solid var(--line-2);padding-top:10px}}
  .gdhist .hh{{font-size:10.5px;letter-spacing:.1em;text-transform:uppercase;color:var(--stone);margin-bottom:6px}}
  .gdhist .h{{display:grid;grid-template-columns:150px 96px minmax(0,1fr);gap:4px 12px;font-size:12.5px;padding:6px 0;border-bottom:1px solid var(--line-2)}}
  .gdhist .h:last-child{{border-bottom:0}}
  .gdhist .w{{color:var(--ink-soft)}}
  .gdhist .who{{color:var(--ink);font-weight:500}}
  .gdhist .what b{{font-weight:600;color:var(--ink)}}
  .gdhist .c{{color:var(--ink-body);overflow-wrap:anywhere}}
  .gdhist .c i{{font-style:normal;font-size:10.5px;letter-spacing:.08em;text-transform:uppercase;color:var(--stone);margin-right:4px}}
  .gdedhead{{font-size:11px;letter-spacing:.12em;text-transform:uppercase;color:var(--red);font-weight:600;margin-bottom:12px}}
  .gdedhead strong{{color:var(--ink)}}
  .gdform{{display:grid;grid-template-columns:1fr 1fr;gap:10px 14px;margin-bottom:12px}}
  .gdform .wide{{grid-column:1 / -1}}
  .gdform textarea.inp{{min-height:0}}
  .gdhours{{display:grid;grid-template-columns:96px minmax(0,1fr);gap:6px 10px;align-items:center}}
  .gdhours label{{font-size:12.5px;color:var(--ink-soft)}}
  .gdcheck{{display:flex;gap:9px;align-items:center;font-size:13px;color:var(--ink);margin:0 0 12px;cursor:pointer}}
  .gdcheck input{{width:18px;height:18px;accent-color:var(--red)}}
  @media(max-width:620px){{
    .gdform{{grid-template-columns:1fr}}
    .gdhist .h{{grid-template-columns:1fr;gap:1px}}
    .gdhours{{grid-template-columns:1fr}}
  }}

  .gdfoot .ver{{font-size:11.5px;color:var(--stone);margin-right:auto}}
  @media(max-width:900px){{
    .gd{{grid-template-columns:1fr}}
    .gdmap{{position:static}}
    #gd-map{{aspect-ratio:4/3;max-height:46vh}}
    .gdfacts{{grid-template-columns:1fr;gap:1px 0}}
    .gdfacts dd{{margin-bottom:7px}}
  }}

  /* ---------- pages builder ---------- */
  .pgblk{{background:var(--paper-2);border:1px solid var(--line);border-radius:var(--radius);margin:0 0 12px}}
  .pgblk .bh{{display:flex;align-items:center;gap:10px;padding:8px 14px;border-bottom:1px solid var(--line-2);background:var(--paper)}}
  .pgblk .bh .k{{font-size:10.5px;letter-spacing:.14em;text-transform:uppercase;font-weight:700;color:var(--ink)}}
  .pgblk .bh .sp{{flex:1}}
  .pgblk .bh button{{background:none;border:1px solid var(--line);border-radius:3px;color:var(--ink-soft);
    cursor:pointer;font-size:13px;padding:2px 9px;line-height:1.4}}
  .pgblk .bh button:hover{{color:var(--ink);border-color:var(--stone)}}
  .pgblk .bb{{padding:12px 14px}}
  .pgaddbar{{display:flex;gap:8px;flex-wrap:wrap;margin:16px 0 0;padding:14px;border:1.5px dashed var(--line);
    border-radius:var(--radius);align-items:center}}
  .pgaddbar .lab{{font-size:10.5px;letter-spacing:.14em;text-transform:uppercase;color:var(--stone);font-weight:700;margin-right:4px}}
  .pgrow .addr{{font-family:ui-monospace,Menlo,monospace;font-size:12px;color:var(--red)}}

{BAR_CSS}
  /* ---------- operations & inventory ---------- */
  body.role-desk .staffonly{{display:none !important}}
  .invstart{{margin-bottom:22px;border-color:var(--ink);padding:20px 22px}}
  .invstart h3{{font-family:var(--fd);font-weight:600;font-size:19px;margin:0 0 4px;color:var(--ink)}}
  .invstart p{{margin:0 0 14px;color:var(--ink-soft);max-width:62ch}}
  .invstart .bigbtn{{font-size:13px;padding:14px 22px}}
  .invstart .or{{margin:18px 0 8px;padding-top:14px;border-top:1px solid var(--line-2);font-size:12px;letter-spacing:.1em;text-transform:uppercase;color:var(--stone)}}
  .invstart .row{{display:flex;gap:12px;flex-wrap:wrap;align-items:center}}
  .invcard{{background:var(--paper-2);border:1px solid var(--line);border-radius:var(--radius);padding:14px 18px;margin-bottom:10px;
    display:flex;align-items:center;gap:18px;flex-wrap:wrap}}
  .invcard.hot{{border-left:5px solid var(--red);background:#fff8f6}}
  .invcard.hot .t{{color:var(--red)}}
  .invcard.quiet{{opacity:.7}}
  .invcard .dt{{flex:none;width:78px;text-align:center;border-right:1px solid var(--line);padding-right:14px}}
  .invcard .dt .d{{font-family:Georgia,serif;font-size:24px;line-height:1}}
  .invcard .dt .m{{font-size:10px;letter-spacing:.18em;text-transform:uppercase;color:var(--red);font-weight:700}}
  .invcard .dt .w{{font-size:11px;color:var(--stone)}}
  .invcard .grow{{flex:1;min-width:220px}}
  .invcard .t{{font-family:var(--fd);font-size:16.5px;font-weight:600;display:flex;gap:8px;align-items:center;flex-wrap:wrap}}
  .invcard .meta{{font-size:12.5px;color:var(--ink-soft);line-height:1.5}}
  .invcard .meta b{{color:var(--ink)}}
  .invprog{{flex:none;width:150px}}
  .invprog .lab{{font-size:10px;letter-spacing:.12em;text-transform:uppercase;color:var(--stone);font-weight:700;margin-bottom:4px}}
  .invprog .track{{height:7px;background:var(--paper);border:1px solid var(--line);border-radius:5px;overflow:hidden}}
  .invprog .fill{{height:100%;background:#2c5c37}}
  .invprog .fill.part{{background:var(--red)}}
  .invsticky{{position:sticky;top:0;z-index:5;background:var(--paper-2);border:1px solid var(--line);border-radius:var(--radius);
    padding:12px 16px;margin-bottom:18px;display:flex;align-items:center;gap:14px;flex-wrap:wrap;box-shadow:0 2px 8px rgba(0,0,0,.06)}}
  .invsticky .grow{{flex:1;min-width:200px}}
  .invsticky .big{{font-family:var(--fd);font-size:17px;font-weight:600}}
  .invsticky .who{{font-size:12px;color:var(--stone)}}
  .invsticky .track{{height:6px;background:var(--paper);border:1px solid var(--line);border-radius:5px;overflow:hidden;margin-top:6px}}
  .invsticky .fill{{height:100%;background:#2c5c37;width:0}}
  @media(max-width:620px){{.invsticky{{padding:10px 12px;gap:8px}}.invsticky .big{{font-size:15px}}.invsticky .grow{{min-width:100%}}.invsticky .btn{{flex:1;padding:10px 8px}}}}
  .invarea{{background:var(--paper-2);border:1px solid var(--line);border-radius:var(--radius);margin-bottom:14px;overflow:hidden}}
  .invarea .ahead{{display:flex;align-items:center;gap:12px;padding:12px 16px;background:var(--paper);border-bottom:1px solid var(--line);cursor:pointer;margin:0}}
  .invarea .ahead .an{{font-family:var(--fd);font-size:16px;font-weight:600;flex:1}}
  .invarea .ahead .ac{{font-size:12px;color:var(--stone)}}
  .invarea .ahead .ac.ok{{color:#2c5c37;font-weight:700}}
  .invarea .ahead .chev{{color:var(--stone);transition:transform .15s;font-size:12px}}
  .invarea.closed .chev{{transform:rotate(-90deg)}}
  .invarea.closed .abody{{display:none}}
  .invarea.closed .ahead{{border-bottom:none}}
  .invrow{{display:grid;grid-template-columns:1fr 110px 120px;gap:12px;align-items:center;padding:9px 16px;border-top:1px solid var(--line-2)}}
  .invrow:first-child{{border-top:none}}
  @media(max-width:620px){{.invrow{{grid-template-columns:1fr 84px 96px;gap:8px;padding:9px 12px}}}}
  .invrow .nm{{font-size:14.5px;color:var(--ink)}}
  .invrow .nm small{{display:block;color:var(--stone);font-size:11.5px}}
  .invrow .par{{font-size:11px;color:var(--stone);text-align:right;letter-spacing:.04em}}
  .invrow .par b{{display:block;color:var(--ink);font-size:13px;letter-spacing:0}}
  .invrow input{{width:100%;min-height:44px;border:1px solid var(--line);border-radius:var(--radius);padding:8px 10px;
    font-family:var(--fb);font-size:17px;text-align:center;background:#fff;color:var(--ink)}}
  .invrow input:focus{{outline:2px solid var(--ink);outline-offset:-1px}}
  .invrow.low input:not(.invlab){{border-color:var(--red);background:#fff4f3;color:var(--red);font-weight:700}}
  .invrow input.invlab{{min-height:36px;font-size:13.5px;text-align:left;margin-top:5px;padding:6px 9px;font-weight:400;color:var(--ink);background:#fff;border-color:var(--line)}}
  .invrow .flag{{grid-column:1 / -1;font-size:12px;color:var(--red);font-weight:600;margin-top:-4px;display:none}}
  .invrow.low .flag{{display:block}}
  .invarea .anote{{padding:10px 16px 14px;border-top:1px solid var(--line-2)}}
  .invarea .anote textarea{{width:100%;border:1px solid var(--line);border-radius:var(--radius);padding:8px 10px;font-family:var(--fb);font-size:13px;min-height:44px;background:#fff;color:var(--ink)}}
  .invgroup{{background:var(--paper-2);border:1px solid var(--line);border-radius:var(--radius);margin-bottom:12px;overflow:hidden}}
  .invgroup .ghead{{display:flex;align-items:center;gap:12px;flex-wrap:wrap;padding:10px 16px;background:var(--paper);border-bottom:1px solid var(--line)}}
  .invgroup .ghead .gn{{font-family:var(--fd);font-size:15.5px;font-weight:600}}
  .invgroup .ghead .eact{{margin-left:auto}}
  .invitem{{display:grid;grid-template-columns:2fr 1fr 1fr auto;gap:12px;align-items:center;padding:8px 16px;border-top:1px solid var(--line-2);font-size:13.5px}}
  .invitem:nth-child(2){{border-top:none}}
  .invitem .in small{{display:block;color:var(--stone);font-size:11.5px}}
  @media(max-width:760px){{.invitem{{grid-template-columns:1fr 1fr;row-gap:4px}}.invitem .io{{display:none}}}}
  .invedit{{display:flex;gap:12px;flex-wrap:wrap;align-items:flex-end;padding:12px 16px;background:#fff8f6;border-left:4px solid var(--red);border-top:1px solid var(--line-2)}}
  .invedit label{{display:flex;flex-direction:column;font-size:10px;letter-spacing:.1em;text-transform:uppercase;color:var(--stone);font-weight:700;gap:3px}}
  .invedit .inp{{width:200px;text-transform:none;letter-spacing:0;font-weight:400}}
  .invedit .edacts{{margin-left:auto;display:flex;gap:6px;align-items:center}}

  /* ---------- residents ---------- */
  /* One card per unit: the header is a banner on its own ground, not a line
     floating in a long list, so where a household starts and ends is never
     in doubt. Rows sit tight inside. */
  .ucard{{background:var(--paper-2);border:1px solid var(--line);border-radius:var(--radius);
    margin-bottom:14px;overflow:hidden}}
  .uhead{{display:flex;align-items:center;gap:10px;font-family:var(--fd);font-weight:600;font-size:14px;
    color:var(--ink);padding:10px 16px;background:var(--paper);border-bottom:1px solid var(--line);letter-spacing:.04em;
    cursor:pointer;user-select:none}}
  .uhead .chev{{color:var(--stone);font-size:18px;line-height:1;transition:transform .15s;flex:0 0 auto}}
  .ucard.open .uhead .chev{{transform:rotate(90deg)}}
  .uhead .ucount{{margin-left:auto;font-family:var(--fb);font-weight:400;font-size:12px;color:var(--stone);letter-spacing:0}}
  .uhead.role .chev,.uhead.role .ucount{{color:#b7b0a5}}
  .ucard .ubody{{display:none}}
  .ucard.open .ubody{{display:block}}
  .ucard:not(.open) .uhead{{border-bottom:none}}
  /* Staff, not a household: the role card wears ink so it never reads as a unit. */
  .uhead.role{{background:var(--ink);color:var(--paper);border-bottom-color:var(--ink);
    font-size:12px;letter-spacing:.14em;text-transform:uppercase}}
  .mini.off{{background:transparent;border-color:var(--line-2);color:#c3bbae;cursor:default;pointer-events:none}}
  .unithead{{display:flex;align-items:center;gap:10px;font-family:var(--fd);font-weight:600;font-size:14px;color:var(--ink);
    padding:14px 16px 6px;letter-spacing:.04em}}
  .flagmany{{display:inline-block;font-size:10px;letter-spacing:.12em;text-transform:uppercase;font-weight:600;
    background:#f0e2e2;color:#8a2b2b;border-radius:100px;padding:3px 10px}}
  .rpills{{display:flex;gap:6px;flex-wrap:wrap;align-items:center}}
  .rrow{{display:grid;gap:12px;grid-template-columns:1.6fr 1fr 1.1fr auto;align-items:center;
    padding:8px 16px;border-top:1px solid var(--line-2)}}
  .ucard .rrow:first-of-type{{border-top:none}}
  .rname{{font-size:14px;color:var(--ink);font-weight:500}}
  .rname em{{display:block;font-style:normal;font-size:12px;color:var(--stone);font-weight:400;margin-top:2px}}
  .rcode{{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:13px;background:#eae3d8;
    padding:4px 9px;border-radius:3px;color:#4a4238;white-space:nowrap}}
  .rrow .pill{{justify-self:start}}
  .rrow.off .rname,.rrow.off .rcode{{opacity:.45}}
  @media(max-width:900px){{ .rrow{{grid-template-columns:1fr 1fr;row-gap:8px}} }}

  /* ---------- messages ---------- */
  .mshade{{height:16px;max-width:520px;border-radius:100px;margin:6px 0 2px;
    background:repeating-linear-gradient(90deg,#e6ded2 0 16px,#efe9e0 16px 34px)}}
  .mrow{{background:var(--paper-2);border:1px solid var(--line);border-radius:var(--radius);padding:14px 16px;margin-bottom:8px}}
  body:not(.role-owner) .owneronly{{display:none !important}}
  .tmrow{{display:grid;grid-template-columns:1fr 150px 92px;gap:10px;align-items:center;padding:9px 0;border-top:1px solid var(--line)}}
  .tmrow:first-child{{border-top:0;padding-top:0}}
  .tmname{{width:100%;border:1px solid transparent;background:transparent;font-family:var(--fd);font-weight:600;font-size:15px;
    color:var(--ink);padding:3px 7px;margin-left:-8px;border-radius:3px}}
  .tmname:hover,.tmname:focus{{border-color:var(--line);background:var(--paper-2);outline:none}}
  .tmmail{{display:block;font-size:12.5px;color:var(--stone);word-break:break-all}}
  .tmsel{{padding:6px 9px;font-size:13px}}
  .tmfixed{{font-size:13.5px;color:var(--ink)}}
  .tmyou{{font-size:10.5px;letter-spacing:.12em;text-transform:uppercase;color:var(--stone);margin-left:8px}}
  .tmact{{text-align:right}}
  .tmadd{{display:grid;grid-template-columns:1fr 1.3fr 150px auto;gap:10px;align-items:center;margin-top:12px;padding-top:14px;border-top:1px solid var(--line)}}
  .tmnote{{font-size:13px;line-height:1.5;color:var(--ink-soft);margin-top:14px;padding:10px 12px;border-left:3px solid var(--line);background:var(--paper-2)}}
  .tmnote.warn{{border-left-color:var(--red);color:var(--ink)}}
  .tmnote .mini{{margin-left:8px}}
  .tmh{{font-size:10.5px;letter-spacing:.14em;text-transform:uppercase;color:var(--stone);font-weight:600;margin:22px 0 6px}}
  .tmsug{{display:flex;flex-wrap:wrap;align-items:center;gap:6px 12px;padding:7px 0;border-top:1px solid var(--line);font-size:13.5px}}
  .tmsug .why{{color:var(--stone);font-size:12.5px;flex:1;min-width:160px}}
  @media(max-width:640px){{.tmrow{{grid-template-columns:1fr 132px}}.tmact{{grid-column:1/-1;text-align:left}}
    .tmadd{{grid-template-columns:1fr}}.tmrow .mini,.tmadd .mini,.tmsug .mini{{min-height:40px}}}}
  .lrow{{display:grid;grid-template-columns:150px 1fr;gap:4px 16px;padding:10px 0;border-top:1px solid var(--line);font-size:14px}}
  .lrow:first-child{{border-top:0}}
  .lwhen{{color:var(--stone);font-size:13px;line-height:1.5}}
  .lwho{{display:block;color:var(--stone);font-size:12px;overflow-wrap:anywhere}}
  .lact{{font-size:11px;letter-spacing:.12em;text-transform:uppercase;font-weight:600;color:var(--red);margin-right:8px}}
  .lwhom{{font-family:var(--fd);font-weight:600;color:var(--ink)}}
  .lch{{color:var(--stone);font-size:13px;margin-top:3px;line-height:1.5}}
  .lch b{{color:var(--ink);font-weight:500}}
  @media(max-width:560px){{.lrow{{grid-template-columns:1fr;gap:2px}}}}
  .mtop{{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:9px}}
  .munit{{font-family:var(--fd);font-weight:600;font-size:14.5px;color:var(--ink)}}
  .mkind{{font-size:11px;letter-spacing:.14em;text-transform:uppercase;font-weight:600;border:1px solid var(--line);
    border-radius:100px;padding:4px 11px;color:var(--stone)}}
  .mstate{{font-size:11px;letter-spacing:.14em;text-transform:uppercase;font-weight:600;border-radius:100px;padding:4px 11px}}
  .mstate.new{{background:var(--red);color:#fff}}
  .mstate.replied{{background:#eae4da;color:#5c5548}}
  .mwhen{{margin-left:auto;font-size:13px;color:var(--stone)}}
  .mtext{{font-size:16px;color:var(--ink-body)}}

  /* ---------- instructions ---------- */
  .docs{{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(255px,1fr))}}
  .doc{{display:block;background:var(--paper-2);border:1px solid var(--line);border-radius:var(--radius);padding:16px 18px}}
  .doc:hover{{border-color:var(--red)}}
  .doc .dt{{display:block;font-family:var(--fd);font-weight:600;font-size:15.5px;color:var(--ink);line-height:1.25}}
  .doc .dd{{display:block;font-size:14px;color:var(--ink-soft);margin-top:8px;line-height:1.5}}
  .doc .dm{{display:block;font-size:11px;letter-spacing:.16em;text-transform:uppercase;color:var(--stone);margin-top:14px;font-weight:500}}

  .prose{{max-width:74ch}}
  .prose h2{{font-size:17px;margin:24px 0 8px}}
  .prose h3{{font-size:14.5px;margin:18px 0 6px}}
  .prose p{{margin:0 0 14px}}
  .prose ol,.prose ul{{margin:0 0 16px;padding-left:22px}}
  .prose li{{margin-bottom:8px}}
  .prose table{{width:100%;border-collapse:collapse;margin:8px 0 20px;font-size:15px}}
  .prose th{{text-align:left;font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--stone);
    padding:10px 12px;border-bottom:1px solid var(--line);font-weight:600}}
  .prose td{{padding:12px;border-bottom:1px solid var(--line-2);vertical-align:top}}
  .tblwrap{{overflow-x:auto}}
  .callout{{background:#f4ecd9;border-radius:var(--radius);padding:18px 20px;margin:18px 0;font-size:15px;color:#5b4a1f;line-height:1.55}}
  .callout strong{{color:#3d3212}}
  .swatches{{display:flex;gap:10px;flex-wrap:wrap;margin:6px 0 18px}}
  .sw{{width:110px}}
  .sw .chip2{{height:56px;border-radius:var(--radius);border:1px solid rgba(0,0,0,.08)}}
  .sw .nm{{font-size:12px;color:var(--ink);margin-top:7px}}
  .sw .hx{{font-size:11px;color:var(--stone);font-family:ui-monospace,Menlo,monospace}}
  /* ---------- dialogs: clear verbs instead of the browser's OK/Cancel ---------- */
  #dlg-wrap{{position:fixed;inset:0;background:rgba(22,22,26,.45);z-index:950;display:none;
    align-items:flex-start;justify-content:center;padding:12vh 16px 16px}}
  #dlg{{background:var(--paper-2);border:1px solid var(--line);border-radius:8px;max-width:440px;width:100%;
    padding:20px 22px;box-shadow:0 18px 50px rgba(0,0,0,.28)}}
  #dlg-t{{font-family:var(--fd);font-weight:600;font-size:19px;color:var(--ink);line-height:1.25}}
  #dlg-p{{font-size:14px;color:var(--ink-soft);line-height:1.5;margin-top:8px}}
  #dlg-f{{display:grid;gap:10px;margin-top:14px}}
  #dlg-f label{{display:block;font-size:11px;letter-spacing:.12em;text-transform:uppercase;color:var(--stone);font-weight:600;margin-bottom:4px}}
  #dlg-f input{{width:100%;border:1px solid var(--line);border-radius:var(--radius);background:var(--paper-2);
    padding:10px 12px;font-size:15px;font-family:inherit;color:var(--ink)}}
  #dlg-b{{display:flex;flex-direction:column;gap:8px;margin-top:16px}}
  /* the event editor runs back-of-house: tighter rows, labels that whisper,
     more form and less air, per the desk's word. Scoped so the resident-facing
     doctrine (big targets, big type) stays untouched elsewhere. */
  #scr-editor .form{{gap:10px 14px}}
  #scr-editor .inp{{padding:7px 10px;font-size:13.5px}}
  #scr-editor .fl{{font-size:10px}}
  #scr-editor .hint{{font-size:11.5px}}
  #scr-editor .picks{{gap:6px}}
  /* combo fields: the arrow opens the standing list from Settings; typing stays free */
  .combo{{position:relative}}
  .combo .inp{{padding-right:34px}}
  .combo-btn{{position:absolute;right:1px;top:1px;bottom:1px;width:32px;border:0;background:transparent;color:var(--stone);cursor:pointer;font-size:13px}}
  .combo-btn:hover{{color:var(--ink)}}
  .combo-menu{{position:absolute;top:calc(100% + 4px);left:0;right:0;background:var(--paper-2);border:1px solid var(--line);
    border-radius:var(--radius);box-shadow:0 12px 30px rgba(0,0,0,.14);z-index:80;max-height:250px;overflow:auto;display:none}}
  .combo-menu.open{{display:block}}
  .combo-menu button{{display:block;width:100%;text-align:left;padding:9px 12px;border:0;background:none;font:inherit;font-size:13.5px;color:var(--ink);cursor:pointer}}
  .combo-menu button:hover{{background:var(--paper)}}
  /* the booking form: fields sized to what they hold, folded until called for */
  .bkgrid{{display:grid;gap:12px 16px;grid-template-columns:repeat(6,1fr)}}
  .bkgrid .sp1{{grid-column:span 1}}
  .bkgrid .sp3{{grid-column:span 3}}
  .bkgrid .sp6{{grid-column:span 6}}
  @media(max-width:700px){{
    .bkgrid{{grid-template-columns:repeat(2,1fr)}}
    .bkgrid .sp3,.bkgrid .sp6{{grid-column:span 2}}
    .bkgrid .sp1{{grid-column:span 1}}
  }}
  /* dashboard rsvp rows: the chevron says open or closed at a glance */
  .rchev{{flex:0 0 14px;color:var(--stone);font-size:19px;line-height:1;transition:transform .15s;display:inline-block}}
  .rchev.open{{transform:rotate(90deg)}}
  .dlgbtn{{border:1px solid var(--line);border-radius:var(--radius);background:var(--paper-2);color:var(--ink);
    padding:12px 14px;font-size:13.5px;font-weight:600;letter-spacing:.04em;cursor:pointer;font-family:inherit;text-align:center;min-height:44px}}
  .dlgbtn.primary{{background:var(--red);border-color:var(--red);color:#fff}}
  .dlgbtn.quiet{{border-color:transparent;color:var(--stone);font-weight:500}}
  .dlgbtn:hover{{border-color:var(--ink)}}
  .dlgbtn.primary:hover{{border-color:var(--red);opacity:.92}}
  .toast{{position:fixed;left:50%;bottom:28px;transform:translateX(-50%) translateY(20px);background:var(--ink);color:#f2efe9;
    padding:14px 22px;border-radius:var(--radius);font-size:15px;opacity:0;pointer-events:none;transition:.25s;z-index:90;max-width:92vw}}
  .toast.show{{opacity:1;transform:translateX(-50%)}}
  .toast.warn{{background:#8a2b2b}}
  button{{font-family:var(--fb);cursor:pointer}}
  button.btn,button.mini{{appearance:none}}
  button:disabled{{opacity:.45;cursor:not-allowed}}
  input.inp,select.inp{{appearance:none}}
  input.inp:focus,textarea.inp:focus,select.inp:focus{{outline:none;border-color:var(--red)}}
  select.inp{{background-image:linear-gradient(45deg,transparent 50%,var(--stone) 50%),linear-gradient(135deg,var(--stone) 50%,transparent 50%);
    background-position:calc(100% - 20px) 50%,calc(100% - 14px) 50%;background-size:6px 6px;background-repeat:no-repeat;padding-right:40px}}
  .check{{display:flex;gap:12px;align-items:center;font-size:15px;color:var(--ink-body)}}
  .check input{{width:20px;height:20px;accent-color:var(--red)}}
  .picks .pick.on{{background:var(--ink);color:var(--paper-2);border-color:var(--ink)}}
  .edates{{grid-column:1/-1;padding:6px 22px 16px;background:#faf7f2;border-top:1px dashed var(--line-2)}}
  .edrow{{display:flex;align-items:center;gap:12px;padding:8px 0;border-top:1px solid var(--line-2);flex-wrap:wrap}}
  .edrow:first-child{{border-top:none}}
  .edwhen{{font-size:15px;color:var(--ink);flex:0 0 220px}}
  .fmtbar{{display:flex;gap:6px;margin-bottom:8px}}
  .fmtbar .mini{{min-width:44px;justify-content:center;background:var(--paper-2)}}
  .desced{{min-height:150px;line-height:1.55;white-space:pre-wrap;overflow-y:auto;cursor:text}}
  .desced:empty::before{{content:attr(data-ph);color:var(--stone);pointer-events:none}}
  .pgblk .desced{{min-height:96px}}
  .pgblk .fmtbar{{margin-bottom:6px}}
  .desced strong{{font-weight:700}} .desced em{{font-style:italic}} .desced u{{text-decoration:underline}}
  .desced a{{color:var(--red);text-decoration:underline}}
  .desced ul,.desced ol{{margin:4px 0;padding-left:1.4em}} .desced li{{margin:0}}
  .chart{{width:100%;height:auto;display:block}}
  .chart .bar{{fill:#cfc6b8}} .chart .bar.hot{{fill:var(--ink)}}
  .chart .tick{{font-size:11px;fill:var(--stone);font-family:var(--fb)}}
  .period{{display:flex;gap:6px}}
  .period button{{border:1px solid var(--line);background:var(--paper-2);border-radius:100px;padding:8px 14px;font-size:12px;letter-spacing:.1em;text-transform:uppercase;font-weight:600;color:var(--stone)}}
  .period button.on{{background:var(--ink);color:var(--paper-2);border-color:var(--ink)}}
  .sval small{{font-weight:400;color:var(--stone);font-size:12px}}
  .twocol{{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(300px,1fr))}}
  .mocknote{{background:#16161a;color:#c9c2b6;font-size:12px;letter-spacing:.1em;text-align:center;padding:10px 16px;text-transform:uppercase}}
</style>
</head>
<body>

<div class="mocknote" id="sysbar">Connecting&hellip;</div>

<input class="state" type="radio" name="scr" id="s-dash" checked>
{"".join(f'<input class="state" type="radio" name="scr" id="s-{s}">' for s in SCREENS if s != "dash")}

<div class="chrome">
<div class="topbar"><div class="inner">
  <div class="brand">181 Fremont<small>Resident Experiences &middot; Admin</small></div>
  <div class="whowrap">
    <div class="who" id="who">Resident Experiences<strong>181 Fremont &middot; Level 39</strong></div>
    <a class="signout" href="/cdn-cgi/access/logout" title="Ends this admin sign-in, so the next person can enter their own email">Sign out</a>
  </div>
</div></div>
<nav class="navbar"><div class="inner">
  {NAV_TOP}
</div></nav>
{NAV_SUBS}
</div>

<div class="body">

<!-- ================= DASHBOARD ================= -->
<section class="screen" id="scr-dash"><div class="wrap">
  <div class="phead"><h1>Dashboard</h1><div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap"><div class="period" id="period"><button data-period="7" data-days="7">7 days</button><button data-period="30" data-days="30" class="on">30 days</button><button data-period="90" data-days="90">90 days</button></div><button class="mini ghost" id="dash-fold" data-dashfold title="Folds the analytics away, so the RSVP work sits right at the top">Hide the charts</button><button class="mini" data-export title="Downloads a CSV that opens in Excel">Download CSV</button></div></div>
  <div class="psub" id="dash-period">Loading&hellip;</div>
  <div class="callout" id="dash-note" style="display:none;margin:0 0 18px"></div>

  <div class="kpis" id="kpis"></div>

  <div id="dash-viz">
  <div class="sec">
    <h2>Visits by day</h2>
    <div class="sd">One visit is one person opening the calendar, however many pages they look at. Tuesdays and Thursdays are marked darker, since that is when the building gathers.</div>
    <div class="card" id="daychart"></div>
  </div>

  <div class="sec twocol">
    <div>
      <h2>Where the traffic came from</h2>
      <div class="sd">Each QR standee and the weekly email carry their own link, so every scan and click is attributable.</div>
      <div class="card" id="sources"></div>
    </div>
    <div>
      <h2>What residents open it on</h2>
      <div class="sd">Useful for deciding what to design for. The site is built for the iPad first.</div>
      <div class="card" id="devices"></div>
    </div>
  </div>

  <div class="sec twocol">
    <div>
      <h2>Live calendar by category</h2>
      <div class="sd">Upcoming dates, grouped the way the budget lines are.</div>
      <div class="card" id="bycat"></div>
    </div>
    <div>
      <h2>Coming up</h2>
      <div class="sd">The next six dates on the resident calendar.</div>
      <div class="card" id="nextlist"></div>
    </div>
  </div>
  <div class="flrow" style="margin-top:16px"><span style="font-size:11px;letter-spacing:.12em;text-transform:uppercase;color:var(--stone);font-weight:600">How to read these figures</span>{info("With about ten year-round residents, two people is 20&percnt;. Every figure shows a count alongside its percentage, and month-to-month swings read as noise until three months agree. Events hosted by others are listed but not counted: Caf&eacute; 181 appears on the resident calendar and is excluded from engagement figures, so nothing here credits Resident Experiences with someone else&rsquo;s attendance. Traffic is measured without cookies and without identifying anyone. RSVP figures come from sign-ups on the site; Arrived marks record who came. Staff role accounts (the desk, leadership) hold real seats, so capacity lines count them, but every reported figure here and in the CSV is residents only; a rollup line says when staff are in the room.")}</div>
  </div>

  <div class="sec">
    <div style="display:flex;align-items:baseline;justify-content:space-between;gap:12px;flex-wrap:wrap">
      <div style="display:flex;align-items:center;gap:8px"><h2>RSVPs</h2>{info("Confirmed parties and heads for upcoming dates, with waitlists. Open an event to see who, by unit; a unit appearing twice for one event is worth a glance, since a household can double-count itself. Edit or cancel any RSVP from the list, and a note to the resident opens ready to send from your own mailbox, web or desktop Outlook. On the day, Check in beside each party works the door: the whole party in one tap, a typed number when fewer came, and a door note for the row. Resident-hosted private events ride this same list with their guest panels. Passed events keep their lists under Past events at the foot, with the arrival tally and an Email guests draft for the thank-you or the survey.")}</div>
      <button class="mini" data-addrsvp title="For the resident who phones the desk or asks in passing">Add an RSVP for someone</button>
    </div>
    <div class="card" id="ar-card" style="display:none;margin-bottom:10px">
      <div id="ar-head" style="display:none;font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--red);font-weight:600;margin-bottom:12px"></div>
      <div style="display:grid;gap:12px 16px;grid-template-columns:repeat(auto-fit,minmax(190px,1fr))">
        <div class="field"><label class="fl" for="ar-person">Person</label><select class="inp" id="ar-person"></select></div>
        <div class="field"><label class="fl" for="ar-event">Event</label><select class="inp" id="ar-event"></select></div>
        <div class="field"><label class="fl" for="ar-count">Party, or outside guests</label><select class="inp" id="ar-count"><option>1</option><option>2</option><option>3</option><option>4</option><option>5</option><option>6</option></select></div>
        <div class="field"><label class="fl" for="ar-names">Their names, optional</label><input class="inp" id="ar-names" autocapitalize="words"></div>
      </div>
      <div id="ar-dish" style="display:none;margin-top:12px">
        <div class="flrow"><span class="fl" style="font-size:10.5px;letter-spacing:.12em;text-transform:uppercase;color:var(--stone);font-weight:600">What they are bringing</span>{info("This event is a potluck. Pick the kind and name the dish, the same two things a resident picks when they RSVP themselves. It lands on the menu board residents see, dishes only, no names. Leave both blank if they are coming empty-handed.")}</div>
        <div style="display:grid;gap:12px 16px;grid-template-columns:minmax(150px,220px) 1fr;margin-top:6px">
          <div class="field"><label class="fl" for="ar-cat">Kind</label><select class="inp" id="ar-cat"><option value="">Nothing</option><option value="main">Main</option><option value="side">Side</option><option value="dessert">Dessert</option><option value="drink">Drink</option></select></div>
          <div class="field"><label class="fl" for="ar-brings">The dish</label><input class="inp" id="ar-brings" maxlength="80" autocapitalize="sentences" placeholder="Green bean casserole"></div>
        </div>
      </div>
      <div style="display:flex;gap:10px;margin-top:14px;align-items:center">
        <button class="btn" data-savearsvp>Save RSVP</button>
        <button class="mini ghost" data-closearsvp>Close</button>
      </div>
      <div class="hint" style="margin-top:8px">Capacity and the waitlist apply the same as on the site, so one queue stays one queue: if the event is full or others are waiting, this RSVP queues too. Saving for someone who already has an RSVP updates theirs.</div>
    </div>
    <div class="card" id="rsvplist"></div>
  </div>

</div></section>

<!-- ================= EVENTS ================= -->
<section class="screen" id="scr-events">
  <input class="state" type="radio" name="filt" id="f-all" checked>
  <input class="state" type="radio" name="filt" id="f-live">
  <input class="state" type="radio" name="filt" id="f-draft">
  <input class="state" type="radio" name="filt" id="f-unpublished">
  <input class="state" type="radio" name="filt" id="f-archived">
  <div class="wrap">
    <div class="phead"><h1>Events</h1><div style="display:flex;gap:10px;flex-wrap:wrap;align-items:center"><label class="mini ghost" for="s-arch" style="min-height:38px;display:inline-flex;align-items:center" title="Passed and cancelled events, with their asset kits, kept for reference">Archive &middot;&nbsp;<span id="arch-count-e">0</span></label><button class="btn ghost" data-publish title="Rebuild the resident calendar from what is saved">Publish calendar</button><button class="btn" data-new>+ New Event</button></div></div>
    <div class="psub" id="evcount">Loading&hellip;</div>
  </div>
  <div class="wrap">
    <div class="card" style="margin-bottom:16px">
      <div style="display:flex;gap:16px 22px;flex-wrap:wrap;align-items:flex-end">
        <div class="field"><label class="fl" for="w-weeks">Full details, weeks out</label>
          <select class="inp" id="w-weeks" style="width:auto">{"".join(f'<option value="{n}">{n} week{"s" if n > 1 else ""}</option>' for n in range(1, 13))}</select></div>
        <div class="field"><label class="fl" for="w-months">Calendar shows, months out</label>
          <select class="inp" id="w-months" style="width:auto">{"".join(f'<option value="{n}">{n} month{"s" if n > 1 else ""}</option>' for n in range(1, 5))}</select></div>
        <button class="mini" data-savewindow style="margin-bottom:2px">Save window</button>
      </div>
      <div class="hint" style="margin-top:10px">The calendar window. Inside the first number, an event is fully open: its page, RSVP, and
      Add to My Calendar. Beyond it but inside the second, the date shows shaded with its title, nothing clickable, so plans can still
      change. Past the second number the calendar ends. Both slide forward on their own with every rebuild.</div>
    </div>
  </div>
  <div class="wrap"><div class="tabs">
    <label for="f-all">All</label><label for="f-live">Live</label><label for="f-draft">Drafts</label><label for="f-unpublished">Unpublished</label><label for="f-archived">Archived</label>
  </div></div>
  <div class="wrap"><div class="emptynote">Unpublishing pulls an event from the resident calendar and holds its RSVPs, so it can go back up unchanged.</div>
    <div class="evlist" id="evlist"></div></div>
</section>

<!-- ================= EVENT EDITOR ================= -->
<section class="screen" id="scr-editor"><div class="wrap">
  <label class="back" for="s-events">&larr; Back to events</label>
  {radios("cat", CATEGORIES, 4)}
  {radios("co", ["Count it", "List only"], 0)}
  {radios("rt", RSVP_TYPES, 2)}
  {radios("pm", ["1", "2", "3", "4", "5"], 2)}
  <div class="phead"><h1 id="ed-title">Edit event</h1><span class="pill draft" id="ed-pill">Draft</span></div>
  <div class="psub" id="ed-sub"></div>
  <div class="callout" id="ed-draftnote" style="display:none;margin:14px 0 4px"></div>

  <div class="form">
    <div class="field f-full" id="ed-occ" style="display:none"><div class="flrow"><label class="fl" for="f-occ">Editing which date</label>{info("A series is one row per date, so a single week can be moved or skipped without touching the rest. Choose The whole series to change every upcoming date in one save, or one date to touch it alone.")}</div>
      <select class="inp" id="f-occ"></select></div>
    <div class="field f-full" id="ed-scope" style="display:none"><label class="check"><input type="checkbox" id="f-scope" checked> Apply these changes to every upcoming date of this series (<span id="f-scope-n">0</span>)</label></div>
    <div class="field f-full"><label class="fl" for="f-title">Event title</label><input class="inp" id="f-title" autocapitalize="words"></div>
    <div class="field f-full"><div class="flrow"><label class="fl">Category</label>{info("Categories match the budget line items, so the monthly report rolls up against what Scott already sees. When an event could sit in two, the budget that pays for it decides.")}</div><div class="picks">{picks("cat", CATEGORIES)}</div></div>
    <div class="field f-full drow">
      <div><div class="flrow"><label class="fl" for="f-date" id="f-date-label">Event start date</label><span id="ed-dateinfo" style="display:none">{info("This is the next date of the series, shown for reference. Editing the whole series changes the details on every upcoming date and leaves the dates themselves where they are. To move one date or take one off the calendar, choose that date in the picker at the top of this form.")}</span></div><input class="inp" type="date" id="f-date"></div>
      <div id="ed-date2"><div class="flrow"><label class="fl" for="f-date2">Event end date</label>{info("Leave blank for a single-day event. A later day makes one entry per day, so a three-day Fleet Week becomes three; each day can then be moved or skipped on its own, and residents RSVP per day.")}</div><input class="inp" type="date" id="f-date2"></div>
      <div><label class="fl" for="f-start">Start time</label><input class="inp" id="f-start" placeholder="5:30 PM" inputmode="text"></div>
      <div><label class="fl" for="f-end">End time</label><input class="inp" id="f-end" placeholder="7:30 PM"></div>
    </div>
    <div class="hint f-full" id="ed-date2note" style="margin:-6px 0 0"></div>
    <div class="field"><label class="fl" for="f-loc">Location</label><div class="combo"><input class="inp" id="f-loc" list="locs"><button type="button" class="combo-btn" data-combo="f-loc|locations" title="Pick from the Locations list, kept under Settings">&#9662;</button><div class="combo-menu" data-combo-menu="f-loc"></div></div><datalist id="locs"><option value="Level 39, Residents’ Club"><option value="Level 7 Terrace"><option value="Lobby"><option value="Fitness Center"></datalist></div>
    <div class="field"><div class="flrow"><label class="fl" for="f-host">Hosted by</label>{info("Shown on the event page so residents know who to ask. The list is kept under Settings.")}</div><div class="combo"><input class="inp" id="f-host" list="hosts" autocapitalize="words"><button type="button" class="combo-btn" data-combo="f-host|hosts" title="Pick from the Hosts list, kept under Settings">&#9662;</button><div class="combo-menu" data-combo-menu="f-host"></div></div><datalist id="hosts"><option value="Resident Experiences"><option value="Leigh Anne"><option value="Front desk"></datalist></div>
    <div class="field"><div class="flrow"><label class="fl">Count in engagement reporting</label>{info("Choose List only whenever the host is not Resident Experiences, so nothing credits you with someone else&rsquo;s attendance. The calendar carries everything happening in the building either way.")}</div><div class="picks">{picks("co", ["Count it", "List only, don’t count"])}</div></div>
    <div class="field f-full" id="rp-builder"><div class="flrow"><label class="fl">Repeats</label>{info("For the standing rhythm: every Tuesday, the last Friday of the month. Each date becomes its own entry. A run of consecutive days is not a repeat; give it an end date above instead.")}</div>
      <div class="picks" id="rp-picks">
        <label class="pick on" data-rp="none">Does not repeat</label>
        <label class="pick" data-rp="weekly">Weekly</label>
        <label class="pick" data-rp="monthly">Monthly</label>
      </div>
      <div id="rp-weekly" class="rp-row" style="display:none">
        <span class="fl" style="margin:14px 0 8px">On these days</span>
        <div class="picks" id="rp-days">
          <label class="pick" data-wd="0">Sunday</label><label class="pick" data-wd="1">Monday</label>
          <label class="pick" data-wd="2">Tuesday</label><label class="pick" data-wd="3">Wednesday</label>
          <label class="pick" data-wd="4">Thursday</label><label class="pick" data-wd="5">Friday</label>
          <label class="pick" data-wd="6">Saturday</label>
        </div>
      </div>
      <div id="rp-monthly" class="rp-row" style="display:none">
        <span class="fl" style="margin:14px 0 8px">Which day of the month</span>
        <div style="display:flex;gap:10px;flex-wrap:wrap">
          <select class="inp" id="rp-ord" style="width:auto"><option>First</option><option>Second</option><option>Third</option><option>Fourth</option><option selected>Last</option></select>
          <select class="inp" id="rp-wd" style="width:auto"><option value="0">Sunday</option><option value="1">Monday</option><option value="2">Tuesday</option><option value="3">Wednesday</option><option value="4">Thursday</option><option value="5">Friday</option><option value="6">Saturday</option></select>
        </div>
      </div>
      <div id="rp-ends" class="rp-row" style="display:none">
        <span class="fl" style="margin:14px 0 8px">Ends</span>
        <div class="picks" id="rp-endpicks">
          <label class="pick on" data-en="cal">End of the calendar</label>
          <label class="pick" data-en="count">After a number of times</label>
          <label class="pick" data-en="date">On a date</label>
        </div>
        <div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:10px;align-items:center">
          <input class="inp" type="number" id="rp-times" min="2" max="60" value="6" style="width:120px;display:none">
          <input class="inp" type="date" id="rp-until" style="width:auto;display:none">
          {info("The resident calendar runs to a fixed end and is extended season by season, so a series runs to the calendar&rsquo;s end rather than forever.")}
        </div>
      </div>
      <div class="hint" id="rp-preview" style="margin-top:10px"></div>
    </div>
    <div class="field f-full"><div class="flrow"><label class="fl" for="f-series">Repeats, as shown to residents</label>{info("The line on the event page under the date, like Every Tuesday or October 9 to 11. It writes itself from the rule or the date range; edit it if you would say it differently.")}</div><input class="inp" id="f-series" placeholder="Writes itself; edit if you like"></div>
    <div class="field f-full"><label class="fl">RSVP type</label>
      <div class="picks">
        <span class="pickpair"><label class="pick" for="rt-0">None</label>{info("A drop-in. The page shows the full details with no button: nobody signs up, nothing is counted ahead, and residents simply come. Right for happy hours and open houses.")}</span>
        <span class="pickpair"><label class="pick" for="rt-1">Guest count only</label>{info("For events residents attend freely but may bring outside guests to. Collects only the number of guests coming, so the building knows who to expect at the door; residents themselves are not counted or seated.")}</span>
        <span class="pickpair"><label class="pick" for="rt-2">Seat</label>{info("Holds real seats for residents and their parties, up to the party size set below. Capacity fills into one waitlist shared with the desk, and freed seats go to the front of that line with Confirm seats on the Dashboard.")}</span>
        <span class="pickpair"><label class="pick" for="rt-3">Paid seat</label>{info("Seats held exactly as Seat, with the price shown beside the RSVP button and on the page. Payment itself stays off the site; staff arrange it, and the page says seats are held.")}</span>
        <span class="pickpair"><label class="pick" for="rt-4">Partner email</label>{info("For an event hosted with a partner building, held offsite, where their team keeps the list. The page shows an Offsite tag in bronze, and the button opens an email to the partner's address with the event named in the subject. Nothing lands on our Dashboard, and Add to My Calendar works as usual. Put the venue in Location and the partner in Hosted by.")}</span>
      </div></div>
    <div class="field f-full" id="ed-partner" style="display:none"><div class="flrow"><label class="fl" for="f-partner">Partner RSVP email</label>{info("Where resident RSVPs go for this event. The RSVP by Email button opens a message to this address; the resident's name and unit are prompted in the body. The Close RSVPs switch still works once the host says their list is set.")}</div><input class="inp" id="f-partner" type="email" inputmode="email" autocapitalize="none" spellcheck="false" placeholder="events@partnerbuilding.com"></div>
    <div class="field f-full" id="ed-address" style="display:none"><div class="flrow"><label class="fl" for="f-address">Street address, for calendar apps</label>{info("Optional. When set, Add to My Calendar files the event at this address, so tapping the entry maps residents to the venue rather than to 181 Fremont. It also appears quietly under Where on the event page. Without it, the calendar entry carries the Location text as written.")}</div><input class="inp" id="f-address" autocapitalize="words" placeholder="384 Post St, San Francisco"></div>
    <div class="field f-full"><div class="flrow"><label class="fl">Largest party a resident may book</label>{info("Residents choose from Just myself up to this size when they RSVP; chips past it never appear. Please contact me always shows for bigger asks, which staff arrange from the Dashboard, up to six. Out of the box: Myself +2.")}</div>
      <div class="picks">
        <label class="pick" for="pm-0">Just myself</label>
        <label class="pick" for="pm-1">Myself +1</label>
        <label class="pick" for="pm-2">Myself +2</label>
        <label class="pick" for="pm-3">Myself +3</label>
        <label class="pick" for="pm-4">Myself +4</label>
      </div></div>
    <div class="field"><div class="flrow"><label class="fl" for="f-cap">Capacity</label>{info("Total heads the room takes; blank means no limit. When it fills, the button becomes Join the Waitlist on its own, one queue shared with the site, the desk, and the Dashboard.")}</div><input class="inp" type="number" id="f-cap" inputmode="numeric" placeholder="Blank for no limit"></div>
    <div class="field"><label class="fl" for="f-price">Price per person</label><input class="inp" id="f-price" placeholder="$75"></div>
    <div class="field"><div class="flrow"><label class="fl" for="f-cutoff">RSVP closes</label>{info("End of that day, Pacific. From the next morning the button reads Join the Waitlist and requests come to you for a yes or a no; Confirm seats is the yes. Blank keeps RSVPs open. Workshops close the Monday of the event week, so materials are ordered against a firm count.")}</div><input class="inp" type="date" id="f-cutoff">
      <div class="flrow" style="margin:10px 0 0"><label class="check"><input type="checkbox" id="f-closed"> Close RSVPs now</label>{info("The by-hand switch, for a sudden max or a change of plans: the button turns to Join the Waitlist the moment this publishes. Capacity and the close date already do this on their own schedule; untick to reopen.")}</div></div>
    <div class="field f-full"><div class="flrow"><label class="fl" for="f-desc">Description</label>{info("The first paragraph is the one that travels: residents who tap Add to My Calendar carry paragraph one into their phone&rsquo;s own calendar, and nothing after it. Lead with the line you want them to keep; menus, schedules, and the rest read beautifully from paragraph two on. Select words and press Link to make them a link (an address pasted on its own becomes one too); the two List buttons start bullets or numbers, and pressing one again on an empty item leaves the list.")}</div>
      <div class="fmtbar">
        <button type="button" class="mini" data-fmt="strong" title="Bold the selected text"><strong>B</strong></button>
        <button type="button" class="mini" data-fmt="em" title="Italicise the selected text"><em>I</em></button>
        <button type="button" class="mini" data-fmt="u" title="Underline the selected text"><u>U</u></button>
        <button type="button" class="mini" data-fmt="link" title="Turn the selected words into a link, or insert an address">Link</button>
        <button type="button" class="mini" data-fmt="ul" title="A bulleted list; press it again to leave the list">&bull; List</button>
        <button type="button" class="mini" data-fmt="ol" title="A numbered list; press it again to leave the list">1. List</button>
      </div>
      <div class="inp desced" id="f-desc" contenteditable="true" data-ph="Write it as if the reader knows nothing about the event. It shows exactly as typed: a return starts a new line, a blank line starts a new paragraph."></div>
      <div class="hint">Select some text, then B, I, or U; it shows here exactly as residents will see it. Titles of books and films take italics. A return is a new line (menus read one item per line), a blank line is a new paragraph. Sizes are set by the calendar itself.</div></div>
    <div class="field f-full"><div class="flrow"><label class="check"><input type="checkbox" id="f-marquee"> Marquee: feature this event on the calendar</label>{info("The featured event: its row on the calendar&rsquo;s list view wears a quiet red highlight so it stands out among the rest. One at a time reads best. The home screen&rsquo;s Next Event tile picks itself and is not affected. The bronze offsite treatment is different: it comes from the Partner email RSVP type, never from this box or the category, and on a partner event the bronze stays.")}</div></div>
    <div class="field f-full"><label class="check"><input type="checkbox" id="f-teaser"> Coming soon: publish the date and title, hold the details</label>
      <div class="hint">For an event still taking shape. It appears on the calendar with a Coming soon note; RSVP and
      Add to My Calendar stay closed until this is unticked, so plans can still change without anyone rebooking.</div></div>
    <div class="field f-full"><div class="flrow"><label class="check"><input type="checkbox" id="f-potluck"> Potluck: ask each party what they are bringing</label>{info("For Friendsgiving and any shared table. The RSVP form gains a category (main, side, dessert, drink) and a line for the dish, both optional, saved with the RSVP and changed the same way. Signed-in residents see a board of what is already coming, by category, so no two tables bring the same thing. The Dashboard rows, the check-in print and My RSVPs carry the dish. Say in the description what the Club itself provides.")}</div></div>
    <div class="field f-full" id="ed-guests"><label class="check"><input type="checkbox" id="f-guests"> Also take outside guests</label>
      <div class="hint" id="ed-guests-hint">For an occasion with two doors, like a reading or a reception: residents RSVP here as usual,
      and saving also reserves the room under Spaces with its own registration page for invitees from outside the building.
      The Dashboard reads both lists under this one event. Set the guest cap and copy the registration link from the
      reservation&rsquo;s guest panel on Spaces. One date at a time; a series date is tied from its own save.</div>
      <div class="hint" id="ed-guests-note" style="display:none"></div></div>
    <div class="field f-full"><label class="check"><input type="checkbox" id="f-announce"> Announce ahead of the calendar window</label>
      <div class="hint">Steps this one event out of the window: full page, RSVP, and Add to My Calendar wherever its
      date falls, while every other event keeps to the dials. For the holiday party and anything else worth announcing
      early. If its month sits past the calendar&rsquo;s edge, the calendar reaches out to it. Pairs with Coming soon
      when the date should be known before the details are. Untick to hand it back to the window.</div></div>
    <div class="field f-full"><label class="fl" for="f-slug">File name stem, generated from the date and title</label>
      <div class="inp" style="display:flex;gap:10px;align-items:center;flex-wrap:wrap"><code id="f-stem"></code><input id="f-slug" placeholder="custom slug, optional" style="border:none;background:transparent;font:inherit;flex:1;min-width:160px"></div>
      <div class="hint">Every file in this kit is named from this stem, so it stays identifiable in Canva, on Nixplay, or at the print shop.</div></div>
    <div class="field f-full"><label class="fl">Asset kit</label>
      <div class="aklist" id="ak"></div>
      <div class="hint">What this date actually shows. A series carries one master kit under Assets that every date inherits;
      <strong>Override this date</strong> gives just this one its own file, and <strong>Back to series kit</strong> hands it back.
      Specs under Settings &rarr; Screens &amp; Print.</div></div>
  </div>

  <div style="display:flex;gap:12px;flex-wrap:wrap;margin-top:30px;align-items:center" id="ed-actions">
    <button class="btn" id="ed-publish" data-edpublish>Publish</button>
    <button class="btn ghost" id="ed-savedraft" data-edsavedraft>Save draft</button>
    <button class="mini ghost" id="ed-discard" data-eddiscard style="display:none">Discard draft</button>
    <button class="btn ghost" id="ed-archivebtn" data-edarchive disabled title="For safety, an event is archived from Unpublished, never straight off the calendar">Archive</button>
    <button class="btn ghost" id="ed-cancel" style="border-color:var(--red);color:var(--red)" disabled>Cancel this date</button>
    <button class="btn ghost" id="ed-delete" data-eddelete style="display:none;border-color:var(--red);color:var(--red)" title="Drafts only: residents never saw this date, so nothing is lost">Delete this date</button>
  </div>
  <div class="hint" id="ed-actions-note" style="margin-top:10px"></div>
  <div class="hint" id="ed-cancel-note" style="margin-top:4px"></div>

  <div class="sec" id="ed-history-sec" style="display:none;margin-top:36px">
    <h2>Change history</h2>
    <div class="sd">Who changed what, and when, newest first. Load an earlier version to review it in the editor;
    nothing on the resident site changes until you publish or save what is loaded.</div>
    <div class="card" id="ed-history"></div>
  </div>
</div></section>

<!-- ================= CALENDAR (STAFF VIEW) ================= -->
<section class="screen" id="scr-cal"><div class="wrap">
  <div class="phead"><h1>Calendar</h1>
    <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap">
      <button class="mini ghost" data-acal="-1" title="Previous month">&larr;</button>
      <span id="acal-label" style="font-family:Georgia,serif;font-size:19px;color:var(--ink);min-width:170px;text-align:center"></span>
      <button class="mini ghost" data-acal="1" title="Next month">&rarr;</button>
      <button class="mini" data-acal="0">Today</button>
    </div></div>
  <div class="psub" id="acal-sub">What residents see, plus drafts still taking shape. Cancelled and archived listings keep their record in the Archive. Open any event straight from its day.</div>
  <div class="acal" id="acal"></div>
  <div id="acal-qv" style="display:none"></div>
  <div class="aleg">
    <span><i style="border-left:3px solid var(--red)"></i> Live</span>
    <span><i style="border-style:dashed"></i> Draft</span>
    <span><i style="opacity:.55"></i> Unpublished</span>
    <span><i style="opacity:.35"></i> Archived</span>
  </div>
</div></section>

<!-- ================= ASSETS ================= -->
<section class="screen" id="scr-assets"><div class="wrap">
  <div class="phead"><h1>Assets</h1><label class="mini ghost" for="s-arch" style="min-height:38px;display:inline-flex;align-items:center" title="Passed and cancelled events, with their asset kits, kept for reference">Archive &middot;&nbsp;<span id="arch-count-a">0</span></label></div>
  <div class="psub">One kit per event, two homes per piece: the <strong>uploaded file</strong> is the final version, here for any admin on any device to download; the <strong>Canva link</strong> beside it opens the living design for edits. Each row says what the piece is and where it goes.</div>
  <div class="callout" id="assets-storage" style="display:none;margin-bottom:18px">
    <strong>File storage is not linked yet.</strong> Canva links save fine already. For uploads, create an R2 bucket
    named <code>residents-assets</code> (Cloudflare dashboard, R2), then in this Pages project add the binding
    <code>KIT</code> pointing at it, and redeploy. Free tier, same Cloudflare account, no new parties.
  </div>
  <div class="callout" style="margin-bottom:22px">
    <strong>File naming is the whole trick.</strong> Every file in a kit uses the same stem, so a file stays identifiable
    anywhere it ends up. Canva, Nixplay, a print shop, or someone&rsquo;s downloads folder:
    <code>2026-09-25_a-night-in-mexico-city_nixplay-still.jpg</code>
  </div>
  <div id="assets"></div>
</div></section>

<!-- ================= ARCHIVE ================= -->
<section class="screen" id="scr-arch"><div class="wrap">
  <label class="back" for="s-events">&larr; Back to Events</label>
  <div class="phead"><h1>Archive</h1></div>
  <div class="psub" id="archcount">Loading&hellip;</div>
  <div class="callout" style="margin:0 0 18px">
    <strong>Nothing here is lost.</strong> Events drift in on their own when
    their last date passes or they are cancelled, bringing their asset kits along: files still download, Canva
    links still open, ready to serve as templates for the next one. A date archived out of a series that
    carries on is filed here too, apart from its series. Restoring is one edit; open it, publish it, and it
    walks back out.
  </div>
  <div id="archlist"></div>
</div></section>

<!-- ================= RESIDENTS ================= -->
<section class="screen" id="scr-res"><div class="wrap">
  <div class="phead"><div style="display:flex;align-items:center;gap:10px"><h1>Residents</h1>{info("One code per person, grouped by unit; couples each get their own. A renter or a visiting family member gets their own row with an end date, and the code simply stops working after it; mark them a tenant and a yellow pill says so. The everyday rescue is Email code, a written draft to the address on file; Print makes one fresh card; Rotate kills a code everywhere at once and is for a card that may be in the wrong hands. Edit on any row fixes spelling, emails, end dates, and standing.")}</div><div style="display:flex;gap:8px;flex-wrap:wrap"><button class="mini ghost" data-reslog title="Every change to the roster, who made it and when, under Settings">Change log</button><button class="mini" data-printcards title="A printable sheet of code cards, one per person">Print code cards</button></div></div>
  <div class="psub" id="rescount">Loading&hellip;</div>
  <div style="margin:0 0 16px;display:flex;gap:10px;flex-wrap:wrap;align-items:center">
    <button class="btn" id="res-open" data-resopen>Add a Person</button>
    <button class="btn ghost" data-resupload>Upload from BuildingLink</button>
    <input type="file" id="r-file" accept=".xlsx" hidden aria-label="BuildingLink Excel file">
    {info("Choose the residence list BuildingLink saves as an Excel file. It is compared with the roster, and everything that differs is listed for you to tick before anything is saved: new people, blank emails it can fill, details that disagree, and anyone on the roster who is not in the file. Nobody already listed loses their code. Each change you apply goes in the change log with your name. The file itself is not kept, and its phone numbers and dates are not read.")}
    <button class="mini ghost" id="res-bulkopen" data-bulkopen style="align-self:center">Add several at once</button>
  </div>
  <div class="card" id="res-card" style="display:none;margin-bottom:18px">
    <div id="res-formhead" style="display:none;font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--red);font-weight:600;margin-bottom:12px"></div>
    <div style="display:grid;gap:12px 16px;grid-template-columns:repeat(auto-fit,minmax(150px,1fr))">
      <div class="field"><label class="fl" for="r-unit">Unit</label><input class="inp" id="r-unit" autocapitalize="characters" placeholder="12A"></div>
      <div class="field"><label class="fl" for="r-name">Name</label><input class="inp" id="r-name" autocapitalize="words" placeholder="Margaret"></div>
      <div class="field"><label class="fl" for="r-email">Email, for sending the code</label><input class="inp" id="r-email" type="email" autocapitalize="none" placeholder="Optional"></div>
      <div class="field"><label class="fl" for="r-tenure">Owner or tenant</label><select class="inp" id="r-tenure"><option value="">Not said</option><option value="owner">Owner</option><option value="tenant">Tenant</option></select></div>
      <div class="field"><label class="fl" for="r-ends">Access ends</label><input class="inp" id="r-ends" type="date"><div class="hint">Only for temporary stays.</div></div>
    </div>
    <div style="display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin-top:14px">
      <button class="btn" data-addres>Add Person</button>
      <label class="check" id="res-rolecheck" style="font-size:13.5px"><input type="checkbox" id="r-role"> Role account, no unit (front desk, building services)</label>
      <button class="btn" data-saveres style="display:none">Save Changes</button>
      <button class="mini ghost" data-cancelres>Close</button>
      <button class="mini ghost" data-edittoggle style="display:none"></button>
      <button class="mini ghost" data-editdelete style="display:none" title="Remove entirely, for typos and test rows. Someone who moved out should be Disabled instead, which keeps their history.">Delete</button>
    </div>
  </div>
  <div class="card" id="res-bulk" style="display:none;margin-bottom:18px">
    <div class="flrow"><label class="fl" for="r-bulk" style="font-size:10.5px;letter-spacing:.12em;text-transform:uppercase;color:var(--stone);font-weight:600">Add several at once</label>{info("Copy the whole Search Unit Profiles table out of BuildingLink and paste it here as is; the form reads the units, splits the names, pairs the emails, and marks everyone after a (s) as a tenant. Lines of unit, name, email work too. Anyone already listed under the same unit and name is skipped, and their code is not touched. Only new names get rows and codes; a blank email or owner-or-tenant standing is filled in from the paste, never overwritten. Someone who moved out stays as you left them and appears in the report below for you to Disable; someone who moved units appears as a new row, and you Disable the old one.")}</div>
      <textarea class="inp" id="r-bulk" rows="3" style="margin-top:6px" placeholder="Paste the BuildingLink table straight from Search Unit Profiles, or one person per line: unit, name, email, owner or tenant&#10;12A, Margaret, margaret@example.com, owner&#10;7C, Elena, , tenant"></textarea>
      <div style="margin-top:10px;display:flex;gap:10px;align-items:center"><button class="mini" data-addbulk>Add Everyone Listed</button><button class="mini ghost" data-bulkclose>Close</button></div>
  </div>
  <div class="card" id="bulk-report" style="display:none;margin-bottom:18px"></div>
  <div style="margin:0 0 14px;max-width:360px">
    <input class="inp" id="r-find" placeholder="Find a person, unit, or email" autocapitalize="none" autocomplete="off">
  </div>
  <div id="reslist"></div>
</div></section>

<!-- ================= PAGES ================= -->
<section class="screen" id="scr-pages"><div class="wrap">
  <div class="phead" style="display:flex;align-items:center;gap:10px"><h1>Pages</h1>{info("Standalone pages for the occasions bigger than one event: a festival week, a holiday guide, a renovation notice. Residents reach a page by its link, from an event&rsquo;s description, the email, or a QR; nothing here appears on the calendar by itself. Publish is the only road onto the site, Unpublish takes a page off the air with its content held, Archive files an unpublished page away as a reusable record, and Delete exists for drafts alone.")}</div>
  <div class="psub" id="pgcount">Loading&hellip;</div>
  <div style="margin:0 0 16px"><button class="btn" data-pgnew>New Page</button></div>
  <div id="pglist"></div>

  <div class="sec" style="margin-top:36px">
    <div style="display:flex;align-items:center;gap:10px"><h2>Pages built in code</h2>{info("Pages that exist as code rather than blocks, like the gala guide with its photo reels. Their words and pictures change through the developer; their life on the site is yours: Unpublish takes one off the air with everything kept, Archive files it, Publish walks it back out. A change takes effect at the next rebuild, within a couple of minutes, and the address stays reserved while a page is off, so nothing else can take it.")}</div>
    <div class="sd">Their words change in code; whether they are on the air is decided here.</div>
    <div id="codedlist"></div>
  </div>
</div></section>

<!-- ================= PAGE EDITOR ================= -->
<section class="screen" id="scr-pageedit"><div class="wrap">
  <label class="back" for="s-pages">&larr; Back to Pages</label>
  <div class="phead" style="display:flex;align-items:center;gap:12px;flex-wrap:wrap">
    <h1 id="pg-title-h">Edit page</h1><span class="pill" id="pg-pill">Draft</span>
  </div>
  <div class="psub" id="pg-sub"></div>
  <div class="callout" id="pg-draftnote" style="display:none;margin:0 0 16px"></div>

  <div class="card" style="margin-bottom:16px">
    <div style="display:flex;gap:12px;flex-wrap:wrap">
      <div class="field" style="flex:2;min-width:220px;margin:0"><label class="fl" for="pg-title">Page title</label>
        <input class="inp" id="pg-title" autocapitalize="words" placeholder="Fleet Week 2026"></div>
      <div class="field" style="flex:1;min-width:160px;margin:0"><div class="flrow"><label class="fl" for="pg-slug">Address</label>{info("The page lives at 181residents.com/this. Lowercase words and hyphens; it can be changed before publishing, but once a link is in an email or on a printed card, changing it breaks that link.")}</div>
        <input class="inp" id="pg-slug" autocapitalize="none" placeholder="fleetweek"></div>
    </div>
    <div class="field" style="margin:12px 0 0"><label class="fl" for="pg-eyebrow">Eyebrow, the small line above the title</label>
      <input class="inp" id="pg-eyebrow" placeholder="The Residents&rsquo; Club &middot; October 4 to 12"></div>
    <div class="field" style="margin:12px 0 0"><label class="fl" for="pg-lede">Opening line</label>
      <textarea class="inp" id="pg-lede" rows="2" placeholder="One or two sentences under the title, setting the scene."></textarea></div>
  </div>

  <div id="pgblocks"></div>

  <div class="pgaddbar">
    <span class="lab">Add</span>
    <button class="mini ghost" data-pbadd="text">Text</button>
    <button class="mini ghost" data-pbadd="feature">Feature card</button>
    <button class="mini ghost" data-pbadd="heading">Section heading</button>
    <button class="mini ghost" data-pbadd="fold">Fold</button>
    <button class="mini ghost" data-pbadd="bullets">Bullet list</button>
    <button class="mini ghost" data-pbadd="links">Link rows</button>
    <button class="mini ghost" data-pbadd="image">Picture from the kit</button>
  </div>

  <div style="display:flex;gap:12px;flex-wrap:wrap;margin-top:28px;align-items:center" id="pg-actions">
    <button class="btn" id="pg-publish" data-pgpublish>Publish</button>
    <button class="btn ghost" id="pg-savedraft" data-pgsavedraft>Save draft</button>
    <button class="mini ghost" id="pg-discard" data-pgdiscard style="display:none">Discard draft</button>
    <button class="btn ghost" id="pg-archive" data-pgarchive disabled title="For safety, a page archives from Unpublished, never straight off the site">Archive</button>
    <button class="btn ghost" id="pg-delete" data-pgdelete style="display:none;border-color:var(--red);color:var(--red)" title="Drafts only: residents never saw this page">Delete draft</button>
    <a class="mini ghost" id="pg-view" href="/" target="_blank" rel="noopener" style="display:none">View page</a>
    <button class="mini ghost" data-pgcopy style="display:none" id="pg-copy">Copy link</button>
  </div>
  <div class="hint" id="pg-actions-note" style="margin-top:10px"></div>
</div></section>

<!-- ================= SPACES ================= -->
<section class="screen" id="scr-spaces"><div class="wrap">
  <div class="phead" style="display:flex;align-items:center;gap:10px"><h1>181 Spaces</h1>{info("Residents see only &ldquo;Reserved&rdquo;: the public Spaces page shows the room, the date, and the hours, nothing else, so a private reservation stays private; the staff note is for this admin alone. A reservation can also be a private event with outside guests: give it an event name and open its registration, an unguessable link the host sends to invitees. Arrivals are checked off in its guest panel, the printed list is what security runs from, and guests buzz in from the street by giving the event name. Nothing is thrown away after the date: past reservations fold at the foot of this list with their guest lists intact, and an event tied to the calendar keeps its outside guests beside its residents under Past events on the Dashboard.")}</div>
  <div class="psub" id="bkcount">Loading&hellip;</div>
  <div style="margin:0 0 16px"><button class="btn" id="bk-open" data-bkopen>Reserve a Space</button></div>
  <div class="card" id="bk-card" style="display:none;margin-bottom:18px">
    <div id="bk-formhead" style="display:none;font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--red);font-weight:600;margin-bottom:12px"></div>
    <div class="bkgrid">
      <div class="field sp3"><label class="fl" for="bk-space">Location</label><div class="combo"><input class="inp" id="bk-space" list="locs" autocapitalize="words" placeholder="Conference Room"><button type="button" class="combo-btn" data-combo="bk-space|locations" title="Pick from the Locations list, kept under Settings">&#9662;</button><div class="combo-menu" data-combo-menu="bk-space"></div></div></div>
      <div class="field sp1"><label class="fl" for="bk-date">Date</label><input class="inp" id="bk-date" type="date"></div>
      <div class="field sp1"><label class="fl" for="bk-start">From</label><input class="inp" id="bk-start" placeholder="2:00 PM"></div>
      <div class="field sp1"><label class="fl" for="bk-end">Until</label><input class="inp" id="bk-end" placeholder="5:00 PM"></div>
      <div class="field sp3"><label class="fl" for="bk-event">Event name, for private events</label><input class="inp" id="bk-event" autocapitalize="words" placeholder="What guests give at the door"></div>
      <div class="field sp3"><label class="fl" for="bk-host">Hosted by</label><input class="inp" id="bk-host" autocapitalize="words" placeholder="The resident hosting"></div>
      <div class="field sp1"><label class="fl" for="bk-cap">Guest cap</label><input class="inp" id="bk-cap" type="number" inputmode="numeric" placeholder="None"></div>
      <div class="field sp3"><div class="flrow"><label class="fl" for="bk-slug">Custom address, optional</label>{info("Reads as 181residents.com/register/summit-reception. A written address can be guessed from the event name; add a number if that matters. Left blank, the link stays the unguessable token.")}</div><input class="inp" id="bk-slug" autocapitalize="none" placeholder="summit-reception"></div>
      <div class="field sp3"><div class="flrow"><label class="fl" for="bk-link">Tied to calendar event, optional</label>{info("For an occasion with two doors: residents RSVP through the calendar event while outside guests register here. Tied, the Dashboard reads both lists under the one event, and if the event&rsquo;s date moves this reservation moves with it. Leave it as Not tied for a purely private reservation.")}</div><select class="inp" id="bk-link"><option value="">Not tied</option></select></div>
      <div class="field sp6"><label class="fl" for="bk-note">Note, staff only</label><textarea class="inp" id="bk-note" rows="2" placeholder="Who booked it and what for; never shown to residents"></textarea></div>
      <div class="field sp6"><div class="flrow"><label class="fl" for="bk-details">Details, shown on the registration page</label>{info("What invitees read under the facts: the evening&rsquo;s shape, a schedule one line per return, parking, whatever guests should know. A blank line starts a new paragraph. Leave it empty and the page keeps just the facts.")}</div><textarea class="inp" id="bk-details" rows="4" placeholder="The schedule, parking, and anything guests should know. A return is a new line; a blank line starts a paragraph."></textarea></div>
    </div>
    <div style="margin-top:14px;display:flex;gap:12px;align-items:center;flex-wrap:wrap">
      <button class="btn" data-addbooking>Reserve the Space</button>
      <button class="btn" data-savebk style="display:none">Save Changes</button>
      <button class="mini ghost" data-cancelbk>Close</button>
      <span class="hint" id="bk-addhint" style="margin:0">Registration starts closed; open it from the reservation&rsquo;s guest panel below.</span>
    </div>
  </div>
  <div id="bklist"></div>
</div></section>

<!-- ================= THE BLACK BOOK ================= -->
<section class="screen" id="scr-guide"><div class="wrap">
  <div class="phead" style="display:flex;align-items:center;justify-content:flex-start;gap:10px"><h1>The Black Book</h1>{info("The front desk&rsquo;s own city guide, for the moment a resident calls down asking where to eat. Type what they asked for; every card answers with the address, today&rsquo;s hours, the phone, how to book, how far it is from the tower, and what kind of place it is. Choose a card and the map moves in on the streets between the tower and that place, with their names; the buttons in its corner zoom by hand, and the square shows the whole map again. Email to a resident writes the note in Outlook; Print makes a clean page of one place or the whole list. Our connection is the team&rsquo;s own line, saved here by anyone on the team and never sent to a resident. Every card carries two dates. Information automatically updated on is the weekly check of each restaurant&rsquo;s own website. Location information last verified on is a person on the team who phoned the place: press Mark verified by phone after the call, and your name goes beside the date. Edit corrects anything on a card, and History lists every change to a listing, by whom, and when. Add a place puts a restaurant of the team&rsquo;s own into the book: fill in the card, choose Set on the map, and click the spot where it stands. The small grey line of Google and Yelp scores is for reference only; the weekly check refreshes it. The book keeps itself: when it is opened and a week has passed, it looks at every restaurant&rsquo;s website on its own and puts a notice on the card of any whose phone numbers or times changed, that stopped answering, or that speaks of closing. What a weekly check finds also waits on the card: Take the new one, or Keep the card as it is. The To settle chip gathers every card with something waiting, and Due for a call lists the places nobody has phoned in sixty days, longest first. A place that has closed is taken out with Remove from the book, inside Edit, and can be restored from the line under the heading.")}</div>
  <div class="psub" id="gd-sub">Loading&hellip;</div>
  <div id="gd-upkeep"></div>
  <div class="gd">
    <div class="gdmap">
      <div class="gdmapbar"><span class="gdtabs"><button data-gd="map|near" class="on">Nearby</button><button data-gd="map|city">The city</button></span><span id="gd-mapnote"></span></div>
      <div id="gd-map"></div>
      <div class="gdcredit">Our own drawing. Street lines from OpenStreetMap contributors.</div>
    </div>
    <div class="gdside">
      <input class="inp" id="gd-q" type="search" inputmode="search" autocapitalize="none" autocomplete="off" spellcheck="false" placeholder="French restaurant, oysters, steak, Jackson Square&hellip;">
      <div class="chips" id="gd-chips"></div>
      <div id="gd-count"></div>
      <div id="gd-list"></div>
    </div>
  </div>
</div></section>

<!-- ================= INVENTORY ================= -->
<section class="screen" id="scr-inv"><div class="wrap">
  <div class="phead" style="display:flex;align-items:center;gap:10px;flex-wrap:wrap"><h1>Inventory</h1>{info("Walk the building with your phone, type what is on each shelf, and submit; the department heads get the report by email. Every count ever taken stays below, newest first. A red-edged card is a count somebody had to leave: anyone presses Pick this up and finishes it. Minimums come from the item list. Nothing here is seen by residents.")}
    <span style="flex:1"></span>
    <button class="mini ghost" data-inv="go|invitems">The item list</button>
    <a class="mini ghost" href="/api/inventory/sheet" target="_blank" rel="noopener" title="Today&rsquo;s list as a paper count sheet, for anyone who prefers a clipboard">Print a blank sheet</a>
  </div>
  <div class="psub" id="invcount">Loading&hellip;</div>
  <div class="card invstart" id="inv-start"></div>
  <div id="invlist"></div>
</div></section>

<!-- ================= THE COUNT ================= -->
<section class="screen" id="scr-invcount"><div class="wrap">
  <button class="back" data-inv="back|" style="background:none;border:none;cursor:pointer;font-family:var(--fb);padding:0">&larr; Back to Inventory</button>
  <div class="invsticky">
    <div class="grow">
      <div class="big" id="ic-title"></div>
      <div class="who" id="ic-who"></div>
      <div class="track"><div class="fill" id="ic-fill"></div></div>
      <div class="who"><span id="ic-count"></span> &middot; <span id="ic-saved">saves as you type</span></div>
    </div>
    <button class="btn ghost" data-inv="handoff|">Hand off</button>
    <button class="btn" data-inv="submit|">Submit</button>
  </div>
  <div class="psub" style="margin-top:-6px">Type what is on the shelf. Red means at or under the minimum, which is the reorder line, not an emergency. Leave a box empty for anything you could not reach and say why in the area note. Everything saves as you type.</div>
  <div id="ic-areas"></div>
  <div style="display:flex;gap:12px;flex-wrap:wrap;align-items:center;margin-top:8px">
    <button class="btn ghost" data-inv="handoff|">Hand off to someone else</button>
    <button class="btn" data-inv="submit|">Submit the count</button>
  </div>
</div></section>

<!-- ================= THE ITEM LIST ================= -->
<section class="screen" id="scr-invitems"><div class="wrap">
  <label class="back" for="s-inv">&larr; Back to Inventory</label>
  <div class="phead" style="display:flex;align-items:center;gap:10px;flex-wrap:wrap"><h1>The item list</h1>{info("What gets counted, where, and what the minimum is. Edit opens a row in place; Add an item puts a new row in an area; Remove retires a row without touching past counts. Areas are in walk order and move with the arrows. A changed minimum applies to the next count, never a past one. Staff and owner edit; the desk reads.")}
    <span style="flex:1"></span>
    <button class="btn ghost staffonly" data-inv="area-add|">Add an area</button>
    <a class="btn ghost" href="/api/inventory/sheet" target="_blank" rel="noopener">Print a blank sheet</a>
  </div>
  <div class="psub"><span id="invitems-n"></span>In walk order, top to bottom. Leadership keeps this table; it is the one truth behind every count.</div>
  <div class="card staffonly" id="inv-seedwrap" style="display:none;margin-bottom:16px">
    <strong>The list is empty.</strong> Load the starting list from the spreadsheet, then edit it here.
    <div style="margin-top:10px"><button class="btn" data-inv="seed|">Load the starting list</button></div>
  </div>
  <div id="invitems"></div>
  <div class="card staffonly" style="margin-top:26px">
    <div style="display:flex;align-items:center;gap:10px"><h3 style="font-family:var(--fd);font-weight:600;font-size:15px;margin:0">Inventory reports go to</h3>{info("Every submitted count is emailed to these addresses from reports@181residents.com. Each address must also be verified once in Cloudflare Email Routing, a single click on a link that person receives; an unverified address simply never gets the report. With nobody listed, reports go to the RSVP addresses.")}</div>
    <div class="chips" id="inv-rcpts" style="margin:10px 0 14px"></div>
    <div style="display:flex;gap:10px;flex-wrap:wrap;align-items:center">
      <input class="inp" id="inv-rcpt-new" type="email" inputmode="email" autocapitalize="none" placeholder="name@181sf.com" style="max-width:320px">
      <button class="mini" data-inv="rcpt-add|">Add address</button>
    </div>
  </div>
</div></section>

<!-- ================= MESSAGES ================= -->
<section class="screen" id="scr-msgs"><div class="wrap">
  <div class="phead"><h1>Messages</h1></div>
  <div class="psub" id="msgcount">What residents send from the Message page, with the promise of a reply within one business day.</div>
  <div class="callout" id="msg-redacted" style="display:none;margin:0 0 18px">
    <strong>Message text is private to Leo.</strong> This view shows who wrote, when, and whether it has
    been answered, so response times are visible without reading residents&rsquo; words.
  </div>
  <div id="msglist"></div>

  <div class="sec" style="margin-top:36px">
    <div style="display:flex;align-items:baseline;justify-content:space-between;gap:12px;flex-wrap:wrap">
      <h2>Neighbor Notes</h2>
      <label class="check" id="nb-openwrap" style="display:none"><input type="checkbox" id="nb-open" data-notesopen> The board is open</label>
    </div>
    <div class="sd">The residents&rsquo; board: signed notes that fade after three days, answered with raised hands.
    Take any note down without ceremony; untick the switch and the whole board rests instantly, no deploy, until
    it is ticked back.</div>
    <div class="card" id="nblist"></div>
  </div>
</div></section>

<!-- ================= HAPPY HOUR ================= -->
<section class="screen" id="scr-bar"><div class="wrap">
  <div class="phead" style="display:flex;align-items:center;gap:10px;justify-content:flex-start"><h1>Happy Hour</h1>{info("Tap who, then tap the drink; the time is kept for you. Everything is saved as you tap. The night closes itself at midnight, and a past night can still be corrected under The night. Names stay on this screen: the patterns and the export only ever count drinks and people. The front desk does not see this page.")}</div>
  <div id="hh-tabs" class="hhtabs"></div>
  <div id="hh">Loading&hellip;</div>
  <dialog id="hh-dlg"></dialog><div id="hh-undo" role="status"><span></span><button type="button">Undo</button></div>
</div></section>

<!-- ================= INSTRUCTIONS: INVENTORY ================= -->
<section class="screen" id="scr-inst-inventory"><div class="wrap prose">
  <label class="back" for="s-inst">&larr; Back to Settings</label>
  <h1 style="font-size:34px">Operations &amp; inventory</h1>
  <p><strong>Operations</strong> is the working side of the Club. Its first screen, open to every tier including the desk, is
  <strong>Inventory</strong>: the building&rsquo;s supplies are counted on a phone, in walk order, and the submitted count is emailed
  to the department heads, who review it and place their own orders. Ordering is management&rsquo;s job; the count only reports.
  The procedure is SOP-RC-002; the screens are SOP-RC-003; the Nespresso pods keep SOP-RC-001.</p>

  <h2>Happy Hour</h2>
  <p>The second screen under Operations, for staff and owners, best on a tablet at the bar. Press <strong>Someone arrived</strong> and tap the
  name, then tap each drink as it is poured. <strong>Same again</strong> repeats the last one, <strong>Add their guest</strong> puts a visitor
  under their host, and <strong>Undo</strong> takes back the last tap. Everything is saved as you tap, and the
  night closes itself at midnight; there is no button to press. A night can be
  written up or corrected later from <strong>The night</strong>, with <strong>Add or correct</strong>. When the menu changes, switch drinks on
  and off under <strong>Drinks</strong>; past orders keep the name they were poured under.</p>
  <p><strong>Export</strong> holds three lines to paste once into a Google Sheet, which then fills itself in about once an hour.
  It never carries a name: people are numbered fresh each night.</p>

  <h2>The Inventory screen</h2>
  <p>The card at the top is always the next step. With nothing open it reads <strong>Start a count</strong>: press
  <strong>Count everything</strong> for the full walk, or tick areas beneath it for a shorter count such as the Monday Nespresso check.
  With a count left unfinished it reads <strong>A count is waiting to be finished</strong>, and <strong>Pick this up</strong> carries on
  where it stopped. Below sits one card per count, newest first. <strong>In progress</strong> is a count still being walked. A
  <strong>red-edged card</strong> is a count somebody had to leave, with their note. <strong>Submitted</strong> (green) is complete;
  <strong>View</strong> opens its report.</p>

  <h2>Counting</h2>
  <ol>
    <li>Areas open one at a time, in walk order. Each row shows the item, its minimum, and one box: type the number on the shelf.
    The row turns <strong>red</strong> at or under the minimum, which is the reorder line, not a problem to solve on the spot.</li>
    <li>Nespresso pods are counted by the <strong>sealed box</strong> only. Opened or loose capsules at the station are in circulation.</li>
    <li>Could not reach something? Leave its box empty and say why in the <strong>area note</strong>, which is also where machine faults,
    a new brand, and resident requests go.</li>
    <li>Everything <strong>saves as you type</strong>. A phone going to sleep or a hand-off loses nothing.</li>
  </ol>
  <div class="callout"><strong>Two ways to end a count.</strong> <strong>Submit</strong> emails the report now; if items remain uncounted it asks
  once, then the card stays red so someone can finish, and their numbers go out as a second email. <strong>Hand off</strong> sends nothing,
  saves everything, and leaves a line for the next person. A count is never left silently open; the incoming shift reads the screen at
  shift change. A count nobody will finish is <strong>closed</strong> by staff from its card.</div>

  <h2>The report</h2>
  <p>Below-minimum items first, with who orders them; then notes from the walk; then everything by area. The report page is the printable
  page, and <strong>CSV</strong> opens in Excel. <strong>Send again</strong> re-sends the stored report. The email comes from
  reports@181residents.com to the addresses under <strong>The item list &rarr; Inventory reports go to</strong>; each address is verified
  once in Cloudflare Email Routing (DEPLOY.md, &ldquo;Inventory&rdquo;).</p>

  <h2>The item list</h2>
  <p>Staff and owner tiers keep the list; the desk reads it. <strong>Edit</strong> opens a row in place (name, minimum, unit, area, who orders
  it); <strong>Add an item</strong> and <strong>Add an area</strong> grow it; <strong>Remove</strong> retires a row without touching past counts;
  the arrows move an area along the walk. A changed minimum applies to the next count. <strong>Print a blank sheet</strong> turns today&rsquo;s
  list into paper for anyone who prefers a clipboard; the numbers are still entered on the site afterwards.</p>
</div></section>

<!-- ================= INSTRUCTIONS ================= -->
<section class="screen" id="scr-inst"><div class="wrap">
  <div class="phead"><h1>Settings</h1></div>
  <div class="psub">The reference shelf and the working lists: instructions for running things, and the names the event form offers.</div>

  <h2 style="margin:6px 0 12px">Instructions</h2>
  <div class="docs">
    <label class="doc" for="s-inst-events"><span class="dt">Creating &amp; archiving events</span>
      <span class="dd">The full loop: draft, asset kit, publish, promote, archive.</span><span class="dm">Updated Sept 2026</span></label>
    <label class="doc" for="s-inst-inventory"><span class="dt">Operations &amp; inventory</span>
      <span class="dd">The count that walks the building on a phone, the report the department heads receive, and the Happy Hour log.</span><span class="dm">Updated Dec 2026</span></label>
    <label class="doc" for="s-inst-private"><span class="dt">Private events &amp; guest lists</span>
      <span class="dd">Registration pages for invited outside guests, and the list the desk runs from.</span><span class="dm">Updated Sept 2026</span></label>
    <label class="doc" for="s-inst-brand"><span class="dt">Brand &amp; Canva templates</span>
      <span class="dd">Colors, type, and the exact template requirements for every asset.</span><span class="dm">Updated Aug 2026</span></label>
    <label class="doc" for="s-inst-screens"><span class="dt">Screens &amp; print</span>
      <span class="dd">Nixplay specs for the bar, lobby, and Level 7, plus the printed signs.</span><span class="dm">Updated Aug 2026</span></label>
    <label class="doc" for="s-inst-email"><span class="dt">Email templates</span>
      <span class="dd">Campaign and automated sequence copy.</span><span class="dm">Awaiting content</span></label>
  </div>

  <div class="sec" style="margin-top:34px">
    <h2>Locations</h2>
    <div class="sd">The places events happen, named once. The event editor offers these under Location.</div>
    <div class="card">
      <div class="chips" id="set-locs" style="margin-bottom:14px"></div>
      <div style="display:flex;gap:10px;flex-wrap:wrap;align-items:center">
        <input class="inp" id="loc-new" placeholder="Level 39, Residents&rsquo; Club" autocapitalize="words" style="max-width:320px">
        <button class="mini" data-addloc>Add Location</button>
      </div>
    </div>
  </div>

  <div class="sec" style="margin-top:26px">
    <h2>Hosts</h2>
    <div class="sd">Who an event can be hosted by. The event editor offers these under Hosted by, and the name shows on the event page so residents know who to ask.</div>
    <div class="card">
      <div class="chips" id="set-hosts" style="margin-bottom:14px"></div>
      <div style="display:flex;gap:10px;flex-wrap:wrap;align-items:center">
        <input class="inp" id="host-new" placeholder="Resident Experiences" autocapitalize="words" style="max-width:320px">
        <button class="mini" data-addhost>Add Host</button>
      </div>
    </div>
  </div>

  <div class="sec owneronly" id="set-teamsec" style="margin-top:34px">
    <div style="display:flex;align-items:center;gap:10px"><h2>Team</h2>{info(TEAM_INFO)}</div>
    <div class="sd">Who can sign in to the staff side of the site, and as what.</div>
    <div class="card"><div id="set-team"><div class="hint" style="margin:0">Loading the list.</div></div></div>
  </div>

  <div class="sec" id="set-logsec" style="margin-top:34px">
    <div style="display:flex;align-items:center;gap:10px"><h2>Change log</h2>{info("Every change to the Residents roster, newest first: who made it, when, and which fields moved. Adding a person, a paste, an edit, a rotated code, Disable, Restore, and Delete all land here the moment they happen, and nothing is ever removed from the log. Find narrows it to one person or one unit; Print gives you the list as it stands, or the narrowed one.")}</div>
    <div class="sd">The roster&rsquo;s paper trail. Codes themselves never appear here.</div>
    <div class="card">
      <div style="display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin-bottom:14px">
        <input class="inp" id="log-find" placeholder="Find a person, unit, or action" autocapitalize="none" autocomplete="off" style="max-width:320px">
        <span class="hint" id="log-count" style="margin:0"></span>
        <button class="mini ghost" data-printlog style="margin-left:auto">Print</button>
      </div>
      <div id="set-log"></div>
    </div>
  </div>

  <div class="sec" id="set-feedsec" style="margin-top:34px">
    <div style="display:flex;align-items:center;gap:10px"><h2>Calendar subscriptions</h2>{info("Every time a calendar app comes back for one of the feeds, it is counted here by the kind of app that asked: Google, Outlook, Apple, a browser, or other. Counts only, no names and no addresses. It answers one question: are subscribers&rsquo; calendars still checking in? A subscription that has stopped asking cannot learn about a change or a cancellation, however the site announces it; the cure on their side is to remove the subscription and add it again. The feeds ask every app to return hourly; Google keeps its own slower pace, about once a day.")}</div>
    <div class="sd">Whether subscribers&rsquo; calendars are still checking in, by app, over the last fourteen days.</div>
    <div class="card"><div id="set-feeds"></div></div>
  </div>
</div></section>

<section class="screen" id="scr-inst-events"><div class="wrap prose">
  <label class="back" for="s-inst">&larr; Settings</label>
  <h1 style="font-size:34px">Creating &amp; archiving events</h1>

  <h2>The loop</h2>
  <ol>
    <li><strong>Create the draft.</strong> Events &rarr; New Event. Fill in title, category, dates, times, location, and capacity, then <em>Save draft</em>: nothing is visible to residents yet. A multi-day event takes a start and an end date and becomes one entry per day, so a three-day Fleet Week is three entries residents RSVP to per day; the Repeats picker is for standing rhythms, weekly and monthly. A draft that turns out wrong deletes cleanly from its row on Events; anything ever published keeps its history through Unpublish and the Archive instead.</li>
    <li><strong>Write both descriptions.</strong> The short one is a single line and appears in the list view. The full one appears on the event page. Write the full one as if the reader knows nothing about the event.</li>
    <li><strong>Build the asset kit.</strong> Six pieces, same six every time. See <em>Brand &amp; Canva templates</em> for sizes.</li>
    <li><strong>Publish.</strong> The <em>Publish</em> button puts it on the calendar; the same button reads <em>Unpublish</em> once it is out. An event whose details are still settling can go out early with the <em>Coming soon</em> box ticked: the date and title show, RSVP and calendars wait.</li>
    <li><strong>Promote, in this order:</strong> Mailchimp campaign, then the Nixplay playlist, then the printed signs. All three point at the same event page.</li>
    <li><strong>After it happens:</strong> attendance is whatever the door marked with <em>Check in</em>; tidy stragglers under Past events on the Dashboard. The Archive files passed events on its own; <em>Archive</em> by hand only from Unpublished.</li>
  </ol>

  <div class="callout"><strong>The Calendar tab</strong> is the staff view of the month: what is live for residents plus
  the drafts still taking shape, each one opening straight into the editor. Cancelled and archived listings leave the
  grid so a cleared date reads as clear; their full record stays in the Archive, one click from Events. When a month
  feels off, look there first; it shows what is actually posted, and what only exists in here.</div>

  <div class="callout"><strong>Editing a series.</strong> Edit on a series row opens <em>the whole series</em>: one save
  reaches every upcoming date, and the editor says so at the top. Pick a single date from the same dropdown to move or
  re-time one week alone; its sign-ups follow wherever it goes.</div>

  <div class="callout"><strong>Editing something already published.</strong> On a Live event, <em>Save draft</em> keeps your
  edits as a working copy that residents never see; the editor says so, and <em>Publish changes</em> sends them out when
  you are ready (or <em>Discard draft</em> lets them go). Every save lands in the event&rsquo;s <strong>change history</strong>
  at the foot of the editor: who, when, and what changed, with <em>Load this version</em> to bring any earlier version back
  into the form for review.</div>

  <div class="callout"><strong>The calendar window.</strong> Two dials atop the Events screen decide how far ahead residents
  see: full pages with RSVP out to a number of weeks, then quiet shaded dates out to a number of months, then nothing. The
  windows slide forward on their own with every rebuild, so an event simply wakes up as its date approaches. One event can
  step out on purpose: <em>Announce ahead of the calendar window</em>, in the editor, gives that event its full page, RSVP,
  and calendar buttons now, wherever its date falls, while everything else keeps to the dials. Made for the holiday party
  and anything else the building should hear about early; untick it and the event goes back to waiting its turn.</div>

  <h2>Pulling an event back down</h2>
  <table>
    <tr><th>State</th><th>What it means</th></tr>
    <tr><td>Draft</td><td>Never published. Still being written; residents have never seen it.</td></tr>
    <tr><td>Live</td><td>On the resident calendar, taking RSVPs.</td></tr>
    <tr><td>Unpublished</td><td>Was live, now pulled. Disappears from the calendar, <strong>RSVPs are held</strong>, and putting it back Live restores it unchanged.</td></tr>
    <tr><td>Archived</td><td>Over. Hidden from residents, kept in full for reporting.</td></tr>
  </table>
  <div class="callout"><strong>Cancelling offers the word; nothing sends itself.</strong> If an event has RSVPs and it
  truly is not happening, use <em>Cancel this date</em>: it pulls the event, holds the RSVPs, and then asks whether to
  open a cancellation note to everyone signed up. The note is an email, a BCC draft in your own mailbox, and nothing
  reaches a resident unless you press Send there; nothing is posted inside the site, and My RSVPs simply stops listing
  the event. Say no to the note when you are quietly re-timing; say yes when twelve people have it in their calendar,
  because the difference is someone arriving on Level 39 to an empty room.</div>

  <div class="callout"><strong>Archive, never delete.</strong> An archived event disappears from the resident calendar but keeps its
  views, RSVPs, and attendance. Delete it and the monthly report loses that history permanently, and a comparison to last
  year&rsquo;s version of the same event is the most useful number you will ever hand the Board.</div>

  <h2>The four categories</h2>
  <p>Every event takes exactly one, and the names match the budget line items so the monthly report rolls up against what Scott already sees.</p>
  <p>The calendar carries <strong>everything happening in the building</strong>, not only what Resident Experiences runs. That is the point of having one place to look. Events hosted by someone else carry their host&rsquo;s name and sit outside the engagement figures.</p>
  <table>
    <tr><th>Category</th><th>What lands here</th></tr>
    <tr><td>Morning Offerings</td><td>Caf&eacute; 181 and anything else that runs before the day starts</td></tr>
    <tr><td>Happy Hours</td><td>The weekly Tuesday and Thursday gatherings</td></tr>
    <tr><td>Community Dinners</td><td>Seated dinners for the building, ticketed or paid</td></tr>
    <tr><td>Culinary Experiences</td><td>Brunch, tastings, dumpling and kimchi classes, wine &amp; cheese</td></tr>
    <tr><td>Enrichment Experiences</td><td>Book club, moss wall, skincare, and everything else that isn&rsquo;t food-led</td></tr>
    <tr><td>Signature Events</td><td>The end-of-year gala and anything else carrying its own approved budget</td></tr>
  </table>
  <div class="callout"><strong>When an event could sit in two, the budget decides.</strong> A dumpling-making class is a
  Culinary Experience even though it is shaped like a workshop, because the culinary line pays for it. That removes the
  judgment call and keeps the report honest. You only ever have to ask who is paying.</div>

  <h2>Capacity and waitlists</h2>
  <p>Capacity is enforced automatically. Once RSVPs reach the number, the button changes to <em>Join the Waitlist</em> and keeps collecting names in order. Freed seats are never given away by the site: while anyone is waiting, new RSVPs join the back of the line, and you hand a freed seat to the front of it with <em>Confirm seats</em> on the Dashboard&rsquo;s RSVP list, then let the resident know. A party that already holds seats never loses them by editing; growing a party only goes through if there is room.</p>
  <div class="callout"><strong>An event stops taking RSVPs three ways.</strong> Capacity fills, and the button becomes
  <em>Join the Waitlist</em> on its own. The <strong>RSVP closes</strong> date passes; from the next morning, new requests
  go to Resident Experiences as requests rather than seats. Or you tick <strong>Close RSVPs now</strong> in the editor,
  which closes them that instant; untick it and they reopen. In every case, parties already holding seats keep them.</div>
  <p>Residents book from <em>Just myself</em> up to the party size each event sets, chosen in the editor under
  <strong>Largest party a resident may book</strong> (out of the box, Myself +2; up to Myself +4). The <em>Please contact
  me</em> chip always shows for bigger asks, which staff seat from the Dashboard, up to six.</p>

  <h2>Handling RSVPs from the Dashboard</h2>
  <p><em>Add an RSVP for someone</em> covers the resident who phones or asks in passing. On any row, <em>Edit</em> opens the
  full card: change the party or the names, or move the RSVP to another event; a move books the new event under its own
  capacity rules, then releases the old seats, and the note offered afterward names both. <em>Cancel</em> asks first, then
  asks separately whether a note should go. After any change, the note opens prefilled from your own mailbox; nothing sends
  itself.</p>
  <p>Every RSVP row also carries its trail: the date of its last change and who made it, staff by name and residents
  as <em>resident</em>, so a cancelled seat or a changed party is never a mystery. With each desk and porter signing
  in under their own email, the trail names the person.</p>
  <p>On the day of an event, <strong>Check in</strong> beside each party works the door: one tap seats the whole party,
  a typed number covers the party that arrives short, a door note rides the row ("two here, the third is parking"), and
  the mark reads plainly, 2 of 4 in. The RSVP itself is never touched, so the pair of numbers survives the evening; the
  export carries an Attendance table of RSVPed beside came, which is the honest pair for the Board.</p>
  <p>Passed events keep their lists under <strong>Past events</strong> at the foot of the RSVP list, with who came, by unit,
  the arrival tally, and each party&rsquo;s email. <em>Email guests</em> there opens one BCC draft to everyone who held
  seats, made for the thank-you note and the survey.</p>

  <h2>Sharing an event</h2>
  <p><em>Link</em> on any event row or series date copies that date&rsquo;s page address, made for emails and reminders.
  For something standing, every event also answers at a short address written by hand from its slug:
  <code>181residents.com/e/book-club</code> always lands on the next upcoming date of that series, so a printed card or a
  bio line never goes stale.</p>

  <h2>Timing</h2>
  <table>
    <tr><th>When</th><th>What</th></tr>
    <tr><td>3 weeks out</td><td>Event goes Live; assets complete</td></tr>
    <tr><td>2 weeks out</td><td>Mailchimp campaign; Nixplay playlist updated</td></tr>
    <tr><td>1 week out</td><td>Elevator prints posted</td></tr>
    <tr><td>Monday of the event week</td><td>RSVP closes on workshops, so materials are ordered against a firm count</td></tr>
    <tr><td>1 day out</td><td>Automated reminder to everyone who RSVP&rsquo;d</td></tr>
    <tr><td>Day after</td><td>Thank-you email; record attendance</td></tr>
    <tr><td>Within a week</td><td>Archive</td></tr>
  </table>
</div></section>

<section class="screen" id="scr-inst-private"><div class="wrap prose">
  <label class="back" for="s-inst">&larr; Settings</label>
  <h1 style="font-size:34px">Private events &amp; guest lists</h1>
  <p>A reservation on the <strong>Spaces</strong> screen can carry a private event: a resident hosts, and their invited
  guests, people from outside the building, register themselves on one page. Nothing about it appears on the resident
  calendar; the calendar is for the building, and a private party is the host&rsquo;s.</p>

  <h2>Setting one up</h2>
  <ol>
    <li>Book the room on <strong>Spaces</strong> as usual, and fill in the private-event fields on the card: the
    <strong>event name</strong> (this is what guests give at the door, so make it what the host would say), the
    <strong>host</strong>, and a <strong>guest cap</strong> if the room or the host wants one.</li>
    <li>Flip <strong>Open registration</strong> on the reservation&rsquo;s row. <strong>Copy registration link</strong>
    puts the page&rsquo;s address on the clipboard; the host sends it to their invitees, and the link itself is the
    invitation. <strong>View page</strong> shows exactly what a guest sees.</li>
    <li>Guests open the link, give their name and email, and say whether they bring a plus-one. No resident code
    is involved; these are outside guests. A full list starts a waitlist rather than closing.</li>
    <li>Dress the page if the evening deserves it: the <strong>Details</strong> box on the card renders under the
    facts the way event pages read (a return is a new line, a blank line a new paragraph), and <strong>Upload page
    header</strong> on the guest panel puts a 1600 &times; 900 picture atop the page, the same size as any web hero,
    so one Canva design can dress both the resident page and the guest page.</li>
  </ol>
  <div class="callout"><strong>The written address, when a link is too clumsy.</strong> The card offers an optional
  custom address, so <code>181residents.com/register/tang50</code> can go on a printed card or be read over the phone.
  A written address is a guessable one; put a number in it, and save it for the parties that need it.</div>

  <h2>The guest list, on the night</h2>
  <p><strong>Guests &middot; N</strong> on the reservation&rsquo;s row opens the list. <em>Print guest list</em> makes
  the sheet the desk and security run from: guests announce the event name at the door, plus-ones ride as their own
  numbered lines, and every name has a checkbox. In the admin itself, the <em>Arrived</em> button stamps each guest in
  to the minute, and <em>Add</em> covers the walk-up the host confirms. <strong>Close registration</strong> stops new
  names whenever the host wants the list settled.</p>
  <p>Editing the reservation, its room, date, or hours, never changes the registration link. Removing the reservation
  removes its guest list with it.</p>

  <h2>One occasion, two doors</h2>
  <p>Some evenings take residents and outside guests at once: residents RSVP through the calendar event, invitees
  register through a reservation&rsquo;s page. Tie the two together and the Dashboard reads both lists under the one
  event, residents on top and outside guests beneath, each with its own print.</p>
  <p>Two ways to tie. From the event editor, tick <strong>Also take outside guests</strong> and saving also reserves
  the room under Spaces, named and dated from the event, with registration closed until you open it. Or on the Spaces
  card, pick the event under <strong>Tied to calendar event</strong>. Either way the counts stay honest: outside
  guests never enter resident figures, and if the event&rsquo;s date moves, the tied reservation moves with it.</p>
</div></section>

<section class="screen" id="scr-inst-brand"><div class="wrap prose">
  <label class="back" for="s-inst">&larr; Settings</label>
  <h1 style="font-size:34px">Brand &amp; Canva templates</h1>

  <h2>Palette</h2>
  <div class="swatches">
    <div class="sw"><div class="chip2" style="background:#c41f26"></div><div class="nm">Brand red</div><div class="hx">#C41F26</div></div>
    <div class="sw"><div class="chip2" style="background:#16161a"></div><div class="nm">Ink</div><div class="hx">#16161A</div></div>
    <div class="sw"><div class="chip2" style="background:#f7f4ef"></div><div class="nm">Paper</div><div class="hx">#F7F4EF</div></div>
    <div class="sw"><div class="chip2" style="background:#7a7266"></div><div class="nm">Stone</div><div class="hx">#7A7266</div></div>
  </div>
  <p>Red is an accent only: a rule, a button, a marker. It is never a background for a full panel. Red as a dominant color reads as a warning and cheapens the look.</p>

  <h2>Type</h2>
  <table>
    <tr><th>Role</th><th>Typeface</th><th>Rule</th></tr>
    <tr><td>Display</td><td>Marcellus <span style="color:var(--stone)">(stand-in for Quainton)</span></td><td>Titles and the building name only. Never below 20px.</td></tr>
    <tr><td>Body</td><td>Hanken Grotesk <span style="color:var(--stone)">(stand-in for Sofia Pro)</span></td><td>Everything a person actually reads. Never below 16px.</td></tr>
  </table>
  <div class="callout"><strong>The one rule that governs everything:</strong> the display face carries the glamour at large sizes, and
  a sturdy sans does all the reading. If the building licenses web versions of Quainton and Sofia Pro, swap them in and the
  rule is unchanged.</div>

  <h2>The six assets, every event</h2>
  <div class="tblwrap"><table>
    <tr><th>Asset</th><th>Size</th><th>Format</th><th>Where it goes</th></tr>
    <tr><td>Web hero</td><td>1600 &times; 900 <span style="color:var(--stone)">(16:9)</span></td><td>JPG, under 500 KB</td><td>Event page on 181residents.com</td></tr>
    <tr><td>Nixplay still</td><td>1920 &times; 1080</td><td>JPG or PNG</td><td>Bar, Lobby, Level 7 screens</td></tr>
    <tr><td>Nixplay video <span style="color:var(--stone)">(optional)</span></td><td>1920 &times; 1080, 10&ndash;20 sec</td><td>MP4, H.264</td><td>Same three screens. Manual upload only, see Screens &amp; Print</td></tr>
    <tr><td>Elevator print</td><td>8.5 &times; 11 portrait, 300 DPI</td><td>Print-ready PDF</td><td>Elevator frames</td></tr>
    <tr><td>Level 39 print <span style="color:var(--stone)">(optional)</span></td><td>8.5 &times; 11 portrait, 300 DPI</td><td>Print-ready PDF</td><td>Level 39 landing sign</td></tr>
    <tr><td>Email header</td><td>1200 &times; 600</td><td>JPG, under 200 KB</td><td>Mailchimp campaign</td></tr>
  </table></div>
  <div class="callout"><strong>The two prints are the same design, not the same file.</strong> Both are 8.5 &times; 11
  portrait, but each carries its own QR code so a scan in the elevator and a scan on the Level 39 landing are told apart in
  the dashboard. Export twice from the same Canva page with the QR swapped.<br><br>
  <strong>Still to confirm:</strong> the Nixplay screen orientation at the bar, lobby, and Level 7. Portrait screens
  need a 1080 &times; 1920 variant instead of 1920 &times; 1080.</div>

  <h2>How the Canva side works</h2>
  <ol>
    <li>One Canva <strong>folder per event</strong>, named with the file stem: <code>2026-09-17_skyline-chef-series</code></li>
    <li>Inside it, duplicate the six brand templates rather than starting from blank. Type, logo placement, and margins are locked in the templates so nothing drifts.</li>
    <li>Swap the photo and the title. Nothing else.</li>
    <li>Export all six, named with the stem plus the asset type.</li>
    <li>Upload the kit here under Assets.</li>
  </ol>
  <p>An event image is optional. If there isn&rsquo;t a good photo, the event page falls back to a typographic card automatically. That is by design, so a rushed event never gets a bad stock photo.</p>
  <p>The web hero is wired to the site: upload it to the kit and the event&rsquo;s page wears it after the next
  <em>Publish calendar</em> (the master-and-override rule applies, this date&rsquo;s own file first, then the
  series&rsquo;). Remove it and the typographic card quietly returns.</p>
</div></section>

<section class="screen" id="scr-inst-screens"><div class="wrap prose">
  <label class="back" for="s-inst">&larr; Settings</label>
  <h1 style="font-size:34px">Screens &amp; print</h1>

  <h2>The three screens</h2>
  <p>Nixplay drives three Smart Frame 15 inch Touch displays: the <strong>bar</strong>, the <strong>lobby</strong>, and the <strong>Level 7 landing</strong>. Each frame is named and given a location in the Nixplay dashboard, so settings can be checked per screen rather than guessed at. The building is on Nixplay <em>frames</em>, which means there is a shortcut most people never find:</p>

  <div class="callout"><strong>The frames have their own email address.</strong>
  <code>181concierge@mynixplay.com</code>. Anything emailed there lands in the <em>Emailed</em> album, which is already
  assigned to the frames. Send a picture and it appears on the screens. No app, no dashboard, no manual upload.</div>

  <h3>What this makes possible</h3>
  <p>Because it is just an email address, publishing to the screens can be automated. When a Nixplay still is added to an event&rsquo;s asset kit here, a rule emails it straight to the frames. One upload, and the artwork is on the web page and on all three screens.</p>
  <p>It is the closest thing to a real integration Nixplay offers, as there is no developer API, and for this building it is enough.</p>

  <div class="callout"><strong>Treat that address like a password.</strong> Anyone who has it can put an image on the
  lobby, bar, and Level 7 screens. It belongs in this admin and in the automation, and nowhere else. Not on a printed sheet, not in a resident email, and not in a shared Canva folder.</div>

  <h3>The two things email can&rsquo;t do</h3>
  <ol>
    <li><strong>Video.</strong> Email-to-frame carries photos. Whether the frames play video at all depends on the model, and it will not arrive this way. Video goes through the Nixplay app or web dashboard. Worth deciding whether the video asset is worth producing at all, or whether a strong still does the job.</li>
    <li><strong>Expiry.</strong> Everything emailed accumulates in one album with no schedule and no end date. Nothing removes a past event on its own.</li>
  </ol>

  <div class="callout"><strong>So the one manual step that matters is removal, not upload.</strong> A poster for a dinner
  that already happened is worse than no poster. It tells every resident walking through the lobby that nobody is
  paying attention. Clear the Emailed album the morning after each event.</div>

  <h3>Frame settings, as they should be</h3>
  <p>The frames are Smart Frame 15 inch Touch. Four settings matter, and three of them are currently not set the way signage wants.</p>
  <div class="tblwrap"><table>
    <tr><th>Setting</th><th>Set to</th><th>Why</th></tr>
    <tr><td>Playback mode</td><td><strong>All photos</strong>, with a clean account</td><td>See the note below. This is the one real decision.</td></tr>
    <tr><td>Sleep schedule</td><td><strong>On</strong>, roughly 6:00 to 11:00 pm</td><td>A frame glowing at three in the morning in an empty lobby looks like nobody is minding the building. It also saves the panel.</td></tr>
    <tr><td>Motion sensor</td><td><strong>Off</strong></td><td>The frame&rsquo;s own note says a sleep schedule disables motion anyway. In a lobby with steady traffic, motion means residents catch a black screen for a moment before it wakes, which looks broken rather than clever.</td></tr>
    <tr><td>When frame wakes up</td><td>Continue the current album</td><td>Fine as it is. Starting over each morning would mean the same image greets everyone at the same hour.</td></tr>
  </table></div>

  <div class="callout"><strong>The one real decision: All photos, or a playlist.</strong><br><br>
  On <em>All photos</em> the frame plays everything in the account, so an emailed still appears with no further steps. That is
  what makes the email automation worth having. The cost is that nothing expires on its own, so the account has to be kept
  clean by hand.<br><br>
  On a <em>playlist</em> you control exactly what shows and in what order, but emailed images land in the Emailed album rather
  than the playlist, so every image needs moving across. That is a manual step on every event, which is the thing we were
  trying to remove.<br><br>
  <strong>Keep All photos, and treat the account as signage rather than a photo library.</strong> Every image in it should be
  for something that has not happened yet. That makes the discipline simple enough to actually keep: clear the album the
  morning after each event.</div>

  <h3>Publishing an event to the screens</h3>
  <ol>
    <li>Export the Nixplay still from the event&rsquo;s Canva folder.</li>
    <li>Upload it to the Assets kit here. This stays the master copy, and it triggers the email to the frames.</li>
    <li>Confirm it appeared on all three screens. They are cloud-connected, so a screen that&rsquo;s offline silently shows nothing new.</li>
    <li>Remove it from the Emailed album the morning after the event.</li>
  </ol>
  <p>Design for distance. These are read by people walking past, not standing still. One idea, a large title, and the date. If it needs a second read, it is too much.</p>
  <div class="callout"><strong>Do not rely on a QR code on the screens.</strong> A code has to be roughly a tenth of the
  distance it is scanned from, so at four feet it needs to be nearly five inches across. On a fifteen inch frame that is a
  third of the width, and it would dominate the artwork. Let the screens announce and the printed signs carry the code.
  Anyone standing close enough to scan a frame is close enough to read a poster.</div>

  <h2>Prints, in two locations</h2>
  <p>Both are 8.5 &times; 11 portrait: the <strong>elevator frames</strong>, and a second sign on the <strong>Level 39 landing</strong>. The Level 39 sign is used rarely, though it is worth producing whenever the event is on Level 39, which is nearly all of them.</p>
  <ol>
    <li>Export both as print-ready PDFs at 300 DPI.</li>
    <li>Post one week out, and remove them the morning after, the same rule as the screens.</li>
    <li>Each print carries a <strong>different QR code</strong>, even though the artwork is otherwise identical. That is what lets the dashboard tell an elevator scan from a Level 39 scan, and tells you whether the second sign is earning its place.</li>
  </ol>
  <p><strong>Making the code.</strong> Every event row on the Events screen has a <strong>QR</strong> button beside Short link. It
  draws the code right here, no service involved, and downloads a PNG on a clear background in ink, white, or red, or an SVG, so it
  drops onto a Canva flyer with the flyer&rsquo;s own color showing through. The event-row code carries the standing address
  (always the next date&rsquo;s RSVP page); the QR on a single date row carries that date alone. For an event further out than the
  calendar window, tick <strong>Announce</strong> on the event so the page is already open when the flyer goes up.</p>
  <p>Note that Level 39 has a printed sign but no Nixplay screen. The screens are the bar, the lobby, and the Level 7 landing.</p>

  <h2>Why all of it points to one place</h2>
  <p>The screens, the prints, the emails, and the QR standees all lead to the same event page on 181residents.com. That is the whole consolidation strategy: the artwork lives in different places because it has to, but there is only ever one source of truth for what an event is, and one destination for everyone who sees it.</p>
</div></section>

<section class="screen" id="scr-inst-email"><div class="wrap prose">
  <label class="back" for="s-inst">&larr; Settings</label>
  <h1 style="font-size:34px">Email templates</h1>
  <div class="callout"><strong>Awaiting your templates.</strong> Send them over and they will be formatted into this section, with the merge fields and send timing documented alongside each one.</div>
  <h2>What this section will hold</h2>
  <table>
    <tr><th>Template</th><th>Trigger</th><th>Status</th></tr>
    <tr><td>Weekly resident email</td><td>Manual, weekly</td><td>Awaiting content</td></tr>
    <tr><td>RSVP confirmation</td><td>Automatic, on RSVP</td><td>Awaiting content</td></tr>
    <tr><td>Reminder</td><td>Automatic, 1 day before</td><td>Awaiting content</td></tr>
    <tr><td>Thank-you &amp; feedback</td><td>Automatic, day after</td><td>Awaiting content</td></tr>
    <tr><td>Waitlist promotion</td><td>Automatic, on a spot opening</td><td>Awaiting content</td></tr>
  </table>
</div></section>

</div>
<input type="file" id="afile" style="display:none">
<script id="inv-catalog" type="application/json">__INV_CATALOG__</script>
<script id="coded-pages" type="application/json">__CODED_PAGES__</script>
<script id="guide-places" type="application/json">__GUIDE_PLACES__</script>
<script id="guide-map" type="application/json">__GUIDE_MAP__</script>
<div id="dlg-wrap"><div id="dlg"><div id="dlg-t"></div><div id="dlg-p"></div><div id="dlg-f"></div><div id="dlg-b"></div></div></div>
<div class="toast" id="toast"></div>
<script>
{APP_JS}
</script>
</body>
</html>
'''

import os
HTML = HTML.replace("__INV_CATALOG__", INV_CATALOG).replace("__CODED_PAGES__", CODED_PAGES).replace("__GUIDE_PLACES__", GUIDE_PLACES).replace("__GUIDE_MAP__", GUIDE_MAP)
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "181fremont_admin_prototype.html"), "w", encoding="utf-8").write(HTML)
print("built", len(HTML), "bytes")
