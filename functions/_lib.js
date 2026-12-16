// Shared helpers for the Pages Functions. Cloudflare D1 (the DB binding) is the only store.
// The API speaks the same field names the admin and the build use: Status, Date, Title, ...

export const FIELDS = ["Status","Date","Title","Category","Start","End","Start24","Location","Host",
  "RSVP","Capacity","Price","Series","Description","Cutoff","Marquee","Counted","Moved","Image","Slug","Teaser","Closed","Announce","Party","Partner","Address","Potluck"];

// SQL column per field. "End" would collide with the SQL keyword, so it gets its own name.
export const COLS = { Status: "status", Date: "date", Title: "title", Category: "category",
  Start: "start", End: "end_time", Start24: "start24", Location: "location", Host: "host",
  RSVP: "rsvp", Capacity: "capacity", Price: "price", Series: "series", Description: "description",
  Cutoff: "cutoff", Marquee: "marquee", Counted: "counted", Moved: "moved", Image: "image", Slug: "slug",
  Teaser: "teaser", Closed: "closed", Announce: "announce", Party: "party", Partner: "partner", Address: "address", Potluck: "potluck" };

export const CREATE_SQL = `CREATE TABLE IF NOT EXISTS events (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  status TEXT NOT NULL DEFAULT 'Draft', date TEXT NOT NULL, title TEXT NOT NULL,
  category TEXT, start TEXT, end_time TEXT, start24 TEXT, location TEXT, host TEXT,
  rsvp TEXT, capacity INTEGER, price TEXT, series TEXT, description TEXT, cutoff TEXT,
  marquee INTEGER DEFAULT 0, counted INTEGER DEFAULT 1, moved INTEGER DEFAULT 0,
  image TEXT, slug TEXT, teaser INTEGER DEFAULT 0, draft_json TEXT, closed INTEGER DEFAULT 0
)`;

// Change history: one row per meaningful edit, carrying who, when, what changed
// (field: [old, new]) and the full snapshot AFTER the change, so any version can
// be loaded back into the editor. settings holds the calendar window dials.
export const EVENT_SIDE_TABLES = [
  `CREATE TABLE IF NOT EXISTS event_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id INTEGER NOT NULL, at TEXT NOT NULL, who TEXT,
    action TEXT NOT NULL, changes TEXT, snapshot TEXT
  )`,
  `CREATE INDEX IF NOT EXISTS event_history_by_event ON event_history(event_id, id)`,
  `CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)`,
];

// The events table predates teaser and draft_json, so they arrive as ALTERs
// that fail quietly once present (same pattern as residents.feed_token).
let eventTablesEnsured = false;
export async function ensureEventTables(env) {
  if (eventTablesEnsured) return;
  await env.DB.prepare(CREATE_SQL).run();
  try { await env.DB.prepare("ALTER TABLE events ADD COLUMN teaser INTEGER DEFAULT 0").run(); } catch (e) {}
  try { await env.DB.prepare("ALTER TABLE events ADD COLUMN draft_json TEXT").run(); } catch (e) {}
  try { await env.DB.prepare("ALTER TABLE events ADD COLUMN closed INTEGER DEFAULT 0").run(); } catch (e) {}
  try { await env.DB.prepare("ALTER TABLE events ADD COLUMN announce INTEGER DEFAULT 0").run(); } catch (e) {}
  try { await env.DB.prepare("ALTER TABLE events ADD COLUMN party INTEGER").run(); } catch (e) {}
  try { await env.DB.prepare("ALTER TABLE events ADD COLUMN partner TEXT").run(); } catch (e) {}
  try { await env.DB.prepare("ALTER TABLE events ADD COLUMN address TEXT").run(); } catch (e) {}
  try { await env.DB.prepare("ALTER TABLE events ADD COLUMN potluck INTEGER DEFAULT 0").run(); } catch (e) {}
  await env.DB.batch(EVENT_SIDE_TABLES.map(s => env.DB.prepare(s)));
  eventTablesEnsured = true;
}

// The calendar window: how far out full detail pages run (weeks), and how far
// out the calendar shows anything at all (months). Defaults match the launch
// posture; the admin's Calendar window card writes these keys.
export const WINDOW_DEFAULTS = { detail_weeks: 8, horizon_months: 4 };
export async function getWindow(env) {
  const out = { ...WINDOW_DEFAULTS };
  try {
    await ensureEventTables(env);
    const { results } = await env.DB.prepare(
      "SELECT key, value FROM settings WHERE key IN ('detail_weeks','horizon_months')").all();
    for (const r of results) {
      const n = Number(r.value);
      if (r.key === "detail_weeks" && n >= 1 && n <= 12) out.detail_weeks = n;
      if (r.key === "horizon_months" && n >= 1 && n <= 4) out.horizon_months = n;
    }
  } catch (e) {}
  return out;
}

// The neighbor-notes board's standing switch: staff can rest the whole board
// from the admin in one tick, no deploy, which is the promised brake if the
// board ever turns. Default open.
export async function notesOpen(env) {
  try {
    const r = await env.DB.prepare("SELECT value FROM settings WHERE key='notes_open'").first();
    return !r || r.value !== "0";
  } catch (e) { return true; }
}

// Last date (YYYY-MM-DD, Pacific) still inside the detail window.
export function detailEnd(win) {
  const t = todayPacific();
  const d = new Date(t + "T12:00:00Z");
  d.setUTCDate(d.getUTCDate() + win.detail_weeks * 7);
  return d.toISOString().slice(0, 10);
}

// Resident sign-in, RSVPs, and messages. One residents row per PERSON, each with
// their own code, grouped by the unit they belong to. Role accounts (kind 'role',
// e.g. the front desk) have no unit. An optional `ends` date quietly expires a
// temporary occupant's code. epoch signs a person out everywhere when their code
// is rotated or their row disabled.
export const RESIDENT_TABLES = [
  `CREATE TABLE IF NOT EXISTS residents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kind TEXT NOT NULL DEFAULT 'resident',
    unit TEXT, name TEXT NOT NULL, email TEXT,
    code TEXT NOT NULL, epoch INTEGER NOT NULL DEFAULT 1,
    status TEXT NOT NULL DEFAULT 'Active', ends TEXT,
    created TEXT NOT NULL, tenure TEXT
  )`,
  `CREATE TABLE IF NOT EXISTS rsvps (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    resident_id INTEGER NOT NULL,
    event_key TEXT NOT NULL, event_date TEXT NOT NULL, event_title TEXT NOT NULL,
    rsvp_type TEXT NOT NULL, count INTEGER NOT NULL DEFAULT 1, names TEXT,
    status TEXT NOT NULL DEFAULT 'Confirmed',
    created TEXT NOT NULL, updated TEXT
  )`,
  `CREATE UNIQUE INDEX IF NOT EXISTS rsvps_one_per_event ON rsvps(resident_id, event_key)`,
  `CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    resident_id INTEGER, unit TEXT, sender TEXT,
    topic TEXT, body TEXT NOT NULL, name TEXT, email TEXT,
    state TEXT NOT NULL DEFAULT 'New', replied TEXT, created TEXT NOT NULL
  )`,
  `CREATE TABLE IF NOT EXISTS attempts (ip TEXT NOT NULL, ts INTEGER NOT NULL)`,
  // The change log: one row per roster write, carrying who, when, what. kind
  // names the record family (resident for now), ref_id the row, label the
  // person as they read at the time, so a deleted row still has a name.
  `CREATE TABLE IF NOT EXISTS change_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kind TEXT NOT NULL, ref_id INTEGER, label TEXT,
    at TEXT NOT NULL, who TEXT, action TEXT NOT NULL, changes TEXT
  )`,
  `CREATE INDEX IF NOT EXISTS change_log_by_kind ON change_log(kind, id)`,
  // How often calendar apps come back for each feed, by app family and day.
  // Counts only: no address, no person, nothing that names a subscriber.
  `CREATE TABLE IF NOT EXISTS feed_hits (
    day TEXT NOT NULL, feed TEXT NOT NULL, agent TEXT NOT NULL,
    n INTEGER NOT NULL DEFAULT 0, last TEXT,
    PRIMARY KEY (day, feed, agent)
  )`,
  // The Black Book, one row per place, keyed by the id in
  // source/guide_places.json: our connection there, who last verified the
  // listing by phone and when, and the team's corrections laid over the
  // file (edits = JSON { field: { v, base } }). Every write also lands in
  // change_log with kind 'guide'.
  `CREATE TABLE IF NOT EXISTS guide_notes (
    place_id TEXT PRIMARY KEY, connected INTEGER NOT NULL DEFAULT 0,
    contact TEXT, phone TEXT, note TEXT, updated TEXT, updated_by TEXT,
    verified_at TEXT, verified_by TEXT, edits TEXT
  )`,
  // Places the team added to the Black Book themselves. place = the whole
  // record as JSON, in the same shape as an entry of guide_places.json, so
  // the page treats it exactly like a place from the file. Removing one
  // stamps it; the row stays for the record.
  `CREATE TABLE IF NOT EXISTS guide_added (
    place_id TEXT PRIMARY KEY, place TEXT NOT NULL, added TEXT, added_by TEXT,
    removed TEXT, removed_by TEXT
  )`,
  // The Black Book keeps itself, without a change to the site's code:
  //   guide_sys        the system's own reading, laid over the file field by
  //                    field: what a person took from a check, plus the facts
  //                    the system owns outright (ratings, the checked-on date)
  //   guide_proposals  what a check found that a person has yet to settle,
  //                    and the notices the website look raises (field _down,
  //                    _page, _phone, _closing), and suggested places (_add)
  //   guide_runs       each check brought in and each look at the websites
  //   guide_sites      the print of each place's website from the last look
  `CREATE TABLE IF NOT EXISTS guide_sys (
    place_id TEXT NOT NULL, field TEXT NOT NULL, v TEXT, at TEXT,
    PRIMARY KEY (place_id, field)
  )`,
  `CREATE TABLE IF NOT EXISTS guide_proposals (
    id INTEGER PRIMARY KEY AUTOINCREMENT, place_id TEXT NOT NULL, field TEXT NOT NULL,
    was TEXT, now TEXT, run TEXT, at TEXT, status TEXT NOT NULL DEFAULT 'open',
    settled_at TEXT, settled_by TEXT
  )`,
  `CREATE TABLE IF NOT EXISTS guide_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT NOT NULL, at TEXT NOT NULL,
    by TEXT, checked INTEGER, found INTEGER, note TEXT
  )`,
  `CREATE TABLE IF NOT EXISTS guide_sites (
    place_id TEXT PRIMARY KEY, checked_at TEXT, status TEXT, print TEXT,
    phone_seen INTEGER, closing INTEGER, fails INTEGER NOT NULL DEFAULT 0
  )`,
  // Who is staff, and as what (owner, staff, desk). Kept by the owners on
  // Settings, Team; read by adminRole on every admin request. Removing a row
  // is the removal; change_log (kind 'team') keeps who did it and when.
  `CREATE TABLE IF NOT EXISTS team (
    email TEXT PRIMARY KEY, name TEXT, role TEXT NOT NULL,
    added_at TEXT, added_by TEXT
  )`,
  `CREATE TABLE IF NOT EXISTS notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    resident_id INTEGER NOT NULL,
    body TEXT NOT NULL, created TEXT NOT NULL,
    asks INTEGER NOT NULL DEFAULT 1
  )`,
  `CREATE TABLE IF NOT EXISTS note_hands (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    note_id INTEGER NOT NULL, resident_id INTEGER NOT NULL,
    created TEXT NOT NULL
  )`,
  `CREATE UNIQUE INDEX IF NOT EXISTS note_hands_once ON note_hands(note_id, resident_id)`,
  `CREATE TABLE IF NOT EXISTS bookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    space TEXT NOT NULL, date TEXT NOT NULL,
    start TEXT, end_time TEXT, start24 TEXT,
    note TEXT, created TEXT NOT NULL,
    event_name TEXT, host TEXT, reg_token TEXT, reg_open INTEGER DEFAULT 0, guest_cap INTEGER,
    reg_slug TEXT
  )`,
  `CREATE TABLE IF NOT EXISTS guests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    booking_id INTEGER NOT NULL,
    name TEXT NOT NULL, plus_one TEXT,
    created TEXT NOT NULL, arrived TEXT
  )`,
  `CREATE INDEX IF NOT EXISTS guests_by_booking ON guests(booking_id, id)`,
  `CREATE TABLE IF NOT EXISTS assets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    stem TEXT NOT NULL, kind TEXT NOT NULL,
    canva TEXT, filename TEXT, size INTEGER, type TEXT, uploaded TEXT
  )`,
  `CREATE UNIQUE INDEX IF NOT EXISTS assets_one_per_kind ON assets(stem, kind)`,
  `CREATE TABLE IF NOT EXISTS pages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL, slug TEXT NOT NULL UNIQUE,
    eyebrow TEXT, lede TEXT, blocks TEXT,
    status TEXT NOT NULL DEFAULT 'Draft',
    draft_json TEXT,
    created TEXT NOT NULL, updated TEXT, updated_by TEXT
  )`,
  // Inventory (the Operations tab): the item list leadership keeps, the counts
  // staff walk on a phone, and the lines each count fills in. A count is never
  // deleted; it is Open, Submitted (complete or still needing finishing), or
  // Closed by staff. report_html is rendered once at submit and is both the
  // email body and the printable page, so the record can never drift.
  `CREATE TABLE IF NOT EXISTS inv_areas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL, floor TEXT, ord INTEGER NOT NULL DEFAULT 0,
    active INTEGER NOT NULL DEFAULT 1,
    created TEXT NOT NULL, updated TEXT, updated_by TEXT
  )`,
  `CREATE TABLE IF NOT EXISTS inv_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    area_id INTEGER NOT NULL, name TEXT NOT NULL,
    minimum REAL, unit TEXT, orderer TEXT, hint TEXT,
    ord INTEGER NOT NULL DEFAULT 0, active INTEGER NOT NULL DEFAULT 1,
    created TEXT NOT NULL, updated TEXT, updated_by TEXT
  )`,
  `CREATE INDEX IF NOT EXISTS inv_items_by_area ON inv_items(area_id, ord)`,
  `CREATE TABLE IF NOT EXISTS inv_counts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    scope TEXT, status TEXT NOT NULL DEFAULT 'Open',
    complete INTEGER NOT NULL DEFAULT 0,
    started TEXT NOT NULL, started_by TEXT,
    handoff_note TEXT, handoff_by TEXT, handoff_at TEXT,
    submitted TEXT, submitted_by TEXT, submits INTEGER NOT NULL DEFAULT 0,
    closed TEXT, closed_by TEXT,
    report_html TEXT, report_text TEXT, emails TEXT,
    updated TEXT, updated_by TEXT
  )`,
  `CREATE TABLE IF NOT EXISTS inv_lines (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    count_id INTEGER NOT NULL, item_id INTEGER NOT NULL,
    qty REAL, who TEXT, at TEXT
  )`,
  `CREATE UNIQUE INDEX IF NOT EXISTS inv_lines_one ON inv_lines(count_id, item_id)`,
  `CREATE TABLE IF NOT EXISTS inv_area_notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    count_id INTEGER NOT NULL, area_id INTEGER NOT NULL,
    body TEXT, who TEXT, at TEXT
  )`,
  `CREATE UNIQUE INDEX IF NOT EXISTS inv_area_notes_one ON inv_area_notes(count_id, area_id)`,
];

// Standalone pages publish at the site root (181residents.com/{slug}), so a
// slug may never shadow a real route or file the site already answers for.
export const RESERVED_SLUGS = new Set([
  "admin", "api", "rsvp", "register", "signin", "signout", "my", "message",
  "board", "spaces", "notes", "calendar", "ics", "fonts", "hero", "e", "q",
  "index.html", "manifest.webmanifest", "admin.webmanifest",
  "_templates", "cdn-cgi", "pages", "gala", "friendsgiving", "hosting", "bar",
]);

// The six pieces of an event's kit, by slug. The file itself lives in R2 (the
// KIT binding); the row carries what staff need to know about it, plus the
// Canva address where the design is edited.
export const ASSET_KINDS = ["web-hero", "nixplay-still", "nixplay-video",
  "elevator-print", "level39-print", "email-header"];

// "Margaret · 12A" for residents, "Front Desk" for role accounts.
export function labelOf(r) {
  return r.unit ? `${r.name} · ${r.unit}` : r.name;
}

// What a roster edit changed: {field: [old, new]} over the fields a person
// can see on their own row. Standing counts; the code itself never appears.
export const RESIDENT_LOG_FIELDS = ["name", "unit", "email", "ends", "tenure", "status"];
export function residentDiff(before, after) {
  const changes = {};
  for (const f of RESIDENT_LOG_FIELDS) {
    const o = before ? (before[f] || "") : "", n = after ? (after[f] || "") : "";
    if (o !== n) changes[f] = [o, n];
  }
  return changes;
}
export async function logChange(env, request, kind, refId, label, action, changes) {
  try {
    const who = (await accessEmail(request)) || env.DEV_ROLE || "";
    await env.DB.prepare(
      "INSERT INTO change_log (kind, ref_id, label, at, who, action, changes) VALUES (?,?,?,?,?,?,?)")
      .bind(kind, refId, label || "", new Date().toISOString(), who, action,
            changes && Object.keys(changes).length ? JSON.stringify(changes) : null).run();
  } catch (e) {}
}

// One shape for a residents row wherever the admin sees it, so a field added
// here reaches the roster and every PATCH response together.
export function residentView(r) {
  return {
    id: r.id, kind: r.kind, unit: r.unit || "", name: r.name, email: r.email || "",
    code: prettyCode(r.code), status: r.status, ends: r.ends || "",
    created: r.created, label: labelOf(r), tenure: r.tenure || "",
    expired: !!(r.ends && r.ends < todayPacific()),
  };
}

// "owner" and "tenant" are the only words the tenure column speaks; anything
// else stays quiet. Only tenant is worn visibly, as a yellow pill.
export function tenureOf(v) {
  const t = String(v || "").trim().toLowerCase();
  return t === "tenant" ? "tenant" : t === "owner" ? "owner" : "";
}

// ---------------------------------------------------------------- admin roles
// Cloudflare Access authenticates everyone who reaches /admin and /api/*, and
// stamps the verified address on the request. Roles are read from that stamp,
// never from anything the browser sends by itself.
//   owner  OWNER_EMAILS   everything, including message bodies
//   desk   DESK_EMAILS    residents and codes only
//   staff  anyone else Access admitted: events + residents, messages redacted
function emailList(v) {
  return String(v || "").toLowerCase().split(",").map(s => s.trim()).filter(Boolean);
}
// Access attaches the verified address two ways: a plain header, and the signed
// login token (JWT). On the locked custom domain both are trustworthy: nothing
// reaches /admin or /api there without passing Access, which sets them itself.
// On *.pages.dev preview addresses Access enforces only if the project's
// preview Access policy is switched on, and headers a client sends itself must
// never be believed, so there the token's SIGNATURE is verified against the
// team's published keys before its email is trusted. Forged tokens fail closed.
export const ACCESS_TEAM = "181sf-events.cloudflareaccess.com";

function b64urlJson(seg) {
  try {
    const pad = seg.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((seg.length + 3) % 4);
    return JSON.parse(atob(pad));
  } catch (e) { return null; }
}

let jwksCache = { keys: null, at: 0 };
async function accessKeys() {
  if (jwksCache.keys && Date.now() - jwksCache.at < 6 * 3600 * 1000) return jwksCache.keys;
  const r = await fetch(`https://${ACCESS_TEAM}/cdn-cgi/access/certs`);
  if (!r.ok) return jwksCache.keys || [];
  const d = await r.json();
  jwksCache = { keys: d.keys || [], at: Date.now() };
  return jwksCache.keys;
}

async function verifiedJwtEmail(jwt) {
  const parts = String(jwt || "").split(".");
  if (parts.length !== 3) return "";
  const header = b64urlJson(parts[0]);
  const payload = b64urlJson(parts[1]);
  if (!header || !payload) return "";
  if (payload.iss !== `https://${ACCESS_TEAM}`) return "";
  if (typeof payload.exp !== "number" || payload.exp < Date.now() / 1000) return "";
  const jwk = (await accessKeys()).find(k => k.kid === header.kid);
  if (!jwk) return "";
  try {
    const key = await crypto.subtle.importKey("jwk", jwk,
      { name: "RSASSA-PKCS1-v1_5", hash: "SHA-256" }, false, ["verify"]);
    const seg = parts[2].replace(/-/g, "+").replace(/_/g, "/") + "===".slice((parts[2].length + 3) % 4);
    const sig = Uint8Array.from(atob(seg), c => c.charCodeAt(0));
    const ok = await crypto.subtle.verify("RSASSA-PKCS1-v1_5", key, sig,
      new TextEncoder().encode(parts[0] + "." + parts[1]));
    return ok && typeof payload.email === "string" ? payload.email.toLowerCase().trim() : "";
  } catch (e) { return ""; }
}

export async function accessEmail(request) {
  const jwt = request.headers.get("cf-access-jwt-assertion") || "";
  if (new URL(request.url).hostname.endsWith(".pages.dev")) {
    return jwt ? verifiedJwtEmail(jwt) : "";
  }
  const direct = (request.headers.get("cf-access-authenticated-user-email") || "").toLowerCase().trim();
  if (direct) return direct;
  const payload = jwt ? b64urlJson(jwt.split(".")[1] || "") : null;
  return payload && typeof payload.email === "string" ? payload.email.toLowerCase().trim() : "";
}

// A machine admitted by the Access lock with a service token carries no
// email; its login token names the token instead (common_name = its client
// id). Only the real domain is trusted for this, where Access stands in front
// of every /api request. A route that accepts a service names the one id it
// accepts; everywhere else a service has no role at all.
export function accessService(request) {
  if (new URL(request.url).hostname.endsWith(".pages.dev")) return "";
  const jwt = request.headers.get("cf-access-jwt-assertion") || "";
  const payload = jwt ? b64urlJson(jwt.split(".")[1] || "") : null;
  return payload && !payload.email && typeof payload.common_name === "string" ? payload.common_name.trim() : "";
}

// The team list (Settings, Team) is where the building says who is staff. Once
// it holds anyone, it is the only word on it: an address the Access lock
// admits but the list does not name has no role, and every route refuses it.
// So a person is removed on the site itself, and it holds on their next click,
// whatever Cloudflare still believes.
//
// OWNER_EMAILS stays as the spare key: those addresses open the site as owner
// without being on the list, so a bad edit or a lost table can never lock the
// building out. An owner can retire a spare key from the Team screen (settings
// key team_retired), and whoever holds the Cloudflare account can always cut a
// new one. If the database cannot answer, the spare keys still work and
// nobody else does.
//
// Before the list is started (an empty or missing table) the old rule stands:
// DESK_EMAILS is the desk, and anyone else the lock admits is staff.
export const TEAM_ROLES = ["owner", "staff", "desk"];
export const spareKeys = env => emailList(env.OWNER_EMAILS);
export async function adminRole(request, env) {
  const email = await accessEmail(request);
  if (!email) return env.DEV_ROLE || null;   // DEV_ROLE is the local dev server's stand-in
  const spare = spareKeys(env).includes(email);
  let row = null;
  if (env.DB) {
    try {
      row = await env.DB.prepare(
        `SELECT (SELECT role FROM team WHERE email = ?1) AS role, (SELECT COUNT(*) FROM team) AS n,
                (SELECT value FROM settings WHERE key = 'team_retired') AS retired`).bind(email).first();
    } catch (e) {
      if (!/no such table/i.test(String((e && e.message) || e))) return spare ? "owner" : null;
    }
  }
  if (row && row.n) {
    let retired = []; try { retired = JSON.parse(row.retired || "[]"); } catch (e) {}
    if (spare && !(Array.isArray(retired) && retired.includes(email))) return "owner";
    return TEAM_ROLES.includes(row.role) ? row.role : null;
  }
  if (spare) return "owner";
  if (emailList(env.DESK_EMAILS).includes(email)) return "desk";
  return "staff";
}
// Staff notifications ride a tiny Worker holding an Email Routing send
// binding, reached through the NOTIFY service binding (see DEPLOY.md).
// Without the binding (local dev, or before it is wired) every call is a
// quiet no-op, and a failure never blocks the visitor's own request.
export function notifyStaff(context, subject, lines) {
  try {
    if (!context.env.NOTIFY) return;
    const body = Array.isArray(lines) ? lines.filter(Boolean).join("\n") : String(lines || "");
    context.waitUntil(context.env.NOTIFY.fetch("https://notify/send", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ subject: String(subject || "RSVP update"), body }),
    }).catch(() => {}));
  } catch (e) {}
}

// A fuller note than notifyStaff: its own recipients (the inventory report
// goes to the department heads, not the RSVP list), an HTML body for phones,
// and a From on the site's own domain. Email Routing still delivers only to
// destinations verified in the dashboard, so an address that was never
// verified simply gets nothing. Same quiet no-op without the binding.
export function notifyMail(context, mail) {
  try {
    if (!context.env.NOTIFY) return;
    context.waitUntil(context.env.NOTIFY.fetch("https://notify/send", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({
        subject: String(mail.subject || "181 Fremont"),
        body: String(mail.text || ""),
        html: mail.html ? String(mail.html) : "",
        to: Array.isArray(mail.to) ? mail.to : [],
        from: mail.from || "",
      }),
    }).catch(() => {}));
  } catch (e) {}
}

export function forbidden() {
  return json({ error: "This part of the admin is not available to this account." }, 403);
}

// The CREATE IF NOT EXISTS batch matters exactly once per database; remembering
// that it ran keeps a six-statement round trip off every later request this
// isolate serves (handlers may call this freely, even twice per request).
// Columns added after launch arrive as ALTERs that fail quietly once present.
let tablesEnsured = false;
export async function ensureResidentTables(env) {
  if (tablesEnsured) return;
  await env.DB.batch(RESIDENT_TABLES.map(s => env.DB.prepare(s)));
  // A place from the file taken out of the book by the team (a closure): the
  // stamp hides it; Restore clears it.
  try { await env.DB.prepare("ALTER TABLE guide_notes ADD COLUMN removed TEXT").run(); } catch (e) {}
  try { await env.DB.prepare("ALTER TABLE guide_notes ADD COLUMN removed_by TEXT").run(); } catch (e) {}
  try { await env.DB.prepare("ALTER TABLE residents ADD COLUMN feed_token TEXT").run(); } catch (e) {}
  // When a calendar app last fetched this resident's own RSVP feed, and which
  // family of app. It lets their pages say "already on its way to your
  // calendar" instead of offering a subscription they already hold. Kept in
  // house, shown only to the resident; the admin's counter stays counts only.
  try { await env.DB.prepare("ALTER TABLE residents ADD COLUMN feed_last TEXT").run(); } catch (e) {}
  try { await env.DB.prepare("ALTER TABLE residents ADD COLUMN feed_agent TEXT").run(); } catch (e) {}
  try { await env.DB.prepare("ALTER TABLE residents ADD COLUMN tenure TEXT").run(); } catch (e) {}
  for (const col of ["event_name TEXT", "host TEXT", "reg_token TEXT",
                     "reg_open INTEGER DEFAULT 0", "guest_cap INTEGER", "reg_slug TEXT", "details TEXT",
                     "event_key TEXT"]) {
    try { await env.DB.prepare(`ALTER TABLE bookings ADD COLUMN ${col}`).run(); } catch (e) {}
  }
  // Attendance: how many of the party actually came, marked at the door.
  // Kept apart from count so the sign-up story survives the evening.
  for (const col of ["arrived INTEGER", "arrived_at TEXT", "updated_by TEXT", "door_note TEXT", "brings_cat TEXT", "brings TEXT"]) {
    try { await env.DB.prepare(`ALTER TABLE rsvps ADD COLUMN ${col}`).run(); } catch (e) {}
  }
  // Outside guests carry an email for updates, and a standing once a guest
  // cap fills: past it, registration keeps taking names onto a waitlist.
  // updated/updated_by mirror the rsvps trail: every write says who and when
  // ('guest' for self-registration, the staff email for desk work).
  // source = which building's invitation link brought them (?from= on the
  // registration address); null for desk adds and untagged links.
  for (const col of ["email TEXT", "status TEXT", "updated TEXT", "updated_by TEXT", "source TEXT"]) {
    try { await env.DB.prepare(`ALTER TABLE guests ADD COLUMN ${col}`).run(); } catch (e) {}
  }
  // Notes archive: nothing is hard-deleted any more. A note leaves the board
  // by fading (three days) or being taken down (by its author or by staff,
  // named), and either way its record stays for the oversight card.
  for (const col of ["deleted_at TEXT", "deleted_by TEXT", "restored_at TEXT", "restored_by TEXT"]) {
    try { await env.DB.prepare(`ALTER TABLE notes ADD COLUMN ${col}`).run(); } catch (e) {}
  }
  // Inventory: an item may ask for a word beside its count (which flavor of
  // the David bars); the word rides the line as label.
  try { await env.DB.prepare("ALTER TABLE inv_items ADD COLUMN variant INTEGER DEFAULT 0").run(); } catch (e) {}
  try { await env.DB.prepare("ALTER TABLE inv_lines ADD COLUMN label TEXT").run(); } catch (e) {}
  tablesEnsured = true;
}

export function esc(s) {
  return String(s == null ? "" : s).replace(/[&<>"]/g,
    c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
}

// Unit codes. The alphabet drops I, L, O, 0 and 1, so a printed card can never
// be misread. Eight characters is about forty bits: not guessable, easy to type.
const CODE_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789";
export function makeCode() {
  const buf = new Uint8Array(8);
  crypto.getRandomValues(buf);
  let out = "";
  for (const b of buf) out += CODE_ALPHABET[b % CODE_ALPHABET.length];
  return out;
}
export function normalizeCode(s) {
  return String(s || "").toUpperCase().replace(/[^A-Z0-9]/g, "");
}
// A personal feed address: long enough that guessing is hopeless, short enough
// to survive being pasted into a calendar app by hand.
export function makeFeedToken() {
  const buf = new Uint8Array(20);
  crypto.getRandomValues(buf);
  let out = "";
  for (const b of buf) out += CODE_ALPHABET[b % CODE_ALPHABET.length].toLowerCase();
  return out;
}

// iCalendar version stamps. SEQUENCE grows with each build day, so re-adding a
// changed event replaces the old entry on the resident's calendar in place.
// The head every feed opens with. METHOD and CALSCALE make it a published
// calendar in the strict readers' eyes; the two refresh lines ask a
// subscriber's app to come back hourly (Outlook reads X-PUBLISHED-TTL, Apple
// reads REFRESH-INTERVAL; without them some apps wait a day or more).
export function icsHead(prodid, name) {
  return ["BEGIN:VCALENDAR", "VERSION:2.0", `PRODID:${prodid}`,
    "CALSCALE:GREGORIAN", "METHOD:PUBLISH",
    `X-WR-CALNAME:${name}`,
    "REFRESH-INTERVAL;VALUE=DURATION:PT1H", "X-PUBLISHED-TTL:PT1H"];
}

// Which family of calendar app is asking, read from its User-Agent.
export function feedAgent(request) {
  const ua = request.headers.get("user-agent") || "";
  if (/Google-Calendar-Importer/i.test(ua)) return "Google";
  if (/Microsoft|Outlook|MSOffice|Exchange/i.test(ua)) return "Outlook";
  if (/dataaccessd|CalendarAgent|iOS|iPhone|iPad|macOS|Mac OS X|CFNetwork|^Calendar/i.test(ua) && !/Mozilla/i.test(ua)) return "Apple";
  if (/Mozilla/i.test(ua)) return "Browser";
  return "Other";
}
// One count per fetch, after the answer has gone out, so a slow write never
// holds up a calendar app. A failure here is silent by design.
export function logFeedHit(context, feed) {
  try {
    const { env, request } = context;
    if (!env.DB) return;
    const now = new Date().toISOString();
    const p = env.DB.prepare(
      `INSERT INTO feed_hits (day, feed, agent, n, last) VALUES (?, ?, ?, 1, ?)
       ON CONFLICT(day, feed, agent) DO UPDATE SET n = n + 1, last = excluded.last`)
      .bind(todayPacific(), feed, feedAgent(request), now).run().catch(() => {});
    if (context.waitUntil) context.waitUntil(p);
  } catch (e) {}
}

export function icsStamp() {
  const now = new Date();
  return {
    seq: Math.floor((now.getTime() - Date.parse("2026-01-01")) / 86400000),
    stamp: now.toISOString().replace(/[-:]/g, "").slice(0, 15) + "Z",
  };
}
export function prettyCode(c) {
  return c.length === 8 ? c.slice(0, 4) + "-" + c.slice(4) : c;
}

// Today's date where the building is, since "upcoming" means Pacific time.
export function todayPacific() {
  return new Date().toLocaleDateString("en-CA", { timeZone: "America/Los_Angeles" });
}

// "5:30 PM" -> "1730", matching the events table's start24 convention.
// A typed 24-hour time ("14:00") sorts correctly instead of collapsing to 0000.
export function to24(t) {
  const m = /(\d{1,2})(?::(\d{2}))?\s*(AM|PM)?/i.exec(String(t || "").trim());
  if (!m || !m[1]) return "0000";
  let h = Number(m[1]);
  if (m[3]) { h = h % 12; if (/pm/i.test(m[3])) h += 12; }
  if (h > 23) return "0000";
  return String(h).padStart(2, "0") + (m[2] || "00");
}

export function json(data, status = 200) {
  return new Response(JSON.stringify(data),
    { status, headers: { "content-type": "application/json", "cache-control": "no-store" } });
}

export function noDb(env) {
  return env.DB ? null : json({ error: "The events database is not linked yet. Add the D1 binding named DB in the Pages settings." }, 503);
}

// SQL row -> API shape. Draft carries a Live event's saved-but-unpublished
// working copy, parsed for the editor; it is not a FIELD, so generic field
// writes can never touch it by accident.
export function fromRow(r) {
  const out = { id: String(r.id) };
  for (const f of FIELDS) {
    let v = r[COLS[f]];
    if (["Marquee", "Counted", "Moved", "Teaser", "Closed", "Announce", "Potluck"].includes(f)) v = !!v;
    if (v === null) v = (f === "Capacity" || f === "Party") ? null : "";
    out[f] = v;
  }
  try { out.Draft = r.draft_json ? JSON.parse(r.draft_json) : null; } catch (e) { out.Draft = null; }
  return out;
}

// API fields -> {cols, vals} for SQL, only known fields, typed.
export function toCols(fields) {
  const cols = [], vals = [];
  for (const f of FIELDS) {
    if (!(f in fields)) continue;
    let v = fields[f];
    if (f === "Capacity" || f === "Party") v = (v === "" || v == null) ? null : Number(v);
    if (["Marquee", "Counted", "Moved", "Teaser", "Closed", "Announce", "Potluck"].includes(f)) v = v ? 1 : 0;
    cols.push(COLS[f]); vals.push(v === undefined ? null : v);
  }
  return { cols, vals };
}

// The history line for one write: which fields changed, old -> new.
export function fieldDiff(beforeRow, afterRow) {
  const changes = {};
  const a = beforeRow ? fromRow(beforeRow) : null, b = fromRow(afterRow);
  for (const f of FIELDS) {
    const o = a ? a[f] : undefined, n = b[f];
    if (JSON.stringify(o) !== JSON.stringify(n)) changes[f] = [o === undefined ? null : o, n];
  }
  return changes;
}

export async function logHistory(env, request, eventId, action, changes, snapshotRow) {
  try {
    const who = (await accessEmail(request)) || env.DEV_ROLE || "";
    await env.DB.prepare(
      "INSERT INTO event_history (event_id, at, who, action, changes, snapshot) VALUES (?,?,?,?,?,?)")
      .bind(eventId, new Date().toISOString(), who, action,
            changes ? JSON.stringify(changes) : null,
            snapshotRow ? JSON.stringify(fromRow(snapshotRow)) : null).run();
  } catch (e) {}
}
