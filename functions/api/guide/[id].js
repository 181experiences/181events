import { json, noDb, adminRole, forbidden, ensureResidentTables, accessEmail, logChange } from "../../_lib.js";
import { noteView, FIELDS, LIMIT, clip, spot } from "../guide.js";

// PUT /api/guide/<place id> -> one of four acts on one place, each signed and
// written to the change log (kind 'guide', label = the place id). Every tier
// may do all four; the desk is who makes the calls.
//
//   { action: "edit", edits: { <field>: { v, base } }, verify? }
//       A correction from the team. v is the new value, base is what the
//       file said when it was made. The edit lies over the file from then
//       on; if v equals base the edit is simply dropped. verify also stamps
//       the listing as verified by phone in the same save.
//   { action: "verify" }
//       "I called, and the card is right": stamps who and when.
//   { action: "resolve", field, take, base }
//       After the weekly check changes a field the team had corrected:
//       take = true drops our edit for the file's value; false keeps ours
//       and remembers the file's new value as seen.
//   { action: "connection", connected, contact, phone, note }
//       The house's own line: do we know someone there.
//   { action: "settle", take }
//       What a check found on this place, settled by a person. take = true:
//       each finding becomes the system's reading (guide_sys) and any team
//       edit on that field steps aside. false: the card stands, and the same
//       finding is not raised again. For a suggested place (id "new-..."),
//       it only closes the suggestion.
//   { action: "seen" }
//       The notices the website look raised on this place, acknowledged.
//       Marking a place verified by phone acknowledges them too.
//   { action: "restore" }
//       A place taken out of the book comes back.
// latlon is the dot on the map, "lat,lon": moved by hand when an address
// changes, and an edit like any other.
//
// DELETE /api/guide/<place id> -> takes a place out of the book: a team place
// by stamping its own row, a place from the file by stamping guide_notes.
// Either way the row stays, every tier may do it (a closure cannot wait for
// a change to the site's code), and Restore brings a file place back.

export async function onRequestPut({ request, env, params }) {
  const err = noDb(env); if (err) return err;
  const role = await adminRole(request, env);
  if (!role) return forbidden();
  const id = String(params.id || "").toLowerCase();
  if (!/^[a-z0-9-]{1,80}$/.test(id)) return json({ error: "Unknown place." }, 400);
  await ensureResidentTables(env);
  let b; try { b = await request.json(); } catch (e) { return json({ error: "Nothing to save." }, 400); }
  const by = (await accessEmail(request)) || env.DEV_ROLE || role;
  const at = new Date().toISOString();
  const have = await env.DB.prepare(
    "SELECT place_id, connected, contact, phone, note, updated, updated_by, verified_at, verified_by, edits, removed, removed_by FROM guide_notes WHERE place_id = ?").bind(id).first();
  const row = noteView(have || {});
  const logs = [], extra = [];
  const seen = () => extra.push(env.DB.prepare(
    "UPDATE guide_proposals SET status='seen', settled_at=?, settled_by=? WHERE place_id=? AND status='open' AND substr(field,1,1)='_' AND field != '_add'")
    .bind(at, by, id));

  if (b.action === "connection") {
    const next = { connected: !!b.connected, contact: clip(b.contact, 80), phone: clip(b.phone, 40), note: clip(b.note, 240) };
    if (!next.connected) { next.contact = ""; next.phone = ""; }
    const ch = {};
    const was = `${row.connected ? "Yes" : "No"}${row.contact ? ", " + row.contact : ""}${row.phone ? ", " + row.phone : ""}`;
    const now = `${next.connected ? "Yes" : "No"}${next.contact ? ", " + next.contact : ""}${next.phone ? ", " + next.phone : ""}`;
    if (was !== now) ch.connection = [was, now];
    if (row.note !== next.note) ch.connection_note = [row.note, next.note];
    Object.assign(row, next);
    if (Object.keys(ch).length) logs.push(["Connection saved", ch]);
  } else if (b.action === "edit") {
    const ch = {};
    for (const f of FIELDS) {
      const e = b.edits && b.edits[f]; if (!e) continue;
      const v = clip(e.v, LIMIT[f] || 200), base = clip(e.base, LIMIT[f] || 200);
      if (f === "latlon" && !spot(v)) continue;
      const before = row.edits[f] ? row.edits[f].v : base;
      if (v === before) continue;
      if (v === base) delete row.edits[f]; else row.edits[f] = { v, base };
      ch[f] = [before, v];
    }
    if (Object.keys(ch).length) { logs.push(["Edited", ch]); row.updated = at; row.updated_by = by; }
    if (b.verify) { row.verified_at = at; row.verified_by = by; logs.push(["Verified by phone", null]); seen(); }
    if (!logs.length) return json({ ok: true, note: have ? row : null, unchanged: true });
  } else if (b.action === "verify") {
    row.verified_at = at; row.verified_by = by; logs.push(["Verified by phone", null]); seen();
  } else if (b.action === "seen") {
    seen(); logs.push(["Website notice seen", null]);
  } else if (b.action === "restore") {
    if (!row.removed) return json({ error: "That place is in the book." }, 400);
    row.removed = ""; row.removed_by = ""; logs.push(["Restored to the book", null]);
  } else if (b.action === "settle") {
    const open = (await env.DB.prepare(
      "SELECT id, field, was, now FROM guide_proposals WHERE place_id=? AND status='open' AND (substr(field,1,1) != '_' OR field = '_add') ORDER BY id")
      .bind(id).all()).results;
    if (!open.length) return json({ error: "Nothing is waiting on that place." }, 400);
    const ch = {};
    for (const p of open) {
      if (b.take && p.field !== "_add") {
        extra.push(env.DB.prepare(
          `INSERT INTO guide_sys (place_id, field, v, at) VALUES (?,?,?,?)
           ON CONFLICT(place_id, field) DO UPDATE SET v = excluded.v, at = excluded.at`).bind(id, p.field, p.now || "", at));
        delete row.edits[p.field];
      }
      extra.push(env.DB.prepare("UPDATE guide_proposals SET status=?, settled_at=?, settled_by=? WHERE id=?")
        .bind(b.take ? "taken" : "kept", at, by, p.id));
      if (p.field !== "_add") ch[p.field] = [p.was || "", p.now || ""];
    }
    if (open.some(p => p.field === "_add")) {
      // a suggested place has no card of its own to carry a note or a history
      await env.DB.batch(extra);
      return json({ ok: true });
    }
    logs.push([b.take ? "Took what the weekly check found" : "Kept the card over the weekly check", ch]);
    if (b.take) { row.updated = at; row.updated_by = by; }
  } else if (b.action === "resolve") {
    const f = String(b.field || ""), e = row.edits[f];
    if (!FIELDS.includes(f) || !e) return json({ error: "Nothing to settle on that field." }, 400);
    const base = clip(b.base, LIMIT[f] || 200);
    if (b.take) { delete row.edits[f]; logs.push(["Took the weekly check's value", { [f]: [e.v, base] }]); }
    else { e.base = base; logs.push(["Kept the team's entry over the weekly check", { [f]: [base, e.v] }]); }
  } else return json({ error: "Unknown action." }, 400);

  await env.DB.prepare(
    `INSERT INTO guide_notes (place_id, connected, contact, phone, note, updated, updated_by, verified_at, verified_by, edits, removed, removed_by)
     VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
     ON CONFLICT(place_id) DO UPDATE SET connected = excluded.connected, contact = excluded.contact, phone = excluded.phone,
       note = excluded.note, updated = excluded.updated, updated_by = excluded.updated_by,
       verified_at = excluded.verified_at, verified_by = excluded.verified_by, edits = excluded.edits,
       removed = excluded.removed, removed_by = excluded.removed_by`)
    .bind(id, row.connected ? 1 : 0, row.contact, row.phone, row.note, row.updated, row.updated_by,
      row.verified_at, row.verified_by, JSON.stringify(row.edits), row.removed || null, row.removed_by || null).run();
  if (extra.length) await env.DB.batch(extra);
  for (const [action, changes] of logs) await logChange(env, request, "guide", null, id, action, changes || {});
  return json({ ok: true, note: row, logged: logs.map(([action, changes]) => ({ place: id, at, who: by, action, changes: changes || null })) });
}

export async function onRequestDelete({ request, env, params }) {
  const err = noDb(env); if (err) return err;
  const role = await adminRole(request, env);
  if (!role) return forbidden();
  const id = String(params.id || "").toLowerCase();
  await ensureResidentTables(env);
  if (!/^[a-z0-9-]{1,80}$/.test(id)) return json({ error: "Unknown place." }, 400);
  const by = (await accessEmail(request)) || env.DEV_ROLE || role;
  const at = new Date().toISOString();
  let name = id;
  if (id.startsWith("t-")) {
    const have = await env.DB.prepare("SELECT place FROM guide_added WHERE place_id = ? AND removed IS NULL").bind(id).first();
    if (!have) return json({ error: "That place is not in the book." }, 400);
    try { name = JSON.parse(have.place).name || id; } catch (e) {}
    await env.DB.prepare("UPDATE guide_added SET removed = ?, removed_by = ? WHERE place_id = ?").bind(at, by, id).run();
  } else {
    // a place from the file: the page names it, since the file lives there
    let b = {}; try { b = await request.json(); } catch (e) {}
    name = clip(b.name, 120) || id;
    await env.DB.prepare(
      `INSERT INTO guide_notes (place_id, edits, removed, removed_by) VALUES (?, '{}', ?, ?)
       ON CONFLICT(place_id) DO UPDATE SET removed = excluded.removed, removed_by = excluded.removed_by`).bind(id, at, by).run();
  }
  await logChange(env, request, "guide", null, id, "Removed from the book", { name: [name, ""] });
  return json({ ok: true });
}
