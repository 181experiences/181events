// GET /bar/{key}/{log|nights|drinks} -> one tab of the Happy Hour sheet as CSV.
// The report's Google Sheet reads these three addresses with IMPORTDATA and comes
// back on its own, so nothing is sent anywhere and no Google account is tied
// to the site. The key is long and random, and staff can replace it or switch
// it off from Operations > Happy Hour. There are no names in any of it: people
// are numbered afresh each night (functions/_bar.js).
import { ensureBarTables, barSheets, sheetKey, toCsv } from "../../_bar.js";

const headers = { "cache-control": "no-store", "x-robots-tag": "noindex", "x-content-type-options": "nosniff" };

export async function onRequestGet({ params, env }) {
  const gone = () => new Response("Not found", { status: 404, headers: { ...headers, "content-type": "text/plain; charset=utf-8" } });
  if (!env.DB || !/^[a-z0-9]{20}$/.test(params.key) || !["log", "nights", "drinks"].includes(params.tab)) return gone();
  await ensureBarTables(env);
  if ((await sheetKey(env)) !== params.key) return gone();
  return new Response(toCsv((await barSheets(env))[params.tab]),
    { headers: { ...headers, "content-type": "text/csv; charset=utf-8" } });
}
