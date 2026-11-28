import { json, noDb, adminRole, forbidden, ensureResidentTables, accessEmail } from "../../_lib.js";
import { FIELDS, LIMIT, clip } from "../guide.js";

// POST /api/guide/check -> a weekly check is brought into the book.
//
// The check itself is research done elsewhere (today: a file of findings). It
// no longer changes the site's code. Whoever brings it in, owner or staff,
// hands this route three lists, and the book takes it from there:
//
//   auto      facts the system owns and nobody quotes to a resident: the crowd
//             ratings and the "automatically updated on" date. These apply at
//             once, into guide_sys, the system's own reading laid over the file.
//   findings  everything a resident could be told (hours, phone, address, how
//             to book, the Michelin line, the description). Each becomes an
//             open row in guide_proposals and shows on its card until a person
//             settles it: Take the new, or Keep the card.
//   adds      a restaurant the check says belongs in the book. It waits as a
//             suggestion; a person adds it and sets its dot on the map.
//
// A finding already waiting, or already declined with the same new value, is
// not raised again, so the same check brought in twice changes nothing.
//
//   { run: "2026-11-30", checked: 62,
//     auto:     [ { place, field: "ratings" | "auto_updated", v } ],
//     findings: [ { place, field, was, now } ],
//     adds:     [ { name, record } ] }
const AUTO = ["ratings", "auto_updated"];
const PLACE = /^[a-z0-9-]{1,80}$/;

export async function onRequestPost({ request, env }) {
  const err = noDb(env); if (err) return err;
  const role = await adminRole(request, env);
  if (!role || role === "desk") return forbidden();
  await ensureResidentTables(env);
  let b; try { b = await request.json(); } catch (e) { return json({ error: "That is not a check." }, 400); }
  const by = (await accessEmail(request)) || env.DEV_ROLE || role;
  const at = new Date().toISOString();
  const run = clip(b.run, 40) || at.slice(0, 10);
  const stmts = [];

  let auto = 0;
  for (const a of Array.isArray(b.auto) ? b.auto.slice(0, 400) : []) {
    const place = String(a.place || "");
    if (!PLACE.test(place) || !AUTO.includes(a.field)) continue;
    stmts.push(env.DB.prepare(
      `INSERT INTO guide_sys (place_id, field, v, at) VALUES (?,?,?,?)
       ON CONFLICT(place_id, field) DO UPDATE SET v = excluded.v, at = excluded.at`)
      .bind(place, a.field, clip(a.v, 400), at));
    auto++;
  }

  // What is already waiting or already declined, newest row per place and field.
  const last = new Map();
  const { results } = await env.DB.prepare(
    "SELECT id, place_id, field, now, status FROM guide_proposals WHERE status IN ('open','kept') ORDER BY id").all();
  for (const r of results) last.set(r.place_id + "|" + r.field, r);

  let raised = 0, known = 0;
  const raise = (place, field, was, now) => {
    const prev = last.get(place + "|" + field);
    if (prev && prev.now === now) { known++; return; }
    if (prev && prev.status === "open")
      stmts.push(env.DB.prepare("UPDATE guide_proposals SET status='superseded', settled_at=? WHERE id=?").bind(at, prev.id));
    stmts.push(env.DB.prepare(
      "INSERT INTO guide_proposals (place_id, field, was, now, run, at, status) VALUES (?,?,?,?,?,?,'open')")
      .bind(place, field, was, now, run, at));
    raised++;
  };
  for (const f of Array.isArray(b.findings) ? b.findings.slice(0, 1500) : []) {
    const place = String(f.place || ""), field = String(f.field || "");
    if (!PLACE.test(place) || !FIELDS.includes(field) || field === "latlon") continue;
    raise(place, field, clip(f.was, LIMIT[field] || 200), clip(f.now, LIMIT[field] || 200));
  }
  for (const a of Array.isArray(b.adds) ? b.adds.slice(0, 40) : []) {
    const name = clip(a.name, 120); if (!name) continue;
    const slug = name.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 60);
    if (!slug) continue;
    let record = ""; try { record = JSON.stringify(a.record || {}).slice(0, 6000); } catch (e) {}
    raise("new-" + slug, "_add", "", record);
  }

  stmts.push(env.DB.prepare("INSERT INTO guide_runs (kind, at, by, checked, found, note) VALUES ('weekly',?,?,?,?,?)")
    .bind(at, by, Number(b.checked) || 0, raised, run));
  for (let i = 0; i < stmts.length; i += 40) await env.DB.batch(stmts.slice(i, i + 40));
  return json({ ok: true, raised, known, auto });
}
