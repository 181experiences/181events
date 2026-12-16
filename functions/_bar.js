// The Happy Hour log (Operations > Happy Hour): what is poured, when, and how
// many people came. The tables, the house menu it starts with, and the three
// sheets the report's Google Sheet reads. Shared by functions/api/bar (the admin)
// and functions/bar (the sheet's own address).
//
// It is a pour log for a free, hosted evening. Nothing here is a tab, a check,
// or a sale, and the wording on every screen keeps to that.

import { ensureEventTables, ensureResidentTables } from "./_lib.js";

export const SECTIONS = ["cocktails", "seasonal", "beer", "wine", "request", "none"];
const SECTION_NAME = { cocktails: "Club cocktails", seasonal: "Seasonal", beer: "Beer and cider",
  wine: "Wine", request: "On request", none: "No alcohol" };

// A visit is one person on one night; host_id points at the visit of the
// resident who brought them, which is what makes someone a guest. An order
// carries the drink's name, type, and section as they stood when it was
// poured, so a later menu change never rewrites the record. Taking something
// off stamps `removed`, and putting it back clears the stamp. night is the
// Pacific date; at is the Pacific clock, "17:30".
const TABLES = [
  `CREATE TABLE IF NOT EXISTS bar_drinks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL, base TEXT NOT NULL, section TEXT NOT NULL,
    active INTEGER NOT NULL DEFAULT 1, updated TEXT, updated_by TEXT
  )`,
  `CREATE UNIQUE INDEX IF NOT EXISTS bar_drinks_one ON bar_drinks(lower(name))`,
  `CREATE TABLE IF NOT EXISTS bar_visits (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    night TEXT NOT NULL, resident_id INTEGER, name TEXT NOT NULL, host_id INTEGER,
    at TEXT NOT NULL, who TEXT, removed TEXT
  )`,
  `CREATE INDEX IF NOT EXISTS bar_visits_by_night ON bar_visits(night)`,
  // two devices adding the same resident make one visit, not two
  `CREATE UNIQUE INDEX IF NOT EXISTS bar_visits_one ON bar_visits(night, resident_id)
     WHERE resident_id IS NOT NULL AND removed IS NULL`,
  `CREATE TABLE IF NOT EXISTS bar_orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    visit_id INTEGER NOT NULL, key TEXT,
    name TEXT NOT NULL, base TEXT NOT NULL, section TEXT NOT NULL,
    at TEXT NOT NULL, who TEXT, removed TEXT
  )`,
  `CREATE INDEX IF NOT EXISTS bar_orders_by_visit ON bar_orders(visit_id)`,
  // a tap sent twice over a weak signal is still one drink
  `CREATE UNIQUE INDEX IF NOT EXISTS bar_orders_key ON bar_orders(key) WHERE key IS NOT NULL`,
];

// The winter 2026 bar menu, the Tuesday wines, and the usual requests. Loaded
// once into an empty table; after that the list is kept on the site.
const MENU = [
  ["Fremont Old Fashioned", "Bourbon", "cocktails"], ["Negroni", "Gin", "cocktails"], ["G&T", "Gin", "cocktails"],
  ["Espresso Martini", "Vodka", "cocktails"], ["Ginger Mule", "Vodka", "cocktails"], ["39 Margarita", "Tequila", "cocktails"],
  ["Dark & Stormy", "Rum", "cocktails"], ["The 181", "Sparkling wine", "cocktails"],
  ["Candy Cane Martini", "Vodka", "seasonal"], ["Aviation", "Gin", "seasonal"], ["Mistletoe", "Liqueur", "seasonal"], ["Holiday Cider", "Bourbon", "seasonal"],
  ["Stella Artois", "Beer", "beer"], ["Guinness", "Beer", "beer"], ["Jackrabbit Pilsner", "Beer", "beer"], ["Modelo Especial", "Beer", "beer"], ["Golden State Cider", "Cider", "beer"],
  ["Sparkling", "Sparkling wine", "wine"], ["White wine", "White wine", "wine"], ["Red wine", "Red wine", "wine"],
  ["Vodka Martini", "Vodka", "request"], ["Gin Martini", "Gin", "request"], ["Vodka Soda", "Vodka", "request"], ["Manhattan", "Bourbon", "request"],
  ["Mocktail", "No alcohol", "none"], ["Soft drink", "No alcohol", "none"], ["Sparkling water", "No alcohol", "none"],
];

let ensured = false;
export async function ensureBarTables(env) {
  if (ensured) return;
  await ensureEventTables(env);      // settings lives there
  await ensureResidentTables(env);
  await env.DB.batch(TABLES.map(s => env.DB.prepare(s)));
  const { n } = await env.DB.prepare("SELECT COUNT(*) AS n FROM bar_drinks").first();
  if (!n) await env.DB.batch(MENU.map(m => env.DB.prepare(
    "INSERT OR IGNORE INTO bar_drinks (name, base, section) VALUES (?, ?, ?)").bind(...m)));
  ensured = true;
}

// The clock on the wall at the bar.
export function clockPacific() {
  return new Date().toLocaleTimeString("en-GB", { timeZone: "America/Los_Angeles", hour: "2-digit", minute: "2-digit" });
}

// Tuesdays are wine and beer; every other evening is the full bar.
const nightKind = iso => new Date(iso + "T12:00:00Z").getUTCDay() === 2 ? "Wine & Beer" : "Full Bar";
const showDate = iso => `${iso.slice(5, 7)}-${iso.slice(8)}-${iso.slice(0, 4)}`;
const showTime = at => { const h = Number(at.slice(0, 2)); return `${h % 12 || 12}:${at.slice(3, 5)} ${h < 12 ? "AM" : "PM"}`; };
// "17:52" -> "17:30", the half hour it falls in
const halfHour = at => at.slice(0, 3) + (Number(at.slice(3, 5)) < 30 ? "00" : "30");

function ranked(list, of) {
  const n = new Map();
  for (const x of list) n.set(of(x), (n.get(of(x)) || 0) + 1);
  return [...n].sort((a, b) => b[1] - a[1]);
}

// The three sheets, header row first. No name ever enters them: people are
// numbered afresh each night in the order they arrived, so the log reads like
// the old table and nobody can be followed from one night to the next.
export async function barSheets(env) {
  const { results: visits } = await env.DB.prepare(
    "SELECT id, night, host_id, at FROM bar_visits WHERE removed IS NULL ORDER BY night, at, id").all();
  const { results: orders } = await env.DB.prepare(
    `SELECT o.visit_id, o.name, o.base, o.section, o.at FROM bar_orders o
     JOIN bar_visits v ON v.id = o.visit_id
     WHERE o.removed IS NULL AND v.removed IS NULL ORDER BY o.at, o.id`).all();
  const had = new Map(), nights = new Map();
  for (const o of orders) { if (!had.has(o.visit_id)) had.set(o.visit_id, []); had.get(o.visit_id).push(o); }
  for (const v of visits) { if (!nights.has(v.night)) nights.set(v.night, []); nights.get(v.night).push(v); }

  const wide = Math.max(4, ...[...had.values()].map(l => l.length));
  const log = [["Date", "Night", "Who", "Arrived", ...Array.from({ length: wide }, (_, i) => `Drink ${i + 1}`)]];
  const summary = [["Date", "Night", "Residents", "Guests", "Drinks", "Drinks each", "Most ordered", "Busiest half hour"]];
  const drinks = [["Date", "Night", "Drink", "Type", "Menu section", "Orders"]];
  for (const [night, people] of nights) {
    const head = [showDate(night), nightKind(night)];
    let r = 0, g = 0;
    const poured = [];
    for (const v of people) {
      const l = had.get(v.id) || [];
      poured.push(...l);
      log.push([...head, v.host_id ? `Guest ${++g}` : `Resident ${++r}`, showTime(v.at),
        ...Array.from({ length: wide }, (_, i) => l[i] ? l[i].name : "")]);
    }
    const best = ranked(poured, o => o.name), busy = ranked(poured, o => halfHour(o.at));
    summary.push([...head, r, g, poured.length, Math.round(poured.length / people.length * 10) / 10,
      best.length ? best[0][0] : "", busy.length ? showTime(busy[0][0]) : ""]);
    for (const [name, n] of best) {
      const o = poured.find(x => x.name === name);
      drinks.push([...head, name, o.base, SECTION_NAME[o.section] || "", n]);
    }
  }
  return { log, nights: summary, drinks };
}

// A typed drink name can never run as a formula in the sheet that reads it.
export function toCsv(rows) {
  return rows.map(r => r.map(v => {
    const s = /^[=+\-@\t\r]/.test(String(v)) ? "'" + v : String(v);
    return /[",\r\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
  }).join(",")).join("\r\n") + "\r\n";
}

export async function sheetKey(env) {
  const r = await env.DB.prepare("SELECT value FROM settings WHERE key='bar_sheet_key'").first();
  return r ? r.value : "";
}
