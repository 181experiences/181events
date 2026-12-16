// The Happy Hour log on the local copy. Unlike the other screens, it has no
// Python twin: dev_server.py hands each /api/bar and /bar request here, and
// this runs the real Functions files against a local SQLite file, so what is
// tested is what ships. One request in on stdin, one answer out on stdout.
import { DatabaseSync } from "node:sqlite";
import { readFileSync } from "node:fs";
import { pathToFileURL, fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

const here = dirname(fileURLToPath(import.meta.url));
const db = new DatabaseSync(process.env.BAR_DB || join(here, "dev_bar.sqlite"));
db.exec("PRAGMA busy_timeout = 4000");

// Just enough of Cloudflare D1: prepare, bind, first, all, run, batch.
const statement = (sql, vals = []) => ({
  bind: (...v) => statement(sql, v),
  async first() { return db.prepare(sql).get(...vals) ?? null; },
  async all() { return { results: db.prepare(sql).all(...vals) }; },
  async run() { return { meta: db.prepare(sql).run(...vals) }; },
});
const DB = {
  prepare: sql => statement(sql),
  async batch(list) {
    db.exec("BEGIN IMMEDIATE");
    try { const out = []; for (const s of list) out.push(await s.all()); db.exec("COMMIT"); return out; }
    catch (e) { db.exec("ROLLBACK"); throw e; }
  },
};

const req = JSON.parse(readFileSync(0, "utf8"));
const env = { DB, DEV_ROLE: req.role === "none" ? "" : req.role };
const lib = await import(pathToFileURL(join(here, "../functions/_bar.js")));
await lib.ensureBarTables(env);

// the roster is the local copy's own
db.exec("BEGIN IMMEDIATE");
db.exec("DELETE FROM residents");
const add = db.prepare("INSERT INTO residents (id, kind, unit, name, code, status, ends, created) VALUES (?, ?, ?, ?, '', ?, ?, '')");
for (const r of req.residents) add.run(r.id, r.kind || "resident", r.unit || "", r.name, r.status || "Active", r.ends || "");
db.exec("COMMIT");

const url = new URL(req.path, "http://localhost");
const parts = url.pathname.split("/").filter(Boolean).map(decodeURIComponent);
const request = new Request(url, { method: req.method, body: req.body || undefined, headers: { "content-type": "application/json" } });
let res;
if (parts[0] === "api") {
  const m = await import(pathToFileURL(join(here, "../functions/api/bar/[[path]].js")));
  res = await m.onRequest({ request, env, params: { path: parts.slice(2) } });
} else if (parts.length === 3 && req.method === "GET") {
  const m = await import(pathToFileURL(join(here, "../functions/bar/[key]/[tab].js")));
  res = await m.onRequestGet({ request, env, params: { key: parts[1], tab: parts[2] } });
} else res = new Response("Not found", { status: 404 });
process.stdout.write(JSON.stringify({ status: res.status, type: res.headers.get("content-type") || "text/plain", body: await res.text() }));
