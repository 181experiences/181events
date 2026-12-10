import { json, noDb, fromRow, toCols, adminRole, forbidden, ensureResidentTables,
         ensureEventTables, fieldDiff, logHistory } from "../../_lib.js";

// PATCH /api/events/:id -> the updated row. Not for the desk tier.
//
// Two kinds of body. {__draft: {...}} stores a Live event's working copy in
// draft_json without touching what residents see ({__draft: null} discards it);
// nothing else changes and the site never reads that column. A regular {fields}
// body writes the row itself, clears any working copy (publishing IS the apply),
// and lands in the change history with who, when, and what changed.
//
// RSVPs are addressed by date_slug, so when a date or slug moves, the event's
// RSVPs are re-addressed with it: the sign-ups, the counts, and every calendar
// feed follow the event to its new day instead of pointing at a ghost.
export async function onRequestPatch({ request, params, env }) {
  const err = noDb(env); if (err) return err;
  const role = await adminRole(request, env);
  if (!role || role === "desk") return forbidden();
  const id = Number(params.id);
  if (!Number.isInteger(id)) return json({ error: "Bad id" }, 400);
  await ensureEventTables(env);
  const body = await request.json();

  if ("__draft" in body) {
    const stored = body.__draft == null ? null : JSON.stringify(body.__draft);
    const row = await env.DB.prepare(
      "UPDATE events SET draft_json=? WHERE id=? RETURNING *").bind(stored, id).first();
    if (!row) return json({ error: "No such event" }, 404);
    await logHistory(env, request, id, stored ? "Draft saved" : "Draft discarded", null, null);
    return json(fromRow(row));
  }

  const { cols, vals } = toCols(body);
  if (!cols.length) return json({ error: "Nothing to save" }, 400);
  const before = await env.DB.prepare("SELECT * FROM events WHERE id=?").bind(id).first();
  if (!before) return json({ error: "No such event" }, 404);
  // One event, one entry a day. A date moved onto a day that already holds
  // this same event (the same slug) would put it on the calendar twice and
  // fold two entries onto one RSVP address, so the move is refused. The same
  // holds for an archived date walking back out onto a day that is taken.
  const toDate = cols.includes("date") ? vals[cols.indexOf("date")] : before.date;
  const toSlug = cols.includes("slug") ? vals[cols.indexOf("slug")] : before.slug;
  const toStatus = cols.includes("status") ? vals[cols.indexOf("status")] : before.status;
  const back = before.status === "Archived" && (toStatus || "Draft") !== "Archived";
  if (toDate && toSlug && (toDate !== before.date || toSlug !== before.slug || back)) {
    const twin = await env.DB.prepare(
      "SELECT id FROM events WHERE date=? AND slug=? AND id<>? AND COALESCE(status,'Draft')<>'Archived' LIMIT 1")
      .bind(toDate, toSlug, id).first();
    if (twin) return json({ error: back
      ? "That day is already on the calendar for this event, so this copy stays in the Archive."
      : "That day already holds this event. Open that date to change it, or remove this one instead." }, 409);
  }
  const sql = `UPDATE events SET ${cols.map(c => c + "=?").join(",")}, draft_json=NULL WHERE id=? RETURNING *`;
  const row = await env.DB.prepare(sql).bind(...vals, id).first();
  if (!row) return json({ error: "No such event" }, 404);
  const oldKey = `${before.date}_${before.slug}`;
  const newKey = `${row.date}_${row.slug}`;
  if (oldKey !== newKey || before.title !== row.title) {
    await ensureResidentTables(env);
    await env.DB.prepare(
      "UPDATE rsvps SET event_key=?, event_date=?, event_title=? WHERE event_key=?")
      .bind(newKey, row.date, row.title, oldKey).run();
    // A Spaces reservation tied to this event follows the same move, so its
    // outside-guest list never drifts away from the date it serves.
    try {
      await env.DB.prepare("UPDATE bookings SET event_key=?, date=? WHERE event_key=?")
        .bind(newKey, row.date, oldKey).run();
    } catch (e) {}
  }
  const changes = fieldDiff(before, row);
  if (Object.keys(changes).length) {
    const action = "Status" in changes ? `Status: ${changes.Status[0] || "Draft"} → ${changes.Status[1]}` : "Edited";
    await logHistory(env, request, id, action, changes, row);
  }
  return json(fromRow(row));
}


// DELETE /api/events/:id -> gone, drafts only. A draft has never been seen by
// residents and holds no RSVPs, so deleting it erases nothing that happened.
// Anything ever published takes the Unpublish then Archive road instead, which
// keeps its history and its story for reporting. Not for the desk tier.
export async function onRequestDelete({ request, params, env }) {
  const err = noDb(env); if (err) return err;
  const role = await adminRole(request, env);
  if (!role || role === "desk") return forbidden();
  const id = Number(params.id);
  if (!Number.isInteger(id)) return json({ error: "Bad id" }, 400);
  await ensureEventTables(env);
  const row = await env.DB.prepare("SELECT * FROM events WHERE id=?").bind(id).first();
  if (!row) return json({ error: "No such event" }, 404);
  if ((row.status || "Draft") !== "Draft")
    return json({ error: "Only drafts delete. Unpublish first, and the Archive keeps its history." }, 400);
  await env.DB.prepare("DELETE FROM event_history WHERE event_id=?").bind(id).run();
  await env.DB.prepare("DELETE FROM events WHERE id=?").bind(id).run();
  return json({ ok: true });
}
