import { json, noDb, adminRole, forbidden, ensureResidentTables, accessEmail } from "../../_lib.js";

// POST /api/guide/sites -> the book looks at the restaurants' own websites by
// itself. No assistant, no outside service, nobody's computer: the admin page
// starts a look whenever the book is opened and the last one is a week old,
// and feeds this route a few places at a time.
//
// It does not try to read a page the way a person would. It keeps a short
// print of what a desk would quote from it (the phone numbers and the clock
// times found anywhere on the page, including its structured data) and
// compares that with the print from the last look. From that it can say four
// honest things, each raised on the place's card for a person to act on:
//
//   _down     the website did not answer on two looks running
//   _page     the phone numbers or times on the website changed
//   _phone    the card's phone number was on the website and no longer is
//   _closing  the website now speaks of closing
//
// A first look only takes the print; it raises nothing. A site that refuses
// automated readers (403 and the like) is marked blocked and left alone.
//
//   { start: true }                     -> { run } or { busy: true }
//   { run, places: [ { id, urls, phone } ] }   up to 6 places, 3 addresses each
//   { run, finish: true }               -> closes the look with its tallies
const PLACE = /^[a-z0-9-]{1,80}$/;
const UA = "Mozilla/5.0 (compatible; site-check/1.0)";

function safeUrl(u) {
  try {
    const x = new URL(String(u || ""));
    if (x.protocol !== "http:" && x.protocol !== "https:") return null;
    const h = x.hostname.toLowerCase();
    if (!h.includes(".") || /^[\d.]+$/.test(h) || h.includes(":") || h === "localhost" || h.endsWith(".local") || h.endsWith(".internal")) return null;
    return x.href;
  } catch (e) { return null; }
}

// The print of one page: every phone number and every clock time on it.
export function readPage(html) {
  const ld = (html.match(/<script[^>]*application\/ld\+json[^>]*>[\s\S]*?<\/script>/gi) || []).join(" ").replace(/<[^>]+>/g, " ");
  const tel = (html.match(/href=["']tel:[^"']+/gi) || []).join(" ");
  const text = (html.replace(/<script[\s\S]*?<\/script>/gi, " ").replace(/<style[\s\S]*?<\/style>/gi, " ").replace(/<[^>]+>/g, " ")
    + " " + ld + " " + tel).replace(/&nbsp;|&#160;/g, " ").replace(/&amp;/g, "&").replace(/\s+/g, " ");
  const phones = new Set();
  for (const m of text.match(/(?:\+?1[\s.\-]?)?\(?\b\d{3}\)?[\s.\-]?\d{3}[\s.\-]\d{4}\b/g) || []) phones.add(m.replace(/\D/g, "").slice(-10));
  for (const m of tel.match(/\d[\d\s.\-()]{8,}\d/g) || []) phones.add(m.replace(/\D/g, "").slice(-10));
  const times = new Set();
  for (const m of text.match(/\b\d{1,2}(?::\d{2})?\s?(?:a\.?m\.?|p\.?m\.?)(?![a-z])/gi) || []) times.add(m.toLowerCase().replace(/[\s.]/g, ""));
  // structured data: only the opening hours, never a page's own timestamps
  for (const m of ld.matchAll(/"(?:opens|closes)"\s*:\s*"(\d{1,2}:\d{2})/g)) times.add(m[1]);
  for (const m of ld.matchAll(/"openingHours"\s*:\s*(\[[^\]]*\]|"[^"]*")/g)) for (const t of m[1].match(/\d{1,2}:\d{2}/g) || []) times.add(t);
  const closing = /permanently closed|closed permanently|closed for good|we have closed|has closed its doors|closing our doors|our (?:last|final) (?:day|night|service)|final (?:day|night) of service/i.test(text);
  return { phones, times, closing };
}

async function look(url) {
  const ctl = new AbortController(), t = setTimeout(() => ctl.abort(), 9000);
  try {
    const r = await fetch(url, { headers: { "user-agent": UA, accept: "text/html,*/*" }, redirect: "follow", signal: ctl.signal });
    if (!r.ok) return { state: [401, 403, 406, 429, 451, 503].includes(r.status) ? "blocked" : "down" };
    return { state: "ok", ...readPage((await r.text()).slice(0, 700000)) };
  } catch (e) { return { state: "down" }; }
  finally { clearTimeout(t); }
}

export async function onRequestPost({ request, env }) {
  const err = noDb(env); if (err) return err;
  const role = await adminRole(request, env);
  if (!role) return forbidden();
  await ensureResidentTables(env);
  let b; try { b = await request.json(); } catch (e) { return json({ error: "Nothing to look at." }, 400); }
  const by = (await accessEmail(request)) || env.DEV_ROLE || role;
  const at = new Date().toISOString();

  if (b.start) {
    const since = new Date(Date.now() - 20 * 60000).toISOString();
    const busy = await env.DB.prepare("SELECT id FROM guide_runs WHERE kind='site' AND note='running' AND at > ?").bind(since).first();
    if (busy) return json({ busy: true });
    await env.DB.prepare("DELETE FROM guide_runs WHERE kind='site' AND note='running'").run();
    await env.DB.prepare("INSERT INTO guide_runs (kind, at, by, note) VALUES ('site',?,?,'running')").bind(at, by).run();
    return json({ run: at });
  }
  const run = String(b.run || "");
  if (!/^\d{4}-\d{2}-\d{2}T/.test(run)) return json({ error: "No look is under way." }, 400);

  if (b.finish) {
    const n = await env.DB.prepare("SELECT COUNT(*) AS n FROM guide_sites WHERE checked_at >= ?").bind(run).first();
    const f = await env.DB.prepare("SELECT COUNT(*) AS n FROM guide_proposals WHERE run = ?").bind(run).first();
    await env.DB.prepare("UPDATE guide_runs SET note=NULL, at=?, checked=?, found=? WHERE kind='site' AND note='running'")
      .bind(at, n ? n.n : 0, f ? f.n : 0).run();
    return json({ ok: true, checked: n ? n.n : 0, found: f ? f.n : 0 });
  }

  const places = (Array.isArray(b.places) ? b.places : []).slice(0, 6)
    .map(p => ({ id: String(p.id || ""), phone: String(p.phone || "").replace(/\D/g, "").slice(-10),
      urls: [...new Set((Array.isArray(p.urls) ? p.urls : []).map(safeUrl).filter(Boolean))].slice(0, 3) }))
    .filter(p => PLACE.test(p.id) && p.urls.length);
  if (!places.length) return json({ ok: true, looked: 0 });

  const read = await Promise.all(places.map(async p => ({ p, pages: await Promise.all(p.urls.map(look)) })));
  const ids = places.map(p => p.id), marks = ids.map(() => "?").join(",");
  const prevRows = (await env.DB.prepare(`SELECT * FROM guide_sites WHERE place_id IN (${marks})`).bind(...ids).all()).results;
  const prev = new Map(prevRows.map(r => [r.place_id, r]));
  const open = (await env.DB.prepare(
    `SELECT id, place_id, field FROM guide_proposals WHERE status='open' AND substr(field,1,1)='_' AND place_id IN (${marks})`)
    .bind(...ids).all()).results;
  const stmts = [];
  const raise = (place, field, text) => {
    for (const o of open) if (o.place_id === place && o.field === field)
      stmts.push(env.DB.prepare("UPDATE guide_proposals SET status='superseded', settled_at=? WHERE id=?").bind(at, o.id));
    stmts.push(env.DB.prepare("INSERT INTO guide_proposals (place_id, field, was, now, run, at, status) VALUES (?,?,'',?,?,?,'open')")
      .bind(place, field, text, run, at));
  };

  for (const { p, pages } of read) {
    const was = prev.get(p.id);
    const ok = pages.filter(x => x.state === "ok");
    const state = ok.length ? "ok" : pages.some(x => x.state === "blocked") ? "blocked" : "down";
    let print = was ? was.print || "" : "", seen = was ? was.phone_seen : null, closing = was ? was.closing || 0 : 0, fails = was ? was.fails || 0 : 0;
    if (state === "ok") {
      const phones = new Set(), times = new Set(); let shut = false;
      for (const x of ok) { x.phones.forEach(v => phones.add(v)); x.times.forEach(v => times.add(v)); shut = shut || x.closing; }
      const now = ([...phones].sort().join(",") + "|" + [...times].sort().join(",")).slice(0, 1500);
      const nowSeen = p.phone ? (phones.has(p.phone) ? 1 : 0) : null;
      if (was && was.status) {
        if (was.print && was.print.length > 1 && now.length > 1 && now !== was.print) {
          const [op, ot] = was.print.split("|"), [np, nt] = now.split("|");
          raise(p.id, "_page", op !== np && ot !== nt ? "The phone numbers and the times shown on its website changed."
            : op !== np ? "A phone number shown on its website changed." : "The times shown on its website changed.");
        }
        if (was.phone_seen === 1 && nowSeen === 0 && phones.size) raise(p.id, "_phone", "The phone number on this card was on its website and no longer is.");
        if (shut && !was.closing) raise(p.id, "_closing", "Its website now speaks of closing.");
      }
      print = now; seen = nowSeen; closing = shut ? 1 : 0; fails = 0;
    } else if (state === "down") {
      fails += 1;
      if (fails === 2) raise(p.id, "_down", "Its website did not answer on two looks running.");
    }
    stmts.push(env.DB.prepare(
      `INSERT INTO guide_sites (place_id, checked_at, status, print, phone_seen, closing, fails) VALUES (?,?,?,?,?,?,?)
       ON CONFLICT(place_id) DO UPDATE SET checked_at=excluded.checked_at, status=excluded.status, print=excluded.print,
         phone_seen=excluded.phone_seen, closing=excluded.closing, fails=excluded.fails`)
      .bind(p.id, at, state, print, seen, closing, fails));
  }
  await env.DB.batch(stmts);
  return json({ ok: true, looked: places.length });
}
