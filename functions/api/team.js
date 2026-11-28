import { json, noDb, adminRole, forbidden, ensureResidentTables, ensureEventTables, accessEmail, logChange,
         TEAM_ROLES, spareKeys } from "../_lib.js";
import { cleanEmails } from "./settings.js";

// The team list: who is staff on this site, and as what. Owners keep it on
// Settings, Team, so adding and removing a person never needs Cloudflare.
//
//   GET  /api/team  -> { on, me, team, spare, cf, log, suggest? }
//   POST /api/team  { action, ... } -> the same view, with a note
//        start   { people: [{ email, name, role }] }   the list begins; from here it alone decides
//        add     { email, name, role }
//        set     { email, name?, role? }
//        remove  { email }
//        retire  { email, off }                        a spare key is retired (off) or restored
//        sync    {}                                    tell the Cloudflare lock again
//
// Two walls, one list. The site's own check (adminRole) is the one that
// counts: it reads this table on every request, so a removal holds on the
// person's next click. The Cloudflare lock in front of /admin is kept in step
// so the removed person is refused at the door as well and a new person can
// sign in at all: both locks include one Access group, and the site rewrites
// that group's email rules through Cloudflare's API with a token that can
// edit Access groups and nothing else (CF_ACCESS_TOKEN, CF_ACCESS_GROUP,
// CF_ACCOUNT_ID). Without those three the list still rules the site; the
// screen says the lock is not following.
//
// The rules that keep the building from locking itself out, or waiting on one
// person: nobody removes themselves or changes their own role; an owner cannot
// be removed or stepped down unless two owners remain; the spare keys
// (OWNER_EMAILS) work until an owner retires them here.
const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const clip = (v, n) => String(v == null ? "" : v).replace(/\s+/g, " ").trim().slice(0, n);
const mail = v => { const s = clip(v, 120).toLowerCase(); return EMAIL.test(s) ? s : ""; };
const guessName = email => String(email).split("@")[0].replace(/[._-]+/g, " ").trim()
  .replace(/\b[a-z]/g, c => c.toUpperCase());
const uniq = list => [...new Set(list)];
const same = (a, b) => a.length === b.length && [...a].sort().join("|") === [...b].sort().join("|");

async function readSetting(env, key, fallback) {
  try { const r = await env.DB.prepare("SELECT value FROM settings WHERE key = ?").bind(key).first(); return r ? JSON.parse(r.value) : fallback; }
  catch (e) { return fallback; }
}
const writeSetting = (env, key, value) => env.DB.prepare(
  "INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value").bind(key, JSON.stringify(value));

async function readTeam(env) {
  return (await env.DB.prepare(
    `SELECT email, name, role, added_at, added_by FROM team
     ORDER BY CASE role WHEN 'owner' THEN 0 WHEN 'staff' THEN 1 ELSE 2 END, name COLLATE NOCASE`).all()).results;
}
// Everyone the door should admit: the list, and the spare keys still in use.
const admitted = (team, env, retired) => uniq(team.map(t => t.email).concat(spareKeys(env).filter(e => !retired.includes(e))));

// ---- the Cloudflare lock. Read the group; with `want`, make its email rules
// exactly that list, leaving its name and any other kind of rule as found.
const emailsOf = rules => uniq((Array.isArray(rules) ? rules : [])
  .map(r => (r && r.email && typeof r.email.email === "string" ? r.email.email.toLowerCase().trim() : "")).filter(Boolean));
function cfSaid(r, d) {
  const m = d && Array.isArray(d.errors) && d.errors[0] && d.errors[0].message;
  if (r.status === 401 || r.status === 403) return "Cloudflare refused the key (" + r.status + ")" + (m ? ": " + m : "");
  if (r.status === 404) return "Cloudflare does not know that group (404). Check CF_ACCESS_GROUP and CF_ACCOUNT_ID";
  return "Cloudflare answered " + r.status + (m ? ": " + m : "");
}
export async function cfGroup(env, want) {
  if (!(env.CF_ACCESS_TOKEN && env.CF_ACCESS_GROUP && env.CF_ACCOUNT_ID)) return { set: false };
  const url = `https://api.cloudflare.com/client/v4/accounts/${env.CF_ACCOUNT_ID}/access/groups/${env.CF_ACCESS_GROUP}`;
  const headers = { authorization: "Bearer " + env.CF_ACCESS_TOKEN, "content-type": "application/json" };
  try {
    let r = await fetch(url, { headers, signal: AbortSignal.timeout(9000) });
    let d = await r.json().catch(() => ({}));
    if (!r.ok || !d.success || !d.result) return { set: true, ok: false, error: cfSaid(r, d) };
    const g = d.result, has = emailsOf(g.include);
    if (!want || same(has, want)) return { set: true, ok: true, emails: has };
    if (!want.length) return { set: true, ok: false, emails: has, error: "The list is empty, so the lock was left alone" };
    const include = (Array.isArray(g.include) ? g.include : []).filter(x => !(x && x.email))
      .concat(want.map(e => ({ email: { email: e } })));
    r = await fetch(url, { method: "PUT", headers, signal: AbortSignal.timeout(9000), body: JSON.stringify({
      name: g.name, include, exclude: g.exclude || [], require: g.require || [], is_default: !!g.is_default }) });
    d = await r.json().catch(() => ({}));
    if (!r.ok || !d.success || !d.result) return { set: true, ok: false, emails: has, error: cfSaid(r, d) };
    const now = emailsOf(d.result.include);
    return same(now, want) ? { set: true, ok: true, emails: now }
      : { set: true, ok: false, emails: now, error: "Cloudflare took the change but its list does not read the same as ours" };
  } catch (e) {
    return { set: true, ok: false, error: "Cloudflare could not be reached" };
  }
}

// Before the list begins: addresses worth offering, never added on their own.
// The ones the lock admits today, the desk's address, and anyone who has
// changed something on the site in the last six months.
async function suggestions(env, me, atLock) {
  const skip = new Set([me, ...spareKeys(env)]);
  const out = new Map();
  const offer = (email, role, from) => { const e = mail(email); if (e && !skip.has(e) && !out.has(e)) out.set(e, { email: e, name: guessName(e), role, from }); };
  for (const e of String(env.DESK_EMAILS || "").split(",")) offer(e, "desk", "desk");
  for (const e of atLock) offer(e, "staff", "lock");
  const since = new Date(Date.now() - 183 * 86400000).toISOString();
  for (const sql of ["SELECT DISTINCT who FROM change_log WHERE who LIKE '%@%' AND at > ?",
                     "SELECT DISTINCT who FROM event_history WHERE who LIKE '%@%' AND at > ?"]) {
    try { for (const r of (await env.DB.prepare(sql).bind(since).all()).results) offer(r.who, "staff", "seen"); } catch (e) {}
  }
  return [...out.values()];
}

async function view(env, me, cf, note, status = 200) {
  const team = await readTeam(env);
  const retired = cleanEmails(await readSetting(env, "team_retired", []));
  const on = team.length > 0;
  const want = admitted(team, env, retired);
  cf = cf || await cfGroup(env);
  const at = cf.emails || [];
  const out = {
    on, me, team, roles: TEAM_ROLES,
    spare: spareKeys(env).map(e => ({ email: e, retired: retired.includes(e), listed: team.some(t => t.email === e) })),
    cf: { set: !!cf.set, ok: !!cf.ok, error: cf.error || "",
          extra: on && cf.ok ? at.filter(e => !want.includes(e)) : [],
          missing: on && cf.ok ? want.filter(e => !at.includes(e)) : [] },
  };
  if (!on) out.suggest = await suggestions(env, me, at);
  try {
    out.log = (await env.DB.prepare(
      "SELECT label, at, who, action, changes FROM change_log WHERE kind = 'team' ORDER BY id DESC LIMIT 25").all()).results
      .map(r => ({ label: r.label || "", at: r.at, who: r.who || "", action: r.action, changes: r.changes ? JSON.parse(r.changes) : null }));
  } catch (e) { out.log = []; }
  if (note) out.note = note;
  return json(out, status);
}

const whoIs = async (request, env) => (await accessEmail(request)) || (env.DEV_ROLE ? env.DEV_ROLE + "@local.dev" : "");
const refuse = msg => json({ error: msg }, 400);

export async function onRequestGet({ request, env }) {
  const err = noDb(env); if (err) return err;
  if ((await adminRole(request, env)) !== "owner") return forbidden();
  await ensureEventTables(env); await ensureResidentTables(env);
  return view(env, await whoIs(request, env));
}

export async function onRequestPost({ request, env }) {
  const err = noDb(env); if (err) return err;
  if ((await adminRole(request, env)) !== "owner") return forbidden();
  await ensureEventTables(env); await ensureResidentTables(env);
  let b; try { b = await request.json(); } catch (e) { b = null; }
  if (!b || typeof b !== "object") return refuse("Nothing to do.");
  const me = await whoIs(request, env);
  const team = await readTeam(env);
  const retired = cleanEmails(await readSetting(env, "team_retired", []));
  const owners = team.filter(t => t.role === "owner").length;
  const at = new Date().toISOString();
  const email = mail(b.email), row = team.find(t => t.email === email);
  const sync = async () => {
    const t = await readTeam(env), r = cleanEmails(await readSetting(env, "team_retired", []));
    return cfGroup(env, admitted(t, env, r));
  };
  const insert = p => env.DB.prepare("INSERT INTO team (email, name, role, added_at, added_by) VALUES (?,?,?,?,?)")
    .bind(p.email, p.name, p.role, at, me);

  if (b.action === "start") {
    if (team.length) return refuse("The list is already in use.");
    if (!me) return refuse("Your sign-in carried no address, so the list cannot be started from here.");
    const people = new Map();
    for (const p of Array.isArray(b.people) ? b.people.slice(0, 60) : []) {
      const e = mail(p && p.email); if (!e || people.has(e)) continue;
      people.set(e, { email: e, name: clip(p.name, 80) || guessName(e), role: TEAM_ROLES.includes(p.role) ? p.role : "staff" });
    }
    const mine = people.get(me);
    people.set(me, { email: me, name: (mine && mine.name) || guessName(me), role: "owner" });   // whoever starts it is on it, as owner
    const rows = [...people.values()];
    await env.DB.batch(rows.map(insert));
    for (const p of rows) await logChange(env, request, "team", null, p.name, "Added", { email: ["", p.email], role: ["", p.role] });
    return view(env, me, await sync(), "The list is in use. From here it alone decides who is staff.");
  }

  if (b.action === "sync") {
    if (!team.length) return refuse("Start the list first.");
    return view(env, me, await sync());
  }

  if (!team.length) return refuse("Start the list first.");

  if (b.action === "add") {
    if (!email) return refuse("That is not an email address.");
    if (row) return refuse(`${row.name || email} is already on the list.`);
    const p = { email, name: clip(b.name, 80), role: TEAM_ROLES.includes(b.role) ? b.role : "" };
    if (!p.name) return refuse("Give the person a name.");
    if (!p.role) return refuse("Choose what they are: owner, staff, or front desk.");
    await insert(p).run();
    await logChange(env, request, "team", null, p.name, "Added", { email: ["", p.email], role: ["", p.role] });
    return view(env, me, await sync(), `${p.name} is on the list.`);
  }

  if (b.action === "set") {
    if (!row) return refuse("That address is not on the list.");
    const name = "name" in b ? clip(b.name, 80) : row.name, role = "role" in b ? String(b.role) : row.role;
    if (!name) return refuse("Give the person a name.");
    if (!TEAM_ROLES.includes(role)) return refuse("Choose owner, staff, or front desk.");
    if (role !== row.role) {
      if (email === me) return refuse("You cannot change your own role. Another owner can.");
      if (row.role === "owner" && owners - 1 < 2) return refuse("There are always two owners. Name another owner first.");
    }
    const changes = {};
    if (name !== row.name) changes.name = [row.name || "", name];
    if (role !== row.role) changes.role = [row.role, role];
    if (!Object.keys(changes).length) return view(env, me);
    await env.DB.prepare("UPDATE team SET name = ?, role = ? WHERE email = ?").bind(name, role, email).run();
    await logChange(env, request, "team", null, name, "Changed", changes);
    return view(env, me, null, "Saved.");
  }

  if (b.action === "remove") {
    if (!row) return refuse("That address is not on the list.");
    if (email === me) return refuse("You cannot remove yourself. Another owner can.");
    if (row.role === "owner" && owners - 1 < 2) return refuse("There are always two owners. Name another owner first.");
    const stmts = [env.DB.prepare("DELETE FROM team WHERE email = ?").bind(email)];
    const changes = { email: [email, ""], role: [row.role, ""] };
    let note = `${row.name || email} is removed, and is shut out on their next click.`;
    // The address leaves the inventory report list with the person.
    const rcpts = cleanEmails(await readSetting(env, "inv_recipients", []));
    if (rcpts.includes(email)) {
      stmts.push(writeSetting(env, "inv_recipients", rcpts.filter(e => e !== email)));
      changes.inventory_reports = ["on the list", "taken off"];
      note += " Taken off the inventory report list.";
    }
    // A spare key that belonged to them goes too, or the removal would be hollow.
    if (spareKeys(env).includes(email) && !retired.includes(email)) {
      stmts.push(writeSetting(env, "team_retired", retired.concat(email)));
      changes.spare_key = ["in use", "retired"];
      note += " Their spare key is retired.";
    }
    await env.DB.batch(stmts);
    await logChange(env, request, "team", null, row.name || email, "Removed", changes);
    const hosts = await readSetting(env, "hosts", null);
    if (row.name && Array.isArray(hosts) && hosts.some(h => String(h).trim().toLowerCase() === row.name.trim().toLowerCase()))
      note += ` "${row.name}" is still offered as a host on events: take the name off Hosts, above, if it should go.`;
    return view(env, me, await sync(), note);
  }

  if (b.action === "retire") {
    if (!spareKeys(env).includes(email)) return refuse("That address is not a spare key.");
    const off = !!b.off;
    if (off && email === me) return refuse("You are signed in with that key. Another owner can retire it.");
    if (off === retired.includes(email)) return view(env, me);
    await writeSetting(env, "team_retired", off ? retired.concat(email) : retired.filter(e => e !== email)).run();
    await logChange(env, request, "team", null, email, off ? "Spare key retired" : "Spare key restored", null);
    return view(env, me, await sync(), off ? "Retired. That address no longer opens the site by itself." : "Restored.");
  }

  return refuse("Nothing to do.");
}
