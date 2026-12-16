import { json, noDb, adminRole, forbidden, accessEmail, todayPacific, makeFeedToken } from "../../_lib.js";
import { ensureBarTables, barSheets, clockPacific, sheetKey, SECTIONS } from "../../_bar.js";

// The Happy Hour log, under the Operations tab. Staff and owners only: it
// holds names beside drinks, so the front desk is not shown it.
//
//   GET    /api/bar[?night=YYYY-MM-DD]  the night's people and drinks, the menu, the roster
//   GET    /api/bar/history             every night's times and drinks, with no names in it
//   GET    /api/bar/sheet               the three sheets as Scott sees them, and the sheet's key
//   POST   /api/bar/sheet               {action: start|renew|stop}
//   POST   /api/bar/visits              {night, resident_id | name | host_id, at?}
//   PATCH  /api/bar/visits/:id          {at?, removed?}
//   POST   /api/bar/orders              {visit_id, drink_id | name + base, key?}
//   PATCH  /api/bar/orders/:id          {removed}
//   POST   /api/bar/drinks              {name, base, section}
//   PATCH  /api/bar/drinks/:id          {active}

const text = (v, n) => String(v || "").replace(/\s+/g, " ").trim().slice(0, n);
const realNight = v => {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(v)) return false;
  const d = new Date(v + "T12:00:00Z");
  return !isNaN(d) && d.toISOString().slice(0, 10) === v && v <= todayPacific();
};
const realClock = v => /^([01]\d|2[0-3]):[0-5]\d$/.test(v);
const bad = (error, status = 400) => json({ error }, status);

async function theNight(env, night) {
  const [visits, orders, drinks, people] = (await env.DB.batch([
    env.DB.prepare("SELECT id, resident_id, name, host_id, at FROM bar_visits WHERE night = ? AND removed IS NULL ORDER BY at, id").bind(night),
    env.DB.prepare(`SELECT o.id, o.visit_id, o.name, o.base, o.at FROM bar_orders o JOIN bar_visits v ON v.id = o.visit_id
      WHERE v.night = ? AND o.removed IS NULL AND v.removed IS NULL ORDER BY o.at, o.id`).bind(night),
    env.DB.prepare("SELECT id, name, base, section, active FROM bar_drinks ORDER BY id"),
    // whoever comes most is offered first
    env.DB.prepare(`SELECT r.id, r.name, r.unit, (SELECT COUNT(*) FROM bar_visits v WHERE v.resident_id = r.id AND v.removed IS NULL) AS seen
      FROM residents r WHERE r.kind = 'resident' AND r.status = 'Active' AND (r.ends IS NULL OR r.ends = '' OR r.ends >= ?)
      ORDER BY seen DESC, r.name`).bind(todayPacific()),
  ])).map(r => r.results);
  return {
    night, today: todayPacific(), drinks, people: people.map(p => ({ id: p.id, name: p.name, unit: p.unit || "" })),
    visits: visits.map(v => ({ ...v, orders: orders.filter(o => o.visit_id === v.id) })),
  };
}

export async function onRequest({ request, params, env }) {
  const err = noDb(env); if (err) return err;
  const role = await adminRole(request, env);
  if (!role || role === "desk") return forbidden();
  await ensureBarTables(env);

  const [what, id, extra] = params.path || [];
  const verb = request.method;
  const url = new URL(request.url);
  const who = (await accessEmail(request)) || env.DEV_ROLE || "staff";
  const now = new Date().toISOString();
  if (extra) return bad("Not found", 404);

  if (verb === "GET" && !id) {
    if (!what) {
      const night = url.searchParams.get("night") || todayPacific();
      return realNight(night) ? json(await theNight(env, night)) : bad("Choose a night up to today.");
    }
    if (what === "history") {
      const [v, o] = await env.DB.batch([
        env.DB.prepare("SELECT night, at, host_id IS NOT NULL AS guest FROM bar_visits WHERE removed IS NULL ORDER BY night, at"),
        env.DB.prepare(`SELECT v.night, o.at, o.name, o.base, o.section FROM bar_orders o JOIN bar_visits v ON v.id = o.visit_id
          WHERE o.removed IS NULL AND v.removed IS NULL ORDER BY v.night, o.at`),
      ]);
      return json({ visits: v.results, orders: o.results });
    }
    if (what === "sheet") return json({ key: await sheetKey(env), sheets: await barSheets(env) });
    return bad("Not found", 404);
  }

  let b;
  try { b = await request.json(); } catch (e) { return bad("That did not arrive whole. Try again."); }
  if (!b || typeof b !== "object") return bad("Nothing to save");

  if (verb === "POST" && !id) {
    if (what === "sheet") {
      if (b.action === "stop") await env.DB.prepare("DELETE FROM settings WHERE key='bar_sheet_key'").run();
      else if (b.action === "renew" || (b.action === "start" && !(await sheetKey(env)))) {
        await env.DB.prepare("INSERT INTO settings (key, value) VALUES ('bar_sheet_key', ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value")
          .bind(makeFeedToken()).run();
      } else if (b.action !== "start") return bad("Nothing to do");
      return json({ key: await sheetKey(env) });
    }

    if (what === "visits") {
      const night = text(b.night, 10) || todayPacific(), at = text(b.at, 5) || clockPacific();
      if (!realNight(night)) return bad("Choose a night up to today.");
      if (!realClock(at)) return bad("That time does not read.");
      let name = text(b.name, 80), resident = null, host = null;
      if (b.host_id) {
        const h = await env.DB.prepare("SELECT id, name FROM bar_visits WHERE id = ? AND night = ? AND host_id IS NULL AND removed IS NULL")
          .bind(Number(b.host_id), night).first();
        if (!h) return bad("Their host is not on this night's list.");
        host = h.id; name = "Guest of " + h.name;
      } else if (b.resident_id) {
        const r = await env.DB.prepare("SELECT id, name FROM residents WHERE id = ? AND kind = 'resident'").bind(Number(b.resident_id)).first();
        if (!r) return bad("No such resident", 404);
        resident = r.id; name = r.name;
      }
      if (!name) return bad("A name is needed.");
      let row = await env.DB.prepare(
        `INSERT INTO bar_visits (night, resident_id, name, host_id, at, who) VALUES (?, ?, ?, ?, ?, ?)
         ON CONFLICT DO NOTHING RETURNING id, resident_id, name, host_id, at`).bind(night, resident, name, host, at, who).first();
      if (!row) row = await env.DB.prepare(
        "SELECT id, resident_id, name, host_id, at FROM bar_visits WHERE night = ? AND resident_id = ? AND removed IS NULL").bind(night, resident).first();
      return json({ visit: { ...row, orders: [] } }, 201);
    }

    if (what === "orders") {
      const v = await env.DB.prepare("SELECT id, night, at FROM bar_visits WHERE id = ? AND removed IS NULL").bind(Number(b.visit_id) || 0).first();
      if (!v) return bad("That person is no longer on this night's list.", 404);
      let d = null;
      if (b.drink_id) {
        d = await env.DB.prepare("SELECT name, base, section FROM bar_drinks WHERE id = ?").bind(Number(b.drink_id)).first();
        if (!d) return bad("No such drink", 404);
      } else {
        const name = text(b.name, 60);
        if (!name) return bad("A drink is needed.");
        // typed in, but already on the list: count it with the others
        d = await env.DB.prepare("SELECT name, base, section FROM bar_drinks WHERE lower(name) = lower(?)").bind(name).first()
          || { name, base: text(b.base, 40) || "Other", section: "request" };
      }
      // a past night is written up afterwards, so its drinks sit at the arrival time
      const at = v.night === todayPacific() ? clockPacific() : v.at;
      const key = text(b.key, 60) || null;
      let row = await env.DB.prepare(
        `INSERT INTO bar_orders (visit_id, key, name, base, section, at, who) VALUES (?, ?, ?, ?, ?, ?, ?)
         ON CONFLICT DO NOTHING RETURNING id, visit_id, name, base, at`).bind(v.id, key, d.name, d.base, d.section, at, who).first();
      if (!row) row = await env.DB.prepare("SELECT id, visit_id, name, base, at FROM bar_orders WHERE key = ?").bind(key).first();
      return json({ order: row }, 201);
    }

    if (what === "drinks") {
      const name = text(b.name, 60), base = text(b.base, 40);
      if (!name || !base) return bad("A drink needs a name and a type.");
      if (!SECTIONS.includes(b.section)) return bad("Choose a menu section.");
      // a drink that comes back keeps its place and its history
      const row = await env.DB.prepare(
        `INSERT INTO bar_drinks (name, base, section, updated, updated_by) VALUES (?, ?, ?, ?, ?)
         ON CONFLICT(lower(name)) DO UPDATE SET base=excluded.base, section=excluded.section, active=1,
           updated=excluded.updated, updated_by=excluded.updated_by
         RETURNING id, name, base, section, active`).bind(name, base, b.section, now, who).first();
      return json({ drink: row }, 201);
    }
    return bad("Not found", 404);
  }

  if (verb === "PATCH" && /^\d+$/.test(id || "")) {
    const n = Number(id);
    if (what === "drinks") {
      if (!("active" in b)) return bad("Nothing to change");
      const row = await env.DB.prepare(
        "UPDATE bar_drinks SET active=?, updated=?, updated_by=? WHERE id=? RETURNING id, name, base, section, active")
        .bind(b.active ? 1 : 0, now, who, n).first();
      return row ? json({ drink: row }) : bad("No such drink", 404);
    }
    if (what === "orders") {
      if (!("removed" in b)) return bad("Nothing to change");
      const row = await env.DB.prepare("UPDATE bar_orders SET removed=? WHERE id=? RETURNING id").bind(b.removed ? now : null, n).first();
      return row ? json({ ok: true }) : bad("No such order", 404);
    }
    if (what === "visits") {
      const sets = [], vals = [];
      if ("at" in b) {
        if (!realClock(String(b.at))) return bad("That time does not read.");
        sets.push("at=?"); vals.push(b.at);
      }
      if ("removed" in b) { sets.push("removed=?"); vals.push(b.removed ? now : null); }
      if (!sets.length) return bad("Nothing to change");
      let row;
      try { row = await env.DB.prepare(`UPDATE bar_visits SET ${sets.join(",")} WHERE id=? RETURNING id, night`).bind(...vals, n).first(); }
      catch (e) {
        if (/unique/i.test(String((e && e.message) || e))) return bad("They are already on this night's list.", 409);
        throw e;
      }
      if (!row) return bad("No such person", 404);
      // written up after the fact, the drinks move with the arrival time
      if ("at" in b && row.night !== todayPacific()) await env.DB.prepare("UPDATE bar_orders SET at=? WHERE visit_id=? AND at < ?").bind(b.at, n, b.at).run();
      return json({ ok: true });
    }
  }
  return bad("Not found", 404);
}
