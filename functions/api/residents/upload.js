import {
  json, noDb, adminRole, forbidden, accessEmail, ensureResidentTables, makeCode, tenureOf,
  labelOf, residentDiff,
} from "../../_lib.js";

// POST /api/residents/upload -> the ticked differences from a BuildingLink
// Excel file. The admin reads the file in the browser and sends only these:
//   {file, read, changes: [{do:"add", unit, name, email, tenure}
//                          {do:"set", id, email | tenure | name | unit}   a blank email clears it
//                          {do:"disable" | "restore", id}]}
// Every change and its change log line are saved in one batch, so the roster
// never moves without its paper trail. One more line records the upload.
// A change that no longer applies (done meanwhile, or sent twice) is passed over.
const text = (v, n) => String(v || "").replace(/\s+/g, " ").trim().slice(0, n);
const keyOf = (unit, name) => `${unit}|${name.toLowerCase()}`;

export async function onRequestPost({ request, env }) {
  const err = noDb(env); if (err) return err;
  if (!(await adminRole(request, env))) return forbidden();
  let body;
  try { body = await request.json(); } catch (e) { return json({ error: "That did not arrive whole. Try again." }, 400); }
  const changes = body && Array.isArray(body.changes) ? body.changes.filter(c => c && typeof c === "object") : [];
  if (!changes.length) return json({ error: "Nothing to change." }, 400);
  if (changes.length > 500) return json({ error: "That is more than one building's worth of changes." }, 400);

  await ensureResidentTables(env);
  const now = new Date().toISOString();
  const who = (await accessEmail(request)) || env.DEV_ROLE || "";
  const { results } = await env.DB.prepare("SELECT * FROM residents WHERE kind='resident'").all();
  const byId = new Map(results.map(r => [r.id, r]));
  const taken = new Set(results.map(r => keyOf(r.unit || "", text(r.name, 120))));
  const todo = [], n = { add: 0, set: 0, disable: 0, restore: 0 };
  // refId "new" is the row just inserted; null is the upload itself
  const log = (refId, label, action, diff) => todo.push(env.DB.prepare(
    `INSERT INTO change_log (kind, ref_id, label, at, who, action, changes) VALUES ('resident', ${refId === "new" ? "last_insert_rowid()" : "?"}, ?, ?, ?, ?, ?)`)
    .bind(...(refId === "new" ? [] : [refId]), label, now, who, action, diff && Object.keys(diff).length ? JSON.stringify(diff) : null));

  for (const c of changes) {
    if (c.do === "add") {
      const p = { unit: text(c.unit, 12).toUpperCase(), name: text(c.name, 120), email: text(c.email, 200),
        tenure: tenureOf(c.tenure), status: "Active" };
      if (!p.unit || !p.name || taken.has(keyOf(p.unit, p.name))) continue;
      taken.add(keyOf(p.unit, p.name));
      todo.push(env.DB.prepare(
        "INSERT INTO residents (kind, unit, name, email, code, created, tenure) VALUES ('resident', ?, ?, ?, ?, ?, ?)")
        .bind(p.unit, p.name, p.email || null, makeCode(), now, p.tenure || null));
      log("new", labelOf(p), "Added from an upload", residentDiff(null, p));
      n.add++;
      continue;
    }
    const was = byId.get(Number(c.id));
    if (!was) continue;
    const is = { ...was };
    if (c.do === "disable") is.status = "Disabled";
    else if (c.do === "restore") is.status = "Active";
    else if (c.do === "set") {
      if ("email" in c) is.email = text(c.email, 200);
      if (tenureOf(c.tenure)) is.tenure = tenureOf(c.tenure);
      if (text(c.name, 120)) is.name = text(c.name, 120);
      if (text(c.unit, 12)) is.unit = text(c.unit, 12).toUpperCase();
    } else continue;
    const diff = residentDiff(was, is);
    if (!Object.keys(diff).length) continue;
    byId.set(was.id, is);
    // a new epoch signs the person out everywhere, as Disable does on the row
    todo.push(env.DB.prepare(`UPDATE residents SET unit=?, name=?, email=?, tenure=?, status=?${diff.status ? ", epoch=epoch+1" : ""} WHERE id=?`)
      .bind(is.unit || null, is.name, is.email || null, is.tenure || null, is.status, was.id));
    log(was.id, labelOf(is), { disable: "Disabled from an upload", restore: "Restored from an upload", set: "Updated from an upload" }[c.do], diff);
    n[c.do]++;
  }

  if (!todo.length) return json({ error: "Those changes are already on the roster." }, 409);
  const said = [[n.add, "added"], [n.set, "updated"], [n.restore, "restored"], [n.disable, "disabled"]]
    .filter(([k]) => k).map(([k, w]) => `${k} ${w}`).join(", ");
  const read = Math.max(0, Math.min(9999, Math.floor(Number(body.read)) || 0));
  log(null, `${text(body.file, 80) || "Excel file"}: ${read} people read, ${said}`, "Excel upload", null);
  await env.DB.batch(todo);
  return json({ ...n, summary: `${said[0].toUpperCase()}${said.slice(1)}.` });
}
