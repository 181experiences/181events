/* 181 Fremont admin. Talks to /api/* (Cloudflare Pages Functions, or dev_server.py locally).
   Staff only, so JavaScript is fine here. The resident site stays script-free. */
(function () {
  "use strict";
  // The Cloudflare Access team domain, used only by Sign out to end the SSO
  // session. If the team domain is ever renamed in Zero Trust -> Settings,
  // this is the one line to update.
  const ACCESS_TEAM = "181sf-events.cloudflareaccess.com";

  const $ = (s, r) => (r || document).querySelector(s);
  const $$ = (s, r) => Array.from((r || document).querySelectorAll(s));
  const esc = s => String(s == null ? "" : s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const UNITS = 55;
  const CATS = ["Morning Offering", "Happy Hour", "Community Dinner", "Culinary Experience", "Enrichment Experience", "Signature Event", "Board Meeting"];
  const STATUSES = ["Draft", "Live", "Unpublished", "Archived"];
  const RSVPS = ["None", "Guest count", "Seat", "Paid seat", "Partner email"];
  // The six pieces of every event's kit: what each is, and where it actually goes.
  const KITINFO = [
    { slug: "web-hero", name: "Web hero", spec: "1600 × 900 JPG, under 500 KB",
      where: "The picture atop this event's page on the site. Without one, the page shows the typographic card, which is fine." },
    { slug: "nixplay-still", name: "Nixplay still", spec: "1080 × 1920 PNG or JPG, portrait",
      where: "The bar, lobby, and Level 7 screens, sent to the frames at their email address." },
    { slug: "nixplay-video", name: "Nixplay video", spec: "1080 × 1920 MP4, 10 to 20 seconds",
      where: "The same three screens. Uploads by hand in the Nixplay dashboard; email cannot carry video." },
    { slug: "elevator-print", name: "Elevator print", spec: "8.5 × 11 portrait PDF, 300 DPI",
      where: "The printed sign in the elevator frames, posted one week out, removed the morning after." },
    { slug: "level39-print", name: "Level 39 print", spec: "8.5 × 11 portrait PDF, 300 DPI",
      where: "The sign on the Level 39 landing, worth printing whenever the event is up here. Its QR differs from the elevator's so scans are told apart." },
    { slug: "email-header", name: "Email header", spec: "1200 × 600 JPG, under 200 KB",
      where: "Tops the Mailchimp campaign for this event, and the weekly email when featured." },
  ];
  let assets = [], assetStorage = false;
  const assetOf = (st, slug) => assets.find(a => a.stem === st && a.kind === slug);
  // The MASTER kit lives on the event family itself (its slug): one upload,
  // every date of a series inherits it. A single date may carry its own
  // override, keyed by that date's full stem, which wins for that day alone.
  const masterKey = e => e.Slug || slugify(e.Title || "");
  const resolvedAsset = (e, kindSlug) => assetOf(stem(e), kindSlug) || assetOf(masterKey(e), kindSlug);
  const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "June", "July", "Aug", "Sept", "Oct", "Nov", "Dec"];
  const DOW = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];

  let events = [], status = {}, analytics = null, days = 30, editing = null;
  let role = "staff", residents = [], msgs = [], rsvps = [];
  let evError = null;   // a failed events load must say so, never render as a quiet zero
  let rp = { mode: "none", days: new Set(), ord: "Last", wd: 0, end: "cal", times: 6, until: "" };
  const DOWFULL = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];

  function calendarEnd() {
    const m = events.reduce((a, e) => e.Date > a ? e.Date : a, "");
    return m || today();
  }

  function addDays(iso, n) { const d = new Date(iso + "T12:00:00"); d.setDate(d.getDate() + n); return d.toISOString().slice(0, 10); }

  function ruleDates(anchor) {
    // Every date the current rule generates, starting at the anchor date.
    const out = [];
    const capIso = rp.end === "date" && rp.until ? rp.until : calendarEnd();
    const capN = rp.end === "count" ? Math.max(2, Math.min(60, rp.times || 6)) : 366;
    if (rp.mode === "weekly") {
      const want = rp.days.size ? rp.days : new Set([new Date(anchor + "T12:00:00").getDay()]);
      for (let d = anchor; d <= capIso && out.length < capN; d = addDays(d, 1)) {
        if (want.has(new Date(d + "T12:00:00").getDay())) out.push(d);
      }
    } else if (rp.mode === "monthly") {
      const a = new Date(anchor + "T12:00:00");
      for (let y = a.getFullYear(), m = a.getMonth(), guard = 0; guard < 14 && out.length < capN; guard++) {
        const hits = [];
        for (let dd = 1; dd <= 31; dd++) {
          const d = new Date(y, m, dd, 12);
          if (d.getMonth() !== m) break;
          if (d.getDay() === Number(rp.wd)) hits.push(d);
        }
        const ordIdx = { First: 0, Second: 1, Third: 2, Fourth: 3, Last: hits.length - 1 }[rp.ord];
        const pick = hits[ordIdx];
        if (pick) {
          const iso = pick.toISOString().slice(0, 10);
          if (iso >= anchor && iso <= capIso) out.push(iso);
        }
        m++; if (m > 11) { m = 0; y++; }
      }
    }
    return out;
  }

  function ruleLabel() {
    if (rp.mode === "weekly") {
      const names = [...rp.days].sort().map(i => DOWFULL[i]);
      if (!names.length) return "Every week";
      if (names.length === 1) return "Every " + names[0];
      return "Every " + names.slice(0, -1).join(", ") + " and " + names[names.length - 1];
    }
    if (rp.mode === "monthly") return `${rp.ord} ${DOWFULL[rp.wd]} of the month`;
    return "";
  }

  // A multi-day event is a date range, not a repeat rule: Fleet Week runs
  // October 9 to 11 and becomes exactly three entries, one per day.
  function rangeDates(start, end) {
    const out = [];
    for (let d = start; d <= end && out.length <= 31; d = addDays(d, 1)) out.push(d);
    return out;
  }
  function rangeLabel(start, end) {
    const a = new Date(start + "T12:00:00"), b = new Date(end + "T12:00:00");
    const M = ["January","February","March","April","May","June","July","August","September","October","November","December"];
    return a.getMonth() === b.getMonth()
      ? `${M[a.getMonth()]} ${a.getDate()} to ${b.getDate()}`
      : `${M[a.getMonth()]} ${a.getDate()} to ${M[b.getMonth()]} ${b.getDate()}`;
  }

  function rpRefresh() {
    // An end date means a run of consecutive days; the repeat builder steps
    // aside and the range writes the series line itself.
    const anchor = $("#f-date").value;
    const d2 = editing && editing.row ? "" : $("#f-date2").value;
    const ranged = !!(d2 && anchor && d2 > anchor);
    $("#rp-builder").style.display = (editing && editing.row) || ranged ? "none" : "";
    if (ranged) {
      rp.mode = "none";
      const n = rangeDates(anchor, d2).length;
      $("#f-series").value = rangeLabel(anchor, d2);
      $("#ed-date2note").textContent = `${n} days, ${fmt(anchor)} through ${fmt(d2)}. Each day becomes its own entry, and residents RSVP per day.`;
    } else {
      $("#ed-date2note").textContent = d2 && anchor && d2 < anchor ? "The end date sits before the start date." : "";
    }
    $$("#rp-picks .pick").forEach(b => b.classList.toggle("on", b.dataset.rp === rp.mode));
    $$("#rp-days .pick").forEach(b => b.classList.toggle("on", rp.days.has(Number(b.dataset.wd))));
    $$("#rp-endpicks .pick").forEach(b => b.classList.toggle("on", b.dataset.en === rp.end));
    $("#rp-weekly").style.display = rp.mode === "weekly" ? "" : "none";
    $("#rp-monthly").style.display = rp.mode === "monthly" ? "" : "none";
    $("#rp-ends").style.display = rp.mode === "none" ? "none" : "";
    $("#rp-times").style.display = rp.end === "count" ? "" : "none";
    $("#rp-until").style.display = rp.end === "date" ? "" : "none";
    if (rp.mode !== "none") $("#f-series").value = ruleLabel();
    else if (!ranged && (!editing || !editing.row)) $("#f-series").value = "";
    const n = rp.mode === "none" || !anchor ? 0 : ruleDates(anchor).length;
    $("#rp-preview").textContent = rp.mode === "none" ? "" :
      (n ? `${n} dates, ${fmt(ruleDates(anchor)[0])} through ${fmt(ruleDates(anchor)[n - 1])}. Each becomes its own entry.` :
           "Pick a start date above and the dates will preview here.");
  }

  // ---------------------------------------------------------------- helpers
  // The building's day, not UTC's: after 5 PM Pacific those differ, and tonight's
  // dinner must not fall out of the counts while residents are still arriving.
  const today = () => new Date().toLocaleDateString("en-CA", { timeZone: "America/Los_Angeles" });
  const fmt = iso => { if (!iso) return ""; const d = new Date(iso + "T12:00:00"); return `${DOW[d.getDay()]}, ${MONTHS[d.getMonth()]} ${d.getDate()}`; };
  const fmtLong = iso => { if (!iso) return ""; const d = new Date(iso + "T12:00:00"); return `${["January","February","March","April","May","June","July","August","September","October","November","December"][d.getMonth()]} ${d.getDate()}, ${d.getFullYear()}`; };
  const slugify = s => s.toLowerCase().replace(/&amp;|&/g, "and").replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
  const to24 = t => { const m = /(\d{1,2})(?::(\d{2}))?\s*(AM|PM)?/i.exec(String(t || "").trim()); if (!m || !m[1]) return "0000"; let h = +m[1]; if (m[3]) { h = h % 12; if (/pm/i.test(m[3])) h += 12; } if (h > 23) return "0000"; return String(h).padStart(2, "0") + (m[2] || "00"); };
  // Times tidy themselves as the box loses focus: "5:30 p", "5.30pm", "530p",
  // "17:30", and "6" all become the one house spelling, "5:30 PM", so every
  // record reads the same and the next person opening the form never guesses.
  // A bare 1-6 reads PM and 7-11 reads AM (the building's rhythm; the result
  // is on screen to correct); 13-23 is a 24-hour clock; noon is PM, 0 and 12 AM
  // are midnight. Anything unreadable stays as typed for a human to fix.
  function prettyTime(raw) {
    const s = String(raw || "").trim().toLowerCase().replace(/[. ]/g, "").replace(/\s+/g, "");
    if (!s) return "";
    const m = /^(\d{1,2})(?::?(\d{2}))?(a|p)?m?$/.exec(s);
    if (!m || !m[1]) return null;
    let h = +m[1], mark = m[3];
    const min = m[2] || "00";
    if (+min > 59 || h > 23) return null;
    if (mark) { if (h < 1 || h > 12) return null; }
    else if (h >= 13 && h <= 23) { mark = "p"; h -= 12; }
    else if (h === 12) mark = "p";
    else if (h === 0) { mark = "a"; h = 12; }
    else if (h >= 7) mark = "a";
    else mark = "p";
    return `${h}:${min} ${mark === "p" ? "PM" : "AM"}`;
  }
  const tidyTime = v => { const p = prettyTime(v); return p === null ? String(v || "").trim() : p; };
  const stem = e => `${e.Date}_${e.Slug || slugify(e.Title || "")}`;
  const cls = s => (s || "Draft").toLowerCase();

  async function api(path, opts) {
    const r = await fetch(path, Object.assign({ headers: { "content-type": "application/json" } }, opts || {}));
    const data = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(data.error || data.detail || ("Request failed: " + r.status));
    return data;
  }

  let toastTimer;
  function toast(msg, kind) {
    const t = $("#toast"); t.textContent = msg; t.className = "toast show " + (kind || "");
    clearTimeout(toastTimer); toastTimer = setTimeout(() => t.className = "toast", 4200);
  }

  function go(screen) { const r = $("#s-" + screen); if (r) { r.checked = true; window.scrollTo(0, 0); } }

  // ---------------------------------------------------------------- grouping
  // One database row per occurrence. The admin shows a series as one line.
  function groups() {
    const by = new Map();
    for (const e of events) {
      const key = e.Series ? "s:" + (e.Slug || slugify(e.Title)) : "e:" + e.id;
      if (!by.has(key)) by.set(key, { key, series: !!e.Series, rows: [] });
      by.get(key).rows.push(e);
    }
    // A date archived out of a series that carries on leaves the series: it
    // is filed as its own listing in the Archive, so the series line, its
    // count, and its pill read only what is still part of it. Publishing a
    // filed date again walks it back into the series.
    for (const g of [...by.values()]) {
      const filed = g.rows.filter(r => r.Status === "Archived");
      if (!filed.length || filed.length === g.rows.length) continue;
      g.rows = g.rows.filter(r => r.Status !== "Archived");
      by.set("x:" + g.key.slice(2), { key: "x:" + g.key.slice(2), filed: true, rows: filed });
    }
    const t = today();
    const out = [];
    for (const g of by.values()) {
      g.rows.sort((a, b) => (a.Date + a.Start24).localeCompare(b.Date + b.Start24));
      g.series = g.rows.length > 1;
      g.head = g.rows.find(r => r.Date >= t) || g.rows[g.rows.length - 1];
      g.upcoming = g.rows.filter(r => r.Date >= t);
      // The pill speaks for what is still to come; passed dates only speak
      // once nothing is left ahead.
      const st = new Set((g.upcoming.length ? g.upcoming : g.rows).map(r => r.Status || "Draft"));
      g.status = st.size === 1 ? [...st][0] : (st.has("Live") ? "Live" : [...st][0]);
      g.mixed = st.size > 1;
      // The count is the dates residents can see; a series not yet published
      // counts every date it will have.
      g.liveN = g.upcoming.filter(r => r.Status === "Live").length;
      g.offN = g.upcoming.filter(r => r.Status === "Unpublished").length;
      g.draftN = g.upcoming.filter(r => (r.Status || "Draft") === "Draft").length;
      g.count = g.liveN || g.upcoming.length;
      out.push(g);
    }
    out.sort((a, b) => (a.head.Date + a.head.Start24).localeCompare(b.head.Date + b.head.Start24));
    return out;
  }

  // The view-only record: every field of the event, label over value, tight
  // and plain, the way a form view reads. Looking is free for everyone on this
  // screen; changing anything still goes through Edit.
  function qvHtml(g) {
    const h = g.head;
    const yes = v => v === true || v === "True" ? "Yes" : "No";
    const dash = v => v == null || v === "" ? "&mdash;" : esc(String(v));
    const dates = g.series
      ? `${g.count || g.upcoming.length || g.rows.length} dates &middot; ${fmt((g.upcoming[0] || g.rows[0]).Date)} to ${fmt((g.upcoming[g.upcoming.length - 1] || g.rows[g.rows.length - 1]).Date)}`
      : fmt(h.Date);
    const counts = rsvpForGroup(g);
    const cell = (l, v) => `<div><span class="ql">${l}</span><span class="qd">${v}</span></div>`;
    return cell("Status", esc(g.status) + (g.mixed ? " &middot; mixed" : "") + (h.Draft ? " &middot; draft pending" : ""))
      + cell("Date", dates)
      + cell("Time", `${dash(h.Start)}${h.End ? " &ndash; " + esc(h.End) : ""}`)
      + cell("Location", dash(h.Location))
      + cell("Hosted by", dash(h.Host))
      + cell("Category", dash(h.Category))
      + cell("RSVP type", dash(h.RSVP || "None"))
      + (h.RSVP === "Partner email" ? cell("Partner RSVP email", dash(h.Partner)) + cell("Calendar address", dash(h.Address)) : "")
      + cell("Largest party", esc(String(Math.max(1, Math.min(5, Number(h.Party) || 3)))))
      + cell("Capacity", dash(h.Capacity))
      + cell("Price", dash(h.Price))
      + cell("RSVP closes", dash(cutoffIso(h.Cutoff, h.Date)))
      + cell("Closed now", yes(h.Closed))
      + cell("Coming soon", yes(h.Teaser)) + cell("Potluck", yes(h.Potluck))
      + cell("Announced ahead", yes(h.Announce))
      + cell("Marquee", yes(h.Marquee))
      + cell("Counted", yes(h.Counted))
      + cell("RSVPs", counts.heads ? `${counts.heads} heads${counts.wait ? " &middot; " + counts.wait + " waitlisted" : ""}` : "&mdash;")
      + cell("Series line", dash(h.Series))
      + cell("Short link", `181residents.com/e/${esc(h.Slug || slugify(h.Title || ""))}`)
      + cell("File stem", esc(stem(h)))
      + `<div class="qfull"><span class="ql">Description</span><span class="qd">${h.Description ? esc(h.Description) : "&mdash;"}</span></div>`;
  }

  // ---------------------------------------------------------------- events list
  function renderEvents() {
    if (evError) {
      $("#evlist").innerHTML = `<div class="erow"><div class="ecell" style="color:var(--stone)">Could not load events: ${esc(evError)}</div></div>`;
      $("#evcount").textContent = "The events could not be loaded, so nothing below is current.";
      return;
    }
    const gs = groups().filter(g => !inArchive(g));
    const badge = (t, c) => ` <span class="badge2 ${c || ""}">${esc(t)}</span>`;
    $("#evlist").innerHTML = gs.map(g => {
      const h = g.head;
      const when = g.series ? `${esc(h.Series)} &middot; next ${esc(fmt(h.Date))}` : `${esc(fmt(h.Date))}, ${esc(h.Start)}`;
      const extra = (g.series ? badge("Series") : "") + (h.Price ? badge(h.Price, "pay") : "") +
        (g.rows.some(r => r.Moved) ? badge(g.rows.filter(r => r.Moved).length + " moved") : "") +
        (h.Counted === true || h.Counted === "True" ? "" : badge("Not counted", "ext"));
      const counts = rsvpForGroup(g);
      const rsvp = h.RSVP === "None" || !h.RSVP ? "Drop in"
        : h.RSVP === "Partner email" ? "By email · partner"
        : `${counts.heads}${h.Capacity && !g.series ? ` of ${h.Capacity}` : ""}${counts.wait ? ` · ${counts.wait} waiting` : ""}`;
      const kits = kitCount(masterKey(h));
      return `<div class="erow ${cls(g.status)}${g.mixed ? " live" : ""}" data-key="${esc(g.key)}">
        <div class="ecell etitle"><span class="et"><button class="etbtn" data-qview="${esc(g.key)}" title="A view-only look at the record; Edit is for changing it">${esc(h.Title)}</button>${extra}</span><span class="esub">${esc(h.Category)} &middot; ${when}${g.series ? ` &middot; ${g.count} upcoming${g.liveN && g.offN ? ` &middot; ${g.offN} off the calendar` : ""}${g.liveN && g.draftN ? ` &middot; ${g.draftN} in draft` : ""}` : ""}</span></div>
        <div class="ecell"><span class="pill ${cls(g.status)}">${esc(g.mixed ? "Mixed" : g.status)}</span></div>
        <div class="ecell"><span class="lbl">RSVPs</span>${rsvp}</div>
        <div class="ecell"><span class="lbl">Asset kit</span>${kits} of 6</div>
        <div class="ecell eact">${g.series ? `<button class="mini ghost" data-dates="${esc(g.key)}">${(g.count || g.rows.length)} date${(g.count || g.rows.length) === 1 ? "" : "s"}</button>` : ""}<button class="mini ghost" data-copylink="${esc(stem(h))}" title="Copies this date's page address, for emails and reminders">Link</button><button class="mini ghost" data-copyshort="${esc(h.Slug || slugify(h.Title || ""))}" title="The standing address: always lands on the next upcoming date of this event, so QR codes, stills, and print never go stale">Short link</button><button class="mini ghost" data-qr="e|${esc(h.Slug || slugify(h.Title || ""))}|${esc(h.Title || "")}" title="A QR code of the standing address, on a clear background, for flyers and the screens">QR</button><button class="mini" data-edit="${esc(g.key)}">Edit</button>${g.status === "Unpublished" ? `<button class="mini ghost" data-archive="${esc(g.key)}" title="Filed away, kept for reporting">Archive</button>` : ""}${g.rows.every(r => (r.Status || "Draft") === "Draft") ? `<button class="mini ghost" data-evdelete="${esc(g.key)}" title="Drafts only: residents never saw it, so nothing is lost">Delete draft</button>` : ""}</div>
      </div>
      <div class="edates" data-dates-for="${esc(g.key)}" style="display:none">${(g.upcoming.length ? g.upcoming : g.rows).map(r => `
        <div class="edrow"><span class="edwhen">${esc(fmt(r.Date))} &middot; ${esc(r.Start)}</span>
          <span class="pill ${cls(r.Status)}">${esc(r.Status || "Draft")}</span>
          ${r.Moved ? '<span class="badge2">moved</span>' : ""}
          <button class="mini ghost" data-copylink="${esc(stem(r))}" title="Copies this date's page address">Link</button>
          <button class="mini ghost" data-qr="d|${esc(stem(r))}|${esc(r.Title || "")} · ${esc(fmt(r.Date))}" title="A QR code of this date's own page">QR</button>
          <button class="mini" data-editrow="${esc(g.key)}|${esc(r.id)}">Edit this date</button>
          ${(r.Status || "Draft") === "Draft" ? `<button class="mini ghost" data-rowdelete="${esc(g.key)}|${esc(r.id)}" title="Drafts only: removes just this date; the rest of the series stays">Delete this date</button>` : ""}
          ${r.Status === "Unpublished" ? `<button class="mini ghost" data-rowarchive="${esc(g.key)}|${esc(r.id)}" title="Files this date in the Archive and takes it out of the series; publishing it again walks it back">Archive this date</button>` : ""}</div>`).join("")}${g.upcoming.length && g.rows.length > g.upcoming.length ? `
        <div class="edrow" style="color:var(--stone)">${g.rows.length - g.upcoming.length} passed date${g.rows.length - g.upcoming.length === 1 ? "" : "s"} ride with the listing, in reporting and later in the Archive.</div>` : ""}
      </div>
      <div class="qv" data-qview-for="${esc(g.key)}" style="display:none">${qvHtml(g)}</div>`;
    }).join("");
    $("#evcount").textContent = `${gs.length} current listings, ${events.filter(e => e.Status === "Live" && e.Date >= today()).length} live upcoming dates. Passed and cancelled listings rest in the Archive. Nothing appears on the resident site until its status is Live.`;
  }

  // ---------------------------------------------------------------- editor
  // "RSVP closes" is a date input now; rows from before carry text like
  // "Monday, Aug 31", which converts on open so nothing is lost or retyped.
  const CUT_MON = { jan: 1, feb: 2, mar: 3, apr: 4, may: 5, jun: 6, june: 6,
                    jul: 7, july: 7, aug: 8, sep: 9, sept: 9, oct: 10, nov: 11, dec: 12 };
  function cutoffIso(cutoff, eventDate) {
    const c = String(cutoff || "").trim();
    if (!c) return "";
    if (/^\d{4}-\d{2}-\d{2}$/.test(c)) return c;
    const m = /([A-Za-z]{3,9})\.?\s+(\d{1,2})(?:st|nd|rd|th)?$/.exec(c);
    if (!m) return "";
    const mon = CUT_MON[m[1].toLowerCase().slice(0, 4)] || CUT_MON[m[1].toLowerCase().slice(0, 3)];
    if (!mon || !eventDate) return "";
    const mk = y => `${y}-${String(mon).padStart(2, "0")}-${String(m[2]).padStart(2, "0")}`;
    const y = Number(String(eventDate).slice(0, 4));
    return mk(y) > eventDate ? mk(y - 1) : mk(y);
  }

  // The partner-email and street-address boxes show only while the Partner
  // email type is picked.
  function syncPartnerField() {
    const i = $$("input[name=rt]").findIndex(r => r.checked);
    const on = RSVPS[i] === "Partner email";
    $("#ed-partner").style.display = on ? "" : "none";
    $("#ed-address").style.display = on ? "" : "none";
  }
  $$("input[name=rt]").forEach(r => r.addEventListener("change", syncPartnerField));
  // Leaving any time box applies the house spelling in place: the event
  // editor's Start and End, and the Spaces booking card's From and Until.
  ["#f-start", "#f-end", "#bk-start", "#bk-end"].forEach(id =>
    $(id).addEventListener("change", () => { $(id).value = tidyTime($(id).value); }));

  // The form's field inputs, set from one place so the editor and the change
  // history's "Load this version" fill them identically.
  // The description box edits rich: what the builder sees is what residents
  // see, no tags on screen. The STORED format is unchanged, the same plain
  // text with <strong>/<em>/<u> and meaningful newlines the site has always
  // rendered — descSet lays that string into the editable box, and descGet
  // walks the box back out to exactly that shape (b->strong, i->em, blocks
  // and <br> back to newlines, anything else stripped to its text).
  // A link address the record may carry: http(s), mailto, or a path on this site.
  function safeHref(u) {
    u = String(u || "").trim();
    if (/^(https?:\/\/|mailto:)[^\s<>"']+$/.test(u) || /^\/[^\s<>"']*$/.test(u)) return u;
    if (/^[a-z0-9.-]+\.[a-z]{2,}(\/[^\s<>"']*)?$/i.test(u)) return "https://" + u;   // typed without the scheme
    return "";
  }
  function descSet(v) { richSet($("#f-desc"), v); }
  function descGet() { return richGet($("#f-desc")); }
  function richSet(box, v) {
    let s = String(v == null ? "" : v).replace(/\r/g, "");
    // Everything is text except the tags the fmtbar writes: strong, em, u, and
    // a link with a safe address. Lines that begin "- " or "1. " are lists.
    s = s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
    s = s.replace(/&lt;(\/?)(strong|em|u)&gt;/gi, "<$1$2>");
    s = s.replace(/&lt;a href="([^"]*)"&gt;([\s\S]*?)&lt;\/a&gt;/gi, (m, href, text) => {
      const h = safeHref(href.replace(/&amp;/g, "&"));
      return h ? `<a href="${esc(h)}">${text}</a>` : text;
    });
    const html = [], lines = s.split("\n");
    let list = null;
    const close = () => { if (list) { html.push(`</${list}>`); list = null; } };
    for (const line of lines) {
      const m = /^\s*(?:[-*\u2022]\s+|(\d+)[.)]\s+)(.*)$/.exec(line);
      if (m) {
        const kind = m[1] ? "ol" : "ul";
        if (list !== kind) { close(); html.push(`<${kind}>`); list = kind; }
        html.push(`<li>${m[2]}</li>`);
      } else {
        close(); html.push(line, "<br>");
      }
    }
    close();
    let out = html.join("");
    out = out.replace(/<\/(ul|ol)><br>/g, "</$1>").replace(/<br>$/, "");
    box.innerHTML = out;
  }
  function richGet(box) {
    const walk = n => {
      if (n.nodeType === 3) return n.nodeValue.replace(/ /g, " ");
      if (n.nodeType !== 1) return "";
      if (n.tagName === "BR") return "\n";
      const inner = [...n.childNodes].map(walk).join("");
      if (n.tagName === "STRONG" || n.tagName === "B") return inner.trim() ? `<strong>${inner}</strong>` : inner;
      if (n.tagName === "EM" || n.tagName === "I") return inner.trim() ? `<em>${inner}</em>` : inner;
      if (n.tagName === "U") return inner.trim() ? `<u>${inner}</u>` : inner;
      if (n.tagName === "A") { const h = safeHref(n.getAttribute("href")); return h && inner.trim() ? `<a href="${h}">${inner.trim()}</a>` : inner; }
      if (n.tagName === "UL" || n.tagName === "OL") {
        const items = [...n.children].filter(c => c.tagName === "LI")
          .map((li, i) => (n.tagName === "OL" ? `${i + 1}. ` : "- ") + [...li.childNodes].map(walk).join("").replace(/\n+/g, " ").trim());
        return "\n" + items.join("\n") + "\n";
      }
      if (n.tagName === "LI") return "\n- " + inner;
      if (n.tagName === "DIV" || n.tagName === "P") return "\n" + (inner === "\n" ? "" : inner);
      return inner;
    };
    return [...box.childNodes].map(walk).join("")
      .replace(/^\n+/, "").replace(/[ \t]+\n/g, "\n").replace(/\n{3,}/g, "\n\n").trimEnd();
  }

  function applyFields(e) {
    const set = (id, v) => { $(id).value = v == null ? "" : v; };
    set("#f-title", e.Title); set("#f-date", e.Date); set("#f-start", e.Start); set("#f-end", e.End);
    set("#f-loc", e.Location); set("#f-host", e.Host); set("#f-series", e.Series); set("#f-cap", e.Capacity);
    set("#f-price", e.Price); set("#f-cutoff", cutoffIso(e.Cutoff, e.Date)); descSet(e.Description); set("#f-slug", e.Slug || "");
    $("#f-marquee").checked = e.Marquee === true || e.Marquee === "True";
    $("#f-teaser").checked = e.Teaser === true || e.Teaser === "True";
    $("#f-closed").checked = e.Closed === true || e.Closed === "True";
    $("#f-announce").checked = e.Announce === true || e.Announce === "True";
    $("#f-potluck").checked = e.Potluck === true || e.Potluck === "True";
    $$("input[name=cat]").forEach((r, i) => r.checked = CATS[i] === e.Category);
    $$("input[name=rt]").forEach((r, i) => r.checked = RSVPS[i] === (e.RSVP || "None"));
    $("#f-partner").value = e.Partner || "";
    $("#f-address").value = e.Address || "";
    syncPartnerField();
    const pmax = Math.max(1, Math.min(5, Number(e.Party) || 3));
    $$("input[name=pm]").forEach((r, i) => r.checked = i + 1 === pmax);
    const counted = e.Counted === true || e.Counted === "True";
    $("#co-0").checked = counted; $("#co-1").checked = !counted;
    $("#f-stem").textContent = stem({ Date: e.Date, Slug: e.Slug, Title: e.Title });
  }

  // Buttons follow the row: Publish turns to Unpublish once an event is out,
  // and to Publish changes when a working copy waits; Archive only wakes from
  // Unpublished; Cancel & notify stands ready on any published event that
  // takes RSVPs, sign-ups or not.
  function refreshEdActions() {
    const row = editing && editing.row;
    const live = !!(row && row.Status === "Live");
    const draft = !!(row && row.Draft);
    $("#ed-pill").className = "pill " + cls(row ? row.Status : "Draft");
    $("#ed-pill").textContent = (row ? row.Status || "Draft" : "Draft") + (draft ? " · draft pending" : "");
    $("#ed-publish").textContent = live ? (draft ? "Publish changes" : "Unpublish") : "Publish";
    $("#ed-discard").style.display = draft ? "" : "none";
    $("#ed-archivebtn").disabled = !(row && row.Status === "Unpublished");
    // Delete lives here only for a Draft date opened on its own; a whole-series
    // edit points at the list's Delete draft, which takes the group at once.
    const series = !!(editing && editing.group && editing.group.series);
    const wholeSeries = series && $("#ed-occ").style.display !== "none" && $("#f-occ").value === "__all";
    $("#ed-delete").style.display = row && (row.Status || "Draft") === "Draft" && !wholeSeries ? "" : "none";
    $("#ed-delete").textContent = series ? "Delete this date" : "Delete draft";
    // The whole-series view edits details, never dates: the date shown is only
    // the next one, and changing it used to move that one date onto another
    // date of the same series, which put the event on the calendar twice.
    $("#f-date").disabled = wholeSeries;
    $("#f-date-label").textContent = wholeSeries ? "Next date of the series" : "Event start date";
    $("#ed-dateinfo").style.display = wholeSeries ? "" : "none";
    $("#ed-draftnote").style.display = draft ? "" : "none";
    if (draft) $("#ed-draftnote").innerHTML =
      "<strong>A saved draft is loaded below, and it is not on the resident site.</strong> " +
      "Residents still see the published version. <strong>Publish changes</strong> applies what you see; " +
      "<strong>Discard draft</strong> lets it go.";
    $("#ed-actions-note").textContent = !row
      ? "Publish puts it on the calendar; Save draft keeps it here, unpublished, until it is ready."
      : live
        ? (draft ? "" : "Edits to a published event save as a draft first, then go out with Publish changes.")
        : row.Status === "Unpublished"
          ? "Off the calendar with its RSVPs held. Publish puts it back; Archive files it away."
          : "";
    const rsvpOn = !!(row && row.RSVP && row.RSVP !== "None");
    const edStemNow = row ? stem(row) : null;
    const hasRsvpers = !!edStemNow && rsvps.some(x => x.event_key === edStemNow);
    // Any Live date can be cancelled, a drop-in one included: with no
    // sign-up list there is simply nobody to offer a note to.
    $("#ed-cancel").disabled = !live;
    $("#ed-cancel-note").textContent = !live ? ""
      : !rsvpOn ? "Cancelling pulls this date from the calendar. It is a drop-in event, so there is no sign-up list to notify."
      : hasRsvpers
          ? "Cancelling pulls this date from the calendar and holds its RSVPs. You then choose whether a note to everyone signed up opens; nothing is ever sent on its own."
          : "Cancelling pulls this date from the calendar. Nobody has signed up yet, so there is nobody to notify.";
  }

  // The outside-guest door. The box offers to reserve the room under Spaces
  // alongside this event; once a tied reservation exists, the box steps aside
  // for a note saying where the guest list lives. One date at a time: the
  // whole-series view hides it, and each date ties from its own save.
  function syncGuestDoor() {
    const box = $("#ed-guests"); if (!box) return;
    const row = editing && editing.row;
    const wholeSeries = !!(editing && editing.group && editing.group.series)
      && $("#ed-occ").style.display !== "none" && $("#f-occ").value === "__all";
    $("#f-guests").checked = false;
    if (wholeSeries) { box.style.display = "none"; return; }
    box.style.display = "";
    const tied = row ? bookings.find(b => b.event_key === stem(row)) : null;
    $("#f-guests").closest("label").style.display = tied ? "none" : "";
    $("#ed-guests-hint").style.display = tied ? "none" : "";
    const n = $("#ed-guests-note");
    n.style.display = tied ? "" : "none";
    if (tied) n.innerHTML = `<strong>Outside guests ride with this event.</strong> Their reservation and guest list live under Spaces as ${esc(tied.event_name || tied.space)}, and the Dashboard reads both lists under this one entry.`;
  }

  function openEditor(key, rowId) {
    const all = key ? groups() : [];
    let g = key ? all.find(x => x.key === key) : null;
    // A date changes listing when it is archived or published back, so a key
    // from before the change still finds its row.
    if (rowId && !(g && g.rows.some(r => r.id === rowId))) g = all.find(x => x.rows.some(r => r.id === rowId)) || g;
    if (g && g.filed && !rowId) rowId = g.head.id;
    const row = g ? (rowId ? g.rows.find(r => r.id === rowId) : g.head) : null;
    editing = { group: g, row };
    // A Live row with a working copy opens showing the working copy; the row
    // itself, what residents see, stays untouched underneath.
    const e = row ? (row.Draft ? { ...row, ...row.Draft } : row)
      : { Status: "Draft", Category: "Enrichment Experience", Location: "Level 39, Residents’ Club", Host: "Resident Experiences", RSVP: "Seat", Counted: true, Date: today() };
    const wholeSeries = !!(g && g.series && !rowId);
    $("#ed-title").textContent = row ? "Edit event" : "New event";
    $("#ed-sub").textContent = !row ? "Fill in the essentials, save a draft, and come back to it."
      : wholeSeries ? `${e.Title} · the whole series, ${g.upcoming.length} upcoming dates`
      : `${e.Title} · ${fmtLong(e.Date)}${g && g.filed ? " · archived out of its series" : g && g.series ? " · one date of the series" : ""}`;
    // occurrence picker for a series: the whole series leads, then each date.
    const occ = $("#ed-occ");
    if (g && g.series) {
      occ.style.display = "";
      // Passed dates leave the picker: time already filed them. If a passed
      // date was opened anyway (an old link, the archive), it stays listed so
      // the form matches what is on screen.
      const occRows = g.upcoming.length ? [...g.upcoming] : [...g.rows];
      if (row && !occRows.includes(row)) occRows.unshift(row);
      $("#f-occ").innerHTML =
        (g.filed ? "" : `<option value="__all"${wholeSeries ? " selected" : ""}>The whole series · every upcoming date</option>`)
        + occRows.map(r => `<option value="${esc(r.id)}"${!wholeSeries && r.id === e.id ? " selected" : ""}>${esc(fmt(r.Date))} · ${esc(r.Status || "Draft")}${r.Moved ? " · moved" : ""}${r.Date < today() ? " · passed" : ""}</option>`).join("");
      $("#ed-scope").style.display = g.filed ? "none" : "";
      $("#f-scope").checked = wholeSeries;
      $("#f-scope-n").textContent = String(g.upcoming.length);
    } else { occ.style.display = "none"; $("#ed-scope").style.display = "none"; $("#f-scope").checked = false; }
    // The repeat builder and the end-date box create rows, so they only show
    // for a brand-new event. An existing series is edited through the picker.
    $("#ed-date2").style.display = row ? "none" : "";
    $("#f-date2").value = "";
    $("#ed-date2note").textContent = "";
    $("#rp-builder").style.display = row ? "none" : "";
    if (!row) { rp = { mode: "none", days: new Set(), ord: "Last", wd: 0, end: "cal", times: 6, until: "" }; rpRefresh(); }
    applyFields(e);
    refreshEdActions();
    syncGuestDoor();
    loadHistory(row);
    renderEditorKit();
    go("editor");
  }

  // ------------------------------------------------------------ change history
  let edHistory = [];
  async function loadHistory(row) {
    const sec = $("#ed-history-sec");
    edHistory = [];
    if (!row) { sec.style.display = "none"; return; }
    try { edHistory = (await api("/api/history?event=" + encodeURIComponent(row.id))).history || []; }
    catch (e) { edHistory = []; }
    if (editing.row !== row) return;   // the editor moved on while we fetched
    sec.style.display = edHistory.length ? "" : "none";
    $("#ed-history").innerHTML = edHistory.map((h, i) => {
      const when = new Date(h.at).toLocaleString([], { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" });
      const fields = h.changes ? Object.keys(h.changes).filter(k => k !== "Status") : [];
      const what = esc(h.action) + (fields.length && h.action !== "Created" ? " · " + fields.join(", ") : "");
      return `<div class="edrow" style="display:flex;gap:14px;align-items:baseline;flex-wrap:wrap;padding:9px 0">`
        + `<span style="white-space:nowrap;color:var(--ink)">${esc(when)}</span>`
        + `<span style="color:var(--ink-soft)">${esc(h.who || "")}</span>`
        + `<span class="sgrow" style="color:var(--ink-soft)">${what}</span>`
        + (h.snapshot ? `<button class="mini ghost" data-histload="${i}">Load this version</button>` : "")
        + `</div>`;
    }).join("");
  }

  function loadVersion(i) {
    const h = edHistory[Number(i)];
    if (!h || !h.snapshot || !editing.row) return;
    applyFields(h.snapshot);
    const when = new Date(h.at).toLocaleString([], { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" });
    toast(`Loaded the version from ${when}. Nothing changes until you publish it or save it as a draft.`);
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  function readForm() {
    const pick = (name, list) => { const i = $$(`input[name=${name}]`).findIndex(r => r.checked); return i < 0 ? list[0] : list[i]; };
    const title = $("#f-title").value.trim();
    const f = {
      Title: title, Date: $("#f-date").value, Start: tidyTime($("#f-start").value), End: tidyTime($("#f-end").value),
      Start24: to24(tidyTime($("#f-start").value)), Location: $("#f-loc").value.trim(), Host: $("#f-host").value.trim() || "Resident Experiences",
      Category: pick("cat", CATS), RSVP: pick("rt", RSVPS),
      Capacity: $("#f-cap").value ? Number($("#f-cap").value) : null, Price: $("#f-price").value.trim(),
      Series: $("#f-series").value.trim(), Cutoff: $("#f-cutoff").value.trim(), Description: descGet().trim(),
      Marquee: $("#f-marquee").checked, Teaser: $("#f-teaser").checked, Closed: $("#f-closed").checked,
      Announce: $("#f-announce").checked, Potluck: $("#f-potluck").checked,
      Counted: $("#co-0").checked, Moved: editing.row ? !!editing.row.Moved : false,
      Party: (() => { const i = $$("input[name=pm]").findIndex(r => r.checked); return i < 0 ? 3 : i + 1; })(),
      Partner: $("#f-partner").value.trim(),
      Address: $("#f-address").value.trim(),
      Slug: $("#f-slug").value.trim() || slugify(title),
    };
    if (f.RSVP !== "Partner email") { f.Partner = ""; f.Address = ""; }
    return f;
  }

  function validate(f) {
    if (!f.Title) return "Give the event a title.";
    if (!f.Date) return "Pick a date.";
    const d2 = (!editing || !editing.row) ? $("#f-date2").value : "";
    if (d2 && d2 < f.Date) return "The end date sits before the start date.";
    if (d2 && rangeDates(f.Date, d2).length > 31) return "That range runs past a month. For a standing rhythm, use Repeats instead.";
    if (!f.Start) return "Add a start time, like 5:30 PM.";
    if (f.RSVP === "Partner email" && !/.+@.+\..+/.test(f.Partner))
      return "A partner event needs the partner's RSVP email address.";
    if (f.Status === "Live" && !f.Description && !f.Teaser)
      return "A published event needs a description, since residents will read it. Tick Coming soon to publish it without one.";
    return null;
  }

  // Which field changes ripple across a series when "apply to every upcoming occurrence" is ticked.
  const SERIES_FIELDS = ["Title", "Start", "End", "Start24", "Location", "Host", "Category", "RSVP", "Capacity", "Price", "Series", "Cutoff", "Description", "Counted", "Image", "Status", "Teaser", "Closed", "Announce", "Party", "Partner", "Address", "Potluck"];

  // The parameter is named newStatus with intent: a `status` parameter once
  // shadowed the module's /api/status capability object, so the publish check
  // below read a property off a string and never fired — every live edit
  // silently waited for the Publish calendar button or the next cron build.
  async function save(newStatus) {
    const f = readForm();
    f.Status = newStatus;
    const err = validate(f); if (err) { toast(err, "warn"); return; }
    // One event, one entry a day: a date cannot move onto a day its own series already holds.
    const sk = r => r.Slug || slugify(r.Title || "");
    const back = !!(editing.row && editing.row.Status === "Archived" && f.Status !== "Archived");
    if (editing.row && (f.Date !== editing.row.Date || back) && (editing.row.Series || editing.group)
        && events.some(r => r.id !== editing.row.id && r.Date === f.Date && sk(r) === sk(editing.row) && (r.Status || "Draft") !== "Archived")) {
      toast(back ? `${fmt(f.Date)} is already on the calendar for this event, so this copy stays in the Archive.`
        : `This series already has ${fmt(f.Date)}. Open that date to change it, or remove this one instead.`, "warn"); return;
    }
    // The outside-guest box is an action, not a field: read it now, act once
    // the event row exists, and only for a single date.
    const guestBox = $("#f-guests");
    const wantGuests = !!(guestBox && guestBox.checked && $("#ed-guests").style.display !== "none"
      && guestBox.closest("label").style.display !== "none");
    let manyDates = false;
    let told = false;
    const wasLive = editing.row && editing.row.Status === "Live";
    const touchesSite = wasLive || f.Status === "Live";
    const btns = $$("#ed-actions button"); btns.forEach(b => b.disabled = true);
    try {
      if (editing.row) {
        const applyAll = editing.group && editing.group.series && $("#f-scope").checked;
        const targets = applyAll ? editing.group.upcoming : [editing.row];
        if (targets.length > 1) manyDates = true;
        const priors = targets.map(r => ({ Date: r.Date, Start: r.Start, End: r.End, Location: r.Location, Title: r.Title, Slug: r.Slug, Status: r.Status }));
        let done = 0, failed = 0, firstErr = "";
        for (const r of targets) {
          const patch = r.id === editing.row.id ? f : Object.fromEntries(SERIES_FIELDS.map(k => [k, f[k]]));
          try {
            const upd = await api("/api/events/" + encodeURIComponent(r.id), { method: "PATCH", body: JSON.stringify(patch) });
            Object.assign(r, upd); done++;
          } catch (ex) { failed++; if (!firstErr) firstErr = ex.message; }
        }
        if (failed) { toast(`Saved ${done} of ${targets.length} dates. ${failed} failed: ${firstErr}`, "warn"); told = true; }
        else if (targets.length > 1) { toast(`Saved all ${done} upcoming dates.`); told = true; }
        const changed = [], taken = [];
        targets.forEach((r, i) => {
          const o = priors[i];
          if (o.Status === "Live" && r.Status !== "Live") { taken.push(r); return; }
          if (o.Status === "Live" && (o.Date !== r.Date || o.Start !== r.Start || o.End !== r.End || o.Location !== r.Location))
            changed.push({ o, n: r });
        });
        if (changed.length) { notifyEventChange(changed); told = true; }
        if (taken.length && await offerTakedownNote(taken)) told = true;
      } else if ($("#f-date2").value && $("#f-date2").value > f.Date) {
        // A multi-day event: one entry per day across the range, sharing a
        // series line so the calendar reads it as one thing.
        const dates = rangeDates(f.Date, $("#f-date2").value);
        if (!f.Series) f.Series = rangeLabel(f.Date, $("#f-date2").value);
        manyDates = true;
        let made = 0;
        for (const d of dates) {
          const created = await api("/api/events", { method: "POST", body: JSON.stringify({ ...f, Date: d }) });
          events.push(created); made++;
        }
        editing.row = events[events.length - 1];
        toast(`Created ${made} days of ${f.Title}, ${fmt(dates[0])} through ${fmt(dates[dates.length - 1])}.`); told = true;
      } else if (rp.mode !== "none") {
        const dates = ruleDates(f.Date);
        if (!dates.length) { toast("The repeat rule produces no dates. Check the start date.", "warn"); return; }
        if (dates.length > 12 && !confirm(`This makes ${dates.length} entries, ${fmt(dates[0])} through ${fmt(dates[dates.length - 1])}, one per date. Create them all?`)) return;
        manyDates = true;
        let made = 0;
        for (const d of dates) {
          const created = await api("/api/events", { method: "POST", body: JSON.stringify({ ...f, Date: d }) });
          events.push(created); made++;
        }
        editing.row = events[events.length - 1];
        toast(`Created ${made} dates of ${f.Title}.`); told = true;
      } else {
        const created = await api("/api/events", { method: "POST", body: JSON.stringify(f) });
        events.push(created); editing.row = created;
      }
      if (wantGuests) {
        if (manyDates) { toast("Outside guests tie to one date at a time. Open the date itself and tick the box there.", "warn"); told = true; }
        else if (await ensureTiedBooking()) told = true;
      }
      renderAll();
      if (touchesSite && status.publish) {
        if (!told) toast("Saved. Publishing the calendar, live in a couple of minutes.");
        api("/api/publish", { method: "POST" }).then(r => toast(r.note || "Published.")).catch(e => toast("Saved, but publishing failed: " + e.message, "warn"));
      } else if (!told) {
        toast(f.Status === "Draft" ? "Saved as a draft. Nothing changes on the resident site." : "Saved.");
      }
      go("events");
    } catch (e) { toast(e.message, "warn"); }
    finally { btns.forEach(b => b.disabled = false); refreshEdActions(); }
  }

  // The outside-guest door, made real: one Spaces reservation tied to the
  // event just saved, carrying its name, date, hours, and host. Registration
  // starts closed as every reservation does; the cap and the link live in its
  // guest panel on Spaces. Returns true when a reservation was made.
  async function ensureTiedBooking() {
    const row = editing && editing.row; if (!row) return false;
    const key = stem(row);
    if (bookings.some(b => b.event_key === key)) return false;
    try {
      const d = await api("/api/bookings", { method: "POST", body: JSON.stringify({
        space: row.Location || "Level 39, Residents’ Club", date: row.Date,
        start: row.Start || "", end: row.End || "",
        event_name: row.Title, host: row.Host || "",
        note: "The outside-guest door for this calendar event, made from the event editor.",
        event_key: key,
      }) });
      bookings.push(d.booking);
      toast("Saved, and the room is reserved under Spaces for outside guests. Open its guest panel there to set the cap, open registration, and copy the invitation link.");
      return true;
    } catch (e) {
      toast("The event saved, but the outside-guest reservation could not be made: " + e.message, "warn");
      return true;
    }
  }

  // A published event's edits live in a working copy: residents keep seeing
  // the published version until Publish changes applies it. With apply-to-all
  // ticked, the copy rides to every upcoming Live date of the series.
  async function saveWorkingCopy() {
    const f = readForm();
    if (!f.Title) { toast("Give the event a title.", "warn"); return; }
    const applyAll = editing.group && editing.group.series && $("#f-scope").checked;
    const targets = applyAll ? editing.group.upcoming.filter(r => r.Status === "Live") : [editing.row];
    const btns = $$("#ed-actions button"); btns.forEach(b => b.disabled = true);
    try {
      for (const r of targets) {
        const copy = r.id === editing.row.id ? f
          : Object.fromEntries(SERIES_FIELDS.filter(k => k !== "Status").map(k => [k, f[k]]));
        const upd = await api("/api/events/" + encodeURIComponent(r.id),
          { method: "PATCH", body: JSON.stringify({ __draft: copy }) });
        Object.assign(r, upd);
      }
      toast(targets.length > 1
        ? `Draft saved on ${targets.length} dates. Residents still see the published version.`
        : "Draft saved. Residents see the published version until you publish the changes.");
    } catch (e) { toast(e.message, "warn"); }
    finally { btns.forEach(b => b.disabled = false); refreshEdActions(); }
  }

  async function discardWorkingCopy() {
    const row = editing && editing.row; if (!row || !row.Draft) return;
    if (!confirm("Let the saved draft go? The editor returns to what residents see.")) return;
    const applyAll = editing.group && editing.group.series && $("#f-scope").checked;
    const targets = applyAll ? editing.group.upcoming.filter(r => r.Draft) : [row];
    try {
      for (const r of targets) {
        const upd = await api("/api/events/" + encodeURIComponent(r.id),
          { method: "PATCH", body: JSON.stringify({ __draft: null }) });
        Object.assign(r, upd);
      }
      openEditor(editing.group ? editing.group.key : null, row.id);
      toast("Draft discarded. This is what residents see.");
    } catch (e) { toast(e.message, "warn"); }
  }

  // The three verb buttons. Publish is the only road onto the calendar,
  // Unpublish the only quiet road off it, and Archive waits behind Unpublish
  // on purpose, so nothing leaves the calendar and the records in one motion.
  function edPublishClick() {
    const row = editing && editing.row;
    if (row && row.Status === "Live" && !row.Draft) { save("Unpublished"); return; }
    save("Live");
  }
  function edSaveDraftClick() {
    const row = editing && editing.row;
    if (row && row.Status === "Live") { saveWorkingCopy(); return; }
    save(row ? row.Status || "Draft" : "Draft");
  }
  function edArchiveClick() {
    const row = editing && editing.row; if (!row || row.Status !== "Unpublished") return;
    if (!confirm(`Archive "${row.Title}"? It is filed away and stays in reporting; publishing it again walks it back out.`)) return;
    save("Archived");
  }

  // ---------------------------------------------------- settings: window + lists
  // Locations and hosts are named once on the Settings screen and offered in
  // the event editor's dropdowns; the calendar window dials live on Events.
  const DEFAULT_LOCATIONS = ["Level 39, Residents’ Club", "Level 7 Terrace", "Lobby", "Fitness Center"];
  const DEFAULT_HOSTS = ["Resident Experiences", "181 Fremont Residences Association", "The Board",
                         "Leo Ramirez", "Leigh Anne", "Carley-Ann", "Scott"];
  let listSettings = { locations: DEFAULT_LOCATIONS.slice(), hosts: DEFAULT_HOSTS.slice() };

  function renderListSettings() {
    const chip = (v, attr, i) => `<span class="setchip">${esc(v)}<button class="x" ${attr}="${i}" title="Remove from the list">&times;</button></span>`;
    const l = $("#set-locs"), h = $("#set-hosts");
    if (l) l.innerHTML = listSettings.locations.map((v, i) => chip(v, "data-delloc", i)).join("")
      || '<span class="hint">Nothing listed yet.</span>';
    if (h) h.innerHTML = listSettings.hosts.map((v, i) => chip(v, "data-delhost", i)).join("")
      || '<span class="hint">Nothing listed yet.</span>';
    const dl = document.getElementById("locs"), dh = document.getElementById("hosts");
    if (dl) dl.innerHTML = listSettings.locations.map(v => `<option value="${esc(v)}">`).join("");
    if (dh) dh.innerHTML = listSettings.hosts.map(v => `<option value="${esc(v)}">`).join("");
  }

  async function saveLists() {
    renderListSettings();
    try {
      await api("/api/settings", { method: "PUT", body: JSON.stringify(
        { locations: listSettings.locations, hosts: listSettings.hosts }) });
    } catch (e) { toast(e.message, "warn"); }
  }

  async function loadWindow() {
    try {
      const w = await api("/api/settings");
      $("#w-weeks").value = String(w.detail_weeks);
      $("#w-months").value = String(w.horizon_months);
      if (Array.isArray(w.locations) && w.locations.length) listSettings.locations = w.locations;
      if (Array.isArray(w.hosts) && w.hosts.length) listSettings.hosts = w.hosts;
      if (w.coded && typeof w.coded === "object") codedStatus = w.coded;
    } catch (e) {}   // the desk tier has no events screen, and no business here
    renderListSettings();
    renderCoded();
  }

  // ---------------------------------------------------------- pages built in code
  // The registry rides the page (coded-pages JSON); the status per page lives
  // in the settings table as page_<slug>, Published when nothing is set.
  let codedStatus = {};
  function codedPages() {
    try { return JSON.parse($("#coded-pages").textContent).pages || []; } catch (e) { return []; }
  }
  function renderCoded() {
    const box = $("#codedlist"); if (!box) return;
    const pages = codedPages();
    const pill = s => s === "Published" ? '<span class="pill live">Published</span>'
      : s === "Archived" ? '<span class="pill archived">Archived</span>' : '<span class="pill unpublished">Unpublished</span>';
    box.innerHTML = pages.map(p => {
      const st = codedStatus[p.slug] || "Published";
      return `<div class="erow pgrow" style="display:flex;align-items:center;gap:14px;flex-wrap:wrap">
        <div style="flex:1;min-width:220px">
          <div style="font-size:15.5px;color:var(--ink);font-weight:600">${esc(p.title)}</div>
          <div class="addr">181residents.com/${esc(p.slug)}${st !== "Published" ? " · not on the air" : ""}</div>
          <div style="font-size:12px;color:var(--stone)">${esc(p.note || "")}${p.since ? ` · since ${esc(p.since)}` : ""}</div>
        </div>
        ${pill(st)}
        <span class="eact">
          ${st === "Published" ? `<button class="mini ghost" data-coded="${esc(p.slug)}|Unpublished">Unpublish</button>` : `<button class="mini" data-coded="${esc(p.slug)}|Published">Publish</button>`}
          ${st === "Unpublished" ? `<button class="mini ghost" data-coded="${esc(p.slug)}|Archived" title="For safety, a page archives from Unpublished, never straight off the site">Archive</button>` : ""}
          <button class="mini ghost" data-codedcopy="${esc(p.slug)}" title="The page's address">Copy link</button>
          ${st === "Published" ? `<a class="mini ghost" href="/${esc(p.slug)}/" target="_blank" rel="noopener">View</a>` : ""}
        </span></div>`;
    }).join("") || '<div class="nodata">No coded pages yet.</div>';
  }
  async function codedSet(slug, st) {
    const p = codedPages().find(x => x.slug === slug); if (!p) return;
    const texts = {
      Unpublished: ["Take this page off the air?", `181residents.com/${esc(slug)} stops answering at the next rebuild; the link falls back to the calendar and everything is kept, ready to republish.`, "Unpublish"],
      Archived: ["Archive this page?", "It files away as a record and stays off the air. Publish walks it back out whenever it is wanted again.", "Archive"],
      Published: ["Put this page back on the air?", `181residents.com/${esc(slug)} is live again at the next rebuild, within a couple of minutes.`, "Publish"],
    }[st];
    const v = await dialog(texts[0], texts[1], [{ label: texts[2], kind: "primary", value: "yes" }, { label: "Not now", kind: "quiet", value: null }]);
    if (!v) return;
    try {
      const w = await api("/api/settings", { method: "PUT", body: JSON.stringify({ coded: { [slug]: st } }) });
      if (w.coded) codedStatus = w.coded;
      renderCoded();
      if (status.publish) { api("/api/publish", { method: "POST" }).catch(() => {}); toast(st === "Published" ? "Publishing. The page is live in a couple of minutes." : "Saved. The page comes off the site in a couple of minutes."); }
      else toast("Saved. It takes effect at the next publish.");
    } catch (e) { toast(e.message, "warn"); }
  }
  document.addEventListener("click", ev => {
    const b = ev.target.closest("[data-coded],[data-codedcopy]"); if (!b) return;
    if (b.dataset.codedcopy) {
      const url = "https://181residents.com/" + b.dataset.codedcopy;
      (navigator.clipboard ? navigator.clipboard.writeText(url) : Promise.reject()).then(() => toast("Link copied: " + url), () => prompt("Copy this address:", url));
      return;
    }
    const [slug, st] = b.dataset.coded.split("|");
    codedSet(slug, st);
  });
  async function saveWindow(btn) {
    btn.disabled = true;
    try {
      await api("/api/settings", { method: "PUT", body: JSON.stringify({
        detail_weeks: Number($("#w-weeks").value), horizon_months: Number($("#w-months").value) }) });
      if (status.publish) {
        toast("Window saved. The calendar is rebuilding with it, live in a couple of minutes.");
        api("/api/publish", { method: "POST" }).catch(() => {});
      } else toast("Window saved. It takes effect at the next publish.");
    } catch (e) { toast(e.message, "warn"); }
    finally { btn.disabled = false; }
  }

  // One Unpublished date of a series, filed from the dates list. It is
  // already off the calendar, so nothing rebuilds and nobody needs telling.
  async function archiveRow(key, id) {
    const g = groups().find(x => x.key === key); if (!g) return;
    const r = g.rows.find(x => String(x.id) === String(id)); if (!r || r.Status !== "Unpublished") return;
    try {
      Object.assign(r, await api("/api/events/" + encodeURIComponent(r.id), { method: "PATCH", body: JSON.stringify({ Status: "Archived" }) }));
      renderAll();
      const d = document.querySelector(`[data-dates-for="${CSS.escape(key)}"]`);
      if (d) d.style.display = "";
      toast(`${fmt(r.Date)} is filed in the Archive and out of the series.`);
    } catch (e) { toast(e.message, "warn"); }
  }

  async function archiveGroup(key) {
    const g = groups().find(x => x.key === key); if (!g) return;
    const n = g.upcoming.length;
    if (!confirm(n > 1 ? `Archive all ${n} upcoming dates of "${g.head.Title}"? They leave the calendar and stay in reporting.` : `Archive "${g.head.Title}"? It leaves the calendar and stays in reporting.`)) return;
    try {
      let touched = false;
      const wereLive = [];
      for (const r of (n ? g.upcoming : [g.head])) {
        if (r.Status === "Live") { touched = true; wereLive.push({ Title: r.Title, Date: r.Date, Slug: r.Slug }); }
        Object.assign(r, await api("/api/events/" + encodeURIComponent(r.id), { method: "PATCH", body: JSON.stringify({ Status: "Archived" }) }));
      }
      renderAll();
      if (touched && status.publish) api("/api/publish", { method: "POST" }).catch(() => {});
      if (!(wereLive.length && await offerTakedownNote(wereLive)))
        toast(touched ? "Archived. The calendar updates in a couple of minutes." : "Archived.");
    } catch (e) { toast(e.message, "warn"); }
  }

  // ---------------------------------------------------------------- dashboard
  function bars(rows, key, total) {
    const top = Math.max(1, ...rows.map(r => r[key]));
    return rows.map(r => `<div class="srow"><span class="slab">${esc(r.label)}</span><span class="strack"><span class="sfill" style="width:${Math.round(r[key] / top * 100)}%"></span></span><span class="sval">${r[key]}${total ? `<small> · ${Math.round(r[key] / total * 100)}%</small>` : ""}</span></div>`).join("");
  }

  function dayChart(byDay) {
    if (!byDay.length) return '<div class="nodata">Nothing yet. Figures begin the day the site goes live.</div>';
    const W = 720, H = 150, pad = 4, n = byDay.length, bw = Math.max(2, (W - pad * 2) / n - 2);
    const top = Math.max(1, ...byDay.map(d => d.visits));
    let s = `<svg viewBox="0 0 ${W} ${H}" class="chart" role="img" aria-label="Visits per day">`;
    byDay.forEach((d, i) => {
      const h = Math.round((d.visits / top) * (H - 30)); const x = pad + i * ((W - pad * 2) / n); const y = H - 22 - h;
      const dt = new Date(d.date + "T12:00:00");
      s += `<rect x="${x.toFixed(1)}" y="${y}" width="${bw.toFixed(1)}" height="${h}" rx="1" class="${dt.getDay() === 2 || dt.getDay() === 4 ? "bar hot" : "bar"}"><title>${esc(fmt(d.date))}: ${d.visits} visits, ${d.views} views</title></rect>`;
      if (n <= 31 ? (i % 5 === 0) : (i % 15 === 0)) s += `<text x="${(x + bw / 2).toFixed(1)}" y="${H - 6}" text-anchor="middle" class="tick">${MONTHS[dt.getMonth()]} ${dt.getDate()}</text>`;
    });
    return s + "</svg>";
  }

  function renderDash() {
    const t = today();
    // Time-aware like the resident site's Next Event tile: once an event has
    // started, the dashboard's Next up and Coming up move on to what is ahead.
    const nowHM = new Date().toTimeString().slice(0, 5).replace(":", "");
    const live = events.filter(e => e.Status === "Live");
    const upcoming = live.filter(e => (e.Date > t || (e.Date === t && (e.Start24 || "2359") > nowHM))
        && e.Category !== "Board Meeting")
      .sort((a, b) => (a.Date + a.Start24).localeCompare(b.Date + b.Start24));
    const a = analytics || { pageviews: 0, visits: 0, byDay: [], bySource: [], byDevice: [], sample: false, configured: false };
    $("#dash-period").textContent = `Last ${days} days · ${UNITS} occupied units`;
    $("#dash-note").style.display = a.configured ? "none" : "";
    $("#dash-note").innerHTML = a.sample
      ? "<strong>Sample figures.</strong> This is what the dashboard looks like with a month of traffic. Real numbers replace them the day the site goes live."
      : "<strong>Analytics not connected yet.</strong> Traffic figures begin once Cloudflare Web Analytics is switched on for the site.";
    const perUnit = a.visits ? (a.visits / UNITS).toFixed(1) : "0";
    const sums = rsvpSummary();
    const heads = sums.reduce((s, x) => s + x.resHeads, 0), waiting = sums.reduce((s, x) => s + x.resWaitHeads, 0);
    const staffAhead = sums.reduce((s, x) => s + x.roleHeads + x.roleWaitHeads, 0);
    $("#kpis").innerHTML = [
      ["Visits", a.visits, `${a.pageviews} page views · ${perUnit} per unit`],
      ["Busiest day", a.byDay.length ? Math.max(...a.byDay.map(d => d.visits)) : 0, a.byDay.length ? "visits on " + fmt(a.byDay.reduce((m, d) => d.visits > m.visits ? d : m).date) : "no traffic yet"],
      ["RSVPs ahead", heads, waiting ? `${waiting} on waitlists${staffAhead ? " · staff not counted" : ""}`
        : staffAhead ? `resident heads · ${staffAhead} staff not counted` : "confirmed heads for upcoming dates"],
      ["Upcoming dates", upcoming.length, `${new Set(upcoming.map(e => e.Slug)).size} live listings on the calendar`],
      ["Next up", upcoming[0] ? fmt(upcoming[0].Date).replace(/^\w+, /, "") : "None", upcoming[0] ? `${upcoming[0].Title}, ${upcoming[0].Start}` : "Nothing scheduled"],
    ].map(([k, v, n]) => `<div class="kpi"><div class="k">${k}</div><div class="v">${esc(v)}</div><div class="n">${esc(n)}</div></div>`).join("");
    $("#daychart").innerHTML = dayChart(a.byDay);
    $("#sources").innerHTML = a.bySource.length ? bars(a.bySource, "visits", a.visits) : '<div class="nodata">Sources appear once the QR standees and the weekly email are in use.</div>';
    const devs = a.byDevice.map(d => ({ label: { mobile: "Phone", tablet: "iPad or tablet", desktop: "Computer" }[d.device] || d.device, views: d.views }));
    $("#devices").innerHTML = devs.length ? bars(devs, "views", devs.reduce((s, d) => s + d.views, 0)) : '<div class="nodata">No device data yet.</div>';
    // Board meetings live on their own page, not the resident calendar, so the
    // category chart keeps to what residents actually see.
    const byCat = CATS.filter(c => c !== "Board Meeting").map(c => ({ label: c, n: upcoming.filter(e => e.Category === c).length })).filter(c => c.n);
    $("#bycat").innerHTML = bars(byCat, "n");
    renderRsvps();
    $("#nextlist").innerHTML = upcoming.slice(0, 6).map(e => `<div class="srow"><span class="slab">${esc(fmt(e.Date))}</span><span class="sgrow" style="font-size:15px;color:var(--ink)">${esc(e.Title)}</span><span class="sval" style="white-space:nowrap">${esc(e.Start)}</span></div>`).join("") || '<div class="nodata">Nothing scheduled.</div>';
    $$("#period button").forEach(b => b.classList.toggle("on", Number(b.dataset.days) === days));
  }

  // ---------------------------------------------------------------- rsvps
  // One RSVP row per person per event; heads = the count each row carries.
  // The summary is derived state, computed once and cached until rsvps change,
  // since the events list asks for it per row.
  let rsvpCache = null;
  function rsvpSummaries() {
    if (rsvpCache) return rsvpCache;
    const t = today();
    const by = new Map();
    for (const r of rsvps) {
      if (r.status === "Cancelled") continue;
      if (!by.has(r.event_key)) by.set(r.event_key, {
        key: r.event_key, date: r.event_date, title: r.event_title, type: r.rsvp_type,
        parties: 0, heads: 0, waitParties: 0, waitHeads: 0, arrivedHeads: 0, arrivedMarks: 0,
        resParties: 0, resHeads: 0, resWaitHeads: 0, resArrivedHeads: 0, roleHeads: 0, roleWaitHeads: 0, rows: [],
      });
      const s = by.get(r.event_key);
      s.rows.push(r);
      // A role account (no unit: the desk, leadership) holds real seats, so the
      // plain tallies keep everyone for capacity work; the res* tallies carry
      // residents only, and every reported figure reads from those.
      const role = !r.unit;
      if (r.status === "Waitlist") {
        s.waitParties++; s.waitHeads += r.count;
        if (role) s.roleWaitHeads += r.count; else s.resWaitHeads += r.count;
      } else {
        s.parties++; s.heads += r.count;
        if (role) s.roleHeads += r.count; else { s.resParties++; s.resHeads += r.count; }
        if (r.arrived != null) {
          s.arrivedHeads += r.arrived; s.arrivedMarks++;
          if (!role) s.resArrivedHeads += r.arrived;
        }
      }
    }
    const all = [...by.values()];
    rsvpCache = {
      upcoming: all.filter(s => s.date >= t).sort((a, b) => a.date.localeCompare(b.date)),
      past: all.filter(s => s.date < t).sort((a, b) => b.date.localeCompare(a.date)),
    };
    return rsvpCache;
  }
  function rsvpSummary() { return rsvpSummaries().upcoming; }

  // When a Live event with sign-ups moves or is cancelled, everyone affected
  // deserves one email naming the change. The addresses come from the RSVPs;
  // the draft opens BCC'd in the operator's own mail program, one click to send.
  function rsvperEmails(stems) {
    const set = new Set();
    for (const r of rsvps) if (stems.has(r.event_key) && r.email) set.add(r.email.toLowerCase());
    return [...set];
  }

  // ------------------------------------------------------------ dialogs & mail
  // In-app dialogs with verb buttons, replacing the browser's anonymous
  // OK/Cancel for the flows the desk lives in. Resolves the chosen value,
  // or null when dismissed.
  function dialog(title, text, buttons, fields) {
    return new Promise(resolve => {
      $("#dlg-t").textContent = title;
      $("#dlg-p").innerHTML = text;
      $("#dlg-f").innerHTML = (fields || []).map(f =>
        `<div><label for="dlgf-${f.id}">${esc(f.label)}</label>
         <input id="dlgf-${f.id}" type="${f.type || "text"}" value="${esc(f.value || "")}" placeholder="${esc(f.placeholder || "")}"${f.type === "number" ? ' inputmode="numeric" min="0" max="6"' : ""}></div>`).join("");
      $("#dlg-b").innerHTML = buttons.map((b, i) =>
        `<button class="dlgbtn ${b.kind || ""}" data-dlgi="${i}">${esc(b.label)}</button>`).join("");
      const wrap = $("#dlg-wrap");
      wrap.style.display = "flex";
      const done = v => {
        const f = {};
        for (const fl of fields || []) f[fl.id] = $("#dlgf-" + fl.id).value;
        wrap.style.display = "none"; wrap.onclick = null;
        resolve(fields ? { value: v, fields: f } : v);
      };
      wrap.onclick = ev => {
        const b = ev.target.closest("[data-dlgi]");
        if (b) done(buttons[Number(b.dataset.dlgi)].value);
        else if (ev.target === wrap) done(null);
      };
    });
  }

  // The desk machines have no desktop Outlook (browser mail only, per the
  // building's licensing), so a bare mailto: goes nowhere there. Every draft
  // now offers Outlook on the web, the desktop mail app, or a copy of the
  // message, and each machine remembers which it uses. Nothing ever sends
  // by itself; the site has no mail service by design.
  async function openMail(opts) {
    let pref = null; try { pref = localStorage.getItem("mailmode"); } catch (e) {}
    const open = [
      { label: "Open in Outlook on the web", value: "owa" },
      { label: "Open in the desktop mail app", value: "app" },
    ];
    if (pref === "app") open.reverse();
    open[0].kind = "primary";
    const picked = await dialog(opts.title || "The note is ready",
      (opts.text || "") + " It opens written and addressed; <strong>nothing sends until you press Send</strong>.",
      [...open, { label: "Copy the message instead", value: "copy" },
        { label: opts.noneLabel || "Not now", kind: "quiet", value: null }]);
    if (!picked) return false;
    const enc = encodeURIComponent;
    if (picked === "owa" || picked === "app") { try { localStorage.setItem("mailmode", picked); } catch (e) {} }
    if (picked === "owa") {
      const q = [];
      if (opts.to) q.push("to=" + enc(opts.to));
      if (opts.bcc) q.push("bcc=" + enc(opts.bcc));
      q.push("subject=" + enc(opts.subject || ""), "body=" + enc(opts.body || ""));
      window.open("https://outlook.office.com/mail/deeplink/compose?" + q.join("&"), "_blank");
    } else if (picked === "app") {
      const q = [];
      if (opts.bcc) q.push("bcc=" + enc(opts.bcc));
      q.push("subject=" + enc(opts.subject || ""), "body=" + enc(opts.body || ""));
      window.location.href = "mailto:" + (opts.to || "") + "?" + q.join("&");
    } else {
      const out = `To: ${opts.to || ""}${opts.bcc ? "\nBcc: " + opts.bcc : ""}\nSubject: ${opts.subject || ""}\n\n${opts.body || ""}`;
      try { await navigator.clipboard.writeText(out); toast("Copied. Paste it into a new email."); }
      catch (e) { toast("Could not copy on this browser; use one of the Open buttons.", "warn"); }
    }
    return true;
  }

  function openBccDraft(subject, body, emails, ctx) {
    return openMail({
      bcc: emails.join(","), subject, body,
      title: (ctx && ctx.title) || "A note to everyone signed up",
      text: `One email, ${emails.length} address${emails.length === 1 ? "" : "es"} on BCC so nobody sees the list.`,
      noneLabel: (ctx && ctx.noneLabel) || "Not now",
    });
  }

  function notifyEventChange(changed) {
    const oldStems = new Set(changed.map(c => stem(c.o)));
    const affected = rsvps.filter(r => oldStems.has(r.event_key));
    if (!affected.length) return;
    const emails = rsvperEmails(oldStems);
    // the local rsvp rows follow the server's re-addressing, so counts stay true
    for (const rv of rsvps) {
      const c = changed.find(x => stem(x.o) === rv.event_key);
      if (c) { rv.event_key = stem(c.n); rv.event_date = c.n.Date; rv.event_title = c.n.Title; }
    }
    rsvpCache = null;
    if (!emails.length) {
      toast("Saved. Those signed up have no email on file, so a call or a word at the desk carries the change.");
      return;
    }
    const lines = changed.map(c => {
      const bits = [];
      if (c.o.Date !== c.n.Date || c.o.Start !== c.n.Start || c.o.End !== c.n.End)
        bits.push(`now ${fmt(c.n.Date)}, ${c.n.Start}${c.n.End ? " to " + c.n.End : ""} (was ${fmt(c.o.Date)}, ${c.o.Start})`);
      if (c.o.Location !== c.n.Location) bits.push(`now in ${c.n.Location}`);
      return `${c.n.Title}: ${bits.join("; ")}`;
    });
    const first = changed[0].n;
    const body = `Hello,\n\nA change to an event you RSVP'd for:\n\n${lines.join("\n")}\n\n`
      + `If you added it to your calendar, that copy will not update by itself: delete the old entry, then open the event and tap Add to My Calendar again. `
      + `If your calendar follows your RSVPs or the whole calendar, it updates on its own.\n\n`
      + `https://181residents.com/rsvp/${stem(first)}\n\nWarmly,\nResident Experiences\n181 Fremont`;
    toast("Saved. A note to everyone signed up is opening; send it so nobody arrives at the wrong hour.");
    openBccDraft(`Update: ${first.Title}`, body, emails);
  }

  // A live date leaving the calendar (unpublished from the editor, archived
  // from the list) is the moment a resident's one-time calendar copy goes
  // stale, so the note to everyone signed up is offered right there, never
  // forced. Cancel this date has offered it all along; this makes the other
  // two doors do the same.
  async function offerTakedownNote(rows) {
    const live = rows.filter(r => r && r.Date);
    if (!live.length) return false;
    const emails = rsvperEmails(new Set(live.map(stem)));
    if (!emails.length) return false;
    const what = live.length === 1
      ? `${live[0].Title} on ${fmt(live[0].Date)} is cancelled.`
      : `these dates are cancelled:\n\n${live.map(r => `${r.Title}, ${fmt(r.Date)}`).join("\n")}`;
    const body = `Hello,\n\nWith our apologies, ${what}\n\n`
      + `If you added ${live.length === 1 ? "it" : "them"} to your calendar, kindly remove that entry; a one-time add does not update by itself. If you subscribe to the calendar, it disappears on its own.\n\n`
      + `Warmly,\nResident Experiences\n181 Fremont`;
    const subject = live.length === 1 ? `Cancelled: ${live[0].Title}, ${fmt(live[0].Date)}` : `Cancelled: ${live[0].Title}`;
    const sent = await openBccDraft(subject, body, emails, { title: "Tell everyone signed up?", noneLabel: "No note" });
    toast(sent ? "Off the calendar. Send the note and nobody shows up to an empty room."
      : "Off the calendar. Nobody has been told; a call or a word at the desk closes the loop.");
    return true;
  }

  async function cancelEvent() {
    const row = editing && editing.row; if (!row) return;
    const st = stem(row);
    const signUps = rsvps.some(x => x.event_key === st);
    const ok = await dialog(`Cancel ${row.Title}?`,
      signUps ? `${esc(fmt(row.Date))}. The date leaves the calendar, its RSVPs stay held, and nothing is sent unless you open the note offered next.`
        : `${esc(fmt(row.Date))}. The date leaves the calendar. Nobody is signed up, so there is nobody to notify.`,
      [{ label: "Cancel this date", kind: "primary", value: true }, { label: "Keep it on", kind: "quiet", value: null }]);
    if (!ok) return;
    api("/api/events/" + encodeURIComponent(row.id), { method: "PATCH", body: JSON.stringify({ Status: "Unpublished" }) })
      .then(async upd => {
        Object.assign(row, upd);
        renderAll();
        if (status.publish) api("/api/publish", { method: "POST" }).catch(() => {});
        // The note is offered, never forced: nothing sends itself anywhere,
        // and a quiet re-timing deserves the choice of saying nothing yet.
        const emails = rsvperEmails(new Set([st]));
        if (emails.length) {
          const body = `Hello,\n\nWith our apologies, ${row.Title} on ${fmt(row.Date)} is cancelled.\n\n`
            + `If you added it to your calendar, kindly remove that entry. If you subscribe to the calendar, it disappears on its own.\n\n`
            + `Warmly,\nResident Experiences\n181 Fremont`;
          const sent = await openBccDraft(`Cancelled: ${row.Title}, ${fmt(row.Date)}`, body, emails,
            { title: "Tell everyone signed up?", noneLabel: "No note" });
          toast(sent ? "Cancelled. Send the note and nobody shows up to an empty room."
            : "Cancelled and pulled from the calendar. Nobody has been told; to offer the note again, publish the date back and cancel once more.");
        } else {
          toast(signUps ? "Cancelled and pulled from the calendar. Those signed up have no email on file; a call closes the loop."
            : "Cancelled and pulled from the calendar.");
        }
        go("events");
      })
      .catch(e => toast(e.message, "warn"));
  }

  // A change made on someone's behalf deserves a word to them. No mail service
  // exists in this stack by design, so the word travels the same way the code
  // cards do: a pre-written email opens from the operator's own mailbox.
  function notifyRsvp(r, kind, extra) {
    if (!r.email) {
      toast(`No email on file for ${r.name}${r.unit ? " · " + r.unit : ""}. A call or a word at the desk closes the loop.`);
      return;
    }
    const when = fmt(r.event_date);
    const what = r.rsvp_type === "guest"
      ? (r.count === 1 ? "1 outside guest" : `${r.count} outside guests`)
      : (r.count === 1 ? "a party of 1" : `a party of ${r.count}`);
    let line;
    if (kind === "cancel") line = `As requested, we have taken you off the list for ${r.event_title} on ${when}. If plans change again, you are always welcome back while there is room.`;
    else if (kind === "confirm") line = `Good news: room opened up for ${r.event_title} on ${when}, and your spot is confirmed, ${what}.`;
    else if (kind === "moved") line = `As requested, your RSVP has moved: it now stands for ${r.event_title} on ${when}, ${what}${r.status === "Waitlist" ? ", currently on the waitlist" : ""}. It was for ${extra}.`;
    else line = `As requested, your RSVP for ${r.event_title} on ${when} is updated: ${what}${r.status === "Waitlist" ? ", currently on the waitlist" : ""}.`;
    const kindWord = kind === "cancel" ? "cancellation" : kind === "confirm" ? "confirmation"
      : kind === "moved" ? "move" : "change";
    return openMail({
      to: r.email,
      subject: `Your RSVP for ${r.event_title}, ${when}`,
      body: `Hello ${r.name},\n\n${line}\n\nWarmly,\nResident Experiences\n181 Fremont`,
      title: `Tell ${r.name} about the ${kindWord}?`,
      text: `An email to their address on file (${esc(r.email)}), from your own mailbox. The site never messages residents in the app; email is the only channel.`,
      noneLabel: "No note",
    });
  }

  function patchRsvp(id, body, after) {
    api("/api/rsvps/" + id, { method: "PATCH", body: JSON.stringify(body) })
      .then(u => {
        const row = rsvps.find(x => String(x.id) === String(u.id));
        if (row) Object.assign(row, { status: u.status, count: u.count, names: u.names, brings_cat: u.brings_cat || "", brings: u.brings || "" });
        rsvpCache = null;
        renderDash(); renderEvents();
        if (after) after(row);
      })
      .catch(e => toast(e.message, "warn"));
  }

  // The add card doubles as the RSVP editor, the same pattern as residents and
  // reservations: Edit on a row fills it with the person held fixed, and the
  // event select means a slip of the hand at booking time is two clicks to fix.
  let editingRsvp = null;
  function exitRsvpEdit() {
    editingRsvp = null;
    $("#ar-person").disabled = false;
    $("#ar-head").style.display = "none";
    const sb = document.querySelector("[data-savearsvp]");
    if (sb) sb.textContent = "Save RSVP";
    $("#ar-names").value = "";
    $("#ar-cat").value = ""; $("#ar-brings").value = "";
    $("#ar-card").style.display = "none";
  }

  // The dish fields show only for a potluck event, read from the event row
  // the moment the Event choice changes, so the card asks for a dish exactly
  // when the resident site would.
  function arIsPotluck() {
    const key = $("#ar-event").value;
    const e = events.find(x => stem(x) === key);
    return !!(e && (e.Potluck === true || e.Potluck === "True"));
  }
  function syncArDish() {
    const on = arIsPotluck();
    $("#ar-dish").style.display = on ? "" : "none";
    if (!on) { $("#ar-cat").value = ""; $("#ar-brings").value = ""; }
  }
  function arDish() {
    if (!arIsPotluck()) return {};
    const brings = $("#ar-brings").value.trim().slice(0, 80);
    return { brings_cat: brings ? $("#ar-cat").value : "", brings };
  }
  document.addEventListener("change", ev => { if (ev.target.id === "ar-event") syncArDish(); });

  function openAddRsvp() {
    const card = $("#ar-card");
    if (editingRsvp) exitRsvpEdit();
    else if (card.style.display !== "none") { card.style.display = "none"; return; }
    const people = residents.filter(p => p.status === "Active")
      .sort((a, b) => (a.unit + a.name).localeCompare(b.unit + b.name, undefined, { numeric: true }));
    $("#ar-person").innerHTML = people.map(p => `<option value="${p.id}">${esc(p.label)}</option>`).join("");
    const t = today();
    const evs = events.filter(e => e.Status === "Live" && e.Date >= t && e.RSVP && e.RSVP !== "None" && e.RSVP !== "Partner email")
      .sort((a, b) => (a.Date + a.Start24).localeCompare(b.Date + b.Start24));
    $("#ar-event").innerHTML = evs.map(e => `<option value="${esc(stem(e))}">${esc(fmt(e.Date))} · ${esc(e.Title)}${e.RSVP === "Guest count" ? " (outside guests)" : ""}</option>`).join("");
    if (!people.length || !evs.length) { toast("Needs at least one active person and one live upcoming event.", "warn"); return; }
    syncArDish();
    card.style.display = "";
  }

  function openRsvpEdit(row) {
    exitRsvpEdit();
    openAddRsvp();
    if ($("#ar-card").style.display === "none") return;
    editingRsvp = row;
    $("#ar-person").value = String(row.resident_id);
    $("#ar-person").disabled = true;
    if (![...$("#ar-event").options].some(o => o.value === row.event_key)) {
      $("#ar-event").insertAdjacentHTML("afterbegin",
        `<option value="${esc(row.event_key)}">${esc(fmt(row.event_date))} · ${esc(row.event_title)} (current)</option>`);
    }
    $("#ar-event").value = row.event_key;
    $("#ar-count").value = String(Math.min(6, Math.max(1, row.count)));
    $("#ar-names").value = row.names || "";
    syncArDish();
    $("#ar-cat").value = row.brings_cat || "";
    $("#ar-brings").value = row.brings || "";
    $("#ar-head").style.display = "";
    $("#ar-head").textContent = `Editing ${row.name}'s RSVP · now ${row.event_title}, ${fmt(row.event_date)}`;
    const sb = document.querySelector("[data-savearsvp]");
    if (sb) sb.textContent = "Save Changes";
    $("#ar-card").scrollIntoView({ behavior: "smooth", block: "start" });
  }

  async function saveRsvpEdit() {
    const row = editingRsvp; if (!row) return;
    const newKey = $("#ar-event").value;
    const count = Number($("#ar-count").value);
    const names = $("#ar-names").value.trim();
    if (newKey === row.event_key) {
      patchRsvp(row.id, { count, names, ...arDish() }, updated => {
        exitRsvpEdit();
        toast("Updated. A note to the resident is opening; send it so the change is in writing.");
        if (updated) notifyRsvp(updated, "update");
      });
      return;
    }
    // A move books the new event first, so its own capacity and waitlist rules
    // give the honest answer; only then is the old seat released.
    try {
      const d = await api("/api/rsvps", { method: "POST",
        body: JSON.stringify({ resident_id: row.resident_id, event_key: newKey, count, names, ...arDish() }) });
      await api("/api/rsvps/" + row.id, { method: "PATCH", body: JSON.stringify({ status: "Cancelled" }) });
      rsvps = rsvps.filter(x => String(x.id) !== String(row.id) && String(x.id) !== String(d.rsvp.id));
      rsvps.push(d.rsvp);
      rsvpCache = null; renderDash(); renderEvents();
      const oldWhat = `${row.event_title} on ${fmt(row.event_date)}`;
      exitRsvpEdit();
      toast(d.rsvp.status === "Waitlist"
        ? `Moved. ${d.rsvp.name} is on the new event's waitlist: it is full or others are ahead in line.`
        : `Moved. ${d.rsvp.name} is confirmed on the new event.`);
      if (d.rsvp.email) notifyRsvp(d.rsvp, "moved", oldWhat);
    } catch (e) { toast(e.message, "warn"); }
  }

  function saveAddRsvp() {
    const body = {
      resident_id: Number($("#ar-person").value),
      event_key: $("#ar-event").value,
      count: Number($("#ar-count").value),
      names: $("#ar-names").value.trim(),
      ...arDish(),
    };
    api("/api/rsvps", { method: "POST", body: JSON.stringify(body) })
      .then(d => {
        const i = rsvps.findIndex(x => String(x.id) === String(d.rsvp.id));
        if (i >= 0) rsvps[i] = d.rsvp; else rsvps.push(d.rsvp);
        rsvpCache = null;
        renderDash(); renderEvents();
        $("#ar-names").value = ""; $("#ar-cat").value = ""; $("#ar-brings").value = "";
        $("#ar-card").style.display = "none";
        toast(d.rsvp.status === "Waitlist"
          ? `Saved. ${d.rsvp.name} is on the waitlist: the event is full or others are ahead in line.`
          : `Saved. ${d.rsvp.name} is confirmed.`);
      })
      .catch(e => toast(e.message, "warn"));
  }

  function rsvpForGroup(g) {
    const keys = new Set(g.upcoming.map(stem));
    let heads = 0, wait = 0;
    for (const s of rsvpSummary()) if (keys.has(s.key)) { heads += s.heads; wait += s.waitHeads; }
    return { heads, wait };
  }

  let pastRsvpsOpen = false;
  // Party lists stay open across re-renders: at the door on an event night,
  // every Arrived tap redraws the section, and a card that folded itself shut
  // after each guest would be unusable.
  const openRsvpDetails = new Set();
  // The attendance control: one tap marks the whole party in, a second tap
  // asks for the true number (0 clears). Waitlisted parties hold no seats,
  // so they carry no button.
  const arriveBtn = r => r.status === "Waitlist" ? "" :
    `<button class="mini${r.arrived == null ? " ghost" : ""}" data-rarrive="${r.id}"
      title="${r.arrived == null ? "Check the party in at the door; a partial count is fine" : "Tap to adjust the count or the door note"}">${
      r.arrived == null ? "Check in" : `&#10003; ${r.arrived} of ${r.count} in`}</button>`;

  // The door dialog: whole party in one tap, a partial count when only some
  // arrived, and a margin note for the row ("third is parking the car").
  async function checkInFlow(row) {
    const res = await dialog(`Check in ${row.name}`,
      `${esc(row.event_title)} &middot; ${row.count === 1 ? "party of 1" : `party of ${row.count}`}. A partial count is fine; come back and adjust as the rest arrive.`,
      [
        { label: row.count === 1 ? `${row.name.split(" ")[0]} is here` : `All ${row.count} are here`, kind: "primary", value: "all" },
        { label: "Save the number below", value: "save" },
        ...(row.arrived != null ? [{ label: "Clear the check-in", value: "clear" }] : []),
        { label: "Not now", kind: "quiet", value: null },
      ],
      [
        { id: "n", label: "How many are in", value: String(row.arrived == null ? row.count : row.arrived), type: "number" },
        { id: "note", label: "Door note, optional", value: row.door_note || "", placeholder: "Two of three here; the third is parking" },
      ]);
    if (!res || !res.value) return;
    const body = { door_note: String(res.fields.note || "").trim() };
    if (res.value === "all") body.arrived = row.count;
    else if (res.value === "clear") body.arrived = null;
    else {
      const n = Math.round(Number(res.fields.n));
      if (!Number.isFinite(n) || n < 0 || n > 6) { toast("A number from 0 to 6.", "warn"); return; }
      body.arrived = n === 0 ? null : n;
    }
    api("/api/rsvps/" + row.id, { method: "PATCH", body: JSON.stringify(body) })
      .then(u => { row.arrived = u.arrived; row.arrived_at = u.arrived_at; row.door_note = u.door_note; rsvpCache = null; renderRsvps(); })
      .catch(e => toast(e.message, "warn"));
  }
  // A resident-hosted private event (a Spaces booking with a guest list) rides
  // the same chronological door list as the house events, wearing a quiet
  // Resident hosted chip so the two never read as one program. Its detail is
  // the full guest toolset, the same panel Spaces shows.
  function hostedRow(b) {
    const k = "bk:" + b.id;
    const openNow = openRsvpDetails.has(k);
    return `<div class="srow" style="cursor:pointer" data-rsvpkey="${k}"><span class="rchev${openNow ? " open" : ""}">&rsaquo;</span><span class="slab">${esc(fmt(b.date))}</span>
      <span class="sgrow" style="font-size:15px;color:var(--ink)">${esc(b.event_name)} <span class="badge2 ext">Resident hosted</span></span>
      <span class="sval">${b.guest_parties || 0} ${(b.guest_parties || 0) === 1 ? "party" : "parties"} &middot; ${b.guest_arrived || 0} in</span></div>
      <div class="card" data-rsvpdetail="${k}" style="${openNow ? "" : "display:none;"}margin:4px 0 10px">
      <div style="font-size:13px;color:var(--ink-soft)">${esc(b.space)}${b.host ? " &middot; hosted by " + esc(b.host) : ""} &middot; outside guests, kept apart from resident figures</div>
      ${guestSection(b)}
      </div>`;
  }
  function renderRsvps() {
    const box = $("#rsvplist"); if (!box) return;
    const { upcoming: sums, past } = rsvpSummaries();
    const t2 = today();
    // A booking tied to a calendar event folds into that event's row: one
    // occasion, one entry, residents on top and outside guests beneath. The
    // standalone Resident hosted row remains for untied reservations, and for
    // a tied one whose event has no RSVPs yet to merge into.
    const tiedByKey = new Map();
    for (const b of bookings) if (b.event_key) tiedByKey.set(b.event_key, b);
    const sumKeys = new Set(sums.map(s => s.key));
    const hosted = bookings.filter(b => b.event_name && b.date >= t2 && !(b.event_key && sumKeys.has(b.event_key)));
    if (!sums.length && !past.length && !hosted.length) {
      box.innerHTML = '<div class="nodata">Nothing yet. Figures begin with the first RSVP made on the site.</div>';
      return;
    }
    const ev = key => events.find(e => stem(e) === key);
    let html = sums.length || hosted.length ? "" : '<div class="nodata">Nothing ahead. Figures begin with the next RSVP made on the site.</div>';
    const items = [];
    for (const b of hosted) items.push({ date: b.date, html: hostedRow(b) });
    for (const s of sums) items.push({ date: s.date, html: null, s });
    items.sort((a, b) => a.date.localeCompare(b.date));
    html += items.map(it => it.html !== null ? it.html : (s => {
      const e = ev(s.key);
      const cap = e && e.Capacity ? ` of ${e.Capacity}` : "";
      const what = s.type === "guest" ? `${s.heads} outside guests` : `${s.heads}${cap} ${s.type === "paid" ? "seats" : "going"}${s.roleHeads ? ` &middot; incl. ${s.roleHeads} staff` : ""}`;
      const bk = tiedByKey.get(s.key);
      const guestTail = bk ? ` &middot; ${bk.guest_heads || 0} outside guest${(bk.guest_heads || 0) === 1 ? "" : "s"}` : "";
      const wait = s.waitHeads ? ` &middot; ${s.waitHeads} waitlisted` : "";
      const units = new Set(s.rows.map(r => r.unit).filter(Boolean));
      const dupUnit = units.size < s.rows.filter(r => r.unit).length;
      return `<div class="srow" style="cursor:pointer" data-rsvpkey="${esc(s.key)}"><span class="rchev${openRsvpDetails.has(s.key) ? " open" : ""}">&rsaquo;</span><span class="slab">${esc(fmt(s.date))}</span>
        <span class="sgrow" style="font-size:15px;color:var(--ink)">${esc(s.title)}${dupUnit ? ' <span class="flagmany" title="One unit holds more than one RSVP for this event">unit twice</span>' : ""}</span>
        <span class="sval">${what}${wait}${guestTail}</span></div>
        <div class="card" data-rsvpdetail="${esc(s.key)}" style="${openRsvpDetails.has(s.key) ? "" : "display:none;"}margin:4px 0 10px">
        <div style="display:flex;justify-content:flex-end;margin-bottom:6px"><button class="mini ghost" data-rsvpprint="${esc(s.key)}" title="The check-in sheet: names, parties, tick boxes">Print check-in list</button></div>
        ${s.rows.map(r => `<div class="srow"><span class="slab">${esc(r.unit || "Role")} &middot; ${esc(r.name)}</span>
          <span class="sgrow" style="font-size:14px;color:var(--ink-soft)">${r.status === "Waitlist" ? "Waitlist" : (s.type === "guest" ? `${r.count} guest${r.count === 1 ? "" : "s"}` : `party of ${r.count}`)}${r.names ? ` &middot; ${esc(r.names)}` : ""}${r.brings ? ` &middot; <b style="color:var(--ink)">bringing ${esc(r.brings_cat ? r.brings_cat + ": " : "")}${esc(r.brings)}</b>` : ""}${r.door_note ? ` &middot; <em>${esc(r.door_note)}</em>` : ""}</span>
          <span class="sval" style="font-size:12px;color:var(--stone)" title="Created ${esc((r.created || "").slice(0, 10))}${r.updated_by ? `; last change by ${esc(r.updated_by)}` : ""}">${esc(((r.updated || r.created) || "").slice(0, 10))}${r.updated_by ? ` &middot; ${esc(r.updated_by === "resident" ? "resident" : r.updated_by.split("@")[0])}` : ""}</span>
          <span class="eact">
          ${arriveBtn(r)}
          ${r.status === "Waitlist" ? `<button class="mini" data-wconfirm="${r.id}" title="Give this party the freed seats, then let them know">Confirm seats</button>` : ""}
          <button class="mini ghost" data-redit="${r.id}" title="Change the party, the names, or move it to another event">Edit</button>
          <button class="mini ghost" data-rcancel="${r.id}" title="Take them off the list; you choose whether a note goes">Cancel</button>
          </span></div>`).join("")}
        ${bk ? `<div style="font-size:13px;color:var(--ink-soft);margin-top:16px"><strong>Outside guests</strong> &middot; ${esc(bk.space)} &middot; registered by invitation, kept apart from resident figures</div>${guestSection(bk)}` : ""}
        </div>`;
    })(it.s)).join("");
    // Passed events keep their lists, folded at the foot: who held seats is the
    // survey and thank-you audience, and Email guests opens the BCC draft.
    if (past.length) {
      html += `<div class="srow" style="cursor:pointer" data-pastchev>
        <span class="sgrow" style="color:var(--stone)">Past events &middot; ${past.length}</span>
        <span class="sval" style="color:var(--stone)">${pastRsvpsOpen ? "Hide" : "Show"}</span></div>
      <div id="pastrsvps" style="${pastRsvpsOpen ? "" : "display:none"}">
        ${past.map(s => {
          const staffTail = s.roleHeads ? ` &middot; +${s.roleHeads} staff` : "";
          // A tied reservation keeps its outside guests beside the residents
          // after the date too: the archive holds both doors of the evening.
          const pbk = tiedByKey.get(s.key);
          const guestTail = pbk ? ` &middot; ${pbk.guest_heads || 0} outside guest${(pbk.guest_heads || 0) === 1 ? "" : "s"}${pbk.guest_arrived ? `, ${pbk.guest_arrived} arrived` : ""}` : "";
          const went = (s.arrivedMarks ? `${s.resArrivedHeads} of ${s.resHeads} arrived${staffTail}`
            : s.type === "guest" ? `${s.heads} outside guests` : `${s.resHeads} confirmed${staffTail}`) + guestTail;
          const wait = s.waitParties ? ` &middot; ${s.waitParties} stayed waitlisted` : "";
          const mails = new Set(s.rows.filter(r => r.status !== "Waitlist" && r.email).map(r => r.email.toLowerCase()));
          const dark = s.rows.filter(r => r.status !== "Waitlist" && !r.email).length;
          return `<div class="srow" style="cursor:pointer" data-rsvpkey="${esc(s.key)}"><span class="rchev${openRsvpDetails.has(s.key) ? " open" : ""}">&rsaquo;</span><span class="slab">${esc(fmt(s.date))}</span>
            <span class="sgrow" style="font-size:15px;color:var(--ink)">${esc(s.title)}</span>
            <span class="sval">${went}${wait}</span></div>
            <div class="card" data-rsvpdetail="${esc(s.key)}" style="${openRsvpDetails.has(s.key) ? "" : "display:none;"}margin:4px 0 10px">
            <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-bottom:10px">
              ${mails.size ? `<button class="mini" data-pastmail="${esc(s.key)}" title="A BCC draft to everyone who held seats, for the thank-you or the survey">Email guests &middot; ${mails.size}</button>` : ""}
              ${dark ? `<span class="hint" style="margin:0">${dark} ${dark === 1 ? "party has" : "parties have"} no email on file.</span>` : ""}
            </div>
            ${s.rows.map(r => `<div class="srow"><span class="slab">${esc(r.unit || "Role")} &middot; ${esc(r.name)}</span>
              <span class="sgrow" style="font-size:14px;color:var(--ink-soft)">${r.status === "Waitlist" ? "Waitlisted" : (s.type === "guest" ? `${r.count} guest${r.count === 1 ? "" : "s"}` : `party of ${r.count}`)}${r.names ? ` &middot; ${esc(r.names)}` : ""}${r.brings ? ` &middot; <b style="color:var(--ink)">bringing ${esc(r.brings_cat ? r.brings_cat + ": " : "")}${esc(r.brings)}</b>` : ""}${r.door_note ? ` &middot; <em>${esc(r.door_note)}</em>` : ""}</span>
              <span class="sval" style="font-size:12px;color:var(--stone)" title="${r.updated_by ? `Last change by ${esc(r.updated_by)}, ${esc((r.updated || "").slice(0, 10))}` : ""}">${esc(r.email || "no email")}${r.updated_by ? ` &middot; ${esc(r.updated_by === "resident" ? "resident" : r.updated_by.split("@")[0])}` : ""}</span>
              <span class="eact">${arriveBtn(r)}</span></div>`).join("")}
            ${pbk ? `<div style="font-size:13px;color:var(--ink-soft);margin-top:16px"><strong>Outside guests</strong> &middot; ${esc(pbk.space)} &middot; registered by invitation, kept apart from resident figures</div>${guestSection(pbk, true)}` : ""}
            </div>`;
        }).join("")}
      </div>`;
    }
    box.innerHTML = html;
  }
  // The check-in sheet for a calendar event's RSVPs: the residents' side of
  // the door, the same paper the private guest list prints, boxes and all.
  function printRsvpList(key) {
    const all = rsvpSummaries();
    const sm = all.upcoming.find(x => x.key === key) || all.past.find(x => x.key === key);
    if (!sm) return;
    const conf = sm.rows.filter(r => r.status !== "Waitlist");
    const wait = sm.rows.filter(r => r.status === "Waitlist");
    const row = (r, i, pre) => `<tr><td><span class="box"></span></td><td class="n">${pre || ""}${i + 1}</td>
      <td>${esc(r.name)}${r.unit ? ` &middot; ${esc(r.unit)}` : ""}</td>
      <td>${sm.type === "guest" ? `${r.count} outside guest${r.count === 1 ? "" : "s"}` : `party of ${r.count}`}</td>
      <td class="note">${esc(r.names || "")}${r.brings ? `${r.names ? " · " : ""}bringing ${esc(r.brings_cat ? r.brings_cat + ": " : "")}${esc(r.brings)}` : ""}</td></tr>`;
    const heads = conf.reduce((a, r) => a + r.count, 0);
    const w = window.open("", "_blank");
    w.document.write(`<!DOCTYPE html><html><head><title>${esc(sm.title)}</title><style>
      body{font-family:Georgia,serif;color:#16161a;margin:40px;font-size:14px}
      h1{font-size:22px;margin:0 0 2px} .sub{color:#55555f;margin:0 0 6px}
      .meta{font-size:12px;color:#7a7266;margin-bottom:20px}
      table{width:100%;border-collapse:collapse}
      th{text-align:left;font-size:11px;letter-spacing:.1em;text-transform:uppercase;color:#7a7266;padding:6px 8px;border-bottom:2px solid #16161a}
      td{padding:8px;border-bottom:1px solid #ddd6cb}
      .box{display:inline-block;width:14px;height:14px;border:1.5px solid #16161a}
      .n{color:#7a7266;width:34px} .note{color:#7a7266;font-style:italic}
      @media print{ body{margin:16px} }
    </style></head><body>
    <h1>${esc(sm.title)} &middot; RSVP Check-In</h1>
    <p class="sub">${esc(fmt(sm.date))}</p>
    <p class="meta">${conf.length} ${conf.length === 1 ? "party" : "parties"}, ${heads} expected &middot; printed ${new Date().toLocaleString([], { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" })}</p>
    <table><tr><th></th><th>#</th><th>Name</th><th>Party</th><th>With</th></tr>
    ${conf.map((r, i) => row(r, i)).join("")}
    </table>
    ${wait.length ? `<h1 style="font-size:16px;margin-top:26px">Waitlist &middot; seated only if room opens</h1>
    <table><tr><th></th><th>#</th><th>Name</th><th>Party</th><th>With</th></tr>
    ${wait.map((r, i) => row(r, i, "W")).join("")}
    </table>` : ""}
    </body></html>`);
    w.document.close();
    w.focus();
    w.print();
  }

  function emailPastGuests(key) {
    const s = rsvpSummaries().past.find(x => x.key === key);
    if (!s) return;
    const emails = [...new Set(s.rows.filter(r => r.status !== "Waitlist" && r.email).map(r => r.email.toLowerCase()))];
    if (!emails.length) { toast("Nobody who held seats has an email on file.", "warn"); return; }
    openBccDraft(`${s.title} at 181 Fremont`,
      `Hello,\n\nThank you for joining us for ${s.title}. We would love to hear how it was for you.\n\n\nWarmly,\nResident Experiences\n181 Fremont`,
      emails);
  }

  // ---------------------------------------------------------------- residents
  function renderResidents() {
    const box = $("#reslist"); if (!box) return;
    const roles = residents.filter(r => r.kind === "role");
    const people = residents.filter(r => r.kind !== "role");
    const byUnit = new Map();
    for (const p of people) {
      if (!byUnit.has(p.unit)) byUnit.set(p.unit, []);
      byUnit.get(p.unit).push(p);
    }
    const units = [...byUnit.keys()].sort((a, b) => a.localeCompare(b, undefined, { numeric: true }));
    const active = people.filter(p => p.status === "Active" && !p.expired);
    $("#rescount").textContent = `${people.length} people across ${units.length} units, ${active.length} with working codes, plus ${roles.length} role account${roles.length === 1 ? "" : "s"}.`;

    const pill = p => p.status !== "Active" ? '<span class="pill archived">Disabled</span>'
      : p.expired ? '<span class="pill unpublished">Ended</span>'
      : p.ends ? `<span class="pill draft">Ends ${esc(p.ends)}</span>`
      : '<span class="pill live">Active</span>';
    // Four buttons, no more: the ones the desk reaches for at 10 pm (code by
    // email or on paper, a rotate), and Edit, which opens everything else
    // (end dates, standing, disable, delete) in the card above, one deliberate
    // step away from the row. Every row carries the same four controls, so the
    // columns line up; an unusable one just shades itself.
    const mailBtn = p => p.email && p.status === "Active"
      ? `<button class="mini" data-mailcode="${p.id}" title="A ready-written email with the code, from your own mailbox">Email code</button>`
      : `<span class="mini off" title="${p.status !== "Active" || p.expired ? "Available once the code is active again" : "No email on file. Edit adds one."}">Email code</span>`;
    const printBtn = p => p.status === "Active" && !p.expired
      ? `<button class="mini ghost" data-printone="${p.id}" title="Prints just this card, for the lobby printer">Print</button>`
      : `<span class="mini off" title="Available once the code is active again">Print</span>`;
    const row = p => `<div class="rrow${p.status !== "Active" || p.expired ? " off" : ""}">
      <span class="rname">${esc(p.name)}${p.email ? `<em>${esc(p.email)}</em>` : ""}</span>
      <span><span class="rcode">${esc(p.code)}</span></span>
      <span class="rpills">${pill(p)}${p.tenure === "tenant" ? '<span class="pill tenant">Tenant</span>' : ""}</span>
      <span class="eact">
        ${mailBtn(p)}
        ${printBtn(p)}
        <button class="mini" data-rotate="${p.id}" title="A fresh code; the old one stops working everywhere">Rotate</button>
        <button class="mini ghost" data-resedit="${p.id}" title="Name, email, unit, tenant, end date, disable, delete">Edit</button>
      </span></div>`;
    // Unit cards fold. A search narrows to the households that match and opens
    // them; with nothing typed, cards keep whatever open state they were left
    // in, role accounts leading and open by default.
    const q = resFilter.trim().toLowerCase();
    const matches = p => !q || `${p.name} ${p.email} ${p.unit} ${p.label}`.toLowerCase().includes(q);
    const card = (head, rows, cls, key) => {
      if (q && !rows.some(matches)) return "";
      const open = q || openUnits.has(key);
      return `<div class="ucard${open ? " open" : ""}">
        <div class="uhead${cls ? " " + cls : ""}" data-uchev="${esc(key)}"><span class="chev">&#8250;</span>${head}<span class="ucount">${rows.length}</span></div>
        <div class="ubody">${rows.map(row).join("")}</div></div>`;
    };

    // Role accounts always lead, in their own dress, so staff never reads as a unit.
    let html = "";
    if (roles.length) html += card("Role accounts", roles, "role", "__roles");
    html += units.map(u => {
      const rows = byUnit.get(u);
      const activeCodes = rows.filter(p => p.status === "Active" && !p.expired).length;
      const flag = activeCodes > 4 ? ` <span class="flagmany" title="More than four working codes on one unit is worth a look">${activeCodes} codes</span>` : "";
      return card(`Unit ${esc(u)}${flag}`, rows, "", u);
    }).join("");
    if (!people.length && !roles.length) html = '<div class="nodata" style="padding:20px">Nobody yet. Add people above, or paste the whole building at once.</div>';
    else if (q && !html) html = `<div class="nodata" style="padding:20px">Nobody matches &ldquo;${esc(resFilter.trim())}&rdquo;.</div>`;
    box.innerHTML = html;
  }

  async function loadResidents() {
    try { const d = await api("/api/residents"); residents = d.residents; } catch (e) {
      residents = [];
      renderResidents();
      $("#rescount").textContent = "Could not load residents: " + e.message;
      return;
    }
    renderResidents();
  }

  async function addResident() {
    const isRole = $("#r-role").checked;
    const body = {
      kind: isRole ? "role" : "resident",
      unit: $("#r-unit").value.trim(), name: $("#r-name").value.trim(),
      email: $("#r-email").value.trim(), ends: $("#r-ends").value,
      tenure: $("#r-tenure").value,
    };
    try {
      const d = await api("/api/residents", { method: "POST", body: JSON.stringify(body) });
      residents.push(...d.residents); renderResidents();
      exitResEdit();
      toast(`Added ${d.residents[0].label}. Their code: ${d.residents[0].code}`);
    } catch (e) { toast(e.message, "warn"); }
  }

  // One key per person, the same shape the server matches on: unit + name,
  // case and whitespace ignored.
  const resKey = (unit, name) => `${String(unit || "").trim().toUpperCase()}|${String(name || "").trim().toLowerCase().replace(/\s+/g, " ")}`;

  // ------------------------------------------- the BuildingLink table, read
  // Leo refreshes the roster by copying the whole Search Unit Profiles table
  // out of BuildingLink and pasting it as is. Those rows are tab-separated:
  // Unit # | Company/Family Name | Contact Name | Email | dates. This turns
  // them into the "unit, name, email, owner or tenant" lines the sync reads,
  // the same reading the September roster was built from, so every name
  // lands on the row it already has:
  //   - "Unit 55A" / "Suite 54A" -> 55A / 54A; a surname BuildingLink glues
  //     onto the unit ("Unit 57ASy") is dropped; Bldg Mgmt and (Vacant) skip.
  //   - Contact Name splits on "/"; "(s)" marks where the unit's tenant block
  //     begins, and everyone from there to the end is a tenant.
  //   - "Declarant Jay Paul Company" is the Jay Paul Company row; a name that
  //     is only the start of a longer one in the same unit ("Bob / Bob Pryt")
  //     is noise; a doubled last word ("Sung Sung") folds.
  //   - Emails: ";" joins the emails inside a block and a bare space divides
  //     the owner block's from the tenant block's. Inside a block they pair
  //     with names in order when the counts agree, and by name otherwise;
  //     a name that nothing fits keeps a blank, never a stranger's email.
  //   - A name one letter off from the roster's spelling in the same unit
  //     (Wai Min / Wai Man) takes the roster's spelling, so a typo in
  //     BuildingLink never makes a second person.
  function blIsTable(text) {
    return text.split("\n").some(l => /^\s*(Unit|Suite)\s+\d+/i.test(l) && l.split("\t").length >= 3);
  }
  // Given names and nicknames decide first, since a household shares its
  // surname: anna.reyes@ is Anna's, not the first Reyes's. Then the
  // surname, then a given name's first three letters. At every step an email
  // that fits two people goes to neither.
  const blWords = name => name.toLowerCase().replace(/[()]/g, " ").split(/[\s-]+/).filter(Boolean);
  const blGiven = (name, email) => {
    const local = email.split("@")[0].toLowerCase();
    return blWords(name).slice(0, -1).some(t => t.length >= 4
      ? local.includes(t) || (t.length >= 5 && local.includes(t.slice(0, 5))) : t.length === 3 && local.startsWith(t));
  };
  const blFamily = (name, email) => {
    const t = blWords(name).pop() || "", local = email.split("@")[0].toLowerCase();
    return t.length >= 4 && (local.includes(t) || (t.length >= 5 && local.includes(t.slice(0, 5))));
  };
  const blStarts = (name, email) => blWords(name).slice(0, -1).some(t => t.length >= 4 && email.toLowerCase().startsWith(t.slice(0, 3)));
  function blAssign(names, emails) {
    if (emails.length === names.length) return emails.slice();
    const out = names.map(() => ""), used = new Set();
    for (const fits of [blGiven, blFamily, blStarts]) {
      for (const e of emails) {
        if (used.has(e)) continue;
        const who = names.map((n, i) => i).filter(i => !out[i] && fits(names[i], e));
        if (who.length === 1) { out[who[0]] = e; used.add(e); }
      }
    }
    return out;
  }
  function blOneOff(a, b) {
    // Levenshtein distance of at most one: an insertion, a deletion, or a swap of a letter.
    a = a.toLowerCase(); b = b.toLowerCase();
    if (a === b) return true;
    if (Math.abs(a.length - b.length) > 1) return false;
    let i = 0, j = 0, edits = 0;
    while (i < a.length && j < b.length) {
      if (a[i] === b[j]) { i++; j++; continue; }
      if (++edits > 1) return false;
      if (a.length > b.length) i++; else if (b.length > a.length) j++; else { i++; j++; }
    }
    return edits + (a.length - i) + (b.length - j) <= 1;
  }
  // The people in one unit's Contact Name cell: [{n, tenant}].
  function blNames(contact, unit) {
    let names = [], tenantFrom = -1;
    contact.split("/").map(s => s.trim()).forEach((n, i) => {
      if (n.startsWith("(s)")) { n = n.slice(3).trim(); if (tenantFrom < 0) tenantFrom = i; }
      n = n.replace(/^Declarant\s+/, "").replace(/[,\s]+/g, " ").replace(/\b(\w+) \1$/, "$1").trim();
      names.push({ n, tenant: tenantFrom >= 0 && i >= tenantFrom });
    });
    names = names.filter(x => x.n && !/^\(?vacant\)?$|^management$/i.test(x.n)
      && !names.some(o => o.n !== x.n && o.n.toLowerCase().startsWith(x.n.toLowerCase() + " ")));
    // the roster's own spelling wins over a one-letter slip in BuildingLink
    const here = residents.filter(r => r.kind !== "role" && (r.unit || "").toUpperCase() === unit);
    for (const x of names) {
      if (here.some(r => r.name === x.n)) continue;
      const twin = here.find(r => blOneOff(r.name, x.n));
      if (twin) x.n = twin.name;
    }
    return names;
  }
  function blToLines(text) {
    const lines = [];
    for (const line of text.replace(/\r/g, "").split("\n")) {
      const cells = line.split("\t");
      if (cells.length < 3) continue;
      const m = cells[0].match(/^\s*(?:Unit|Suite)\s+(\d+)\s*([A-Za-z])?/);
      if (!m) continue;
      const unit = (m[1] + (m[2] || "")).toUpperCase();
      const contact = cells[2].trim();
      if (!contact || /^\(vacant\)$/i.test(contact) || /^management$/i.test(contact)) continue;
      const names = blNames(contact, unit);
      const em = (cells[3] || "").trim();
      const blocks = em ? em.split(/(?<=[^;\s])\s+(?=\S)/).map(b => b.split(";").map(e => e.trim()).filter(Boolean)) : [];
      const owners = names.filter(x => !x.tenant), tenants = names.filter(x => x.tenant);
      let oe, te;
      if (tenants.length && blocks.length >= 2) { oe = blocks[0]; te = blocks.slice(1).flat(); }
      else { oe = blocks.flat(); te = []; if (tenants.length && !owners.length) { te = oe; oe = []; } }
      const emap = new Map();
      blAssign(owners.map(x => x.n), oe).forEach((e, i) => emap.set(owners[i].n, e));
      blAssign(tenants.map(x => x.n), te).forEach((e, i) => emap.set(tenants[i].n, e));
      for (const x of names) lines.push(`${unit}, ${x.n}, ${emap.get(x.n) || ""}${x.tenant ? ", tenant" : ""}`);
    }
    return lines.join("\n");
  }

  async function addBulk() {
    let bulk = $("#r-bulk").value;
    if (!bulk.trim()) { toast("Paste at least one line first: the BuildingLink table, or unit, name, email.", "warn"); return; }
    if (blIsTable(bulk)) {
      // The roster as it stands right now, so the spelling pass and the
      // departures list judge against the truth, not a list loaded hours ago.
      try { await loadResidents(); } catch (e) {}
      bulk = blToLines(bulk);
      if (!bulk) { toast("That looks like the BuildingLink table, but no unit rows were found in it.", "warn"); return; }
    }
    // The paste, parsed the way the server parses it, so the report can say
    // who in the system did NOT appear in it (departure candidates).
    const pasteKeys = new Set();
    for (const line of bulk.split("\n")) {
      const parts = line.split(",");
      if (parts.length >= 2 && parts[0].trim() && parts[1].trim()) pasteKeys.add(resKey(parts[0], parts[1]));
    }
    try {
      const d = await api("/api/residents", { method: "POST", body: JSON.stringify({ bulk }) });
      residents.push(...d.residents);
      // Skipped duplicates may still have gained an email or standing; swap
      // the freshened rows in so the list tells the truth without a reload.
      for (const u of d.updated || []) {
        const i = residents.findIndex(r => r.id === u.id);
        if (i >= 0) residents[i] = u;
      }
      renderResidents();
      $("#r-bulk").value = "";
      exitResEdit();
      const bits = [];
      bits.push(d.residents.length ? `Added ${d.residents.length} new ${d.residents.length === 1 ? "person" : "people"}; codes are in the list.` : "Nobody new to add.");
      if (d.skipped) bits.push(`Skipped ${d.skipped} already listed; their codes are untouched.`);
      if ((d.updated || []).length) bits.push(`Filled blanks on ${d.updated.length} existing ${d.updated.length === 1 ? "row" : "rows"} from the paste.`);
      if (d.disabled) bits.push(`${d.disabled} of the skipped ${d.disabled === 1 ? "is" : "are"} disabled; Edit restores anyone who is back.`);
      toast(bits.join(" "));
      renderBulkReport(d, pasteKeys);
    } catch (e) { toast(e.message, "warn"); }
  }

  // The reconciliation report after a bulk sync: who was added, whose blanks
  // were filled, and who sits in the system but was absent from the paste.
  // Nothing is ever removed automatically; the absent list is a shortlist for
  // the human verbs, Disable (keeps history) or Delete (typos and test rows).
  function renderBulkReport(d, pasteKeys) {
    const box = $("#bulk-report"); if (!box) return;
    const nameLine = p => `<div class="srow"><span class="slab">${esc(p.unit || "Role")} &middot; ${esc(p.name)}</span>
      <span class="sgrow" style="font-size:13px;color:var(--ink-soft)">${esc(p.email || "no email")}</span></div>`;
    const absent = pasteKeys.size
      ? residents.filter(p => p.kind !== "role" && p.status === "Active" && !pasteKeys.has(resKey(p.unit, p.name)))
      : [];
    const disabledMatches = residents.filter(p => p.status === "Disabled" && pasteKeys.has(resKey(p.unit, p.name)));
    const sec = (head, body) => body ? `<div style="margin-top:14px"><div style="font-size:10.5px;letter-spacing:.14em;text-transform:uppercase;color:var(--stone);font-weight:600;margin-bottom:6px">${head}</div>${body}</div>` : "";
    box.innerHTML = `<div style="display:flex;align-items:baseline;gap:12px;flex-wrap:wrap">
      <strong>The sync, reconciled</strong>
      <span class="hint" style="margin:0">Codes of everyone already listed are untouched. Nobody is removed by a paste; the lists below are for your eyes and your verbs.</span>
      <button class="mini ghost" data-bulkreportclose style="margin-left:auto">Close</button></div>`
      + sec(`Added &middot; ${d.residents.length}`, d.residents.map(nameLine).join("") || "")
      + sec(`Blanks filled from the paste &middot; ${(d.updated || []).length}`, (d.updated || []).map(nameLine).join("") || "")
      + sec(`In the paste but disabled here &middot; ${disabledMatches.length}`,
          disabledMatches.length ? disabledMatches.map(nameLine).join("") + '<div class="hint">Back in the building? Edit their row and Restore; their old code returns with them.</div>' : "")
      + sec(`In the system but not in this paste &middot; ${absent.length}`,
          absent.length ? absent.map(nameLine).join("") + '<div class="hint">Moved out? Disable from their row, which signs them out everywhere and keeps their history. Role accounts are never listed here.</div>'
            : '<div class="hint">Everyone active matches the paste; nothing to review.</div>');
    box.style.display = "";
    box.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }

/*__ADMIN_ROSTER__*/
  // Folding and finding. openUnits remembers which cards are open across
  // re-renders; the find box overrides it while a search is typed.
  let openUnits = new Set(["__roles"]);
  let resFilter = "";
  document.addEventListener("click", ev => {
    const h = ev.target.closest("[data-uchev]");
    if (!h || ev.target.closest("button,a,.mini")) return;
    const cardEl = h.closest(".ucard");
    cardEl.classList.toggle("open");
    if (cardEl.classList.contains("open")) openUnits.add(h.dataset.uchev);
    else openUnits.delete(h.dataset.uchev);
  });
  document.addEventListener("input", ev => {
    if (ev.target.id === "r-find") { resFilter = ev.target.value; renderResidents(); }
  });

  // ------------------------------------------------------- resident edit mode
  // The add-person card doubles as the editor: Edit on a row fills it, the
  // buttons swap, and the rarely-used levers (disable, delete) live here,
  // one deliberate step off the row.
  let editingResId = null;
  // Both cards fold away until called for: Add a Person and the bulk paste
  // each open from their own button, and Edit on a row opens the person card
  // filled, the same shape the Spaces screen keeps.
  function showResCard() {
    $("#res-card").style.display = "";
    $("#res-open").style.display = "none";
    $("#res-bulkopen").style.display = "none";
    $("#res-bulk").style.display = "none";
  }
  function enterResEdit(p) {
    editingResId = p.id;
    showResCard();
    $("#r-unit").value = p.unit || ""; $("#r-name").value = p.name || "";
    $("#r-email").value = p.email || ""; $("#r-ends").value = p.ends || "";
    $("#r-tenure").value = p.tenure || "";
    $("#res-formhead").style.display = "";
    $("#res-formhead").textContent = `Editing ${p.label} · added ${(p.created || "").slice(0, 10)}`;
    document.querySelector("[data-addres]").style.display = "none";
    $("#res-rolecheck").style.display = "none";
    document.querySelector("[data-saveres]").style.display = "";
    const t = document.querySelector("[data-edittoggle]");
    t.style.display = ""; t.textContent = p.status === "Active" ? "Disable" : "Restore";
    document.querySelector("[data-editdelete]").style.display = "";
    $("#res-formhead").closest(".card").scrollIntoView({ behavior: "smooth", block: "start" });
  }
  // ------------------------------------------------------------ change log
  // The roster's paper trail, read from /api/residents/history whenever the
  // Settings screen opens or the Residents shortcut is pressed. Find narrows
  // by person, unit, action, or who; Print takes whatever is showing.
  let changeLog = [], changeLogLoaded = false;
  const LOG_FIELD = { name: "Name", unit: "Unit", email: "Email", ends: "Access ends", tenure: "Standing", status: "Status" };
  const logWhen = t => new Date(t).toLocaleString([], { month: "short", day: "numeric", year: "numeric", hour: "numeric", minute: "2-digit" });
  function logChangeLines(h) {
    if (!h.changes) return "";
    return Object.entries(h.changes).map(([f, [o, n]]) =>
      h.action.startsWith("Added")
        ? (n ? `${LOG_FIELD[f] || f}: <b>${esc(n)}</b>` : "")
        : `${LOG_FIELD[f] || f}: ${o ? esc(o) : "<i>blank</i>"} &rarr; <b>${n ? esc(n) : "<i>blank</i>"}</b>`
    ).filter(Boolean).join(" &middot; ");
  }
  function logRows(filter) {
    const q = (filter || "").trim().toLowerCase();
    return q ? changeLog.filter(h => `${h.label} ${h.action} ${h.who} ${logChangeLines(h)}`.toLowerCase().includes(q)) : changeLog;
  }
  function renderChangeLog() {
    const box = $("#set-log"); if (!box) return;
    const rows = logRows($("#log-find").value);
    $("#log-count").textContent = changeLog.length
      ? (rows.length === changeLog.length ? `${changeLog.length} change${changeLog.length === 1 ? "" : "s"}` : `${rows.length} of ${changeLog.length}`)
      : "";
    box.innerHTML = rows.length ? rows.map(h => `<div class="lrow">
      <div class="lwhen">${esc(logWhen(h.at))}<span class="lwho">${esc(h.who || "")}</span></div>
      <div><span class="lact">${esc(h.action)}</span><span class="lwhom">${esc(h.label)}</span>${h.changes ? `<div class="lch">${logChangeLines(h)}</div>` : ""}</div>
    </div>`).join("")
      : `<div class="hint" style="margin:0">${changeLog.length ? "Nothing matches." : "Nothing yet. The first change to the roster starts the log."}</div>`;
  }
  async function loadChangeLog() {
    try { changeLog = (await api("/api/residents/history")).log || []; changeLogLoaded = true; }
    catch (e) { changeLog = []; }
    renderChangeLog();
  }
  function printChangeLog() {
    const rows = logRows($("#log-find").value);
    if (!rows.length) { toast("Nothing to print yet.", "warn"); return; }
    const q = $("#log-find").value.trim();
    const w = window.open("", "_blank");
    w.document.write(`<!DOCTYPE html><html><head><title>Roster change log</title><style>
      body{font-family:Georgia,serif;color:#16161a;margin:40px;font-size:13px}
      h1{font-size:22px;margin:0 0 2px} .meta{font-size:12px;color:#7a7266;margin-bottom:20px}
      table{width:100%;border-collapse:collapse}
      th{text-align:left;font-size:11px;letter-spacing:.1em;text-transform:uppercase;color:#7a7266;padding:6px 8px;border-bottom:2px solid #16161a}
      td{padding:7px 8px;border-bottom:1px solid #ddd6cb;vertical-align:top}
      .w{white-space:nowrap;color:#55555f} .who{color:#7a7266;font-size:11.5px} .a{font-size:11px;letter-spacing:.08em;text-transform:uppercase}
      @media print{ body{margin:16px} }
    </style></head><body>
    <h1>Residents &middot; Change log</h1>
    <p class="meta">${rows.length} change${rows.length === 1 ? "" : "s"}${q ? ` matching &ldquo;${esc(q)}&rdquo;` : ""} &middot; newest first &middot; printed ${new Date().toLocaleString([], { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" })}</p>
    <table><tr><th>When</th><th>By</th><th>Action</th><th>Person</th><th>What changed</th></tr>
    ${rows.map(h => `<tr><td class="w">${esc(logWhen(h.at))}</td><td class="who">${esc(h.who || "")}</td><td class="a">${esc(h.action)}</td><td>${esc(h.label)}</td><td>${logChangeLines(h)}</td></tr>`).join("")}
    </table></body></html>`);
    w.document.close();
    w.focus();
    w.print();
  }
  document.addEventListener("input", ev => { if (ev.target.id === "log-find") renderChangeLog(); });
  document.addEventListener("change", ev => { if (ev.target.id === "s-inst" && ev.target.checked) { loadChangeLog(); loadFeedHits(); loadTeam(); } });

  // --------------------------------------------------- calendar subscriptions
  // Counts of calendar apps returning for each feed, by app family. The one
  // question it answers: is anyone's calendar still asking?
  const FEED_NAME = { calendar: "Resident Events", my: "My RSVPs (personal)", board: "Board Meetings" };
  function agoText(iso) {
    if (!iso) return "never";
    const mins = Math.max(0, Math.round((Date.now() - new Date(iso).getTime()) / 60000));
    if (mins < 2) return "just now";
    if (mins < 90) return `${mins} minutes ago`;
    if (mins < 36 * 60) return `${Math.round(mins / 60)} hours ago`;
    return `${Math.round(mins / 1440)} days ago`;
  }
  async function loadFeedHits() {
    const box = $("#set-feeds"); if (!box) return;
    let d;
    try { d = await api("/api/feeds"); } catch (e) { box.innerHTML = `<div class="hint" style="margin:0">${esc(e.message)}</div>`; return; }
    const rows = d.rows || [];
    if (!rows.length) { box.innerHTML = '<div class="hint" style="margin:0">Nothing yet. The count begins with the next calendar app that comes back for a feed.</div>'; return; }
    box.innerHTML = Object.keys(FEED_NAME).filter(f => rows.some(r => r.feed === f)).map(f => `
      <div style="font-size:10.5px;letter-spacing:.14em;text-transform:uppercase;color:var(--stone);font-weight:600;margin:14px 0 4px">${FEED_NAME[f]}</div>
      ${rows.filter(r => r.feed === f).map(r => `<div class="lrow">
        <div class="lwhen"><span class="lwhom">${esc(r.agent)}</span></div>
        <div>last asked <b style="color:var(--ink);font-weight:500">${esc(agoText(r.last))}</b><div class="lch">${r.today} today &middot; ${r.total} in fourteen days</div></div>
      </div>`).join("")}`).join("");
  }


  // ------------------------------------------------------------------ the team
  // Who is staff, kept by the owners (Settings, Team). Until the list is
  // started the screen holds a draft and nothing changes; from then on every
  // change saves as it is made and the server tells the Cloudflare lock.
  let tm = null, tmDraft = null;
  const TM_ROLE = { owner: "Owner", staff: "Staff", desk: "Front desk" };
  const TM_WHY = { lock: "on the Cloudflare lock today", seen: "has made changes here", desk: "the front desk address" };
  const TM_FIELD = { email: "Email", role: "Role", name: "Name", inventory_reports: "Inventory reports", spare_key: "Spare key" };
  const tmGuess = e => String(e).split("@")[0].replace(/[._-]+/g, " ").trim().replace(/\b[a-z]/g, c => c.toUpperCase());
  const tmSel = (attr, v) => `<select class="inp tmsel" ${attr} aria-label="Role">${Object.keys(TM_ROLE).map(r =>
    `<option value="${r}"${r === v ? " selected" : ""}>${TM_ROLE[r]}</option>`).join("")}</select>`;
  const tmList = l => l.map(e => `<b>${esc(e)}</b>`).join(", ");

  function tmRow(p, mine) {
    return `<div class="tmrow">
      <div><input class="tmname" data-tmname="${esc(p.email)}" value="${esc(p.name || "")}" placeholder="Name" autocapitalize="words" autocomplete="off" aria-label="Name">
        <span class="tmmail">${esc(p.email)}</span></div>
      <div>${mine ? `<span class="tmfixed">${TM_ROLE[p.role] || esc(p.role)}</span><span class="tmyou">you</span>` : tmSel(`data-tmrole="${esc(p.email)}"`, p.role)}</div>
      <div class="tmact">${mine ? "" : `<button class="mini ghost" data-tm="remove|${esc(p.email)}">Remove</button>`}</div>
    </div>`;
  }
  function tmCfLine() {
    const c = tm.cf || {};
    if (!c.set) return `<div class="tmnote">The Cloudflare lock does not follow this list yet. The list decides who is staff either way; but until the lock is connected (once, in DEPLOY.md under The team list), a new person must also be added to the lock in Cloudflare before they can sign in, and a removed person still reaches the sign-in page and then finds nothing.</div>`;
    if (!c.ok) return `<div class="tmnote warn">The Cloudflare lock could not be read or updated: ${esc(c.error || "no reason given")}. This list is in force on the site either way. <button class="mini" data-tm="sync">Try again</button></div>`;
    if (c.extra.length || c.missing.length) return `<div class="tmnote warn">The Cloudflare lock is out of step with this list.${c.extra.length ? ` It still admits ${tmList(c.extra)}.` : ""}${c.missing.length ? ` It does not yet admit ${tmList(c.missing)}.` : ""} <button class="mini" data-tm="sync">Bring it in step</button></div>`;
    return `<div class="tmnote">The Cloudflare lock is in step with this list.</div>`;
  }
  function tmLogLines(h) {
    if (!h.changes) return "";
    return Object.entries(h.changes).map(([f, [o, n]]) => {
      const say = v => f === "role" ? (TM_ROLE[v] || v) : v;
      if (o && n) return `${TM_FIELD[f] || f}: ${esc(say(o))} &rarr; <b>${esc(say(n))}</b>`;
      return `${TM_FIELD[f] || f}: <b>${esc(say(n || o))}</b>`;
    }).join(" &middot; ");
  }
  function renderTeam() {
    const box = $("#set-team"); if (!box || !tm) return;
    const keep = {}; ["tm-name", "tm-email", "tm-role"].forEach(id => { const el = $("#" + id); if (el) keep[id] = el.value; });
    const add = `<div class="tmadd">
        <input class="inp" id="tm-name" placeholder="Name" autocapitalize="words" autocomplete="off">
        <input class="inp" id="tm-email" type="email" inputmode="email" placeholder="Email" autocapitalize="none" autocomplete="off" spellcheck="false">
        ${tmSel('id="tm-role"', "staff")}
        <button class="mini" data-tm="add">Add person</button>
      </div>`;
    let html = "";
    if (!tm.on) {
      const listed = new Set(tmDraft.map(p => p.email));
      const sug = (tm.suggest || []).filter(s => !listed.has(s.email));
      html = `<div class="tmnote" style="margin:0 0 14px">The list has not been started. Today, everyone the Cloudflare lock admits is staff. Build the list here, then start it: from that moment only the people on it can use the staff side.</div>`
        + tmDraft.map(p => tmRow(p, p.email === tm.me)).join("") + add
        + (sug.length ? `<div class="tmh">Others you may want</div>` + sug.map(s => `<div class="tmsug"><b>${esc(s.name)}</b><span class="why">${esc(s.email)} &middot; ${TM_WHY[s.from] || ""}</span><button class="mini ghost" data-tm="sug|${esc(s.email)}">Add to the list</button></div>`).join("") : "")
        + (tmDraft.filter(p => p.role === "owner").length < 2 ? `<div class="tmnote warn">One owner so far. Name a second, so the site never waits on one person. An owner reads the text of resident messages.</div>` : "")
        + `<div style="margin-top:16px;display:flex;gap:12px;align-items:center;flex-wrap:wrap"><button class="btn" data-tm="start">Start using this list</button><span class="hint" style="margin:0">${tmDraft.length} ${tmDraft.length === 1 ? "person" : "people"}. Nothing changes until you press this.</span></div>`;
    } else {
      const spare = (tm.spare || []);
      html = tm.team.map(p => tmRow(p, p.email === tm.me)).join("") + add
        + (tm.team.filter(p => p.role === "owner").length < 2 ? `<div class="tmnote warn">One owner on the list. Name a second, so the site never waits on one person. An owner reads the text of resident messages.</div>` : "")
        + tmCfLine()
        + (spare.length ? `<div class="tmh">Spare keys</div><div class="hint" style="margin:0 0 6px">Addresses set in Cloudflare that open the site as owner even if this list were lost. Retire one when its holder moves on.</div>`
            + spare.map(s => `<div class="tmsug"><b>${esc(s.email)}</b><span class="why">${s.retired ? "retired" : s.email === tm.me ? "in use &middot; the key you are signed in with" : "in use"}</span>${s.email === tm.me ? "" : `<button class="mini ghost" data-tm="${s.retired ? "unretire" : "retire"}|${esc(s.email)}">${s.retired ? "Restore" : "Retire"}</button>`}</div>`).join("") : "")
        + ((tm.log || []).length ? `<div class="tmh">Recent changes</div>` + tm.log.map(h => `<div class="lrow">
            <div class="lwhen">${esc(logWhen(h.at))}<span class="lwho">${esc(h.who || "")}</span></div>
            <div><span class="lact">${esc(h.action)}</span><span class="lwhom">${esc(h.label)}</span>${h.changes ? `<div class="lch">${tmLogLines(h)}</div>` : ""}</div>
          </div>`).join("") : "");
    }
    box.innerHTML = html;
    Object.keys(keep).forEach(id => { const el = $("#" + id); if (el && keep[id]) el.value = keep[id]; });
  }
  async function loadTeam() {
    const box = $("#set-team"); if (!box || role !== "owner") return;
    try { tm = await api("/api/team"); }
    catch (e) { box.innerHTML = `<div class="hint" style="margin:0">${esc(e.message)}</div>`; return; }
    if (!tm.on && !tmDraft) tmDraft = [{ email: tm.me, name: tmGuess(tm.me), role: "owner" }];
    renderTeam();
  }
  async function tmPost(body, clear) {
    try {
      tm = await api("/api/team", { method: "POST", body: JSON.stringify(body) });
      if (clear) ["tm-name", "tm-email", "tm-role"].forEach(id => { const el = $("#" + id); if (el) el.value = id === "tm-role" ? "staff" : ""; });
      if (tm.on) tmDraft = null;
      renderTeam();
      if (tm.note) toast(tm.note);
      return true;
    } catch (e) { toast(e.message, "warn"); renderTeam(); return false; }
  }
  function tmAdd() {
    const name = $("#tm-name").value.trim(), email = $("#tm-email").value.trim().toLowerCase(), r = $("#tm-role").value;
    if (!name) { toast("Give the person a name.", "warn"); $("#tm-name").focus(); return; }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) { toast("That is not an email address.", "warn"); $("#tm-email").focus(); return; }
    if (tm.on) { tmPost({ action: "add", name, email, role: r }, true); return; }
    if (tmDraft.some(p => p.email === email)) { toast("That address is already on the list.", "warn"); return; }
    tmDraft.push({ email, name, role: r });
    $("#tm-name").value = ""; $("#tm-email").value = ""; $("#tm-role").value = "staff"; renderTeam();
  }
  document.addEventListener("click", ev => {
    const b = ev.target.closest("[data-tm]"); if (!b || !tm) return;
    const [verb, arg] = b.dataset.tm.split("|");
    if (verb === "add") tmAdd();
    else if (verb === "sug") { const s = (tm.suggest || []).find(x => x.email === arg); if (s && !tm.on) { tmDraft.push({ email: s.email, name: s.name, role: s.role }); renderTeam(); } }
    else if (verb === "start") {
      const owners = tmDraft.filter(p => p.role === "owner").length;
      if (!confirm(`Start the list with ${tmDraft.length} ${tmDraft.length === 1 ? "person" : "people"}? From this moment only they can use the staff side.${owners < 2 ? " There is one owner; name a second soon." : ""}`)) return;
      tmPost({ action: "start", people: tmDraft });
    }
    else if (verb === "remove") {
      if (!tm.on) { tmDraft = tmDraft.filter(p => p.email !== arg); renderTeam(); return; }
      const p = tm.team.find(x => x.email === arg); if (!p) return;
      if (confirm(`Remove ${p.name || p.email}? They are shut out on their next click, and their address leaves the inventory report list.`)) tmPost({ action: "remove", email: arg });
    }
    else if (verb === "retire" || verb === "unretire") {
      if (verb === "retire" && !confirm(`Retire the spare key ${arg}? That address will no longer open the site by itself.`)) return;
      tmPost({ action: "retire", email: arg, off: verb === "retire" });
    }
    else if (verb === "sync") tmPost({ action: "sync" });
  });
  document.addEventListener("change", ev => {
    const t = ev.target; if (!tm || !t.dataset) return;
    const email = t.dataset.tmrole || t.dataset.tmname; if (!email) return;
    const patch = t.dataset.tmrole ? { role: t.value } : { name: t.value.trim() };
    if (!tm.on) { const p = tmDraft.find(x => x.email === email); if (p) Object.assign(p, patch); renderTeam(); return; }
    tmPost(Object.assign({ action: "set", email }, patch));
  });
  document.addEventListener("keydown", ev => { if (ev.key === "Enter" && (ev.target.id === "tm-name" || ev.target.id === "tm-email")) { ev.preventDefault(); tmAdd(); } });

  function exitResEdit() {
    editingResId = null;
    ["r-unit", "r-name", "r-email", "r-ends", "r-tenure"].forEach(id => { $("#" + id).value = ""; });
    $("#r-role").checked = false;
    $("#res-formhead").style.display = "none";
    document.querySelector("[data-addres]").style.display = "";
    $("#res-rolecheck").style.display = "";
    $("#res-card").style.display = "none";
    $("#res-bulk").style.display = "none";
    $("#res-open").style.display = "";
    $("#res-bulkopen").style.display = "";
    ["[data-saveres]", "[data-edittoggle]", "[data-editdelete]"]
      .forEach(s => { document.querySelector(s).style.display = "none"; });
  }
  async function saveResEdit() {
    if (!editingResId) return;
    const name = $("#r-name").value.trim();
    if (!name) { toast("A name is needed.", "warn"); return; }
    await patchResident(editingResId, {
      name, unit: $("#r-unit").value.trim(), email: $("#r-email").value.trim(),
      ends: $("#r-ends").value, tenure: $("#r-tenure").value,
    }, u => `Saved ${u.label}.`);
    exitResEdit();
  }

  async function patchResident(id, body, note) {
    try {
      const upd = await api("/api/residents/" + id, { method: "PATCH", body: JSON.stringify(body) });
      const i = residents.findIndex(r => String(r.id) === String(id));
      if (i >= 0) residents[i] = upd;
      renderResidents();
      if (note) toast(note(upd));
    } catch (e) { toast(e.message, "warn"); }
  }

  // With no argument, every active card at once; with one person, just their
  // card, for the lobby printer when the original walked off the desk.
  // Code cards print onto Avery 5371 stock (letter sheet, ten 3.5 x 2 inch
  // business cards, two columns by five rows: columns at 0.75in and 4.25in,
  // rows every 2in from 0.5in). Every cell is placed at Avery's own position
  // on a zero-margin page, so the print lands on the die-cut cards; no drawn
  // borders, since the cut edge is the border. Print at 100% ("Actual size",
  // margins None) or the geometry shifts. On screen the cells show a dashed
  // outline for a sanity look that never prints.
  async function printCards(only) {
    let list = only ? [only] : residents.filter(p => p.status === "Active" && !p.expired);
    if (!list.length) { toast("Nobody to print for yet.", "warn"); return; }
    // The developer's units (rows named for Jay Paul) hold codes like anyone
    // else, but nobody collects their cards; printing all offers to leave
    // them out, out loud rather than silently.
    if (!only) {
      const dev = list.filter(p => (p.name || "").toLowerCase().includes("jay paul"));
      if (dev.length) {
        const v = await dialog("Include the developer's units?",
          `${dev.length} ${dev.length === 1 ? "row belongs" : "rows belong"} to Jay Paul Company. Their codes stay valid either way; this only decides whether cards are printed for them.`,
          [{ label: `Print without them (${list.length - dev.length} cards)`, kind: "primary", value: "skip" },
           { label: `Print all ${list.length}`, value: "all" },
           { label: "Never mind", kind: "quiet", value: null }]);
        if (!v) return;
        if (v === "skip") list = list.filter(p => !dev.includes(p));
      }
    }
    const card = (p, i) => {
      const col = i % 2, row = Math.floor(i / 2) % 5;
      return `<div class="pc" style="left:${col ? "4.25" : "0.75"}in;top:${(0.5 + row * 2).toFixed(1)}in">
        <div class="pc-h">181 Fremont<span>Resident Events</span></div>
        <div class="pc-n">${esc(p.name)}${p.unit ? ` &middot; Unit ${esc(p.unit)}` : ""}</div>
        <div class="pc-c">${esc(p.code)}</div>
        <div class="pc-s">181residents.com &middot; enter this code once at RSVP.<br>Lost? The front desk has a fresh one.</div>
      </div>`;
    };
    const sheets = [];
    for (let s = 0; s < list.length; s += 10) {
      sheets.push(`<div class="sheet">${list.slice(s, s + 10).map((p, i) => card(p, i)).join("")}</div>`);
    }
    const w = window.open("", "_blank");
    w.document.write(`<!DOCTYPE html><html><head><title>181 Fremont resident code cards &middot; Avery 5371</title><style>
      @page{size:letter;margin:0}
      html,body{margin:0;padding:0}
      body{font-family:'Hanken Grotesk',-apple-system,sans-serif;color:#16161a}
      .sheet{position:relative;width:8.5in;height:11in;overflow:hidden;page-break-after:always}
      .sheet:last-child{page-break-after:auto}
      .pc{position:absolute;width:3.5in;height:2in;box-sizing:border-box;padding:0.13in 0.22in;overflow:hidden}
      .pc-h{font-size:14px;letter-spacing:.16em;text-transform:uppercase;white-space:nowrap}
      .pc-h span{display:block;font-size:9px;letter-spacing:.22em;color:#7a7266;margin-top:2px}
      .pc-n{font-size:17.5px;font-weight:600;margin-top:6px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
      .pc-c{font-family:ui-monospace,Menlo,monospace;font-size:33px;letter-spacing:.05em;margin:3px 0 4px;color:#c41f26;white-space:nowrap}
      .pc-s{font-size:11px;color:#55555f;line-height:1.38}
      @media screen{body{background:#eee}.sheet{margin:10px auto;background:#fff;box-shadow:0 1px 6px rgba(0,0,0,.2)}.pc{outline:1px dashed #b9afa1}}
    </style></head><body>${sheets.join("")}
    <script>window.print()<\/script></body></html>`);
    w.document.close();
  }

  // ---------------------------------------------------------------- pages
  // Standalone pages from the Pages builder. The builder decides words and
  // order; the publisher pours blocks into the fixed house template. The
  // lifecycle mirrors events exactly: Publish is the only road onto the site,
  // Unpublish holds content with the link falling back to the calendar,
  // Archive files an unpublished page away, Delete is for drafts alone, and a
  // published page edits as a working copy until Publish changes applies it.
  let pages = [], pgEditing = null, pgBlocks = [];

  const PG_KINDS = {
    text: "Text",
    feature: "Feature card",
    heading: "Section heading",
    fold: "Fold · opens and closes",
    bullets: "Bullet list",
    links: "Link rows",
    image: "Picture from the kit",
  };

  async function loadPages() {
    try { pages = (await api("/api/pages")).pages || []; } catch (e) { pages = []; }
    renderPages();
  }

  function pgUrl(p) { return `https://181residents.com/${p.slug}`; }

  function renderPages() {
    const box = $("#pglist"); if (!box) return;
    const act = pages.filter(p => p.status !== "Archived");
    const arch = pages.filter(p => p.status === "Archived");
    $("#pgcount").textContent = act.length
      ? `${act.length} page${act.length === 1 ? "" : "s"}. Residents reach a page by its link; publish puts it on the site at its address within a couple of minutes.`
      : "Nothing yet. A page is for the occasions bigger than one event; New Page starts one.";
    const pill = s => s === "Published" ? '<span class="pill live">Published</span>'
      : s === "Unpublished" ? '<span class="pill unpublished">Unpublished</span>'
      : s === "Archived" ? '<span class="pill archived">Archived</span>'
      : '<span class="pill draft">Draft</span>';
    const row = p => `<div class="erow pgrow" style="display:flex;align-items:center;gap:14px;flex-wrap:wrap">
      <div style="flex:1;min-width:220px">
        <div style="font-size:15.5px;color:var(--ink);font-weight:600">${esc(p.title)}${p.draft_json ? ' <span class="pill draft">draft pending</span>' : ""}</div>
        <div class="addr">181residents.com/${esc(p.slug)}${p.status !== "Published" ? " · not on the air" : ""}</div>
        <div style="font-size:12px;color:var(--stone)">${esc((p.updated || p.created || "").slice(0, 10))}${p.updated_by ? ` · ${esc(String(p.updated_by).split("@")[0])}` : ""}</div>
      </div>
      ${pill(p.status || "Draft")}
      <span class="eact">
        <button class="mini ghost" data-pgedit="${p.id}">${p.status === "Archived" ? "Open" : "Edit"}</button>
        <button class="mini ghost" data-pgcopylink="${p.id}" title="The page's address, for an event description or the email">Copy link</button>
        ${p.status === "Published" ? `<a class="mini ghost" href="/${esc(p.slug)}" target="_blank" rel="noopener">View</a>` : ""}
      </span></div>`;
    let html = act.map(row).join("") || "";
    if (arch.length) {
      html += `<div style="margin:26px 0 8px;font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--stone)">Archive · ${arch.length}</div>`
        + arch.map(row).join("");
    }
    box.innerHTML = html || '<div class="nodata">Nothing yet.</div>';
  }

  // One form card per block; typing updates the array in place (no re-render,
  // so focus never jumps), structural changes re-render the stack.
  function pgBlockForm(b, i) {
    const inp = (k, label, ph) => `<div class="field" style="margin:0 0 10px"><label class="fl">${label}</label>
      <input class="inp" data-pb="${i}|${k}" value="${esc(b[k] || "")}" placeholder="${ph || ""}"></div>`;
    const ta = (k, label, ph, rows) => `<div class="field" style="margin:0 0 10px"><label class="fl">${label}</label>
      <textarea class="inp" data-pb="${i}|${k}" rows="${rows || 3}" placeholder="${ph || ""}">${esc(b[k] || "")}</textarea></div>`;
    const rich = (k, label, ph) => `<div class="field" style="margin:0 0 10px"><label class="fl">${label}</label>
      <div class="fmtbar"><button type="button" class="mini" data-pfmt="strong" title="Bold"><strong>B</strong></button><button type="button" class="mini" data-pfmt="em" title="Italic"><em>I</em></button><button type="button" class="mini" data-pfmt="u" title="Underline"><u>U</u></button><button type="button" class="mini" data-pfmt="link" title="Turn the selected words into a link, or insert an address">Link</button><button type="button" class="mini" data-pfmt="ul" title="A bulleted list">&bull; List</button><button type="button" class="mini" data-pfmt="ol" title="A numbered list">1. List</button></div>
      <div class="inp desced" data-pb="${i}|${k}" data-rich contenteditable="true" data-ph="${esc(ph || "")}"></div></div>`;
    let fields = "";
    if (b.kind === "text") fields = rich("body", "Text", "Paragraphs show as written; a blank line starts a new one. Select words for bold, a link, or a list.");
    else if (b.kind === "feature") fields = inp("heading", "Heading", "Watch the air show from the Terrace")
      + inp("when", "The red line, when", "Friday, October 9 · Noon to 4:00 PM")
      + rich("body", "Body", "What we are doing, in a paragraph or two.");
    else if (b.kind === "heading") fields = inp("heading", "Heading", "Your Fleet Week cheat sheet")
      + inp("sub", "Small line under it, optional", "Tap a day to open it.");
    else if (b.kind === "fold") fields = inp("title", "Fold title", "Friday, October 9")
      + inp("ours", "Our red-dot line at the top, optional", "The Residents' Club · lemonade on the Terrace · noon to 4")
      + ta("lines", "Lines inside, one per row: time : what", "11:00 AM : Parade of Ships along the waterfront\n12:00 PM : Air show over the Bay until 4:00", 4);
    else if (b.kind === "bullets") fields = ta("lines", "One bullet per line", "San Francisco has hosted Fleet Week since 1981.", 3);
    else if (b.kind === "links") fields = ta("lines", "One per line: Title : https://link : small line (the link is optional)", "Marina Green : Free general admission\nOfficial site : https://fleetweeksf.org : Maps and tickets", 3);
    else if (b.kind === "image") {
      const stems = [...new Set(assets.filter(a => a.kind === "web-hero" && a.filename).map(a => a.stem))].sort();
      fields = `<div class="field" style="margin:0"><label class="fl">Which kit picture (web heroes with an uploaded file)</label>
        <select class="inp" data-pb="${i}|stem"><option value="">Pick one</option>
        ${stems.map(s => `<option value="${esc(s)}"${b.stem === s ? " selected" : ""}>${esc(s)}</option>`).join("")}</select></div>`;
    }
    return `<div class="pgblk">
      <div class="bh"><span class="k">${PG_KINDS[b.kind] || b.kind}</span><span class="sp"></span>
        <button data-pbmove="${i}|-1" title="Move up">&uarr;</button>
        <button data-pbmove="${i}|1" title="Move down">&darr;</button>
        <button data-pbdel="${i}" title="Remove this block">&times;</button></div>
      <div class="bb">${fields}</div></div>`;
  }

  function renderPgBlocks() {
    const box = $("#pgblocks"); if (!box) return;
    box.innerHTML = pgBlocks.map((b, i) => pgBlockForm(b, i)).join("")
      || '<div class="nodata" style="margin-bottom:4px">No blocks yet. Add the first one below; the page shows them top to bottom.</div>';
    // the rich bodies are laid in after the markup lands, the way the description is
    $$("[data-rich]", box).forEach(el => { const [i, k] = el.dataset.pb.split("|"); richSet(el, (pgBlocks[Number(i)] || {})[k] || ""); });
  }

  function readPageForm() {
    return {
      title: $("#pg-title").value.trim(),
      slug: $("#pg-slug").value.trim() || slugify($("#pg-title").value.trim()),
      eyebrow: $("#pg-eyebrow").value.trim(),
      lede: $("#pg-lede").value.trim(),
      blocks: pgBlocks,
    };
  }

  function pgRow() { return pages.find(p => p.id === pgEditing) || null; }

  function refreshPgActions() {
    const row = pgRow();
    const st = row ? row.status || "Draft" : "Draft";
    const hasDraft = !!(row && row.draft_json);
    $("#pg-pill").className = "pill " + (st === "Published" ? "live" : st.toLowerCase());
    $("#pg-pill").textContent = st + (hasDraft ? " · draft pending" : "");
    $("#pg-publish").textContent = st === "Published" ? (hasDraft ? "Publish changes" : "Unpublish") : "Publish";
    $("#pg-discard").style.display = hasDraft ? "" : "none";
    $("#pg-archive").disabled = st !== "Unpublished";
    $("#pg-delete").style.display = row && st === "Draft" ? "" : "none";
    $("#pg-view").style.display = st === "Published" && row ? "" : "none";
    if (row) $("#pg-view").href = "/" + row.slug;
    $("#pg-copy").style.display = row ? "" : "none";
    $("#pg-draftnote").style.display = hasDraft ? "" : "none";
    if (hasDraft) $("#pg-draftnote").innerHTML =
      "<strong>A saved draft is loaded below, and it is not on the resident site.</strong> "
      + "Residents still see the published version. <strong>Publish changes</strong> applies what you see; "
      + "<strong>Discard draft</strong> lets it go.";
    $("#pg-actions-note").textContent = !row
      ? "Publish puts it on the site at its address; Save draft keeps it here until it is ready."
      : st === "Published"
        ? (hasDraft ? "" : "Edits to a published page save as a draft first, then go out with Publish changes.")
        : st === "Unpublished"
          ? "Off the air with its content held; the link answers with the calendar. Publish puts it back; Archive files it away."
          : st === "Archived"
            ? "Filed away as a record. Publishing walks it back out."
            : "";
  }

  function openPageEditor(id) {
    pgEditing = id;
    const row = pgRow();
    // A page with a working copy opens showing the working copy; the page
    // itself, what residents see, stays untouched underneath.
    let src = row || { title: "", slug: "", eyebrow: "", lede: "", blocks: "[]" };
    if (row && row.draft_json) { try { src = { ...row, ...JSON.parse(row.draft_json) }; } catch (e) {} }
    $("#pg-title-h").textContent = row ? "Edit page" : "New page";
    $("#pg-sub").textContent = row ? `181residents.com/${row.slug}` : "Fill in the essentials; the address can still change until the first link goes out.";
    $("#pg-title").value = src.title || "";
    $("#pg-slug").value = src.slug || "";
    $("#pg-eyebrow").value = src.eyebrow || "";
    $("#pg-lede").value = src.lede || "";
    let blocks = src.blocks;
    if (typeof blocks === "string") { try { blocks = JSON.parse(blocks); } catch (e) { blocks = []; } }
    pgBlocks = Array.isArray(blocks) ? blocks.map(b => ({ ...b })) : [];
    renderPgBlocks();
    refreshPgActions();
    go("pageedit");
  }

  // The rebuild that makes a lifecycle change real on the static site.
  function pgRebuild(note) {
    if (!status.publish) return;
    api("/api/publish", { method: "POST" }).then(r => toast(note || r.note || "Publishing.")).catch(() => {});
  }

  async function pgSave(wantStatus) {
    const f = readPageForm();
    if (!f.title) { toast("Give the page a title.", "warn"); return; }
    if ((f.slug || "").length < 3) { toast("The address needs at least three characters.", "warn"); return; }
    const btns = $$("#pg-actions button"); btns.forEach(b => b.disabled = true);
    try {
      let row = pgRow();
      if (!row) {
        row = (await api("/api/pages", { method: "POST", body: JSON.stringify(f) })).page;
        pages.unshift(row); pgEditing = row.id;
      }
      const touchedSite = row.status === "Published" || wantStatus === "Published" || wantStatus === "Unpublished";
      const upd = (await api("/api/pages/" + row.id, { method: "PATCH",
        body: JSON.stringify({ ...f, status: wantStatus || row.status || "Draft" }) })).page;
      Object.assign(row, upd);
      renderPages(); refreshPgActions();
      $("#pg-sub").textContent = `181residents.com/${row.slug}`;
      if (touchedSite) {
        pgRebuild(wantStatus === "Unpublished"
          ? "Off the air in a couple of minutes; the content is held here."
          : "Saved. The page is live at its address in a couple of minutes.");
      } else {
        toast(upd.status === "Draft" ? "Saved as a draft. Nothing is on the resident site." : "Saved.");
      }
      if (wantStatus === "Archived") { toast("Archived. Publishing walks it back out."); go("pages"); }
    } catch (e) { toast(e.message, "warn"); }
    finally { btns.forEach(b => b.disabled = false); refreshPgActions(); }
  }

  async function pgSaveDraftClick() {
    const row = pgRow();
    if (row && row.status === "Published") {
      // The working copy: residents keep the published page until Publish changes.
      const f = readPageForm();
      try {
        const upd = (await api("/api/pages/" + row.id, { method: "PATCH", body: JSON.stringify({ __draft: f }) })).page;
        Object.assign(row, upd);
        toast("Draft saved. Residents see the published version until you publish the changes.");
      } catch (e) { toast(e.message, "warn"); }
      renderPages(); refreshPgActions();
      return;
    }
    pgSave(row ? row.status || "Draft" : "Draft");
  }

  function pgPublishClick() {
    const row = pgRow();
    if (row && row.status === "Published" && !row.draft_json) {
      dialog("Take this page off the air?",
        `181residents.com/${esc(row.slug)} stops answering (the link falls back to the calendar); the content is held here, ready to republish.`,
        [{ label: "Unpublish", kind: "primary", value: "yes" }, { label: "Keep it up", kind: "quiet", value: null }])
        .then(v => { if (v) pgSave("Unpublished"); });
      return;
    }
    pgSave("Published");
  }

  async function pgDiscardDraft() {
    const row = pgRow(); if (!row || !row.draft_json) return;
    const v = await dialog("Let the saved draft go?", "The editor returns to what residents see.",
      [{ label: "Discard it", kind: "primary", value: "yes" }, { label: "Keep working", kind: "quiet", value: null }]);
    if (!v) return;
    try {
      const upd = (await api("/api/pages/" + row.id, { method: "PATCH", body: JSON.stringify({ __draft: null }) })).page;
      Object.assign(row, upd);
      openPageEditor(row.id);
      toast("Draft discarded. This is what residents see.");
    } catch (e) { toast(e.message, "warn"); }
  }

  async function pgDelete() {
    const row = pgRow(); if (!row || (row.status || "Draft") !== "Draft") return;
    const v = await dialog(`Delete "${esc(row.title)}"?`, "Drafts only ever lived here; nothing residents saw is lost.",
      [{ label: "Delete the draft", kind: "primary", value: "yes" }, { label: "Keep it", kind: "quiet", value: null }]);
    if (!v) return;
    try {
      await api("/api/pages/" + row.id, { method: "DELETE" });
      pages = pages.filter(p => p.id !== row.id);
      pgEditing = null;
      renderPages();
      go("pages");
      toast("Deleted.");
    } catch (e) { toast(e.message, "warn"); }
  }

  // ---------------------------------------------------------------- inventory
  // Inventory, the first screen under Operations. Every tier counts (the desk does the
  // walking); the item list and the report recipients belong to staff and
  // owner, and the server refuses the desk's writes. Numbers autosave as they
  // are typed, so a hand-off or a sleeping phone loses nothing; Submit is the
  // only button that sends email. Mirrors functions/api/inventory.
  let inv = { areas: [], items: [], counts: [], recipients: null };
  let invCount = null;                       // the open count: {count, lines, notes}
  let invPending = { lines: {}, notes: {}, labels: {} }, invTimer = null, invSaving = false;
  let invScope = new Set();                  // the starter's picked areas; empty = everything
  let invEditItem = null, invAddTo = null;
  let meEmail = "";

  const invStaff = () => role !== "desk";
  const invName = e => { const s = String(e || "").split("@")[0].replace(/[._-]+/g, " ").trim(); return s ? s[0].toUpperCase() + s.slice(1) : "staff"; };
  const invQty = q => q == null ? "" : q === 0.5 ? "½" : (Math.abs(q - Math.round(q)) < 1e-9 ? String(Math.round(q)) : String(q));
  const invMin = it => it.minimum == null ? "" : invQty(it.minimum) + (it.unit ? " " + it.unit : "");
  const invLow = (it, q) => q != null && it.minimum != null && q <= it.minimum;
  const PT = { timeZone: "America/Los_Angeles" };
  const invWhen = iso => { if (!iso) return ""; const d = new Date(iso); return d.toLocaleDateString("en-US", { ...PT, weekday: "short", month: "short", day: "numeric" }) + " " + d.toLocaleTimeString("en-US", { ...PT, hour: "numeric", minute: "2-digit" }); };
  const invTime = iso => { if (!iso) return ""; return new Date(iso).toLocaleTimeString("en-US", { ...PT, hour: "numeric", minute: "2-digit" }); };
  const invDate = iso => { const d = new Date(iso); return { m: d.toLocaleDateString("en-US", { ...PT, month: "short" }), d: d.toLocaleDateString("en-US", { ...PT, day: "numeric" }), w: d.toLocaleDateString("en-US", { ...PT, weekday: "long" }) }; };
  const activeAreas = () => inv.areas.filter(a => a.active).sort((a, b) => a.ord - b.ord || a.id - b.id);
  const itemsIn = (aid, all) => inv.items.filter(i => i.area_id === aid && (all || i.active)).sort((a, b) => a.ord - b.ord || a.id - b.id);
  const invEditable = c => c.status === "Open" || (c.status === "Submitted" && !c.complete);

  async function loadInventory() {
    try { inv = await api("/api/inventory"); } catch (e) { inv = { areas: [], items: [], counts: [], recipients: null }; }
    renderOps(); renderInv(); renderInvItems();
  }

  // ---- the card at the top of Inventory: whatever the next step is, it is
  // the first thing on the screen and one press away. Three states: no item
  // list yet (load it here, no hunting for another screen), a count somebody
  // left (pick it up), or a clear floor (count everything, or pick areas).
  let invAnother = false;      // true once someone asks for a second count beside an open one
  function renderInvStart() {
    const box = $("#inv-start"); if (!box) return;
    const areas = activeAreas(), nItems = inv.items.filter(i => i.active).length;
    if (!inv.areas.length) {
      box.innerHTML = invStaff()
        ? `<h3>First, load the item list</h3>
           <p>Nothing can be counted until the list of items is here. It loads once, in walk order, and is yours to edit afterwards under The item list.</p>
           <button class="btn bigbtn" data-inv="seed|">Load the item list</button>`
        : `<h3>The item list is not loaded yet</h3>
           <p>A manager loads it once. After that, anyone on the team can start a count from this screen.</p>`;
      return;
    }
    const open = inv.counts.filter(invEditable);
    const chips = areas.map(a => `<span class="chip${invScope.has(a.id) ? " done" : ""}" data-inv="scope|${a.id}">${esc(a.name)}${a.floor ? ` <span style="opacity:.6">&middot; floor ${esc(a.floor)}</span>` : ""}</span>`).join("");
    const picked = invScope.size;
    const starter = `<div class="row"><button class="btn bigbtn" data-inv="start-all|">Count everything</button>
        <span style="color:var(--ink-soft)">The full walk: ${areas.length} area${areas.length === 1 ? "" : "s"}, ${nItems} items, in order.</span></div>
      <div class="or">Or count only some areas</div>
      <div class="chips" style="margin-bottom:${picked ? 12 : 0}px">${chips}</div>
      ${picked ? `<button class="btn" data-inv="start|">Count ${picked === 1 ? "this area" : `these ${picked} areas`}</button>` : ""}`;
    if (open.length && !invAnother) {
      const c = open[0], scope = c.scope_names.length ? c.scope_names.join(", ") : "the full walk";
      box.innerHTML = `<h3>A count is waiting to be finished</h3>
        <p>${esc(invDate(c.started).w)}&rsquo;s count of ${esc(scope)} stopped at ${c.counted} of ${c.total}, started by ${esc(invName(c.started_by))}. Anyone can pick it up; nothing already typed is lost.</p>
        <div class="row"><button class="btn bigbtn" data-inv="open|${c.id}">Pick this up</button>
        <button class="mini ghost" data-inv="another|">Start a separate count instead</button></div>`;
      return;
    }
    box.innerHTML = `<h3>Start a count</h3>
      <p>${open.length ? "A count is already open; it stays red below until someone finishes or closes it." : "One press and the first shelf is in front of you. Everything saves as you type, and you can hand off or stop partway."}</p>` + starter;
  }
  const renderOps = renderInvStart;

  // ---- the Inventory door: every count, newest first
  function renderInv() {
    const box = $("#invlist"); if (!box) return;
    const n = inv.counts.length;
    $("#invcount").textContent = !inv.areas.length
      ? "Nothing has been counted yet."
      : n ? `${n} count${n === 1 ? "" : "s"} on file below. A red-edged card is a count somebody had to leave; anyone can pick it up and finish.`
        : "No counts yet. Submit emails the report to the department heads.";
    const prog = c => `<div class="invprog"><div class="lab">${c.counted} of ${c.total} counted</div><div class="track"><div class="fill${c.status === "Submitted" && c.complete ? "" : " part"}" style="width:${c.total ? Math.round(c.counted / c.total * 100) : 0}%"></div></div></div>`;
    const card = c => {
      const d = invDate(c.started), hot = invEditable(c);
      const scope = c.scope_names.length ? c.scope_names.join(", ") : "Full walk";
      const pill = c.status === "Closed" ? '<span class="pill archived">Closed</span>'
        : c.status === "Open" ? '<span class="pill draft">In progress</span>'
        : c.complete ? '<span class="pill live">Submitted</span>' : '<span class="pill unpublished">Needs finishing</span>';
      const people = c.people.map(invName).join(", ");
      let meta = `Started ${esc(invWhen(c.started))} by <b>${esc(invName(c.started_by))}</b>`;
      if (c.handoff_by) meta += ` &middot; handed off ${esc(invTime(c.handoff_at))}${c.handoff_note ? ` (&ldquo;${esc(c.handoff_note)}&rdquo;)` : ""}`;
      if (c.submitted) meta += ` &middot; submitted ${esc(invWhen(c.submitted))}${c.submits > 1 ? ` (${c.submits} times)` : ""}`;
      if (c.closed) meta += ` &middot; closed ${esc(invWhen(c.closed))} by ${esc(invName(c.closed_by))}`;
      meta += ` &middot; <b>${c.low} below minimum</b>`;
      if (c.people.length > 1) meta += ` &middot; counted by ${esc(people)}`;
      const last = c.emails && c.emails.length ? c.emails[c.emails.length - 1] : null;
      if (last) meta += `<br>Emailed ${esc(invTime(last.at))} to ${esc(last.to.join(", "))}`;
      return `<div class="invcard${hot ? " hot" : ""}${c.status === "Closed" ? " quiet" : ""}">
        <div class="dt"><div class="m">${esc(d.m)}</div><div class="d">${esc(d.d)}</div><div class="w">${esc(d.w)}</div></div>
        <div class="grow"><div class="t">${esc(scope)} ${pill}</div><div class="meta">${meta}</div></div>
        ${prog(c)}
        <span class="eact">
          ${hot ? `<button class="btn" data-inv="open|${c.id}">${c.counted ? "Pick this up" : "Continue"}</button>` : ""}
          ${c.submitted ? `<a class="mini ghost" href="/api/inventory/counts/${c.id}/report" target="_blank" rel="noopener">View</a>` : (hot ? `<a class="mini ghost" href="/api/inventory/counts/${c.id}/report" target="_blank" rel="noopener">So far</a>` : "")}
          ${c.submitted ? `<a class="mini ghost" href="/api/inventory/counts/${c.id}/report?format=csv">CSV</a><button class="mini ghost" data-inv="resend|${c.id}" title="Sends the stored report again to the recipients under Settings">Send again</button>` : ""}
          ${hot && invStaff() ? `<button class="mini ghost staffonly" data-inv="close|${c.id}" title="Files this count as Closed with what was counted; nothing is deleted">Close</button>` : ""}
        </span></div>`;
    };
    const live = inv.counts.filter(c => c.status !== "Closed"), closed = inv.counts.filter(c => c.status === "Closed");
    let html = live.map(card).join("");
    if (closed.length) html += `<div class="archhead" style="margin:26px 0 8px;font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--stone)">Closed &middot; ${closed.length}</div>` + closed.map(card).join("");
    box.innerHTML = html || "";
    renderOps();
  }

  async function invStart() {
    if (!inv.areas.length) { toast("The item list is empty; load it first.", "warn"); return; }
    try {
      const r = await api("/api/inventory/counts", { method: "POST", body: JSON.stringify({ scope: [...invScope] }) });
      invScope = new Set(); invAnother = false;
      await loadInventory();
      invOpen(r.count.id);
    } catch (e) { toast(e.message, "warn"); }
  }

  // ---- the count itself
  async function invOpen(id) {
    try { invCount = await api("/api/inventory/counts/" + id); } catch (e) { toast(e.message, "warn"); return; }
    inv.areas = invCount.areas; inv.items = invCount.items;
    invPending = { lines: {}, notes: {}, labels: {} };
    renderInvCount();
    go("invcount");
  }

  function invState() {
    const c = invCount.count, scope = c.scope;
    const areas = activeAreas().filter(a => !scope.length || scope.includes(a.id));
    const q = {}; for (const l of invCount.lines) q[l.item_id] = l.qty;
    for (const [k, v] of Object.entries(invPending.lines)) q[k] = v;
    const notes = {}; for (const n of invCount.notes) notes[n.area_id] = n.body || "";
    Object.assign(notes, invPending.notes);
    let total = 0, counted = 0, low = 0;
    const per = areas.map(a => {
      const its = itemsIn(a.id);
      let done = 0;
      for (const it of its) { total++; const v = q[it.id]; if (v != null) { counted++; done++; if (invLow(it, v)) low++; } }
      return { a, its, done };
    });
    return { c, per, q, notes, total, counted, low };
  }

  function renderInvCount() {
    const st = invState(), c = st.c, d = invDate(c.started);
    $("#ic-title").textContent = `${d.w}, ${d.m} ${d.d} · ${c.scope_names && c.scope_names.length ? c.scope_names.join(", ") : (c.scope.length && c.scope.length < activeAreas().length ? st.per.map(x => x.a.name).join(", ") : "full walk")}`;
    const who = [`Started ${invTime(c.started)} by ${invName(c.started_by)}`];
    if (c.handoff_by) who.push(`handed off ${invTime(c.handoff_at)}${c.handoff_note ? ` (“${c.handoff_note}”)` : ""}`);
    if (c.submitted) who.push(`submitted ${invTime(c.submitted)}, still needs finishing`);
    who.push(`you: ${invName(meEmail || role)}`);
    $("#ic-who").textContent = who.join(" · ");
    invProgress(st);
    const box = $("#ic-areas");
    box.innerHTML = st.per.map(({ a, its, done }) => `<div class="invarea${done === its.length && its.length ? " closed" : ""}" id="invarea-${a.id}">
      <div class="ahead" data-inv="fold|${a.id}"><span class="chev">&#9660;</span><span class="an">${esc(a.name)}${a.floor ? ` <span class="hint" style="margin:0">floor ${esc(a.floor)}</span>` : ""}</span><span class="ac${done === its.length && its.length ? " ok" : ""}" id="invac-${a.id}">${done === its.length && its.length ? `all ${its.length} counted` : `${done} of ${its.length} counted`}</span></div>
      <div class="abody">${its.map(it => { const v = st.q[it.id]; const lab = (invPending.labels[it.id] !== undefined ? invPending.labels[it.id] : (invCount.lines.find(x => x.item_id === it.id) || {}).label) || ""; return `<div class="invrow${invLow(it, v) ? " low" : ""}" id="invrow-${it.id}">
          <div class="nm">${esc(it.name)}${it.hint ? `<small>${esc(it.hint)}</small>` : ""}${it.variant ? `<input class="invlab" data-invlabel="${it.id}" value="${esc(lab)}" placeholder="Which one, e.g. the flavor" autocapitalize="words">` : ""}</div>
          <div class="par">minimum<b>${esc(invMin(it)) || "none"}</b></div>
          <input inputmode="decimal" placeholder="&ndash;" data-invline="${it.id}" value="${v == null ? "" : esc(invQty(v) === "½" ? "0.5" : invQty(v))}">
          <div class="flag">At or under the minimum. The reorder line, not an emergency.</div></div>`; }).join("") || '<div class="nodata" style="padding:12px 16px">No items in this area.</div>'}
        <div class="anote"><textarea placeholder="Note for ${esc(a.name)}: machine faults, what a resident said, a locked door" data-invnote="${a.id}">${esc(st.notes[a.id] || "")}</textarea></div>
      </div></div>`).join("");
  }

  function invProgress(st) {
    st = st || invState();
    $("#ic-fill").style.width = (st.total ? Math.round(st.counted / st.total * 100) : 0) + "%";
    $("#ic-count").textContent = `${st.counted} of ${st.total} counted · ${st.low} below minimum`;
    for (const { a, its, done } of st.per) {
      const ac = $("#invac-" + a.id); if (ac) { ac.textContent = done === its.length && its.length ? `all ${its.length} counted` : `${done} of ${its.length} counted`; ac.classList.toggle("ok", done === its.length && its.length > 0); }
    }
  }

  function invQueue() {
    clearTimeout(invTimer);
    invTimer = setTimeout(invFlush, 700);
    const s = $("#ic-saved"); if (s) s.textContent = "typing…";
  }
  async function invFlush() {
    clearTimeout(invTimer);
    if (!invCount || invSaving) return;
    const body = {};
    if (Object.keys(invPending.lines).length) body.lines = invPending.lines;
    if (Object.keys(invPending.notes).length) body.notes = invPending.notes;
    if (Object.keys(invPending.labels).length) body.labels = invPending.labels;
    if (!body.lines && !body.notes && !body.labels) return;
    invSaving = true; invPending = { lines: {}, notes: {}, labels: {} };
    try {
      await api("/api/inventory/counts/" + invCount.count.id, { method: "PATCH", body: JSON.stringify(body) });
      // fold the saved values into the loaded record so a re-render reads true
      for (const [k, v] of Object.entries(body.lines || {})) {
        const l = invCount.lines.find(x => String(x.item_id) === k);
        if (l) l.qty = v; else invCount.lines.push({ count_id: invCount.count.id, item_id: Number(k), qty: v, who: meEmail });
      }
      for (const [k, v] of Object.entries(body.notes || {})) {
        const n = invCount.notes.find(x => String(x.area_id) === k);
        if (n) n.body = v; else invCount.notes.push({ count_id: invCount.count.id, area_id: Number(k), body: v });
      }
      for (const [k, v] of Object.entries(body.labels || {})) {
        const l = invCount.lines.find(x => String(x.item_id) === k);
        if (l) l.label = v; else invCount.lines.push({ count_id: invCount.count.id, item_id: Number(k), qty: null, label: v, who: meEmail });
      }
      const s = $("#ic-saved"); if (s) s.textContent = "saved";
    } catch (e) {
      // put it back for the next try; the walk goes on
      for (const [k, v] of Object.entries(body.lines || {})) if (!(k in invPending.lines)) invPending.lines[k] = v;
      for (const [k, v] of Object.entries(body.notes || {})) if (!(k in invPending.notes)) invPending.notes[k] = v;
      for (const [k, v] of Object.entries(body.labels || {})) if (!(k in invPending.labels)) invPending.labels[k] = v;
      const s = $("#ic-saved"); if (s) s.textContent = "not saved yet, retrying";
      toast(e.message, "warn"); invTimer = setTimeout(invFlush, 4000);
    } finally { invSaving = false; }
    if (Object.keys(invPending.lines).length || Object.keys(invPending.notes).length || Object.keys(invPending.labels).length) invQueue();
  }

  async function invHandoff() {
    const r = await dialog("Hand this count off?",
      "Nothing is emailed. Your numbers are saved, the card turns red on the Inventory screen, and the next person presses Pick this up. One line for them, optional:",
      [{ label: "Hand off", kind: "primary", value: "yes" }, { label: "Keep counting", kind: "quiet", value: null }],
      [{ id: "note", label: "A line for the next person", placeholder: "East Lounge not started, kitchen key at the desk" }]);
    if (!r || !r.value) return;
    await invFlush();
    try {
      await api("/api/inventory/counts/" + invCount.count.id, { method: "PATCH", body: JSON.stringify({ action: "handoff", note: r.fields.note }) });
      toast("Handed off. The card is red until someone finishes it.");
      invCount = null; await loadInventory(); go("inv");
    } catch (e) { toast(e.message, "warn"); }
  }

  async function invSubmit() {
    await invFlush();
    const st = invState();
    const left = st.total - st.counted;
    const to = inv.recipients && inv.recipients.length ? `${inv.recipients.length} address${inv.recipients.length === 1 ? "" : "es"} under Settings` : "the RSVP addresses (no recipients set yet)";
    const v = await dialog(left ? `Submit with ${left} item${left === 1 ? "" : "s"} not counted?` : "Submit the count?",
      left ? `The report goes to ${esc(to)} now with what you have: ${st.counted} items, ${st.low} below minimum. This count stays red on the Inventory screen so someone can finish; their numbers go out in a second email when they do.`
           : `All ${st.total} items counted, ${st.low} below minimum. The report is emailed to ${esc(to)} and this count is filed as complete.`,
      [{ label: left ? "Submit what I have" : "Submit", kind: "primary", value: "yes" }, { label: "Keep counting", kind: "quiet", value: null }]);
    if (!v) return;
    try {
      const r = await api("/api/inventory/counts/" + invCount.count.id, { method: "PATCH", body: JSON.stringify({ action: "submit" }) });
      toast(r.complete ? `Submitted and emailed: ${r.low} below minimum.` : `Submitted ${r.counted} of ${r.total}; the card stays red for whoever finishes.`);
      const id = invCount.count.id; invCount = null;
      await loadInventory(); go("inv");
      window.open("/api/inventory/counts/" + id + "/report", "_blank");
    } catch (e) { toast(e.message, "warn"); }
  }

  // ---- the item list (staff and owner edit; the desk reads)
  function renderInvItems() {
    const box = $("#invitems"); if (!box) return;
    const staff = invStaff();
    const seed = $("#inv-seedwrap"); if (seed) seed.style.display = staff && !inv.areas.length ? "" : "none";
    const tally = $("#invitems-n");
    if (tally) { const na = activeAreas().length, ni = inv.items.filter(i => i.active).length; tally.textContent = na ? `${na} area${na === 1 ? "" : "s"}, ${ni} item${ni === 1 ? "" : "s"}. ` : ""; }
    const sel = `<select class="inp" data-invf="orderer" style="width:auto">${["", "Front Desk", "Resident Experiences", "HOA", "Facilities"].map(o => `<option value="${o}">${o || "Nobody set"}</option>`).join("")}</select>`;
    const areaSel = (cur) => `<select class="inp" data-invf="area_id" style="width:auto">${activeAreas().map(a => `<option value="${a.id}"${a.id === cur ? " selected" : ""}>${esc(a.name)}${a.floor ? ` · floor ${esc(a.floor)}` : ""}</option>`).join("")}</select>`;
    const editor = (it, aid) => `<div class="invedit" data-invedit="${it ? it.id : "new"}">
      <label>Item<input class="inp" data-invf="name" value="${esc(it ? it.name : "")}" placeholder="Clorox Wipes" autocapitalize="words"></label>
      <label>Minimum<input class="inp" data-invf="minimum" inputmode="decimal" value="${it && it.minimum != null ? esc(invQty(it.minimum) === "½" ? "0.5" : invQty(it.minimum)) : ""}" placeholder="3" style="width:80px"></label>
      <label>Unit<input class="inp" data-invf="unit" value="${esc(it ? it.unit || "" : "")}" placeholder="boxes" style="width:120px"></label>
      <label>Area${areaSel(it ? it.area_id : aid)}</label>
      <label>Ordered by${sel}</label>
      <label style="flex:1;min-width:200px">Small line under the name, optional<input class="inp" data-invf="hint" value="${esc(it ? it.hint || "" : "")}" placeholder="Sealed boxes only"></label>
      <label class="check" style="flex-direction:row;align-items:center;gap:6px;text-transform:none;letter-spacing:0;font-weight:400;font-size:13px;color:var(--ink)"><input type="checkbox" data-invf="variant"${it && it.variant ? " checked" : ""}> Ask which one beside the count (a flavor, a size)</label>
      <span class="edacts">
        <button class="mini" data-inv="item-save|${it ? it.id : "new"}">Save</button>
        <button class="mini ghost" data-inv="item-cancel|">Cancel</button>
        ${it ? `<button class="mini ghost" style="color:var(--red)" data-inv="item-retire|${it.id}" title="Takes the row off future counts; past counts keep it">Remove</button>` : ""}
      </span></div>`;
    const areas = inv.areas.filter(a => a.active).sort((a, b) => a.ord - b.ord || a.id - b.id);
    let html = "";
    areas.forEach((a, i) => {
      const its = itemsIn(a.id);
      html += `<div class="invgroup"><div class="ghead"><span class="gn">${esc(a.name)}</span><span class="hint" style="margin:0">${a.floor ? `floor ${esc(a.floor)} &middot; ` : ""}${its.length} item${its.length === 1 ? "" : "s"}</span>
        ${staff ? `<span class="eact staffonly"><button class="mini ghost" data-inv="item-add|${a.id}">Add an item</button><button class="mini ghost" data-inv="area-rename|${a.id}">Rename</button><button class="mini ghost" data-inv="area-move|${a.id}|-1" title="Earlier in the walk"${i === 0 ? " disabled" : ""}>&uarr;</button><button class="mini ghost" data-inv="area-move|${a.id}|1" title="Later in the walk"${i === areas.length - 1 ? " disabled" : ""}>&darr;</button>${its.length ? "" : `<button class="mini ghost" style="color:var(--red)" data-inv="area-retire|${a.id}">Remove area</button>`}</span>` : ""}</div>`;
      if (invAddTo === a.id) html += editor(null, a.id);
      html += its.map(it => invEditItem === it.id ? editor(it) : `<div class="invitem"><span class="in">${esc(it.name)}${it.variant ? ' <span class="hint" style="margin:0">&middot; asks which one</span>' : ""}${it.hint ? `<small>${esc(it.hint)}</small>` : ""}</span><span class="im">${esc(invMin(it)) || '<span class="hint" style="margin:0">no minimum</span>'}</span><span class="io hint" style="margin:0">${esc(it.orderer || "")}</span>${staff ? `<span class="eact staffonly"><button class="mini ghost" data-inv="item-edit|${it.id}">Edit</button></span>` : "<span></span>"}</div>`).join("")
        || (invAddTo === a.id ? "" : '<div class="nodata" style="padding:10px 16px">Nothing here yet.</div>');
      html += `</div>`;
    });
    box.innerHTML = html || (inv.areas.length ? "" : '<div class="nodata">The list is empty.</div>');
    // the editor's selects carry their current values after the markup lands
    $$("[data-invedit]").forEach(ed => {
      const id = ed.dataset.invedit; const it = id === "new" ? null : inv.items.find(x => String(x.id) === id);
      const o = $("[data-invf=orderer]", ed); if (o) o.value = it ? it.orderer || "" : (inv.areas.find(a => a.id === invAddTo) || {}).orderer || "";
    });
    // recipients
    const rc = $("#inv-rcpts");
    if (rc) {
      if (!staff) rc.closest(".card").style.display = "none";
      else rc.innerHTML = (inv.recipients || []).map((e, i) => `<span class="setchip">${esc(e)}<button class="x" data-inv="rcpt-del|${i}" title="Remove from the list">&times;</button></span>`).join("")
        || '<span class="hint">Nobody yet. Until an address is added, reports go to the RSVP addresses.</span>';
    }
  }

  function invReadEditor(ed) {
    const v = k => { const el = $(`[data-invf=${k}]`, ed); return el ? el.value.trim() : ""; };
    const cb = $("[data-invf=variant]", ed);
    return { name: v("name"), minimum: v("minimum") === "" ? null : Number(v("minimum").replace(",", ".")), unit: v("unit"), orderer: v("orderer"), hint: v("hint"), area_id: Number(v("area_id")), variant: !!(cb && cb.checked) };
  }

  async function invItemSave(id, ed) {
    const f = invReadEditor(ed);
    if (!f.name) { toast("Give the item a name.", "warn"); return; }
    if (f.minimum != null && !(f.minimum >= 0)) { toast("The minimum is a number, like 3 or 0.5.", "warn"); return; }
    try {
      if (id === "new") { const r = await api("/api/inventory/items", { method: "POST", body: JSON.stringify(f) }); inv.items.push(r.item); toast("Added. It is on the next count."); }
      else { const r = await api("/api/inventory/items/" + id, { method: "PATCH", body: JSON.stringify(f) }); const i = inv.items.findIndex(x => String(x.id) === id); if (i >= 0) inv.items[i] = r.item; toast("Saved. The next count uses it; past counts are untouched."); }
      invEditItem = null; invAddTo = null; renderInvItems();
    } catch (e) { toast(e.message, "warn"); }
  }

  async function invAreaMove(id, dir) {
    const areas = activeAreas(); const i = areas.findIndex(a => a.id === id); const j = i + dir;
    if (i < 0 || j < 0 || j >= areas.length) return;
    const a = areas[i], b = areas[j];
    // give every area a clean 0..n order, then swap the two
    const order = areas.map(x => x.id); order[i] = b.id; order[j] = a.id;
    try {
      for (let k = 0; k < order.length; k++) { const ar = inv.areas.find(x => x.id === order[k]); if (ar.ord !== k) { ar.ord = k; await api("/api/inventory/areas/" + ar.id, { method: "PATCH", body: JSON.stringify({ ord: k }) }); } }
      renderInvItems();
    } catch (e) { toast(e.message, "warn"); }
  }

  async function invSaveRecipients() {
    try {
      const r = await api("/api/settings", { method: "PUT", body: JSON.stringify({ inv_recipients: inv.recipients }) });
      inv.recipients = r.inv_recipients || inv.recipients;
    } catch (e) { toast(e.message, "warn"); }
    renderInvItems();
  }

  document.addEventListener("click", async ev => {
    const b = ev.target.closest("[data-inv]"); if (!b) return;
    const [verb, arg, arg2] = b.dataset.inv.split("|");
    if (verb === "go") { go(arg); if (arg === "inv" || arg === "invitems") loadInventory(); return; }
    if (verb === "another") { invAnother = true; renderInvStart(); return; }
    if (verb === "start-all") { invScope = new Set(); invStart(); return; }
    if (verb === "scope") {
      if (arg === "all") invScope = new Set(); else { const id = Number(arg); if (invScope.has(id)) invScope.delete(id); else invScope.add(id); }
      renderInv(); return;
    }
    if (verb === "start") { invStart(); return; }
    if (verb === "open") { invOpen(Number(arg)); return; }
    if (verb === "fold") { const a = $("#invarea-" + arg); if (a) a.classList.toggle("closed"); return; }
    if (verb === "handoff") { invHandoff(); return; }
    if (verb === "submit") { invSubmit(); return; }
    if (verb === "back") { await invFlush(); invCount = null; await loadInventory(); go("inv"); return; }
    if (verb === "resend") {
      const v = await dialog("Send the report again?", "The stored report goes to the recipients under Settings, exactly as submitted.",
        [{ label: "Send again", kind: "primary", value: "yes" }, { label: "Not now", kind: "quiet", value: null }]);
      if (!v) return;
      try { await api("/api/inventory/counts/" + arg, { method: "PATCH", body: JSON.stringify({ action: "resend" }) }); toast("Sent again."); loadInventory(); } catch (e) { toast(e.message, "warn"); }
      return;
    }
    if (verb === "close") {
      const v = await dialog("Close this count?", "It files as Closed with what was counted, the red edge comes off, and nothing is emailed or deleted. For a count nobody will finish.",
        [{ label: "Close it", kind: "primary", value: "yes" }, { label: "Leave it open", kind: "quiet", value: null }]);
      if (!v) return;
      try { await api("/api/inventory/counts/" + arg, { method: "PATCH", body: JSON.stringify({ action: "close" }) }); toast("Closed."); loadInventory(); } catch (e) { toast(e.message, "warn"); }
      return;
    }
    if (verb === "seed") {
      let cat = null; try { cat = JSON.parse($("#inv-catalog").textContent); } catch (e) {}
      if (!cat) { toast("The starting list is missing from this build.", "warn"); return; }
      const n = cat.areas.reduce((s, a) => s + a.items.length, 0);
      const v = await dialog("Load the starting list?", `${cat.areas.length} areas and ${n} items from the spreadsheet, in walk order. After this the list lives here and is edited on this screen.`,
        [{ label: "Load it", kind: "primary", value: "yes" }, { label: "Not now", kind: "quiet", value: null }]);
      if (!v) return;
      try { const r = await api("/api/inventory/seed", { method: "POST", body: JSON.stringify(cat) }); toast(`Loaded ${r.areas} areas, ${r.items} items. Ready to count.`); await loadInventory(); }
      catch (e) { toast(e.message, "warn"); await loadInventory(); }
      return;
    }
    if (verb === "item-edit") { invEditItem = Number(arg); invAddTo = null; renderInvItems(); return; }
    if (verb === "item-add") { invAddTo = Number(arg); invEditItem = null; renderInvItems(); const f = $("[data-invedit=new] [data-invf=name]"); if (f) f.focus(); return; }
    if (verb === "item-cancel") { invEditItem = null; invAddTo = null; renderInvItems(); return; }
    if (verb === "item-save") { invItemSave(arg, b.closest("[data-invedit]")); return; }
    if (verb === "item-retire") {
      const it = inv.items.find(x => String(x.id) === arg); if (!it) return;
      const v = await dialog(`Remove "${esc(it.name)}" from the list?`, "It leaves future counts. Past counts keep their numbers for it.",
        [{ label: "Remove", kind: "primary", value: "yes" }, { label: "Keep it", kind: "quiet", value: null }]);
      if (!v) return;
      try { const r = await api("/api/inventory/items/" + arg, { method: "PATCH", body: JSON.stringify({ active: 0 }) }); Object.assign(it, r.item); invEditItem = null; renderInvItems(); toast("Removed from the list."); } catch (e) { toast(e.message, "warn"); }
      return;
    }
    if (verb === "area-add") {
      const r = await dialog("Add an area", "A stop on the walk. Items are added inside it afterwards.",
        [{ label: "Add", kind: "primary", value: "yes" }, { label: "Cancel", kind: "quiet", value: null }],
        [{ id: "name", label: "Area name", placeholder: "Parcel Closet" }, { id: "floor", label: "Floor", placeholder: "1" }]);
      if (!r || !r.value) return;
      try { const a = await api("/api/inventory/areas", { method: "POST", body: JSON.stringify({ name: r.fields.name, floor: r.fields.floor }) }); inv.areas.push(a.area); renderInvItems(); toast("Area added at the end of the walk."); } catch (e) { toast(e.message, "warn"); }
      return;
    }
    if (verb === "area-rename") {
      const a = inv.areas.find(x => String(x.id) === arg); if (!a) return;
      const r = await dialog("Rename this area", "",
        [{ label: "Save", kind: "primary", value: "yes" }, { label: "Cancel", kind: "quiet", value: null }],
        [{ id: "name", label: "Area name", value: a.name }, { id: "floor", label: "Floor", value: a.floor || "" }]);
      if (!r || !r.value) return;
      try { const u = await api("/api/inventory/areas/" + arg, { method: "PATCH", body: JSON.stringify({ name: r.fields.name, floor: r.fields.floor }) }); Object.assign(a, u.area); renderInvItems(); } catch (e) { toast(e.message, "warn"); }
      return;
    }
    if (verb === "area-move") { invAreaMove(Number(arg), Number(arg2)); return; }
    if (verb === "area-retire") {
      const a = inv.areas.find(x => String(x.id) === arg); if (!a) return;
      const v = await dialog(`Remove the area "${esc(a.name)}"?`, "It has no items. Past counts keep their record of it.",
        [{ label: "Remove", kind: "primary", value: "yes" }, { label: "Keep it", kind: "quiet", value: null }]);
      if (!v) return;
      try { const u = await api("/api/inventory/areas/" + arg, { method: "PATCH", body: JSON.stringify({ active: 0 }) }); Object.assign(a, u.area); renderInvItems(); } catch (e) { toast(e.message, "warn"); }
      return;
    }
    if (verb === "rcpt-add") {
      const el = $("#inv-rcpt-new"); const v = el.value.trim().toLowerCase();
      if (!v || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v)) { toast("That does not read as an email address.", "warn"); return; }
      inv.recipients = inv.recipients || [];
      if (!inv.recipients.includes(v)) inv.recipients.push(v);
      el.value = ""; await invSaveRecipients();
      toast("Added. Remember: the address must also be verified in Cloudflare Email Routing, once.");
      return;
    }
    if (verb === "rcpt-del") { inv.recipients.splice(Number(arg), 1); await invSaveRecipients(); return; }
  });
  document.addEventListener("input", ev => {
    const t = ev.target;
    if (t.dataset.invline !== undefined) {
      if (!invCount) return;
      const raw = t.value.trim().replace(",", ".");
      const v = raw === "" ? null : Number(raw);
      if (raw !== "" && !(v >= 0)) return;    // half-typed; wait
      invPending.lines[t.dataset.invline] = v;
      const it = inv.items.find(x => String(x.id) === t.dataset.invline);
      const row = $("#invrow-" + t.dataset.invline); if (row && it) row.classList.toggle("low", invLow(it, v));
      invProgress(); invQueue();
    } else if (t.dataset.invnote !== undefined) {
      if (!invCount) return;
      invPending.notes[t.dataset.invnote] = t.value;
      invQueue();
    } else if (t.dataset.invlabel !== undefined) {
      if (!invCount) return;
      invPending.labels[t.dataset.invlabel] = t.value;
      invQueue();
    }
  });
  // leaving the screen or the page mid-type still saves
  window.addEventListener("pagehide", () => { if (invCount) invFlush(); });
  document.addEventListener("visibilitychange", () => { if (document.hidden && invCount) invFlush(); });

  // ---------------------------------------------------------------- qr codes
  // A QR for any event, made here in the browser: no service, no server, no
  // file that goes stale. The code carries the event's standing address
  // (/e/slug, which always lands on the next date's RSVP page) or one date's
  // own page. Byte mode, error level M, versions 1 to 10, mask chosen by the
  // standard penalty, exactly as the ISO spec lays it out.
  const QR = (() => {
    const EXP = new Array(512), LOG = new Array(256);
    let x = 1;
    for (let i = 0; i < 255; i++) { EXP[i] = x; LOG[x] = i; x <<= 1; if (x & 0x100) x ^= 0x11D; }
    for (let i = 255; i < 512; i++) EXP[i] = EXP[i - 255];
    const mul = (a, b) => (a && b) ? EXP[LOG[a] + LOG[b]] : 0;
    function genPoly(n) {
      let g = [1];
      for (let i = 0; i < n; i++) {
        const ng = new Array(g.length + 1).fill(0);
        for (let j = 0; j < g.length; j++) { ng[j] ^= g[j]; ng[j + 1] ^= mul(g[j], EXP[i]); }
        g = ng;
      }
      return g;
    }
    function ecBytes(data, n) {
      const g = genPoly(n), res = new Array(n).fill(0);
      for (const d of data) {
        const f = d ^ res[0]; res.shift(); res.push(0);
        if (f) for (let j = 0; j < n; j++) res[j] ^= mul(g[j + 1], f);
      }
      return res;
    }
    // Level M: error codewords per block, then [blocks, data codewords per block] groups.
    const V = [null,
      [10, [[1, 16]]], [16, [[1, 28]]], [26, [[1, 44]]], [18, [[2, 32]]], [24, [[2, 43]]],
      [16, [[4, 27]]], [18, [[4, 31]]], [22, [[2, 38], [2, 39]]], [22, [[3, 36], [2, 37]]], [26, [[4, 43], [1, 44]]]];
    const ALIGN = [null, [], [6, 18], [6, 22], [6, 26], [6, 30], [6, 34], [6, 22, 38], [6, 24, 42], [6, 26, 46], [6, 28, 52]];
    const dataCap = v => V[v][1].reduce((s, [c, l]) => s + c * l, 0);

    function encode(text) {
      const bytes = Array.from(new TextEncoder().encode(text));
      let ver = 1;
      while (ver <= 10 && (dataCap(ver) * 8) < 4 + (ver < 10 ? 8 : 16) + bytes.length * 8) ver++;
      if (ver > 10) throw new Error("Too long for a QR code here.");
      const bits = [];
      const push = (val, n) => { for (let i = n - 1; i >= 0; i--) bits.push((val >>> i) & 1); };
      push(4, 4); push(bytes.length, ver < 10 ? 8 : 16);
      for (const b of bytes) push(b, 8);
      const cap = dataCap(ver) * 8;
      push(0, Math.min(4, cap - bits.length));
      while (bits.length % 8) bits.push(0);
      for (let pad = 0xEC; bits.length < cap; pad ^= 0xEC ^ 0x11) push(pad, 8);
      const data = [];
      for (let i = 0; i < bits.length; i += 8) data.push(parseInt(bits.slice(i, i + 8).join(""), 2));
      // split into blocks, compute ec, interleave
      const [ecn, groups] = V[ver];
      const blocks = [], ecs = [];
      let k = 0;
      for (const [count, len] of groups) for (let c = 0; c < count; c++) { const blk = data.slice(k, k + len); k += len; blocks.push(blk); ecs.push(ecBytes(blk, ecn)); }
      const out = [];
      const maxLen = Math.max(...blocks.map(b => b.length));
      for (let i = 0; i < maxLen; i++) for (const b of blocks) if (i < b.length) out.push(b[i]);
      for (let i = 0; i < ecn; i++) for (const e of ecs) out.push(e[i]);
      return { ver, codewords: out };
    }

    function matrix(text) {
      const { ver, codewords } = encode(text);
      const n = ver * 4 + 17;
      const m = Array.from({ length: n }, () => new Array(n).fill(false));
      const fn = Array.from({ length: n }, () => new Array(n).fill(false));
      const set = (x, y, dark) => { m[y][x] = !!dark; fn[y][x] = true; };
      const finder = (cx, cy) => { for (let dy = -4; dy <= 4; dy++) for (let dx = -4; dx <= 4; dx++) { const xx = cx + dx, yy = cy + dy; if (xx >= 0 && xx < n && yy >= 0 && yy < n) { const d = Math.max(Math.abs(dx), Math.abs(dy)); set(xx, yy, d !== 2 && d !== 4); } } };
      finder(3, 3); finder(n - 4, 3); finder(3, n - 4);
      for (let i = 0; i < n; i++) { if (!fn[6][i]) set(i, 6, i % 2 === 0); if (!fn[i][6]) set(6, i, i % 2 === 0); }
      const al = ALIGN[ver];
      for (const ay of al) for (const ax of al) {
        if ((ax === 6 && ay === 6) || (ax === 6 && ay === al[al.length - 1]) || (ay === 6 && ax === al[al.length - 1])) continue;
        for (let dy = -2; dy <= 2; dy++) for (let dx = -2; dx <= 2; dx++) set(ax + dx, ay + dy, Math.max(Math.abs(dx), Math.abs(dy)) !== 1);
      }
      // reserve format areas (values written after masking)
      for (let i = 0; i <= 8; i++) { if (!fn[8][i]) set(i, 8, false); if (!fn[i][8]) set(8, i, false); }
      for (let i = 0; i < 8; i++) { set(n - 1 - i, 8, false); set(8, n - 1 - i, false); }
      set(8, n - 8, true);
      if (ver >= 7) {
        let rem = ver; for (let i = 0; i < 12; i++) rem = (rem << 1) ^ ((rem >>> 11) * 0x1F25);
        const vb = (ver << 12) | rem;
        for (let i = 0; i < 18; i++) { const bit = (vb >>> i) & 1, a = n - 11 + (i % 3), b = Math.floor(i / 3); set(a, b, bit); set(b, a, bit); }
      }
      // place the data
      let bi = 0; const total = codewords.length * 8;
      for (let right = n - 1; right >= 1; right -= 2) {
        if (right === 6) right = 5;
        for (let vert = 0; vert < n; vert++) {
          for (let j = 0; j < 2; j++) {
            const xx = right - j, up = ((right + 1) & 2) === 0, yy = up ? n - 1 - vert : vert;
            if (!fn[yy][xx]) { m[yy][xx] = bi < total ? ((codewords[bi >>> 3] >>> (7 - (bi & 7))) & 1) === 1 : false; bi++; }
          }
        }
      }
      const MASKS = [
        (i, j) => (i + j) % 2 === 0, (i, j) => i % 2 === 0, (i, j) => j % 3 === 0, (i, j) => (i + j) % 3 === 0,
        (i, j) => (Math.floor(i / 2) + Math.floor(j / 3)) % 2 === 0, (i, j) => (i * j) % 2 + (i * j) % 3 === 0,
        (i, j) => ((i * j) % 2 + (i * j) % 3) % 2 === 0, (i, j) => ((i + j) % 2 + (i * j) % 3) % 2 === 0];
      const applyMask = k => { for (let y = 0; y < n; y++) for (let xx = 0; xx < n; xx++) if (!fn[y][xx] && MASKS[k](y, xx)) m[y][xx] = !m[y][xx]; };
      const writeFormat = k => {
        const dat = (0 << 3) | k;   // level M = 00
        let rem = dat; for (let i = 0; i < 10; i++) rem = (rem << 1) ^ ((rem >>> 9) * 0x537);
        const fb = ((dat << 10) | rem) ^ 0x5412;
        const bit = i => ((fb >>> i) & 1) === 1;
        for (let i = 0; i <= 5; i++) set(8, i, bit(i));
        set(8, 7, bit(6)); set(8, 8, bit(7)); set(7, 8, bit(8));
        for (let i = 9; i < 15; i++) set(14 - i, 8, bit(i));
        for (let i = 0; i < 8; i++) set(n - 1 - i, 8, bit(i));
        for (let i = 8; i < 15; i++) set(8, n - 15 + i, bit(i));
        set(8, n - 8, true);
      };
      const penalty = () => {
        let p = 0;
        const run = line => { let r = 1; for (let i = 1; i <= line.length; i++) { if (i < line.length && line[i] === line[i - 1]) r++; else { if (r >= 5) p += 3 + (r - 5); r = 1; } } };
        for (let y = 0; y < n; y++) run(m[y]);
        for (let xx = 0; xx < n; xx++) run(m.map(row => row[xx]));
        for (let y = 0; y < n - 1; y++) for (let xx = 0; xx < n - 1; xx++) { const c = m[y][xx]; if (c === m[y][xx + 1] && c === m[y + 1][xx] && c === m[y + 1][xx + 1]) p += 3; }
        const pat = [true, false, true, true, true, false, true];
        const find = (get, len) => { for (let i = 0; i + 7 <= len; i++) { let ok = true; for (let q = 0; q < 7; q++) if (get(i + q) !== pat[q]) { ok = false; break; } if (!ok) continue; const before = i >= 4 && [1, 2, 3, 4].every(q => !get(i - q)); const after = i + 11 <= len && [7, 8, 9, 10].every(q => !get(i + q)); if (before || after) p += 40; } };
        for (let y = 0; y < n; y++) find(i => m[y][i], n);
        for (let xx = 0; xx < n; xx++) find(i => m[i][xx], n);
        let dark = 0; for (const row of m) for (const c of row) if (c) dark++;
        p += Math.floor(Math.abs(dark * 100 / (n * n) - 50) / 5) * 10;
        return p;
      };
      let best = 0, bestScore = Infinity;
      for (let k = 0; k < 8; k++) { applyMask(k); writeFormat(k); const s = penalty(); if (s < bestScore) { bestScore = s; best = k; } applyMask(k); }
      applyMask(best); writeFormat(best);
      return { n, m, ver, mask: best };
    }

    function png(text, color, bg, size) {
      const { n, m } = matrix(text);
      const scale = Math.max(1, Math.floor((size || 1200) / (n + 8)));
      const px = (n + 8) * scale;
      const c = document.createElement("canvas"); c.width = px; c.height = px;
      const g = c.getContext("2d");
      if (bg) { g.fillStyle = bg; g.fillRect(0, 0, px, px); }
      g.fillStyle = color;
      for (let y = 0; y < n; y++) for (let xx = 0; xx < n; xx++) if (m[y][xx]) g.fillRect((xx + 4) * scale, (y + 4) * scale, scale, scale);
      return c;
    }
    function svg(text, color, bg) {
      const { n, m } = matrix(text);
      const s = n + 8;
      let d = "";
      for (let y = 0; y < n; y++) for (let xx = 0; xx < n; xx++) if (m[y][xx]) d += `M${xx + 4} ${y + 4}h1v1h-1z`;
      return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${s} ${s}" width="${s * 10}" height="${s * 10}" shape-rendering="crispEdges">${bg ? `<rect width="${s}" height="${s}" fill="${bg}"/>` : ""}<path d="${d}" fill="${color}"/></svg>`;
    }
    return { matrix, png, svg };
  })();

  function qrDownload(blob, name) {
    const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = name;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 5000);
  }

  async function qrDialog(kind, key, title) {
    const standing = kind === "e";
    const url = standing ? `https://181residents.com/e/${key}` : `https://181residents.com/rsvp/${key}`;
    const name = (standing ? key : key) + "-qr";
    let preview;
    try { preview = QR.png(url, "#16161a", "#ffffff", 320).toDataURL("image/png"); } catch (e) { toast(e.message, "warn"); return; }
    const what = standing
      ? "the event&rsquo;s <strong>standing address</strong>: it always opens the RSVP page of the next upcoming date, so a flyer or a Nixplay still never goes stale"
      : "<strong>this date&rsquo;s own RSVP page</strong>. For a flyer that may outlive this date, use the QR on the event row instead";
    const v = await dialog(`QR for ${esc(title)}`,
      `<div style="display:flex;gap:16px;align-items:flex-start;flex-wrap:wrap"><img src="${preview}" style="width:132px;height:132px;border:1px solid var(--line);border-radius:4px;background:#fff">
       <div style="flex:1;min-width:200px;font-size:13.5px">The code opens ${what}.<br><span style="font-family:ui-monospace,Menlo,monospace;font-size:12px;color:var(--red)">${esc(url)}</span>
       <div class="hint" style="margin-top:8px">The PNG has a <strong>clear background</strong>, so your flyer&rsquo;s own color shows through in Canva. Keep it at least an inch wide in print, and on the screens a good tenth of the width; scan-test from where people actually stand.</div></div></div>`,
      [{ label: "PNG, ink on clear", kind: "primary", value: "png|#16161a|" },
       { label: "PNG, white on clear", value: "png|#ffffff|" },
       { label: "PNG, red on clear", value: "png|#c41f26|" },
       { label: "SVG, ink on clear", value: "svg|#16161a|" },
       { label: "Not now", kind: "quiet", value: null }]);
    if (!v) return;
    const [fmt, color] = v.split("|");
    try {
      if (fmt === "svg") qrDownload(new Blob([QR.svg(url, color, "")], { type: "image/svg+xml" }), name + ".svg");
      else QR.png(url, color, "", 1200).toBlob(b => qrDownload(b, name + (color === "#ffffff" ? "-white" : color === "#c41f26" ? "-red" : "") + ".png"), "image/png");
      toast("Downloaded. Drop it on the flyer; the background stays clear.");
    } catch (e) { toast(e.message, "warn"); }
  }

  document.addEventListener("click", ev => {
    const b = ev.target.closest("[data-qr]"); if (!b) return;
    const [kind, key, ...rest] = b.dataset.qr.split("|");
    qrDialog(kind, key, rest.join("|"));
  });

  // ---------------------------------------------------------------- messages
  function renderMsgs() {
    const box = $("#msglist"); if (!box) return;
    const visible = msgs.filter(m => m.state !== "Archived");
    const fresh = visible.filter(m => m.state === "New").length;
    $("#msgcount").textContent = visible.length
      ? `${visible.length} message${visible.length === 1 ? "" : "s"}, ${fresh} awaiting a reply. Residents are promised an answer within one business day.`
      : "Nothing yet. Notes from the Message tile land here the moment they are sent.";
    $("#msg-redacted").style.display = role === "owner" || !visible.length ? "none" : "";
    const msgsLabel = document.querySelector('.subnav label[for="s-msgs"]');
    if (msgsLabel) msgsLabel.textContent = fresh ? `Messages · ${fresh}` : "Messages";
    const resGroup = document.querySelector(".navbar label.g-residents");
    if (resGroup) resGroup.textContent = fresh ? `Residents · ${fresh}` : "Residents";
    box.innerHTML = visible.map(m => {
      const when = (m.created || "").slice(0, 10);
      const state = m.state === "New" ? '<span class="mstate new">New</span>'
        : `<span class="mstate replied">Replied${m.replied ? " " + esc(m.replied.slice(0, 10)) : ""}</span>`;
      const text = m.body != null
        ? `<div class="mtext">${esc(m.body).replace(/\n/g, "<br>")}</div>`
          + (m.name || m.email ? `<div style="font-size:13px;color:var(--stone);margin-top:8px">${esc([m.name, m.email].filter(Boolean).join(" · "))}</div>` : "")
        : '<div class="mshade" title="Message text is private to Leo"></div>';
      const acts = role === "owner" ? `<span class="eact" style="margin-left:auto">
          ${m.state === "New" ? `<button class="mini" data-mreplied="${m.id}">Mark replied</button>` : ""}
          <button class="mini ghost" data-marchive="${m.id}">Archive</button></span>` : "";
      return `<div class="mrow"><div class="mtop">
        <span class="munit">${esc(m.sender || "Resident")}</span>
        <span class="mkind">${esc(m.topic || "Note")}</span>${state}
        <span class="mwhen">${esc(when)}</span>${acts}</div>${text}</div>`;
    }).join("");
  }

  async function loadMsgs() {
    try { const d = await api("/api/messages"); msgs = d.messages; } catch (e) {
      msgs = [];
      renderMsgs();
      $("#msgcount").textContent = "Could not load messages: " + e.message;
      return;
    }
    renderMsgs();
  }

  // ---------------------------------------------------------------- assets
  function kitCount(st) {
    return KITINFO.filter(k => { const a = assetOf(st, k.slug); return a && a.uploaded; }).length;
  }

  // A group belongs in the archive when nothing about it is still to come:
  // its last date passed, it was cancelled (Unpublished), or it was archived.
  // Time does the filing; restoring an event walks it back out.
  function inArchive(g) {
    const t = today();
    return !g.rows.some(r => r.Date >= t && r.Status !== "Archived" && r.Status !== "Unpublished");
  }

  function kitRowsHtml(st) {
    return KITINFO.map(k => {
      const a = assetOf(st, k.slug);
      const up = a && a.uploaded;
      const state = up
        ? `<span class="akstate done">${esc(a.filename)} &middot; ${a.size ? Math.max(1, Math.round(a.size / 1024)) + " KB &middot; " : ""}${esc((a.uploaded || "").slice(0, 10))}</span>`
        : `<span class="akstate miss">Not uploaded</span>`;
      return `<div class="akrow">
        <span class="akname">${k.name}<em>${k.spec}</em></span>
        <span>${state}<span class="akwhere">${k.where}</span></span>
        <span class="akact">
          ${up ? `<a class="mini" href="/api/assets/${esc(st)}/${k.slug}" title="The final version, for any admin on any device">Download</a>` : ""}
          <button class="mini${up ? " ghost" : ""}" data-aupload="${esc(st)}|${k.slug}" ${assetStorage ? "" : 'disabled title="Link the R2 bucket first; see the note above"'}>${up ? "Replace" : "Upload"}</button>
          ${a && a.canva ? `<a class="mini ghost" href="${esc(a.canva)}" target="_blank" rel="noopener" title="Opens the design in Canva for editing">Canva</a>` : ""}
          <button class="mini ghost" data-acanva="${esc(st)}|${k.slug}" title="Save the Canva address where this piece is edited">${a && a.canva ? "Edit link" : "Canva link"}</button>
          ${up ? `<button class="mini ghost" data-adelete="${esc(st)}|${k.slug}">Remove file</button>` : ""}
        </span></div>`;
    }).join("");
  }

  // The editor shows a date's EFFECTIVE kit: its own override when one exists,
  // else what it inherits from the series master. Overriding touches this date
  // alone; "Back to series kit" hands the date back to the master.
  function renderEditorKit() {
    const box = $("#ak"); if (!box || !editing) return;
    const row = editing.row;
    if (!row) {
      box.innerHTML = '<div class="akrow"><span class="akstate miss">Save the event first; its kit then lives under Assets, and each date can override it here.</span></div>';
      return;
    }
    const mk = masterKey(row), dk = stem(row);
    const isSeries = !!(editing.group && editing.group.series);
    box.innerHTML = KITINFO.map(k => {
      const own = isSeries ? assetOf(dk, k.slug) : null;
      const mast = assetOf(mk, k.slug);
      const ownUp = own && own.uploaded, mastUp = mast && mast.uploaded;
      const eff = ownUp ? own : (mastUp ? mast : null);
      const effKey = ownUp ? dk : mk;
      let state;
      if (ownUp) state = `<span class="akstate done">This date&rsquo;s own &middot; ${esc(own.filename)} &middot; ${esc((own.uploaded || "").slice(0, 10))}</span>`;
      else if (mastUp) state = `<span class="akstate done">${isSeries ? "From the series kit" : "Uploaded"} &middot; ${esc(mast.filename)} &middot; ${esc((mast.uploaded || "").slice(0, 10))}</span>`;
      else state = `<span class="akstate miss">Not uploaded${isSeries ? " &middot; the series kit lives under Assets" : ""}</span>`;
      const canva = (own && own.canva) || (mast && mast.canva);
      const acts = [
        eff ? `<a class="mini" href="/api/assets/${esc(effKey)}/${k.slug}">Download</a>` : "",
        isSeries
          ? `<button class="mini ghost" data-aupload="${esc(dk)}|${k.slug}" ${assetStorage ? "" : 'disabled title="Link the R2 bucket first"'}>${ownUp ? "Replace override" : "Override this date"}</button>`
          : `<button class="mini${eff ? " ghost" : ""}" data-aupload="${esc(mk)}|${k.slug}" ${assetStorage ? "" : 'disabled title="Link the R2 bucket first"'}>${eff ? "Replace" : "Upload"}</button>`,
        ownUp ? `<button class="mini ghost" data-adelete="${esc(dk)}|${k.slug}" title="This date returns to the series kit">Back to series kit</button>` : "",
        canva ? `<a class="mini ghost" href="${esc(canva)}" target="_blank" rel="noopener" title="Opens the design in Canva for editing">Canva</a>` : "",
        `<button class="mini ghost" data-acanva="${esc(mk)}|${k.slug}" title="Save the Canva address where this piece is edited; it saves to the ${isSeries ? "series kit, every date" : "kit"}">${canva ? "Edit link" : "Canva link"}</button>`,
      ].join("");
      return `<div class="akrow"><span class="akname">${k.name}<em>${k.spec}</em></span><span>${state}</span><span class="akact">${acts}</span></div>`;
    }).join("");
  }

  function assetCard(g, sub) {
    const st = masterKey(g.head);
    const overrides = g.series ? assets.filter(a => a.stem !== st && a.stem.endsWith("_" + st)).length : 0;
    const inherit = g.series ? ` &middot; every date inherits this kit${overrides ? `, ${overrides} date override${overrides === 1 ? "" : "s"} (see the date in the editor)` : ""}` : "";
    return `<div class="acard"><div class="ahead" data-chev>
      <span><span class="at">${esc(g.head.Title)}</span><span class="asub">${sub} &middot; <code>${esc(st)}</code> &middot; ${kitCount(st)} of 6 uploaded${inherit}</span></span>
      <span class="chev">&rsaquo;</span></div>
      <div class="aklist">${kitRowsHtml(st)}</div></div>`;
  }

  function renderAssets() {
    const box = $("#assets"); if (!box) return;
    const note = $("#assets-storage");
    if (note) note.style.display = assetStorage ? "none" : "";
    const all = groups();
    const gs = all.filter(g => !inArchive(g));
    const archived = all.length - gs.length;
    const ce = $("#arch-count-e"), ca = $("#arch-count-a");
    if (ce) ce.textContent = archived;
    if (ca) ca.textContent = archived;
    box.innerHTML = gs.map(g => assetCard(g, esc(g.series ? g.head.Series : fmt(g.head.Date)))).join("")
      || '<div class="nodata">Nothing current. New events bring their kits with them.</div>';
    renderArchive(all.filter(inArchive));
  }

  function renderArchive(gs) {
    const box = $("#archlist"); if (!box) return;
    gs.sort((a, b) => b.rows[b.rows.length - 1].Date.localeCompare(a.rows[a.rows.length - 1].Date));
    $("#archcount").textContent = gs.length
      ? `${gs.length} listing${gs.length === 1 ? "" : "s"}, newest first. Files and Canva links stay live for reference.`
      : "Empty so far. Events arrive here on their own once their last date passes.";
    box.innerHTML = gs.map(g => {
      const first = g.rows[0].Date, last = g.rows[g.rows.length - 1].Date;
      const span = g.filed
        ? (g.rows.length <= 4 ? g.rows.map(r => fmt(r.Date)).join(" · ") : `${g.rows.length} dates, ${fmt(first)} to ${fmt(last)}`) + " · out of the series"
        : g.series ? `${fmt(first)} to ${fmt(last)}` : fmt(g.head.Date);
      const why = g.status === "Archived" ? "Archived" : g.status === "Unpublished" ? "Cancelled" : "Passed";
      const sub = `${esc(span)} &middot; <span class="pill ${cls(g.status === "Live" ? "archived" : g.status)}">${why}</span> <button class="mini ghost" data-edit="${esc(g.key)}" style="margin-left:8px">Open</button>`;
      // A filed date keeps no kit of its own; the series it left still holds it.
      if (g.filed) return `<div class="acard"><div class="ahead"><span><span class="at">${esc(g.head.Title)}</span><span class="asub">${sub}</span></span></div></div>`;
      return assetCard(g, sub);
    }).join("");
  }

  async function loadAssets() {
    try { const d = await api("/api/assets"); assets = d.assets; assetStorage = d.storage; }
    catch (e) { assets = []; assetStorage = false; }
    renderAssets();
  }

  let pendingAsset = null;
  function uploadAsset(st, slug) {
    pendingAsset = { st, slug };
    const inp = $("#afile"); inp.value = ""; inp.click();
  }

  async function sendAssetFile(file) {
    const { st, slug } = pendingAsset; pendingAsset = null;
    if (file.size > 95 * 1024 * 1024) { toast("That file is over the 95 MB upload ceiling. Compress it, or keep the master in Canva.", "warn"); return; }
    toast(`Uploading ${file.name}…`);
    try {
      const r = await fetch(`/api/assets/${encodeURIComponent(st)}/${slug}`, {
        method: "PUT",
        headers: { "x-filename": encodeURIComponent(file.name), "content-type": file.type || "application/octet-stream" },
        body: file,
      });
      const d = await r.json();
      if (!r.ok) throw new Error(d.error || "Upload failed: " + r.status);
      assets = assets.filter(a => !(a.stem === st && a.kind === slug)).concat([d.asset]);
      renderAssets(); renderEvents(); renderEditorKit(); renderBookings();
      toast(`${file.name} is up. Any admin can download it from here now.`);
    } catch (e) { toast(e.message, "warn"); }
  }

  function editCanva(st, slug) {
    const a = assetOf(st, slug);
    const v = prompt("The Canva address for this piece (blank removes the link):", (a && a.canva) || "https://www.canva.com/design/");
    if (v === null) return;
    api(`/api/assets/${encodeURIComponent(st)}/${slug}`, { method: "PATCH", body: JSON.stringify({ canva: v.trim() }) })
      .then(d => {
        assets = assets.filter(x => !(x.stem === st && x.kind === slug));
        if (d.asset) assets.push(d.asset);
        renderAssets(); renderEditorKit();
        toast(v.trim() ? "Canva link saved." : "Canva link removed.");
      })
      .catch(e => toast(e.message, "warn"));
  }

  // ---------------------------------------------------------------- spaces
  // Reservations for the Level 39 rooms. Residents see only "Reserved" with the
  // space and hours on /spaces; the note stays in this admin.
  let bookings = [];

  // The guest lists behind private events, fetched per reservation when its
  // panel opens and kept for the session.
  let guestsByBooking = {};
  let pastBookingsOpen = false;
  const openGuestPanels = new Set();

  // The registration page's address: the written one when set, else the token.
  const regPath = b => `/register/${b.reg_slug || b.reg_token}`;

  function guestSection(b, past) {
    const g = guestsByBooking[b.id];
    const heads = r => r.plus_one ? 2 : 1;
    const rows = !g ? '<div class="nodata" style="padding:12px">Loading&hellip;</div>'
      : !g.length ? '<div class="nodata" style="padding:12px">Nobody registered yet. Copy the link and the host sends it to the invitees.</div>'
      : g.map(r => `<div class="srow">
          <span class="slab">${esc(r.name)}${r.plus_one ? ` <span style="color:var(--stone)">+ ${esc(r.plus_one)}</span>` : ""}${r.status === "Waitlist" ? ' <span class="pill draft">Waitlist</span>' : ""}</span>
          <span class="sgrow" style="font-size:12px;color:var(--stone)" title="${r.updated_by ? `Last change by ${esc(r.updated_by)}, ${esc((r.updated || r.created || "").slice(0, 10))}` : ""}">${r.email ? esc(r.email) + " · " : ""}${esc((r.created || "").slice(0, 10))}${r.updated_by ? ` · ${esc(r.updated_by === "guest" ? "self-registered" : r.updated_by.split("@")[0])}` : ""}${r.source ? ` · via ${esc(r.source)}` : ""}${r.arrived ? ` · in at ${new Date(r.arrived).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" })}` : ""}</span>
          <span class="eact">
            <button class="mini${r.arrived ? "" : " ghost"}" data-garrive="${r.id}|${b.id}">${r.arrived ? "Arrived ✓" : "Arrived"}</button>
            ${r.email ? `<button class="mini ghost" data-gmail="${r.id}|${b.id}" title="A ready-written email to the address they registered with">Email</button>` : ""}
            <button class="mini ghost" data-gedit="${r.id}|${b.id}" title="Fix the name, the plus one, or the email">Edit</button>
            <button class="mini ghost" data-gdel="${r.id}|${b.id}" title="Remove this registration">Remove</button>
          </span></div>`).join("");
    const confirmed = (g || []).filter(r => r.status !== "Waitlist");
    const total = confirmed.reduce((a, r) => a + heads(r), 0);
    const waitHeads = (g || []).filter(r => r.status === "Waitlist").reduce((a, r) => a + heads(r), 0);
    const inCount = (g || []).filter(r => r.arrived).length;
    // After the date the levers go quiet: no registration toggle, no link to
    // hand out, no desk add. The list itself, its print, and the marks stay.
    if (past) return `
      <div style="display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin:14px 0 12px">
        <button class="mini ghost" data-bkprint="${b.id}" title="The list as it stood, for the file">Print guest list</button>
        <span class="hint" style="margin:0">The date has passed${g ? ` · ${confirmed.length} ${confirmed.length === 1 ? "party" : "parties"}, ${total} guests${waitHeads ? `, ${waitHeads} waitlisted` : ""}, ${inCount} arrived` : ""}${(() => {
          const by = {};
          for (const r of g || []) { if (r.source) by[r.source] = (by[r.source] || 0) + 1; }
          const parts = Object.entries(by).sort((a, z) => z[1] - a[1]).map(([s, n]) => `${esc(s)} ${n}`);
          return parts.length ? ` · by link: ${parts.join(", ")}` : "";
        })()}</span>
      </div>
      ${rows}`;
    return `
      <div style="display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin:14px 0 12px">
        <button class="mini" data-bkreg="${b.id}">${b.reg_open ? "Close registration" : "Open registration"}</button>
        <button class="mini ghost" data-bkcopy="${b.id}" title="The unguessable page the host sends to invitees">Copy registration link</button>
        <a class="mini ghost" href="${esc(regPath(b))}" target="_blank" rel="noopener" title="The page invitees see, exactly as it stands">View page</a>
        <button class="mini ghost" data-bkprint="${b.id}" title="The list the desk and security run from">Print guest list</button>
        ${(() => { const st = b.reg_slug || b.reg_token; const up = assetOf(st, "web-hero");
          return `<button class="mini ghost" data-aupload="${esc(st)}|web-hero" title="A 1600 x 900 picture atop the registration page, the same size as any web hero">${up && up.uploaded ? "Replace page header" : "Upload page header"}</button>${up && up.uploaded ? `<button class="mini ghost" data-adelete="${esc(st)}|web-hero" title="The page returns to plain">Remove header</button>` : ""}`; })()}
        <span class="hint" style="margin:0">${b.reg_open ? "Registration is open" : "Registration is closed"}${b.guest_cap ? ` · cap ${b.guest_cap}` : ""}${g ? ` · ${confirmed.length} ${confirmed.length === 1 ? "party" : "parties"}, ${total} guests${waitHeads ? `, ${waitHeads} waitlisted` : ""}, ${inCount} arrived` : ""}${(() => {
          const by = {};
          for (const r of g || []) { if (r.source) by[r.source] = (by[r.source] || 0) + 1; }
          const parts = Object.entries(by).sort((a, z) => z[1] - a[1]).map(([s, n]) => `${esc(s)} ${n}`);
          return parts.length ? ` · by link: ${parts.join(", ")}` : "";
        })()}</span>
      </div>
      <div style="display:flex;gap:10px;flex-wrap:wrap;align-items:flex-end;margin-bottom:6px">
        <div class="field" style="margin:0"><label class="fl" for="g-name-${b.id}">Add at the desk</label><input class="inp" id="g-name-${b.id}" autocapitalize="words" placeholder="Guest name"></div>
        <div class="field" style="margin:0"><label class="fl" for="g-plus-${b.id}">Plus one</label><input class="inp" id="g-plus-${b.id}" autocapitalize="words" placeholder="Optional"></div>
        <button class="mini" data-gadd="${b.id}" style="margin-bottom:2px">Add</button>
      </div>
      ${rows}`;
  }

  function renderBookings() {
    const box = $("#bklist"); if (!box) return;
    const t = today();
    const ahead = bookings.filter(b => b.date >= t).sort((a, b2) => (a.date + (a.start24 || "")).localeCompare(b2.date + (b2.start24 || "")));
    $("#bkcount").textContent = ahead.length
      ? `${ahead.length} reservation${ahead.length === 1 ? "" : "s"} ahead. Residents see the space and hours only, marked Reserved, never who or why.`
      : "Nothing reserved ahead. Residents see open rooms and can walk in anytime.";
    // Every reservation folds like a unit card: the header carries what the eye
    // scans for, the body holds the working parts, and a private event's guest
    // machinery lives inside its own card.
    const gone = bookings.filter(b => b.date < t).sort((a, b2) => (b2.date + (b2.start24 || "")).localeCompare(a.date + (a.start24 || "")));
    const card = (b, past) => {
      const open = openGuestPanels.has(b.id);
      const isEvent = !!b.event_name;
      const hours = b.start ? `${esc(b.start)}${b.end_time ? " – " + esc(b.end_time) : ""}` : "";
      return `<div class="ucard${open ? " open" : ""}">
        <div class="uhead" data-bkchev="${b.id}"><span class="chev">&#8250;</span>
          <span>${esc(b.event_name || b.space)}</span>
          <span style="font-weight:400;color:var(--stone)">${esc(fmt(b.date))}${hours ? " · " + hours : ""}</span>
          <span class="ucount">${isEvent ? `${b.guest_parties || 0} ${(b.guest_parties || 0) === 1 ? "party" : "parties"} · ${b.guest_arrived || 0} in` : "reservation"}</span>
        </div>
        <div class="ubody"><div style="padding:12px 16px 16px">
          <div style="font-size:13px;color:var(--ink-soft)">${isEvent ? `${esc(b.space)}${b.host ? " · hosted by " + esc(b.host) : ""}` : esc(b.space)}${b.note ? ` · ${esc(b.note)} <span style="color:var(--stone)">(staff only)</span>` : ""}</div>
          ${past ? "" : `<div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:12px">
            <button class="mini ghost" data-bkedit="${b.id}" title="Space, date, hours, note, event name, host, cap. The page invitees see is drawn from these.">Edit</button>
            <button class="mini ghost" data-unbook="${b.id}">Remove</button>
          </div>`}
          ${isEvent ? guestSection(b, past) : ""}
        </div></div>
      </div>`;
    };
    // Passed reservations fold at the foot and keep everything: a private
    // event's guest list is the record of who came, and it stays printable.
    box.innerHTML = ahead.map(b => card(b, false)).join("") + (gone.length ? `
      <div class="srow" style="cursor:pointer;margin-top:18px" data-bkpast>
        <span class="sgrow" style="color:var(--stone)">Past reservations &middot; ${gone.length}</span>
        <span class="sval" style="color:var(--stone)">${pastBookingsOpen ? "Hide" : "Show"}</span></div>
      <div style="${pastBookingsOpen ? "" : "display:none"}">${gone.map(b => card(b, true)).join("")}</div>` : "");
    // The dashboard's Resident hosted rows read the same stores, so any guest
    // or booking change repaints both surfaces. renderRsvps never calls back.
    renderRsvps();
  }

  async function loadGuests(bookingId) {
    try {
      const d = await api("/api/guests?booking=" + bookingId);
      guestsByBooking[bookingId] = d.guests;
    } catch (e) { toast(e.message, "warn"); guestsByBooking[bookingId] = []; }
    renderBookings();
  }

  function printGuestList(b) {
    const g = guestsByBooking[b.id] || [];
    const mk = rows => {
      const lines = [];
      let n = 0;
      for (const r of rows) {
        n++; lines.push({ n, name: r.name, note: (r.email || "") + (r.source ? ` · via ${r.source}` : "") });
        if (r.plus_one) { n++; lines.push({ n, name: r.plus_one, note: `guest of ${r.name}` }); }
      }
      return lines;
    };
    const lines = mk(g.filter(r => r.status !== "Waitlist"));
    const waitLines = mk(g.filter(r => r.status === "Waitlist"));
    const w = window.open("", "_blank");
    w.document.write(`<!DOCTYPE html><html><head><title>${esc(b.event_name || "Guest list")}</title><style>
      body{font-family:Georgia,serif;color:#16161a;margin:40px;font-size:14px}
      h1{font-size:22px;margin:0 0 2px} .sub{color:#55555f;margin:0 0 6px}
      .meta{font-size:12px;color:#7a7266;margin-bottom:20px}
      table{width:100%;border-collapse:collapse}
      th{text-align:left;font-size:11px;letter-spacing:.1em;text-transform:uppercase;color:#7a7266;padding:6px 8px;border-bottom:2px solid #16161a}
      td{padding:8px;border-bottom:1px solid #ddd6cb}
      .box{display:inline-block;width:14px;height:14px;border:1.5px solid #16161a}
      .n{color:#7a7266;width:30px} .note{color:#7a7266;font-style:italic}
      @media print{ body{margin:16px} }
    </style></head><body>
    <h1>${esc(b.event_name || "Private event")} &middot; Guest List</h1>
    <p class="sub">${esc(b.space)}, 181 Fremont &middot; ${esc(fmt(b.date))}${b.start ? ` &middot; ${esc(b.start)}${b.end_time ? " – " + esc(b.end_time) : ""}` : ""}${b.host ? ` &middot; hosted by ${esc(b.host)}` : ""}</p>
    <p class="meta">${lines.length} expected guest${lines.length === 1 ? "" : "s"}${waitLines.length ? ` &middot; ${waitLines.length} on the waitlist below` : ""} &middot; guests give the event name at the door &middot; printed ${new Date().toLocaleString([], { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" })}</p>
    <table><tr><th></th><th>#</th><th>Guest</th><th></th></tr>
    ${lines.map(l => `<tr><td><span class="box"></span></td><td class="n">${l.n}</td><td>${esc(l.name)}</td><td class="note">${esc(l.note)}</td></tr>`).join("")}
    </table>
    ${waitLines.length ? `<h1 style="font-size:16px;margin-top:26px">Waitlist &middot; admitted only if seats open</h1>
    <table><tr><th></th><th>#</th><th>Guest</th><th></th></tr>
    ${waitLines.map(l => `<tr><td><span class="box"></span></td><td class="n">W${l.n}</td><td>${esc(l.name)}</td><td class="note">${esc(l.note)}</td></tr>`).join("")}
    </table>` : ""}
    </body></html>`);
    w.document.close();
    w.focus();
    w.print();
  }

  async function loadBookings() {
    try { const d = await api("/api/bookings"); bookings = d.bookings; } catch (e) {
      bookings = [];
      renderBookings();
      $("#bkcount").textContent = "Could not load reservations: " + e.message;
      return;
    }
    renderBookings();
  }

  // The tie to a calendar event: one occasion, two doors. The picker offers
  // the upcoming dates; a tie the picker no longer lists (a passed date, an
  // archived event) stays selectable so an edit never silently drops it.
  function fillBkLink(selected) {
    const sel = $("#bk-link"); if (!sel) return;
    const t = today();
    const opts = events
      .filter(e => e.Date >= t && (e.Status === "Live" || (e.Status || "Draft") === "Draft"))
      .sort((a, b2) => a.Date.localeCompare(b2.Date))
      .map(e => ({ v: stem(e), label: `${fmt(e.Date)} · ${e.Title}${(e.Status || "Draft") === "Draft" ? " · draft" : ""}` }));
    if (selected && !opts.some(o => o.v === selected))
      opts.unshift({ v: selected, label: `${selected} · (current tie)` });
    sel.innerHTML = '<option value="">Not tied</option>'
      + opts.map(o => `<option value="${esc(o.v)}"${o.v === selected ? " selected" : ""}>${esc(o.label)}</option>`).join("");
    sel.value = selected || "";
  }

  // The reservation card doubles as the editor, same as the residents card:
  // Edit fills it, the buttons swap, and the registration link never changes.
  let editingBkId = null;
  function enterBkEdit(b) {
    editingBkId = b.id;
    $("#bk-card").style.display = "";
    $("#bk-open").style.display = "none";
    $("#bk-space").value = b.space || ""; $("#bk-date").value = b.date || "";
    $("#bk-start").value = b.start || ""; $("#bk-end").value = b.end_time || "";
    $("#bk-note").value = b.note || ""; $("#bk-event").value = b.event_name || "";
    $("#bk-host").value = b.host || ""; $("#bk-cap").value = b.guest_cap || "";
    $("#bk-slug").value = b.reg_slug || "";
    $("#bk-details").value = b.details || "";
    fillBkLink(b.event_key || "");
    $("#bk-formhead").style.display = "";
    $("#bk-formhead").textContent = `Editing ${b.event_name || b.space} · ${fmt(b.date)}`;
    document.querySelector("[data-addbooking]").style.display = "none";
    $("#bk-addhint").style.display = "none";
    document.querySelector("[data-savebk]").style.display = "";
    document.querySelector("[data-cancelbk]").style.display = "";
    $("#bk-formhead").closest(".card").scrollIntoView({ behavior: "smooth", block: "start" });
  }
  function exitBkEdit() {
    editingBkId = null;
    ["#bk-space", "#bk-date", "#bk-start", "#bk-end", "#bk-note", "#bk-event", "#bk-host", "#bk-cap", "#bk-slug", "#bk-details"]
      .forEach(s => { $(s).value = ""; });
    if ($("#bk-link")) $("#bk-link").value = "";
    $("#bk-formhead").style.display = "none";
    // The form folds away when it is not in hand; Reserve a Space brings it back.
    $("#bk-card").style.display = "none";
    $("#bk-open").style.display = "";
    document.querySelector("[data-addbooking]").style.display = "";
    $("#bk-addhint").style.display = "";
    document.querySelector("[data-savebk]").style.display = "none";
  }
  async function saveBkEdit() {
    const b = bookings.find(x => x.id === editingBkId); if (!b) { exitBkEdit(); return; }
    const space = $("#bk-space").value.trim(), date = $("#bk-date").value;
    if (!space || !date) { toast("A space and a date are needed.", "warn"); return; }
    try {
      const d = await api("/api/bookings/" + b.id, { method: "PATCH", body: JSON.stringify({
        space, date, start: tidyTime($("#bk-start").value), end: tidyTime($("#bk-end").value),
        note: $("#bk-note").value.trim(), event_name: $("#bk-event").value.trim(),
        host: $("#bk-host").value.trim(), guest_cap: $("#bk-cap").value ? Number($("#bk-cap").value) : null,
        reg_slug: $("#bk-slug").value.trim(), details: $("#bk-details").value.trim(),
        event_key: $("#bk-link").value,
      }) });
      Object.assign(b, d.booking);
      renderBookings();
      exitBkEdit();
      toast("Saved. The Spaces page and the registration page both show it now.");
    } catch (e) { toast(e.message, "warn"); }
  }

  // The desk's corrections to a registration, in one small dialog: a fixed
  // spelling, a plus one added or dropped, a right email for the updates.
  async function editGuestFlow(gid, bid) {
    const g = (guestsByBooking[bid] || []).find(x => String(x.id) === gid);
    if (!g) return;
    const res = await dialog(`Edit ${g.name}'s registration`,
      "Fix a spelling, add or drop the plus one, or correct the email.",
      [{ label: "Save the changes", kind: "primary", value: "save" }, { label: "Never mind", kind: "quiet", value: null }],
      [{ id: "name", label: "Name", value: g.name || "" },
       { id: "plus", label: "Plus one, blank for none", value: g.plus_one || "" },
       { id: "email", label: "Email", value: g.email || "" }]);
    if (!res || !res.value) return;
    const name = res.fields.name.trim();
    if (!name) { toast("A name is needed.", "warn"); return; }
    try {
      const d = await api("/api/guests/" + gid, { method: "PATCH", body: JSON.stringify({
        name, plus_one: res.fields.plus.trim(), email: res.fields.email.trim() }) });
      Object.assign(g, { name: d.guest.name, plus_one: d.guest.plus_one, email: d.guest.email });
      renderBookings();
      toast("Saved.");
    } catch (e) { toast(e.message, "warn"); }
  }

  async function addBooking() {
    const body = {
      space: $("#bk-space").value.trim(), date: $("#bk-date").value,
      start: tidyTime($("#bk-start").value), end: tidyTime($("#bk-end").value),
      note: $("#bk-note").value.trim(),
      event_name: $("#bk-event").value.trim(), host: $("#bk-host").value.trim(),
      guest_cap: $("#bk-cap").value ? Number($("#bk-cap").value) : null,
      reg_slug: $("#bk-slug").value.trim(), details: $("#bk-details").value.trim(),
      event_key: $("#bk-link").value,
    };
    if (!body.space || !body.date) { toast("A location and a date are needed.", "warn"); return; }
    try {
      const d = await api("/api/bookings", { method: "POST", body: JSON.stringify(body) });
      bookings.push(d.booking); renderBookings();
      exitBkEdit();
      toast(body.event_name
        ? "Reserved. Open its Guests panel to switch on registration and copy the link for the host."
        : "Reserved. It shows on the Spaces page immediately.");
    } catch (e) { toast(e.message, "warn"); }
  }

  // ---------------------------------------------------------------- delete drafts
  // Only drafts delete: residents never saw one, so nothing real is lost.
  // Anything ever published keeps its history through Unpublish then Archive.
  async function deleteDraftGroup(key) {
    const g = groups().find(x => x.key === key); if (!g) return;
    const n = g.rows.length;
    if (!confirm(n === 1
      ? `Delete the draft of "${g.head.Title}"? Residents never saw it.`
      : `Delete all ${n} dates of the draft "${g.head.Title}"? Residents never saw any of them.`)) return;
    const goneIds = new Set();
    let firstErr = "";
    for (const r of g.rows) {
      try { await api("/api/events/" + encodeURIComponent(r.id), { method: "DELETE" }); goneIds.add(r.id); }
      catch (e) { if (!firstErr) firstErr = e.message; }
    }
    events = events.filter(e => !goneIds.has(e.id));
    renderAll();
    if (goneIds.size < n) toast(`Deleted ${goneIds.size} of ${n}. ${firstErr}`, "warn");
    else toast(n === 1 ? "Draft deleted." : `Deleted all ${n} dates of the draft.`);
  }

  // One date of a draft series can leave without the rest: the calendar-app
  // gesture ("delete only this event") for drafts. Server-side the DELETE is
  // Draft-only, so a published date can never fall through this door.
  async function deleteDraftRow(key, id) {
    const g = groups().find(x => x.key === key); if (!g) return;
    const r = g.rows.find(x => String(x.id) === String(id)); if (!r) return;
    const others = g.rows.length - 1;
    const tail = others === 0 ? "" : others === 1 ? " The other date stays." : ` The other ${others} dates stay.`;
    if (!confirm(`Delete ${fmt(r.Date)} from "${r.Title}"? Residents never saw it.${tail}`)) return;
    try { await api("/api/events/" + encodeURIComponent(r.id), { method: "DELETE" }); }
    catch (e) { toast(e.message, "warn"); return; }
    events = events.filter(e => e.id !== r.id);
    if (editing && editing.row && editing.row.id === r.id) { editing = null; go("events"); }
    renderAll();
    toast(others ? `${fmt(r.Date)} deleted; the series keeps its other date${others === 1 ? "" : "s"}.` : "Draft deleted.");
  }

  // ---------------------------------------------------------------- staff calendar
  // The month grid for staff eyes: every event in every state, including what
  // residents cannot see yet, each day opening straight into the editor.
  let acalYM = null;
  function moveAdminCal(step) {
    const t = today().slice(0, 7);
    if (!acalYM || step === 0) acalYM = t;
    if (step) {
      let [y, m] = acalYM.split("-").map(Number);
      m += step; if (m > 12) { m = 1; y++; } if (m < 1) { m = 12; y--; }
      acalYM = `${y}-${String(m).padStart(2, "0")}`;
      // Finished months leave the calendar everywhere; the Archive keeps history.
      if (acalYM < t) acalYM = t;
    }
    renderAdminCal();
  }
  function renderAdminCal() {
    const box = $("#acal"); if (!box) return;
    if (!acalYM) acalYM = today().slice(0, 7);
    const [y, m] = acalYM.split("-").map(Number);
    $("#acal-label").textContent = ["January","February","March","April","May","June","July",
      "August","September","October","November","December"][m - 1] + " " + y;
    const first = new Date(y, m - 1, 1, 12);
    const days = new Date(y, m, 0).getDate();
    const t = today();
    const by = new Map();
    for (const e of events) {
      // Cancelled and archived listings keep their full record in the Archive;
      // the working calendar carries only what is live or being drafted, so a
      // cleared date reads as clear instead of haunting the grid.
      if (e.Status === "Unpublished" || e.Status === "Archived") continue;
      if ((e.Date || "").slice(0, 7) !== acalYM) continue;
      if (!by.has(e.Date)) by.set(e.Date, []);
      by.get(e.Date).push(e);
    }
    let html = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"].map(d => `<div class="adow">${d}</div>`).join("");
    for (let i = 0; i < first.getDay(); i++) html += '<div class="acell out"></div>';
    for (let d = 1; d <= days; d++) {
      const iso = `${acalYM}-${String(d).padStart(2, "0")}`;
      const evs = (by.get(iso) || []).sort((a, b) => (a.Start24 || "").localeCompare(b.Start24 || ""));
      // The desk looks without editing: the same grid, and a chip opens the
      // view-only record below it rather than the editor.
      const chip = e => role === "desk"
        ? `<button class="acev st-${cls(e.Status)}${iso < t ? " past" : ""}" data-acalqv="${esc(String(e.id))}" title="A view-only look at ${esc(e.Title)}"><span class="at">${esc(e.Start || "")}</span> ${esc(e.Title)}</button>`
        : `<button class="acev st-${cls(e.Status)}${iso < t ? " past" : ""}" data-acev="${esc(String(e.id))}" title="${esc(e.Status || "Draft")}${e.Draft ? ", edits pending" : ""}"><span class="at">${esc(e.Start || "")}</span> ${esc(e.Title)}</button>`;
      html += `<div class="acell${iso === t ? " tod" : ""}"><div class="adn">${d}</div>`
        + evs.map(chip).join("")
        + `</div>`;
    }
    box.innerHTML = html;
    const qv = $("#acal-qv"); if (qv) { qv.style.display = "none"; qv.innerHTML = ""; }
    const sub2 = $("#acal-sub");
    if (sub2 && role === "desk")
      sub2.textContent = "The month at a glance: what residents see, plus drafts still taking shape. Event changes are Resident Experiences’ side of the desk.";
  }

  // Combo fields: the arrow opens the standing list (Locations and Hosts, kept
  // under Settings); typing stays free, so a one-off place never has to join
  // the list. Any tap elsewhere closes an open menu.
  document.addEventListener("click", ev => {
    const pick = ev.target.closest("[data-combopick]");
    if (pick) {
      const menu = pick.closest(".combo-menu");
      const input = document.getElementById(menu.dataset.comboMenu);
      input.value = pick.dataset.combopick;
      menu.classList.remove("open");
      input.dispatchEvent(new Event("change"));
      return;
    }
    const cb = ev.target.closest(".combo-btn");
    $$(".combo-menu.open").forEach(m => {
      if (!cb || m.dataset.comboMenu !== cb.dataset.combo.split("|")[0]) m.classList.remove("open");
    });
    if (!cb) return;
    const [inputId, listName] = cb.dataset.combo.split("|");
    const menu = document.querySelector(`[data-combo-menu="${CSS.escape(inputId)}"]`);
    const opts = listName === "hosts" ? listSettings.hosts : listSettings.locations;
    menu.innerHTML = opts.length
      ? opts.map(o => `<button type="button" data-combopick="${esc(o)}">${esc(o)}</button>`).join("")
      : '<button type="button" disabled style="color:var(--stone);cursor:default">Nothing listed yet; add options under Settings</button>';
    menu.classList.toggle("open");
  });

  // Info popovers: one open at a time, any other tap closes it.
  document.addEventListener("click", ev => {
    const ib = ev.target.closest(".ib");
    $$(".iwrap.open").forEach(w => { if (!ib || w !== ib.parentElement) w.classList.remove("open"); });
    if (ib) ib.parentElement.classList.toggle("open");
  });

  function renderAll() { renderEvents(); renderDash(); renderAssets(); renderAdminCal(); }

  // ---------------------------------------------------------------- csv export
  function csvCell(v) { v = String(v == null ? "" : v); return /[",\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; }
  function exportCsv() {
    const a = analytics || { byDay: [], bySource: [], byDevice: [], visits: 0, pageviews: 0, sample: false };
    const t = today();
    const upcoming = events.filter(e => e.Status === "Live" && e.Date >= t);
    const rows = [];
    rows.push(["181 Fremont Resident Experiences, analytics export"]);
    rows.push(["Exported", t, a.sample ? "SAMPLE FIGURES, site not yet collecting" : `last ${days} days`]);
    rows.push([]);
    rows.push(["Totals"]); rows.push(["Visits", a.visits]); rows.push(["Page views", a.pageviews]);
    rows.push(["Live upcoming dates", upcoming.length]);
    rows.push([]);
    rows.push(["Visits by day"]); rows.push(["Date", "Visits", "Page views"]);
    for (const d of a.byDay) rows.push([d.date, d.visits, d.views]);
    rows.push([]);
    rows.push(["Traffic by source"]); rows.push(["Source", "Visits"]);
    for (const s2 of a.bySource) rows.push([s2.label, s2.visits]);
    rows.push([]);
    rows.push(["Devices"]); rows.push(["Device", "Page views"]);
    for (const d of a.byDevice) rows.push([d.device, d.views]);
    rows.push([]);
    rows.push(["Live calendar by category"]); rows.push(["Category", "Upcoming dates"]);
    for (const c of CATS) { const n = upcoming.filter(e => e.Category === c).length; if (n) rows.push([c, n]); }
    const sums = rsvpSummary();
    rows.push([]);
    rows.push(["RSVPs by event, upcoming", "resident figures; staff role accounts sit in their own column"]);
    rows.push(["Date", "Event", "Type", "Parties", "Heads", "Capacity", "Waitlisted heads", "Staff heads"]);
    for (const s2 of sums) {
      const e = events.find(x => stem(x) === s2.key);
      rows.push([s2.date, s2.title, s2.type, s2.resParties, s2.resHeads, e && e.Capacity ? e.Capacity : "", s2.resWaitHeads, s2.roleHeads || ""]);
    }
    if (!sums.length) rows.push(["No RSVPs yet"]);
    // Attendance, once the door starts marking arrivals: RSVPed beside came
    // is the honest pair of numbers for the board.
    const past = rsvpSummaries().past;
    if (past.length) {
      rows.push([]);
      rows.push(["Attendance, past events", "resident figures; staff role accounts sit in their own column"]);
      rows.push(["Date", "Event", "Confirmed heads", "Arrived heads", "Parties marked", "Staff heads"]);
      for (const s2 of past) rows.push([s2.date, s2.title, s2.resHeads,
        s2.arrivedMarks ? s2.resArrivedHeads : "not marked", s2.arrivedMarks || "", s2.roleHeads || ""]);
    }
    rows.push([]);
    rows.push(["Messages"]);
    rows.push(["Awaiting reply", msgs.filter(m => m.state === "New").length]);
    rows.push(["Replied", msgs.filter(m => m.state === "Replied").length]);
    const csv = rows.map(r => r.map(csvCell).join(",")).join("\r\n");
    const blob = new Blob(["\ufeff" + csv], { type: "text/csv;charset=utf-8" });
    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = `181fremont-analytics-${t}-${days}d.csv`;
    document.body.appendChild(link); link.click(); link.remove();
    setTimeout(() => URL.revokeObjectURL(link.href), 5000);
    toast("Downloaded. The file opens straight into Excel.");
  }

  // ---------------------------------------------------------------- boot
  async function loadAnalytics() {
    try { analytics = await api("/api/analytics?days=" + days); } catch (e) { analytics = null; }
    renderDash();
  }

  // ---------------------------------------------------------------- the Black Book
  // The front desk's city guide: a resident calls down for a recommendation,
  // the desk types a word, and every fact needed to answer (and to book) is
  // on one card. Three sources, each saying when it last spoke:
  //   the file   source/guide_places.json, what the weekly check found on each
  //              place's own website ("Information automatically updated on")
  //   the team   corrections typed at the desk, laid over the file field by
  //              field, and the stamp of whoever phoned to verify the listing
  //              ("Location information last verified on, by")
  //   the house  our connection there
  // The team can also add a place of its own: a whole record kept beside the
  // file's, set on the map by a click, and corrected like any other.
  // Every change by anyone, the system included, is in the listing's History.
  // The map is our own two-tone drawing, never a map service: the tower in
  // red at the center, and whichever place is under the hand lit in gold.
  const GD_DAYS = ["sun", "mon", "tue", "wed", "thu", "fri", "sat"];
  const GD_WEEK = [["mon", "Monday"], ["tue", "Tuesday"], ["wed", "Wednesday"], ["thu", "Thursday"], ["fri", "Friday"], ["sat", "Saturday"], ["sun", "Sunday"]];
  const GD_STOP = new Set("restaurant restaurants food foods place places spot spots a an the for with in and of on at good great best nice cuisine near to me somewhere something anything some any want looking".split(" "));
  const GD_MICH = { "3": "Michelin · three stars", "2": "Michelin · two stars", "1": "Michelin · one star", bib: "Michelin · Bib Gourmand", guide: "In the Michelin Guide" };
  const GD_QUICK = ["French", "Italian", "Japanese", "Steakhouse", "Seafood", "Chinese"];
  const GD_FLAGS = [["michelin", "Michelin"], ["open", "Open now"], ["walk", "Walkable"]];
  const GD_GOLD = "#e8b23a", GD_GROUND = "#232220", GD_STREET = "#e9e3d8";
  // Every fact the team can correct, as one flat list: the edit form, the
  // edits laid over the file, and the History all speak in these names.
  const GD_FIELDS = [["name", "Name"], ["cuisines", "Cuisine"], ["neighborhood", "Neighborhood"], ["price", "Price"], ["michelin", "Michelin"],
    ["address", "Address"], ...GD_WEEK.map(([k, n]) => ["hours_" + k, n + " hours"]), ["hours_note", "Hours note"],
    ["phone", "Phone"], ["website", "Website"], ["email", "Email"], ["book_how", "Reservations"], ["book_url", "Booking link"],
    ["description", "Description"], ["desk_note", "Before you quote it"]];
  const GD_LABEL = { ...Object.fromEntries(GD_FIELDS), latlon: "Map position", connection: "Our connection", connection_note: "Connection note" };
  // The dot on the map travels as "lat,lon" text, so moving it is an edit like any other.
  const gdSpot = s => { const m = /^(-?\d+(?:\.\d+)?),(-?\d+(?:\.\d+)?)$/.exec(String(s || "").trim()); return m ? { lat: Number(m[1]), lon: Number(m[2]) } : null; };
  function gdFlat(p) {
    const b = p.book || {};
    const f = { name: p.name || "", cuisines: (p.cuisines || []).join(", "), neighborhood: p.neighborhood || "", price: p.price || "",
      michelin: p.michelin || "", address: p.address || "", hours_note: p.hours_note || "", phone: p.phone || "", website: p.website || "",
      email: p.email || "", book_how: b.how || "", book_url: b.url || "", description: p.description || "", desk_note: p.desk_note || "",
      latlon: p.lat != null && p.lon != null ? `${p.lat},${p.lon}` : "" };
    for (const [k] of GD_WEEK) f["hours_" + k] = (p.hours && p.hours[k]) || "";
    return f;
  }
  function gdUnflat(base, f) {
    const anyHours = GD_WEEK.some(([k]) => f["hours_" + k]), at = gdSpot(f.latlon) || { lat: base.lat, lon: base.lon };
    return { ...base, lat: at.lat, lon: at.lon, name: f.name, cuisines: f.cuisines.split(",").map(s => s.trim()).filter(Boolean), neighborhood: f.neighborhood,
      price: f.price || null, michelin: f.michelin || null, address: f.address, hours_note: f.hours_note || null,
      phone: f.phone || null, website: f.website || null, email: f.email || null, book: { how: f.book_how || null, url: f.book_url || null },
      description: f.description, desk_note: f.desk_note || null,
      hours: anyHours ? Object.fromEntries(GD_WEEK.map(([k]) => [k, f["hours_" + k] || null])) : null };
  }
  let gd = null;

  const gdUrl = u => /^https?:\/\//i.test(u || "") ? u : "";
  const gdHost = u => { try { return new URL(u).hostname.replace(/^www\./, ""); } catch (e) { return u || ""; } };
  const gdPlain = s => String(s || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
  const gdClock = m => { m = ((m % 1440) + 1440) % 1440; const h = Math.floor(m / 60), mm = m % 60; return `${h % 12 || 12}:${String(mm).padStart(2, "0")} ${h < 12 ? "AM" : "PM"}`; };
  const gdDate = iso => { if (!iso) return ""; const d = new Date(String(iso).length <= 10 ? iso + "T12:00:00" : iso); return isNaN(d) ? iso : d.toLocaleDateString("en-US", { timeZone: "America/Los_Angeles", month: "short", day: "numeric", year: "numeric" }); };
  const gdStamp = iso => String(iso).length <= 10 ? gdDate(iso) : gdDate(iso) + ", " + new Date(iso).toLocaleTimeString("en-US", { timeZone: "America/Los_Angeles", hour: "numeric", minute: "2-digit" });

  function gdMiles(a, b) {
    const R = 3958.8, rad = x => x * Math.PI / 180;
    const dLat = rad(b.lat - a.lat), dLon = rad(b.lon - a.lon);
    const h = Math.sin(dLat / 2) ** 2 + Math.cos(rad(a.lat)) * Math.cos(rad(b.lat)) * Math.sin(dLon / 2) ** 2;
    return 2 * R * Math.asin(Math.sqrt(h));
  }
  function gdCompass(a, b) {
    const dy = b.lat - a.lat, dx = (b.lon - a.lon) * Math.cos(a.lat * Math.PI / 180);
    const deg = (Math.atan2(dx, dy) * 180 / Math.PI + 360) % 360;
    return ["north", "northeast", "east", "southeast", "south", "southwest", "west", "northwest"][Math.round(deg / 45) % 8];
  }
  // Straight-line miles are exact; the minutes are an honest estimate (a city
  // grid adds about a quarter to the walk; a car averages twelve miles an hour
  // downtown and twenty beyond, plus the wait for it), and they read as
  // "about" everywhere.
  function gdTravel(mi) {
    if (mi < 0.08) return "a few steps away";
    if (mi <= 1.2) { const m = Math.max(2, Math.round(mi * 1.25 * 20)); return `about a ${m} minute walk`; }
    // downtown crawls; past the first two miles the streets open up
    const m = Math.round(3 + 1.35 * (Math.min(mi, 2) * 5 + Math.max(0, mi - 2) * 3)); return `about ${m} minutes by car`;
  }
  const gdMi = mi => mi < 0.1 ? "under 0.1 mi" : `${mi.toFixed(1)} mi`;
  const gdProx = p => `${gdMi(p.mi)} ${p.dir} · ${gdTravel(p.mi)}`;

  // Hours are kept as words a person can read aloud. When a day is nothing
  // but clean ranges the card can also say open or closed right now; anything
  // looser ("Seatings at 5:00 and 8:00") is shown as written, never guessed.
  function gdRanges(s) {
    const one = "\\d{1,2}:\\d{2} [AP]M to \\d{1,2}:\\d{2} [AP]M";
    if (!s || !new RegExp(`^${one}(, ${one})*$`).test(s)) return null;
    const mins = (h, m, ap) => (Number(h) % 12 + (ap === "P" ? 12 : 0)) * 60 + Number(m);
    return [...s.matchAll(/(\d{1,2}):(\d{2}) ([AP])M to (\d{1,2}):(\d{2}) ([AP])M/g)].map(x => {
      const a = mins(x[1], x[2], x[3]); let b = mins(x[4], x[5], x[6]); if (b <= a) b += 1440; return [a, b];
    });
  }
  function gdNow() {
    const parts = new Intl.DateTimeFormat("en-US", { timeZone: "America/Los_Angeles", weekday: "short", hour: "numeric", minute: "numeric", hour12: false }).formatToParts(new Date());
    const get = t => (parts.find(x => x.type === t) || {}).value || "";
    return { day: get("weekday").toLowerCase().slice(0, 3), mins: (Number(get("hour")) % 24) * 60 + Number(get("minute")) };
  }
  function gdStatus(p) {
    const now = gdNow(), t = p.hours && p.hours[now.day];
    if (!t) return { cls: "", text: "Hours by phone" };
    if (t === "Closed") return { cls: "shut", text: "Closed today" };
    const r = gdRanges(t);
    if (!r) return { cls: "", text: "Today: " + t };
    for (const [a, b] of r) if (now.mins >= a && now.mins < b) return { cls: "open", open: true, text: "Open now until " + gdClock(b) };
    const next = r.find(([a]) => a > now.mins);
    return next ? { cls: "", text: "Opens " + gdClock(next[0]) + " today" } : { cls: "shut", text: "Closed for the day" };
  }

  function gdBoot() {
    if (gd) { gdRender(); return; }
    let places = [], map = null, verified = "";
    try { const j = JSON.parse($("#guide-places").textContent); places = j.places || []; verified = j.auto_updated || ""; } catch (e) {}
    try { map = JSON.parse($("#guide-map").textContent); } catch (e) {}
    const home = map ? map.home : { lat: 37.789788, lon: -122.395356 };
    gd = { base: places, added: [], places: [], map, home, verified, notes: {}, log: [], q: "", flags: new Set(), active: null, hover: null,
      pick: "near", view: "near", shown: [], editing: null, history: null, placing: false, draft: null,
      sys: {}, props: [], runs: {}, sites: {}, removed: [], checking: null, prefill: null, addFrom: null, showGone: false };
    gdBuild(); gdDrawMaps(); gdRender();
    gdReload().then(() => gdLook(false));
  }
  // Everything the book keeps in the database, read fresh: the team's notes,
  // the places it added, the system's own reading, and what waits on a person.
  function gdTake(r) {
    r = r || {};
    gd.notes = r.notes || {}; gd.log = r.log || []; gd.added = r.added || [];
    gd.sys = r.sys || {}; gd.props = r.props || []; gd.runs = r.runs || {}; gd.sites = r.sites || {};
    const keep = gd.active; gdBuild(); gdRender(); gd.active = keep; gdMark();
  }
  async function gdReload() { try { gdTake(await api("/api/guide")); } catch (e) {} }
  // The system's reading of one place: the file, with what a person has taken
  // from a check and the facts the system owns (ratings, the checked-on date)
  // laid over it. A reading older than the file's own date gives way to the file.
  function gdSysOf(b0) {
    const s = gd.sys[b0.id] || {}, fresh = k => s[k] && (!b0.auto_updated || String(s[k].at).slice(0, 10) >= b0.auto_updated);
    let b = b0;
    if (fresh("ratings")) { try { b = { ...b, ratings: JSON.parse(s.ratings.v) }; } catch (e) {} }
    if (fresh("auto_updated")) b = { ...b, auto_updated: s.auto_updated.v };
    const file = gdFlat(b);
    for (const k of Object.keys(file)) if (fresh(k)) file[k] = s[k].v;
    return { b, file };
  }
  const GD_ALERT = { _down: "Its website is not answering.", _page: "Its website changed.", _phone: "Its phone number may have changed.", _closing: "It may be closing." };
  const gdWaits = p => p.props.length || p.alerts.length || p.conflicts.length;
  const gdDue = p => { const n = gd.notes[p.id]; return !n || !n.verified_at || Date.now() - Date.parse(n.verified_at) > 60 * 86400000; };
  // The listing the desk sees: the file's record with the team's edits laid
  // over it. A team edit wins until someone settles it; when the weekly check
  // later changes a field the team had corrected, both readings are shown.
  function gdBuild() {
    gd.removed = [];
    gd.places = [...gd.base, ...gd.added].map(b0 => {
      const { b, file } = gdSysOf(b0), flat = { ...file }, n = gd.notes[b.id], conflicts = [];
      for (const [k, e] of Object.entries((n && n.edits) || {})) {
        if (!(k in flat) || e.v === file[k]) continue;
        if (e.base !== file[k] && k !== "latlon") conflicts.push({ field: k, ours: e.v, theirs: file[k] });
        flat[k] = e.v;
      }
      const p = gdUnflat(b, flat);
      p.file = file; p.flat = flat; p.conflicts = conflicts;
      // what a check found and nobody has settled, and the website look's notices
      p.props = gd.props.filter(x => x.place === b.id && x.field[0] !== "_" && x.field in flat && x.now !== flat[x.field]);
      p.alerts = gd.props.filter(x => x.place === b.id && x.field[0] === "_" && x.field !== "_add");
      p.mi = gdMiles(gd.home, p); p.dir = gdCompass(gd.home, p);
      p.hay = " " + gdPlain([p.name, p.kind, (p.cuisines || []).join(" "), p.neighborhood, (p.good_for || []).join(" "), p.description,
        p.price, p.michelin ? "michelin " + (p.michelin === "bib" ? "bib gourmand" : p.michelin === "guide" ? "guide" : "star starred") : ""].join(" ")).replace(/[^a-z0-9$]+/g, " ");
      if (n && n.removed) { gd.removed.push(p); return null; }     // taken out of the book by the team
      return p;
    }).filter(Boolean);
    gd.places.sort((a, b) => a.mi - b.mi);
  }

  function gdTokens(q) { return gdPlain(q).replace(/[^a-z0-9$]+/g, " ").split(" ").filter(t => t && !GD_STOP.has(t)); }
  function gdFind() {
    // "three stars", "2 star", "one michelin star" ask for an exact count
    let stars = null;
    const asked = gdPlain(gd.q).replace(/\b(one|two|three|1|2|3)[\s-]*(michelin[\s-]*)?stars?\b/, (m, n) => { stars = { one: "1", two: "2", three: "3" }[n] || n; return " "; });
    const tokens = gdTokens(asked);
    const word = (p, t) => p.hay.includes(" " + t) || (t.length > 3 && t.endsWith("s") && p.hay.includes(" " + t.slice(0, -1)));
    const since = p => (gd.notes[p.id] || {}).verified_at || "";
    const pool = gd.flags.has("call") ? gd.places.slice().sort((a, b) => since(a).localeCompare(since(b)) || a.mi - b.mi) : gd.places;
    return pool.filter(p => {
      if (stars && p.michelin !== stars) return false;
      if (gd.flags.has("settle") && !gdWaits(p)) return false;
      if (gd.flags.has("call") && !gdDue(p)) return false;
      if (gd.flags.has("michelin") && !p.michelin) return false;
      if (gd.flags.has("open") && !gdStatus(p).open) return false;
      if (gd.flags.has("walk") && p.mi > 0.8) return false;
      return tokens.every(t => {
        if (t === "open") return !!gdStatus(p).open;
        if (["walk", "walkable", "walking", "close", "closest", "nearby"].includes(t)) return p.mi <= 0.8;
        return word(p, t);
      });
    });
  }

  // ---- the cards
  function gdConn(p) {
    const n = gd.notes[p.id];
    const line = n && n.connected ? `<strong>Yes</strong> · ${esc(n.contact || "name not recorded")}${n.phone ? ` · <a href="tel:${esc(n.phone.replace(/[^0-9+]/g, ""))}">${esc(n.phone)}</a>` : ""}` : "None on file";
    return `${line} <button class="gdlink" data-gd="conn|${p.id}">${n ? "Edit" : "Add"}</button>${n && n.note ? `<div class="gdsub">${esc(n.note)}</div>` : ""}`;
  }
  function gdWeek(p) {
    if (!p.hours) return "";
    const today = gdNow().day;
    return `<details class="gdweek"><summary>The week</summary><table>${GD_WEEK.map(([k, name]) =>
      `<tr class="${k === today ? "today" : ""}"><td>${name}</td><td>${esc(p.hours[k] || "By phone")}</td></tr>`).join("")}</table></details>`;
  }
  const gdWho = w => !w ? "the team" : /^system$/i.test(w) ? "System" : invName(w);
  function gdProv(p) {
    const n = gd.notes[p.id] || {};
    return `<div class="gdprov">
      ${p.team ? `<div>Added by the team on: <b>${esc(gdDate(p.added_at))}</b> by: <b>${esc(gdWho(p.added_by))}</b> · kept current by the team</div>`
        : `<div>Information automatically updated on: <b>${esc(gdDate(p.auto_updated))}</b></div>`}
      <div>Location information last verified on: ${n.verified_at ? `<b>${esc(gdDate(n.verified_at))}</b> by: <b>${esc(gdWho(n.verified_by))}</b>` : "<b>not yet verified by phone</b>"}</div>
    </div>`;
  }
  function gdHistory(p) {
    const say = c => !c ? "" : Object.entries(c).map(([k, v]) => {
      const [a, b] = Array.isArray(v) ? v : ["", v];
      if (k === "latlon") return `<div class="c"><i>Map position</i> the dot was moved</div>`;
      return `<div class="c"><i>${esc(GD_LABEL[k] || k)}</i> ${a ? `&ldquo;${esc(a)}&rdquo;` : "<em>empty</em>"} &rarr; ${b ? `&ldquo;${esc(b)}&rdquo;` : "<em>empty</em>"}</div>`;
    }).join("");
    // a finding that was declined changed nothing: say what was read and what stayed
    const kept = c => !c ? "" : Object.entries(c).map(([k, v]) =>
      `<div class="c"><i>${esc(GD_LABEL[k] || k)}</i> the check read ${v[1] ? `&ldquo;${esc(v[1])}&rdquo;` : "<em>nothing</em>"}; the card stayed as it was</div>`).join("");
    const rows = [...gd.log.filter(h => h.place === p.id).map(h => ({ at: h.at, who: gdWho(h.who), action: h.action, changes: h.changes })),
      ...(p.history || []).map(h => ({ at: h.at, who: "System", action: h.action, changes: h.changes }))]
      .sort((a, b) => String(b.at).localeCompare(String(a.at)));
    return `<div class="gdhist"><div class="hh">History of this listing · newest first</div>${rows.map(h =>
      `<div class="h"><span class="w">${esc(gdStamp(h.at))}</span><span class="who">${esc(h.who)}</span><span class="what"><b>${esc(h.action)}</b>${/^Kept the card/.test(h.action) ? kept(h.changes) : say(h.changes)}</span></div>`).join("")
      || '<div class="h">Nothing yet.</div>'}</div>`;
  }
  // The edit form: every fact on the card, as the team would correct it after
  // a call. Saving stores only what differs from the card, signed and logged.
  function gdEditCard(p) {
    const f = p.flat, i = text => `<span class="iwrap"><button type="button" class="ib" aria-label="What this does">i</button><span class="ipop">${text}</span></span>`;
    const inp = (k, label, extra) => `<div class="field ${extra && extra.cls || ""}"><label class="fl" for="gde-${k}">${label}</label><input class="inp" id="gde-${k}" data-gdf="${k}" value="${esc(f[k])}" ${extra && extra.attrs || 'autocapitalize="sentences"'}></div>`;
    const sel = (k, label, opts) => `<div class="field"><label class="fl" for="gde-${k}">${label}</label><select class="inp" id="gde-${k}" data-gdf="${k}">${opts.map(([v, t]) => `<option value="${v}"${f[k] === v ? " selected" : ""}>${t}</option>`).join("")}</select></div>`;
    const area = (k, label, rows) => `<div class="field wide"><label class="fl" for="gde-${k}">${label}</label><textarea class="inp" id="gde-${k}" data-gdf="${k}" rows="${rows}">${esc(f[k])}</textarea></div>`;
    return `<article class="gdcard gdedit on" data-gdcard="${p.id}">
      <div class="gdedhead">${p.isNew ? "Adding a place to the book" : `Editing <strong>${esc(p.name)}</strong>`}</div>
      <div class="gdform">
        ${inp("name", "Name", { cls: "wide", attrs: 'autocapitalize="words"' })}
        ${inp("cuisines", "Cuisine, comma between", { attrs: 'autocapitalize="words"' })}
        ${inp("neighborhood", "Neighborhood", { attrs: 'autocapitalize="words"' })}
        ${sel("price", "Price", [["", "Not shown"], ["$", "$"], ["$$", "$$"], ["$$$", "$$$"], ["$$$$", "$$$$"]])}
        ${sel("michelin", "Michelin", [["", "None"], ["guide", "In the Michelin Guide"], ["bib", "Bib Gourmand"], ["1", "One star"], ["2", "Two stars"], ["3", "Three stars"]])}
        ${inp("address", "Address", { cls: "wide", attrs: 'autocapitalize="words"' })}
        <div class="field wide"><div class="flrow"><label class="fl">On the map</label>${i("Every distance in the book is measured from this dot. Choose <strong>Set on the map</strong>, then click the spot where the place stands. Zoom in first and the street names appear. When an address changes, move the dot too.")}</div>
          <div class="gdpos"><span id="gde-posline"></span><button type="button" class="mini ghost" data-gd="place|${p.id}">Set on the map</button></div>
          <input type="hidden" id="gde-latlon" data-gdf="latlon" value="${esc(f.latlon)}"></div>
        <div class="field wide"><div class="flrow"><label class="fl">Hours</label>${i("Write a day as <strong>Closed</strong>, or as times exactly like <strong>11:30 AM to 2:30 PM, 5:00 PM to 9:30 PM</strong>. Written that way, the card can say Open now or Closed on its own. Anything looser, such as Seatings at 5:00 PM and 8:00 PM, is shown just as typed. Leave a day empty when the place gives no hours for it.")}</div>
          <div class="gdhours">${GD_WEEK.map(([k, n]) => `<label for="gde-hours_${k}">${n}</label><input class="inp" id="gde-hours_${k}" data-gdf="hours_${k}" value="${esc(f["hours_" + k])}" autocapitalize="none" placeholder="Closed, or 5:00 PM to 9:30 PM">`).join("")}</div></div>
        ${inp("hours_note", "Hours note", { cls: "wide" })}
        ${inp("phone", "Phone", { attrs: 'type="tel" inputmode="tel" autocapitalize="none"' })}
        ${inp("email", "Email", { attrs: 'type="email" inputmode="email" autocapitalize="none" spellcheck="false"' })}
        ${inp("website", "Website", { cls: "wide", attrs: 'type="url" inputmode="url" autocapitalize="none" spellcheck="false"' })}
        ${inp("book_how", "Reservations, how")}
        ${inp("book_url", "Booking link", { attrs: 'type="url" inputmode="url" autocapitalize="none" spellcheck="false"' })}
        ${area("description", "Description", 3)}
        <div class="field wide"><div class="flrow"><label class="fl" for="gde-desk_note">Before you quote it</label>${i("A line for the team only: what to confirm or mention before reading this listing to a resident. It never goes into an email or onto a printout.")}</div><textarea class="inp" id="gde-desk_note" data-gdf="desk_note" rows="2">${esc(f.desk_note)}</textarea></div>
      </div>
      <label class="gdcheck"><input type="checkbox" id="gde-verify"> I confirmed these details by phone just now</label>
      <div class="gdfoot"><span class="ver">${p.isNew ? "Added under your name, with the date." : "Saved under your name, with the date and what changed."}</span>
        ${!p.isNew ? `<button class="mini ghost" data-gd="remove|${p.id}">Remove from the book</button>` : ""}
        <button class="btn" data-gd="save|${p.id}">${p.isNew ? "Add to the book" : "Save changes"}</button><button class="mini ghost" data-gd="cancel|${p.id}">Cancel</button></div>
    </article>`;
  }
  // The empty card the add form is drawn from.
  function gdBlank() {
    const b = { id: "new", name: "", kind: "Restaurant", team: true, cuisines: [], neighborhood: "", address: "", lat: null, lon: null,
      hours: null, book: {}, description: "", good_for: [] };
    // a place the weekly check suggested arrives with what the check knows of it
    const flat = gd.prefill ? { ...gdFlat(b), ...gd.prefill, latlon: "" } : gdFlat(b);
    return { ...b, flat, file: flat, conflicts: [], props: [], alerts: [], isNew: true };
  }
  // The line beside "Set on the map": where the dot is, in the book's own terms.
  function gdPosLine() {
    const el = $("#gde-posline"), inp = $("#gde-latlon"); if (!el || !inp) return;
    const at = gdSpot(inp.value);
    el.textContent = gd.placing ? "Click the map where it stands." : at ? `${gdMi(gdMiles(gd.home, at))} ${gdCompass(gd.home, at)} of 181 Fremont` : "Not on the map yet.";
    const b = $("#gd-list [data-gd^='place|']"); if (b) b.textContent = gd.placing ? "Never mind" : at ? "Move the dot" : "Set on the map";
  }
  // Crowd ratings, kept quiet: a small grey line, never a badge.
  function gdRate(p) {
    const r = p.ratings || {}, one = (name, x) => x && x.score ? `${name} ${Number(x.score).toFixed(1)}` : "";
    return [one("Google", r.google), one("Yelp", r.yelp)].filter(Boolean);
  }
  function gdCard(p) {
    if (gd.editing === p.id) return gdEditCard(p);
    const st = gdStatus(p), today = p.hours && p.hours[gdNow().day];
    const site = gdUrl(p.website), book = p.book || {}, bookUrl = gdUrl(book.url);
    const contact = [
      p.phone ? `<a href="tel:${esc(p.phone.replace(/[^0-9+]/g, ""))}">${esc(p.phone)}</a>` : "",
      site ? `<a href="${esc(site)}" target="_blank" rel="noopener">${esc(gdHost(site))}</a>` : "",
      p.email ? `<a href="mailto:${esc(p.email)}">${esc(p.email)}</a>` : "",
    ].filter(Boolean).join(" · ") || "Not published";
    const reserve = book.how ? `${esc(book.how)}${bookUrl ? ` · <a href="${esc(bookUrl)}" target="_blank" rel="noopener">Open the booking page</a>` : ""}` : "By phone";
    return `<article class="gdcard${gd.active === p.id ? " on" : ""}" data-gdcard="${p.id}">
      <div class="top"><h3>${esc(p.name)}</h3><div class="dist">${esc(gdMi(p.mi))} ${esc(p.dir)}<br>${esc(gdTravel(p.mi))}</div></div>
      <div class="tags">${esc([(p.cuisines || []).join(", "), p.neighborhood, p.price].filter(Boolean).join(" · "))}</div>
      <div class="badges"><span class="gdb ${st.cls}">${esc(st.text)}</span>${p.michelin ? `<span class="gdb mich">${esc(GD_MICH[p.michelin])}</span>` : ""}${gdRate(p).length ? `<span class="gdrate" title="As found ${esc(gdDate((p.ratings || {}).at))}. Crowd ratings drift; the weekly check refreshes them.">${esc(gdRate(p).join(" · "))}</span>` : ""}</div>
      <p class="desc">${esc(p.description)}</p>
      <dl class="gdfacts">
        <dt>Address</dt><dd>${esc(p.address)}</dd>
        <dt>Hours</dt><dd>${today ? `<strong>Today</strong> ${esc(today)}` : "Not published; confirm by phone"}${p.hours_note ? `<div class="gdsub">${esc(p.hours_note)}</div>` : ""}${gdWeek(p)}</dd>
        <dt>Contact</dt><dd>${contact}</dd>
        <dt>Reservations</dt><dd>${reserve}</dd>
        <dt>Our connection</dt><dd>${gdConn(p)}</dd>
      </dl>
      ${p.desk_note ? `<div class="gdnote"><strong>Before you quote it.</strong> ${esc(p.desk_note)}</div>` : ""}
      ${p.conflicts.map(c => `<div class="gdnote alt"><strong>The weekly check found something different.</strong> ${esc(GD_LABEL[c.field] || c.field)}: its website now reads ${c.theirs ? `&ldquo;${esc(c.theirs)}&rdquo;` : "nothing"}; the team&rsquo;s entry reads ${c.ours ? `&ldquo;${esc(c.ours)}&rdquo;` : "nothing"}.
        <span class="acts"><button class="mini" data-gd="keep|${p.id}|${c.field}">Keep ours</button><button class="mini ghost" data-gd="take|${p.id}|${c.field}">Take the new one</button></span></div>`).join("")}
      ${p.props.length ? `<div class="gdnote alt"><strong>The weekly check found something different.</strong> Brought in ${esc(gdDate(p.props[0].at))}.
        ${p.props.map(c => `<div class="pl"><i>${esc(GD_LABEL[c.field] || c.field)}</i> the check read ${c.now ? `&ldquo;${esc(c.now)}&rdquo;` : "nothing"}; the card reads ${p.flat[c.field] ? `&ldquo;${esc(p.flat[c.field])}&rdquo;` : "nothing"}</div>`).join("")}
        <span class="acts"><button class="mini" data-gd="ptake|${p.id}">${p.props.length === 1 ? "Take the new one" : "Take all " + p.props.length}</button><button class="mini ghost" data-gd="pkeep|${p.id}">Keep the card as it is</button></span></div>` : ""}
      ${p.alerts.map(a => `<div class="gdnote"><strong>${esc(GD_ALERT[a.field] || "A notice from the website look.")}</strong> ${esc(a.now)} Noticed ${esc(gdDate(a.at))}. Look or call, correct the card if it needs it, then mark it verified.
        <span class="acts">${site ? `<button class="mini" data-gd="open|${p.id}">Open its website</button>` : ""}<button class="mini ghost" data-gd="seen|${p.id}">Seen</button></span></div>`).join("")}
      ${gdProv(p)}
      <div class="gdfoot">
        <button class="mini" data-gd="verify|${p.id}">Mark verified by phone</button><button class="mini ghost" data-gd="edit|${p.id}">Edit</button><button class="mini ghost" data-gd="hist|${p.id}">${gd.history === p.id ? "Hide history" : "History"}</button>
        <span style="flex:1"></span>
        <button class="mini" data-gd="mail|${p.id}">Email to a resident</button><button class="mini ghost" data-gd="print|${p.id}">Print</button></div>
      ${gd.history === p.id ? gdHistory(p) : ""}
    </article>`;
  }

  function gdRender() {
    if (!gd) return;
    // once the last waiting card is settled, the To settle filter lets go by itself
    if (gd.flags.has("settle") && !gd.places.some(gdWaits)) gd.flags.delete("settle");
    const found = gd.shown = gdFind(), list = found.slice();
    // a listing being edited, or the one being added, stays on screen whatever is typed or filtered
    if (gd.editing && !list.some(p => p.id === gd.editing)) { const e = gd.editing === "new" ? gdBlank() : gd.places.find(p => p.id === gd.editing); if (e) list.unshift(e); else gd.editing = null; }
    if (!gd.editing) { gd.placing = false; gd.draft = null; }
    if (gd.active && !list.some(p => p.id === gd.active)) gd.active = null;
    gd.hover = null; gd.hoverWant = null;
    const qWord = gdTokens(gd.q).join(" ");
    $("#gd-chips").innerHTML = GD_QUICK.map(c => `<span class="chip${gdPlain(c) === qWord ? " done" : ""}" data-gd="quick|${c}">${c}</span>`).join("")
      + GD_FLAGS.map(([k, label]) => `<span class="chip${gd.flags.has(k) ? " done" : ""}" data-gd="flag|${k}">${label}</span>`).join("")
      // what waits on the desk, shown only while something does
      + [["settle", "To settle", gd.places.filter(gdWaits).length], ["call", "Due for a call", gd.places.filter(gdDue).length]]
        .filter(([k, , n]) => n || gd.flags.has(k))
        .map(([k, label, n]) => `<span class="chip wait${gd.flags.has(k) ? " done" : ""}" data-gd="flag|${k}">${label} · ${n}</span>`).join("");
    const asked = gd.q.trim() || gd.flags.size;
    const adder = gd.editing === "new" ? "" : `<button class="mini ghost" data-gd="add|">Add a place</button>`;
    $("#gd-count").innerHTML = found.length
      ? `<span><strong>${found.length}</strong> ${found.length === 1 ? "place" : "places"}${gd.q.trim() ? ` for &ldquo;${esc(gd.q.trim())}&rdquo;` : ""} · nearest first</span>
         <span class="acts">${adder}<button class="mini ghost" data-gd="print-all|">Print ${asked ? "these" : "the whole book"}</button></span>`.replace("nearest first", gd.flags.has("call") ? "longest since a call first" : "nearest first")
      : `<span>Nothing in the book for &ldquo;${esc(gd.q.trim())}&rdquo;${gd.flags.size ? " with those filters" : ""}. The book holds restaurants for now; try a cuisine, a neighborhood, or a name. Know the place they mean? Add it.</span><span class="acts">${adder}</span>`;
    // a redraw must never eat what someone is halfway through typing
    const typed = {}; let ticked = false;
    if (gd.editing) { $$("#gd-list [data-gdf]").forEach(el => { typed[el.dataset.gdf] = el.value; }); const t = $("#gde-verify"); ticked = !!(t && t.checked); }
    const suggested = gd.editing === "new" ? "" : gd.props.filter(x => x.field === "_add").map(a => {
      let r = {}; try { r = JSON.parse(a.now) || {}; } catch (e) {}
      return `<div class="gdnote alt gdsug"><strong>The weekly check suggests adding ${esc(r.name || "a place")}.</strong> ${esc([(r.cuisines || []).join(", "), r.neighborhood, r.michelin ? GD_MICH[r.michelin] : ""].filter(Boolean).join(" · "))}
        <span class="acts"><button class="mini" data-gd="sadd|${a.place}">Add it</button><button class="mini ghost" data-gd="sno|${a.place}">Not for the book</button></span></div>`;
    }).join("");
    const gone = gd.showGone && gd.removed.length ? `<div class="gdgone"><div class="hh">Taken out of the book</div>${gd.removed.map(p => {
      const n = gd.notes[p.id] || {};
      return `<div class="g"><span><b>${esc(p.name)}</b> · ${esc(gdDate(n.removed))} by ${esc(gdWho(n.removed_by))}</span><button class="mini ghost" data-gd="restore|${p.id}">Restore</button></div>`;
    }).join("")}</div>` : "";
    $("#gd-list").innerHTML = suggested + list.map(gdCard).join("") + gone;
    if (gd.editing) { $$("#gd-list [data-gdf]").forEach(el => { if (el.dataset.gdf in typed) el.value = typed[el.dataset.gdf]; }); const t = $("#gde-verify"); if (t) t.checked = ticked; gdPosLine(); }
    const called = gd.places.filter(p => (gd.notes[p.id] || {}).verified_at).length, ours = gd.places.filter(p => p.team).length;
    $("#gd-sub").textContent = `${gd.places.length} restaurants${ours ? `, ${ours} added by the team` : ""}. ${called ? called : "None"} verified by phone so far. Type what the resident asked for.`;
    gdUpkeep();
    gdMark();
  }
  // The line under the heading: how the book is being kept, and by what. If
  // the checks stop coming, it is here that the silence shows.
  function gdUpkeep() {
    const el = $("#gd-upkeep"); if (!el) return;
    // a check is dated by what it read, not by the day someone brought it in
    const s = gd.runs.site, w = gd.runs.weekly, last = w ? (/^\d{4}-\d{2}-\d{2}/.test(w.note) ? w.note : w.at) : gd.verified;
    const stale = last && Date.now() - Date.parse(last) > 10 * 86400000;
    const parts = [
      gd.checking ? `Looking at the restaurants&rsquo; websites: ${gd.checking.done} of ${gd.checking.total}`
        : s ? `Websites looked at ${esc(gdDate(s.at))}` : "Websites not looked at yet",
      `<span class="${stale ? "warn" : ""}">${stale ? "No weekly check since " : "Weekly check of "}${esc(gdDate(last))}</span>`,
    ];
    const acts = [
      role !== "desk" ? `<button class="gdlink" data-gd="bring|">Bring in a weekly check</button>` : "",
      gd.checking ? "" : `<button class="gdlink" data-gd="look|">Look at the websites now</button>`,
      gd.removed.length ? `<button class="gdlink" data-gd="gone|">${gd.showGone ? "Hide" : "Show"} the ${gd.removed.length} taken out</button>` : "",
    ].join("");
    el.innerHTML = parts.join(" · ") + acts;
  }

  // ---- the book keeps itself
  // A look at the restaurants' own websites, run by this page a few places at
  // a time whenever the book is opened and the last look is a week old. The
  // server keeps a print of each site and raises a notice on the card when it
  // changes, stops answering, drops the card's phone number, or speaks of closing.
  async function gdLook(force) {
    if (!gd || gd.checking) return;
    const last = gd.runs.site && gd.runs.site.at;
    if (!force && last && Date.now() - Date.parse(last) < 7 * 86400000) return;
    const list = gd.places.filter(p => gdUrl(p.website)).map(p => ({ id: p.id, phone: p.phone || "",
      urls: [p.website, ...(p.sources || []).filter(u => gdUrl(u) && gdHost(u) === gdHost(p.website))].filter((u, i, a) => a.indexOf(u) === i).slice(0, 3) }));
    if (!list.length) return;
    try {
      const st = await api("/api/guide/sites", { method: "POST", body: JSON.stringify({ start: true }) });
      if (st.busy) { if (force) toast("Someone else's look at the websites is under way."); return; }
      gd.checking = { done: 0, total: list.length }; gdUpkeep();
      for (let i = 0; i < list.length; i += 6) {
        await api("/api/guide/sites", { method: "POST", body: JSON.stringify({ run: st.run, places: list.slice(i, i + 6) }) });
        gd.checking.done = Math.min(list.length, i + 6); gdUpkeep();
      }
      const end = await api("/api/guide/sites", { method: "POST", body: JSON.stringify({ run: st.run, finish: true }) });
      gd.checking = null; await gdReload();
      if (force || end.found) toast(end.found ? `Looked at ${end.checked} websites. ${end.found} ${end.found === 1 ? "notice is" : "notices are"} on the cards, under To settle.` : `Looked at ${end.checked} websites. Nothing new to act on.`);
    } catch (e) { gd.checking = null; gdUpkeep(); if (force) toast(e.message, "warn"); }
  }
  // A weekly check arrives as a file of the whole book as the check found it.
  // The page compares it with the system's reading and hands the difference to
  // the book: ratings and checked-on dates apply at once, everything a resident
  // could be told waits on its card for a person, and a place the book does
  // not hold waits as a suggestion. Nothing about the site's code changes.
  function gdBring() {
    const inp = document.createElement("input"); inp.type = "file"; inp.accept = ".json,application/json";
    inp.onchange = async () => {
      const f = inp.files[0]; if (!f) return;
      let j = null; try { j = JSON.parse(await f.text()); } catch (e) {}
      if (!j || !Array.isArray(j.places) || !j.places.length) { toast("That file is not a weekly check: it holds no list of places.", "warn"); return; }
      gdBringIn(j);
    };
    inp.click();
  }
  async function gdBringIn(j) {
    const byId = new Map(gd.base.map(b => [b.id, b])), findings = [], auto = [], adds = [], touched = new Set(), refreshed = new Set();
    const known = new Set([...gd.places, ...gd.removed].map(p => gdPlain(p.name)));
    let newest = "", ours = "";
    for (const q of j.places) {
      if (!q || !q.id) continue;
      if ((q.auto_updated || "") > newest) newest = q.auto_updated || "";
      const b0 = byId.get(q.id);
      if (!b0) {
        if (q.name && !known.has(gdPlain(q.name))) adds.push({ name: q.name, record: { name: q.name, cuisines: q.cuisines || [], neighborhood: q.neighborhood || "",
          address: q.address || "", hours: q.hours || null, hours_note: q.hours_note || null, phone: q.phone || null, website: q.website || null, email: q.email || null,
          book: q.book || {}, price: q.price || null, michelin: q.michelin || null, description: q.description || "", desk_note: q.desk_note || null } });
        continue;
      }
      const { b, file } = gdSysOf(b0), now = gdFlat(q);
      if ((b.auto_updated || "") > ours) ours = b.auto_updated || "";
      for (const k of Object.keys(now)) if (k !== "latlon" && now[k] !== file[k]) { findings.push({ place: q.id, field: k, was: file[k], now: now[k] }); touched.add(q.id); }
      if (q.ratings && JSON.stringify(q.ratings) !== JSON.stringify(b.ratings || null)) { auto.push({ place: q.id, field: "ratings", v: JSON.stringify(q.ratings) }); refreshed.add(q.id); }
      if (q.auto_updated && q.auto_updated !== b.auto_updated) { auto.push({ place: q.id, field: "auto_updated", v: q.auto_updated }); refreshed.add(q.id); }
    }
    if (newest && ours && newest < ours) {
      await dialog("This check is older than the book", `Its newest date is ${esc(gdDate(newest))}; the book was last checked ${esc(gdDate(ours))}. Bringing it in would walk the book backwards, so nothing was done. Choose the newest check instead.`,
        [{ label: "Understood", kind: "primary", value: null }]);
      return;
    }
    const left = gd.base.filter(b => !j.places.some(q => q && q.id === b.id)).length;
    const say = [`${j.places.length} places were read.`,
      findings.length ? `<strong>${findings.length} ${findings.length === 1 ? "finding" : "findings"} on ${touched.size} ${touched.size === 1 ? "place" : "places"}</strong> will wait on the cards for someone to settle.` : "It found nothing that differs from the cards.",
      refreshed.size ? `Ratings and checked-on dates refresh on ${refreshed.size} places at once.` : "",
      adds.length ? `${adds.length} ${adds.length === 1 ? "place is" : "places are"} suggested for the book.` : "",
      left ? `${left} ${left === 1 ? "place in the book is" : "places in the book are"} not in this file and stay as they are.` : ""].filter(Boolean).join(" ");
    const go = await dialog(`Bring in the check of ${gdDate(newest || j.auto_updated)}?`, say,
      [{ label: "Bring it in", kind: "primary", value: "go" }, { label: "Cancel", kind: "quiet", value: null }]);
    if (!go) return;
    try {
      const res = await api("/api/guide/check", { method: "POST", body: JSON.stringify({ run: newest || j.auto_updated || "", checked: j.places.length, auto, findings, adds }) });
      await gdReload();
      if (res.raised) { gd.flags.add("settle"); gdRender(); }
      toast(res.raised ? `Brought in. ${res.raised} to settle${res.known ? `, ${res.known} already known` : ""}.` : `Brought in. Nothing new to settle${res.known ? ` (${res.known} already known)` : ""}.`);
    } catch (e) { toast(e.message, "warn"); }
  }
  async function gdSettle(id, take, said) {
    try {
      await api("/api/guide/" + encodeURIComponent(id), { method: "PUT", body: JSON.stringify({ action: "settle", take }) });
      await gdReload(); toast(said);
    } catch (e) { toast(e.message, "warn"); }
  }

  // ---- the map
  // Two drawings (nearby, and the whole city), each an SVG whose viewBox is
  // the camera. Choosing a place moves the camera in to frame the tower and
  // the place together, so the streets between them are large enough to
  // read, and street names come in as the view tightens. With nothing chosen
  // the camera pulls back to the whole drawing. The buttons in the corner and
  // a drag with the mouse move it by hand.
  const GD_PX = { a: 2, b: 1.4, c: 0.8, shore: 0.8, pier: 0.7 };   // street widths in screen pixels at full view
  const gdSvg = key => $(`#gd-map .gdsvg[data-map="${key}"]`);
  const gdTarget = () => gd.places.find(p => p.id === (gd.hover || gd.active)) || null;
  function gdDrawMaps() {
    const box = $("#gd-map"); if (!box || !gd.map) return;
    const svg = key => {
      const m = gd.map[key];
      const lay = (k, op) => m.layers[k] ? `<path data-lay="${k}" d="${m.layers[k]}" fill="none" stroke="${GD_STREET}"${op ? ` stroke-opacity="${op}"` : ""} stroke-width="${GD_PX[k]}" vector-effect="non-scaling-stroke" stroke-linecap="round" stroke-linejoin="round"/>` : "";
      return `<svg class="gdsvg" data-map="${key}" viewBox="0 0 ${m.w} ${m.h}" preserveAspectRatio="xMidYMid meet" role="img" aria-label="Street map, 181 Fremont marked in red">
        ${lay("shore")}${lay("pier", ".5")}${lay("c")}${lay("b")}${lay("a")}<g class="names"></g><g class="dots"></g><g class="tie"></g><g class="home"></g><g class="mark"></g></svg>`;
    };
    box.innerHTML = svg("near") + svg("city")
      + `<div class="gdzoom"><button data-gd="zoom|in" title="Closer" aria-label="Zoom in">+</button><button data-gd="zoom|out" title="Farther" aria-label="Zoom out">&minus;</button><button data-gd="zoom|all" title="The whole map" aria-label="Show the whole map">&#9635;</button></div>`;
    const full = key => [0, 0, gd.map[key].w, gd.map[key].h];
    gd.vb = { near: full("near"), city: full("city") };      // where the camera is headed
    gd.cam = { near: full("near"), city: full("city") };     // where it is this instant
    gd.framed = "";
  }
  const gdXY = (key, p) => { const m = gd.map[key]; return [(p.lon - m.west) * m.kx, (m.north - p.lat) * m.ky]; };
  const gdOnMap = (key, p) => { const m = gd.map[key], [x, y] = gdXY(key, p); return x >= 14 && x <= m.w - 14 && y >= 14 && y <= m.h - 14; };

  // A view widened to the shape of its box and kept inside the drawing.
  function gdFit(key, vb, el) {
    const m = gd.map[key], ar = (el.clientWidth || 1) / (el.clientHeight || 1);
    let [x, y, w, h] = vb;
    if (w / h < ar) { const nw = h * ar; x -= (nw - w) / 2; w = nw; } else { const nh = w / ar; y -= (nh - h) / 2; h = nh; }
    if (w >= m.w || h >= m.h) return [0, 0, m.w, m.h];
    return [Math.min(Math.max(0, x), m.w - w), Math.min(Math.max(0, y), m.h - h), w, h];
  }
  // The view that holds the tower and one place, with room around the pair
  // for their names, and never closer than a few blocks across.
  function gdFrame(key, t, el) {
    const [hx, hy] = gdXY(key, gd.home), [x, y] = gdXY(key, t), min = key === "near" ? 250 : 230;
    const w = Math.max(min, Math.abs(x - hx) * 1.3 + 130), h = Math.max(min, Math.abs(y - hy) * 1.3 + 130);
    return gdFit(key, [(x + hx) / 2 - w / 2, (y + hy) / 2 - h / 2, w, h], el);
  }
  function gdCamera(key, to, instant) {
    const el = gdSvg(key), from = gd.cam[key].slice();
    const set = v => { gd.cam[key] = v; el.setAttribute("viewBox", v.map(n => +n.toFixed(2)).join(" ")); };
    cancelAnimationFrame(gd.raf || 0); clearTimeout(gd.camT);
    gd.vb[key] = to;
    const still = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (instant || still || from.every((n, i) => Math.abs(n - to[i]) < 0.5)) { set(to); return; }
    const t0 = performance.now(), dur = 560;
    const step = now => {
      const k = Math.min(1, (now - t0) / dur), e = k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2;
      set(from.map((n, i) => n + (to[i] - n) * e));
      if (k < 1) gd.raf = requestAnimationFrame(step);
    };
    gd.raf = requestAnimationFrame(step);
    gd.camT = setTimeout(() => { cancelAnimationFrame(gd.raf); set(to); }, dur + 150);   // a hidden tab never animates; land anyway
  }

  // Street names for the view the camera is headed to: the main streets from
  // far out, every street once close, never two on top of each other and
  // never under the tower's or the chosen place's own label.
  function gdNames(key, vb, u, avoid) {
    const m = gd.map[key], z = m.w / vb[2], most = z >= 2.6 ? 3 : z >= 1.9 ? 2 : z >= 1.35 ? 1 : 0;
    const placed = []; let out = "";
    for (const [t, x, y, a, r] of m.labels || []) {
      if (r > most) break;
      if (x < vb[0] + 26 * u || x > vb[0] + vb[2] - 26 * u || y < vb[1] + 14 * u || y > vb[1] + vb[3] - 14 * u) continue;
      if (avoid.some(p => Math.hypot(p[0] - x, p[1] - y) / u < 44)) continue;
      if (placed.some(p => { const d = Math.hypot(p.x - x, p.y - y) / u; return d < 26 + 2.7 * (t.length + p.t.length) / 2 || (p.t === t && d < 210); })) continue;
      placed.push({ t, x, y });
      out += `<text x="${x}" y="${y}" transform="rotate(${a} ${x} ${y})" text-anchor="middle" dominant-baseline="central" font-size="${10 * u}" font-weight="500" fill="${GD_STREET}" fill-opacity=".82" stroke="${GD_GROUND}" stroke-width="${3.4 * u}" paint-order="stroke" stroke-linejoin="round" style="font-family:var(--fb);letter-spacing:.05em">${esc(t)}</text>`;
      if (placed.length >= 60) break;
    }
    return out;
  }

  // Everything drawn over the streets, sized for the view the camera is
  // headed to: the tower, a quiet dot per result, the chosen place in gold
  // with its line back to the tower, and the street names.
  function gdOverlay(key) {
    const m = gd.map[key], el = gdSvg(key), vb = gd.vb[key], target = gdTarget();
    const u = Math.max(vb[2] / Math.max(240, el.clientWidth || 520), vb[3] / Math.max(240, el.clientHeight || 520));   // drawing units per screen pixel
    const grow = Math.pow(m.w / vb[2], 0.42);
    el.querySelectorAll("[data-lay]").forEach(p => p.setAttribute("stroke-width", (GD_PX[p.dataset.lay] * grow).toFixed(2)));
    const avoid = [];
    const label = (x, y, text, sub, fill) => {
      const right = x > vb[0] + vb[2] * 0.6, dir = right ? -1 : 1, tx = x + dir * 13 * u, anchor = right ? "end" : "start";
      avoid.push([x, y], [x + dir * 45 * u, y], [x + dir * 85 * u, y]);
      const t = (dy, s, size, weight) => `<text x="${tx}" y="${y + dy * u}" text-anchor="${anchor}" font-size="${size * u}" font-weight="${weight}" fill="${fill}" stroke="${GD_GROUND}" stroke-width="${4 * u}" paint-order="stroke" stroke-linejoin="round" style="font-family:var(--fb);letter-spacing:.02em">${esc(s)}</text>`;
      return t(sub ? -2 : 4, text, 13, 600) + (sub ? t(13, sub, 11, 400) : "");
    };
    const [hx, hy] = gdXY(key, gd.home), txy = target ? gdXY(key, target) : null;
    const crowded = txy && Math.hypot(txy[0] - hx, txy[1] - hy) / u < 64;
    el.querySelector(".home").innerHTML = (key === "near" && m.home
      ? `<path d="${m.home}" fill="var(--red)" stroke="var(--red)" stroke-width="${1.5 * u}" stroke-linejoin="round"/>`
      : `<circle cx="${hx}" cy="${hy}" r="${4.5 * u}" fill="var(--red)"/>`)
      + `<circle cx="${hx}" cy="${hy}" r="${11 * u}" fill="none" stroke="var(--red)" stroke-width="${1.6 * u}"/>`
      + (crowded ? (avoid.push([hx, hy]), "") : label(hx, hy, "181 Fremont", "", "#fff"));
    el.querySelector(".dots").innerHTML = gd.shown.filter(p => gdOnMap(key, p) && (!target || p.id !== target.id)).map(p => {
      const [x, y] = gdXY(key, p);
      return `<circle class="gddot" data-gd="pick|${p.id}" cx="${x}" cy="${y}" r="${3.6 * u}" fill="${GD_STREET}" stroke="${GD_GROUND}" stroke-width="${1.4 * u}"><title>${esc(p.name)}</title></circle>`;
    }).join("");
    let tie = "", mark = "";
    if (target) {
      const [x, y] = txy;
      tie = `<line x1="${hx}" y1="${hy}" x2="${x}" y2="${y}" stroke="${GD_GOLD}" stroke-width="${1.8 * u}" stroke-dasharray="${5 * u} ${4 * u}" stroke-linecap="round"/>`;
      mark = `<circle cx="${x}" cy="${y}" r="${12 * u}" fill="${GD_GOLD}" fill-opacity=".25"/>
        <circle cx="${x}" cy="${y}" r="${6 * u}" fill="${GD_GOLD}" stroke="${GD_GROUND}" stroke-width="${1.6 * u}"/>`
        + label(x, y, target.name, gdMi(target.mi) + " " + target.dir, GD_GOLD);
    }
    if (gd.draft && gdOnMap(key, gd.draft)) {
      const [x, y] = gdXY(key, gd.draft);
      mark += `<circle cx="${x}" cy="${y}" r="${11 * u}" fill="none" stroke="${GD_GOLD}" stroke-width="${1.6 * u}" stroke-dasharray="${3 * u} ${3 * u}"/>
        <circle cx="${x}" cy="${y}" r="${4.5 * u}" fill="${GD_GOLD}" stroke="${GD_GROUND}" stroke-width="${1.4 * u}"/>` + label(x, y, "The dot goes here", "", GD_GOLD);
    }
    el.querySelector(".tie").innerHTML = tie;
    el.querySelector(".mark").innerHTML = mark;
    el.querySelector(".names").innerHTML = gdNames(key, vb, u, avoid);
  }

  function gdMark() {
    if (!gd || !gd.map) return;
    const target = gdTarget();
    gd.view = target ? (gdOnMap("near", target) ? (gd.pick === "city" ? "city" : "near") : "city") : gd.pick;
    $$("#gd-map .gdsvg").forEach(s => s.classList.toggle("on", s.dataset.map === gd.view));
    $$("[data-gd^='map|']").forEach(b => b.classList.toggle("on", b.dataset.gd === "map|" + gd.view));
    const key = gd.view, m = gd.map[key], el = gdSvg(key);
    // the camera moves only when what it should hold has changed, so a hand
    // that zoomed or dragged keeps its view through an ordinary redraw
    const holds = key + "|" + (target ? target.id : "");
    if (holds !== gd.framed) {
      gdCamera(key, target ? gdFrame(key, target, el) : [0, 0, m.w, m.h], gd.framed === "");
      gd.framed = holds;
    }
    gdOverlay(key);
    const frame = $(".gdmap"); if (frame) frame.classList.toggle("placing", !!gd.placing);
    $("#gd-mapnote").textContent = gd.placing ? "Click the spot where it stands. Zoom in and the street names appear."
      : target ? `${target.name} · ${gdProx(target)}`
      : key === "near" ? "About 1.3 miles each way. Choose a place and the map moves in on it."
        : "All of San Francisco. Choose a place and the map moves in on it.";
    $$("#gd-list .gdcard").forEach(c => c.classList.toggle("on", c.dataset.gdcard === gd.active));
  }
  function gdZoom(how) {
    const key = gd.view, m = gd.map[key], el = gdSvg(key), vb = gd.vb[key];
    if (how === "all") { gd.active = null; gd.hover = null; gd.hoverWant = null; gd.framed = "~"; gdMark(); return; }
    const f = how === "in" ? 0.62 : 1.6, w = Math.max(120, vb[2] * f), h = vb[3] * (w / vb[2]);
    gdCamera(key, gdFit(key, [vb[0] + vb[2] / 2 - w / 2, vb[1] + vb[3] / 2 - h / 2, w, h], el));
    gdOverlay(key);
  }
  // A drag with the mouse slides the map; a finger is left alone so the page
  // still scrolls on a tablet.
  let gdDrag = null;
  document.addEventListener("pointerdown", ev => {
    const s = gd && ev.pointerType !== "touch" && ev.target.closest && ev.target.closest(".gdsvg");
    if (s) gdDrag = { key: s.dataset.map, el: s, x: ev.clientX, y: ev.clientY, vb: gd.vb[s.dataset.map].slice(), moved: false };
  });
  document.addEventListener("pointermove", ev => {
    if (!gdDrag) return;
    const dx = ev.clientX - gdDrag.x, dy = ev.clientY - gdDrag.y;
    if (!gdDrag.moved && Math.hypot(dx, dy) < 5) return;
    gdDrag.moved = true;
    const { key, el, vb } = gdDrag, m = gd.map[key], u = Math.max(vb[2] / el.clientWidth, vb[3] / el.clientHeight);
    gdCamera(key, [Math.max(0, Math.min(vb[0] - dx * u, m.w - vb[2])), Math.max(0, Math.min(vb[1] - dy * u, m.h - vb[3])), vb[2], vb[3]], true);
  });
  document.addEventListener("pointerup", () => {
    if (gdDrag && gdDrag.moved) { gd.dragged = Date.now(); gdOverlay(gdDrag.key); }
    gdDrag = null;
  });

  // ---- what leaves the desk: an email draft, or paper. Both carry the same
  // facts and neither carries the house's own notes.
  function gdLines(p) {
    const out = [p.name, [(p.cuisines || []).join(", "), p.neighborhood, p.price].filter(Boolean).join(" · ")];
    if (p.michelin) out.push(GD_MICH[p.michelin]);
    if (gdRate(p).length) out.push("Ratings: " + gdRate(p).join(" · "));
    out.push("", p.address, `${gdMi(p.mi)} ${p.dir} of 181 Fremont, ${gdTravel(p.mi)}`, "");
    if (p.hours) { out.push("Hours"); for (const [k, name] of GD_WEEK) out.push(`${name}: ${p.hours[k] || "by phone"}`); }
    else out.push("Hours: kindly confirm by phone");
    if (p.hours_note) out.push(p.hours_note);
    out.push("");
    if (p.phone) out.push("Phone: " + p.phone);
    if (gdUrl(p.website)) out.push("Website: " + p.website);
    if (p.email) out.push("Email: " + p.email);
    const b = p.book || {};
    if (b.how) out.push("Reservations: " + b.how + (gdUrl(b.url) ? ", " + b.url : ""));
    out.push("", p.description);
    return out;
  }
  async function gdMail(p) {
    const withMail = residents.filter(r => r.email && r.status !== "Disabled");
    const opt = r => `${r.name}${r.unit ? ", " + r.unit : ""} <${r.email}>`;
    const asked = dialog(`Email ${p.name} to a resident`,
      "Start typing a name or a unit and pick the resident, or type any address. Leave it empty to address the note in Outlook.",
      [{ label: "Write the note", kind: "primary", value: "go" }, { label: "Cancel", kind: "quiet", value: null }],
      [{ id: "to", label: "To", placeholder: "Name, unit, or email address" }]);
    const inp = $("#dlgf-to");
    if (inp) {
      let dl = $("#gd-reslist");
      if (!dl) { dl = document.createElement("datalist"); dl.id = "gd-reslist"; document.body.appendChild(dl); }
      dl.innerHTML = withMail.map(r => `<option value="${esc(opt(r))}"></option>`).join("");
      inp.setAttribute("list", "gd-reslist"); inp.setAttribute("autocomplete", "off"); inp.setAttribute("autocapitalize", "none"); inp.focus();
    }
    const r = await asked;
    if (!r || !r.value) return;
    const typed = (r.fields.to || "").trim();
    const m = typed.match(/<([^<>\s]+@[^<>\s]+)>/) || typed.match(/^([^\s<>]+@[^\s<>]+)$/);
    if (typed && !m) { toast("That is not an address yet. Pick the resident from the list, or type the full email.", "warn"); return; }
    const who = withMail.find(x => m && x.email === m[1]);
    const first = who ? String(who.name).split(" ")[0] : "";
    const body = `Hello${first ? " " + first : ""},\n\nAs promised, here are the details for ${p.name}.\n\n${gdLines(p).join("\n")}\n\n`
      + `If you would like us to arrange the reservation, say the word and we will take care of it.`;
    openMail({ to: m ? m[1] : "", subject: `${p.name}: the details, from the front desk`, body,
      title: "The note is written", text: `Everything on the card for ${esc(p.name)}, addressed${m ? " to " + esc(m[1]) : " to nobody yet"}.` });
  }
  function gdPrint(list) {
    if (!list.length) { toast("Nothing to print.", "warn"); return; }
    const block = p => {
      const b = p.book || {};
      return `<section><div class="h"><h2>${esc(p.name)}</h2><div class="d">${esc(gdProx(p))}</div></div>
        <div class="t">${esc([(p.cuisines || []).join(", "), p.neighborhood, p.price].filter(Boolean).join(" · "))}${p.michelin ? ` · <b>${esc(GD_MICH[p.michelin])}</b>` : ""}${gdRate(p).length ? ` · ${esc(gdRate(p).join(" · "))}` : ""}</div>
        <p>${esc(p.description)}</p>
        <table><tr><td>Address</td><td>${esc(p.address)}</td></tr>
        <tr><td>Hours</td><td>${p.hours ? GD_WEEK.map(([k, n]) => `<span class="dy"><i>${n.slice(0, 3)}</i> ${esc(p.hours[k] || "by phone")}</span>`).join("") : "Kindly confirm by phone"}${p.hours_note ? `<div class="n">${esc(p.hours_note)}</div>` : ""}</td></tr>
        <tr><td>Contact</td><td>${[p.phone, gdUrl(p.website) ? gdHost(p.website) : "", p.email].filter(Boolean).map(esc).join(" · ") || "Not published"}</td></tr>
        <tr><td>Reservations</td><td>${esc(b.how || "By phone")}</td></tr></table></section>`;
    };
    const title = list.length === 1 ? list[0].name : (gd.q.trim() ? `"${gd.q.trim()}"` : "Restaurants");
    const w = window.open("", "_blank");
    if (!w) { toast("The browser blocked the print window; allow pop-ups for this site.", "warn"); return; }
    w.document.write(`<!DOCTYPE html><html><head><title>${esc(title)} · 181 Fremont</title><style>
      body{font-family:Georgia,serif;color:#16161a;margin:38px 44px;font-size:12.5px;line-height:1.45}
      header{border-bottom:2px solid #16161a;padding-bottom:8px;margin-bottom:6px;display:flex;justify-content:space-between;align-items:flex-end}
      header .k{font-family:Helvetica,Arial,sans-serif;font-size:10px;letter-spacing:.16em;text-transform:uppercase;color:#7a7266}
      h1{font-size:22px;margin:2px 0 0;font-weight:normal}
      section{padding:14px 0 12px;border-bottom:1px solid #ddd6cb;break-inside:avoid}
      .h{display:flex;justify-content:space-between;align-items:baseline;gap:16px} h2{font-size:17px;margin:0;font-weight:bold}
      .d{font-family:Helvetica,Arial,sans-serif;font-size:10.5px;color:#55555f;white-space:nowrap}
      .t{font-family:Helvetica,Arial,sans-serif;font-size:10.5px;letter-spacing:.04em;color:#7a7266;margin:2px 0 6px}
      p{margin:0 0 8px} table{border-collapse:collapse;width:100%} td{padding:2px 0;vertical-align:top}
      td:first-child{font-family:Helvetica,Arial,sans-serif;font-size:9.5px;letter-spacing:.12em;text-transform:uppercase;color:#7a7266;width:96px;padding-top:4px}
      .dy{display:inline-block;margin-right:14px;white-space:nowrap} .dy i{font-style:normal;font-family:Helvetica,Arial,sans-serif;font-size:10px;color:#7a7266;text-transform:uppercase;letter-spacing:.06em}
      .n{color:#55555f;font-style:italic;margin-top:2px}
      footer{margin-top:14px;font-family:Helvetica,Arial,sans-serif;font-size:9.5px;color:#7a7266}
      @media print{ body{margin:14px 18px} }
    </style></head><body>
    <header><div><div class="k">181 Fremont · From the front desk</div><h1>${esc(list.length === 1 ? list[0].name : "Restaurants" + (gd.q.trim() ? `: ${gd.q.trim()}` : ""))}</h1></div>
      <div class="k">${list.length === 1 ? "" : list.length + " places · nearest first"}</div></header>
    ${list.map(block).join("")}
    <footer>Distances are measured from 181 Fremont; times are estimates. Hours can change, so a call ahead is wise.</footer>
    </body></html>`);
    w.document.close(); w.focus(); w.print();
  }
  async function gdEditConn(p) {
    const n = gd.notes[p.id] || {};
    const r = await dialog(`Our connection at ${p.name}`,
      "Someone there who knows the building and takes our call. For the team only: it never goes into an email or onto a printout.",
      [{ label: "Save", kind: "primary", value: "save" }, { label: "No connection here", value: "clear" }, { label: "Cancel", kind: "quiet", value: null }],
      [{ id: "contact", label: "Who, and their role", value: n.contact, placeholder: "Marco, general manager" },
        { id: "phone", label: "Their direct number", value: n.phone, placeholder: "(415) 555-0100" },
        { id: "note", label: "A note for the team, optional", value: n.note, placeholder: "Ask for the corner banquette" }]);
    if (!r || !r.value) return;
    const f = r.fields, clear = r.value === "clear";
    const body = clear ? { action: "connection", connected: false, note: "" }
      : { action: "connection", connected: !!(f.contact.trim() || f.phone.trim()), contact: f.contact, phone: f.phone, note: f.note };
    gdPut(p, body, clear ? "Cleared." : "Saved to the book.");
  }
  // Every write goes through here: save, take back the signed row and the log
  // lines the server wrote, and redraw without losing the desk's place.
  async function gdPut(p, body, said) {
    try {
      const res = await api("/api/guide/" + encodeURIComponent(p.id), { method: "PUT", body: JSON.stringify(body) });
      if (res.note) gd.notes[p.id] = res.note;
      if (res.logged) gd.log.unshift(...res.logged.slice().reverse());
      if (res.unchanged) { toast("Nothing was changed."); return false; }
      // a call, or a notice marked seen, clears the website look's notices on this place
      if (body.verify || body.action === "verify" || body.action === "seen") gd.props = gd.props.filter(x => !(x.place === p.id && x.field[0] === "_" && x.field !== "_add"));
      const keep = gd.active; gdBuild(); gdRender(); gd.active = keep; gdMark();
      toast(said);
      return true;
    } catch (e) { toast(e.message, "warn"); return false; }
  }
  async function gdSaveEdit(p) {
    const card = $(`[data-gdcard="${p.id}"]`), edits = {};
    for (const el of $$("[data-gdf]", card)) {
      const k = el.dataset.gdf, v = el.value.trim().replace(/\s+/g, " ");
      if (v !== p.flat[k]) edits[k] = { v, base: p.file[k] };
    }
    if ("name" in edits && !edits.name.v) { toast("A listing needs a name.", "warn"); return; }
    const verify = $("#gde-verify", card).checked;
    if (!Object.keys(edits).length && !verify) { gd.editing = null; gdRender(); toast("Nothing was changed."); return; }
    gd.editing = null; gd.history = p.id;
    const ok = await gdPut(p, { action: "edit", edits, verify }, verify ? "Saved, and marked verified by phone." : "Saved. It is in this listing's history.");
    if (!ok) { gd.editing = p.id; gdRender(); }
  }
  async function gdAddSave() {
    const card = $('[data-gdcard="new"]'), fields = {};
    for (const el of $$("[data-gdf]", card)) fields[el.dataset.gdf] = el.value.trim().replace(/\s+/g, " ");
    if (!fields.name) { toast("A place needs a name.", "warn"); return; }
    if (!fields.address) { toast("A place needs an address.", "warn"); return; }
    if (!gdSpot(fields.latlon)) { toast("Set it on the map first: choose Set on the map, then click where it stands.", "warn"); return; }
    try {
      const res = await api("/api/guide", { method: "POST", body: JSON.stringify({ fields, verify: $("#gde-verify", card).checked }) });
      gd.added.push(res.place);
      if (res.note) gd.notes[res.place.id] = res.note;
      if (res.logged) gd.log.unshift(...res.logged.slice().reverse());
      gd.editing = null; gd.q = ""; $("#gd-q").value = ""; gd.flags.clear();
      const from = gd.addFrom; gd.prefill = null; gd.addFrom = null;
      if (from) { try { await api("/api/guide/" + encodeURIComponent(from), { method: "PUT", body: JSON.stringify({ action: "settle", take: true }) }); gd.props = gd.props.filter(x => x.place !== from); } catch (e) {} }
      gdBuild(); gd.active = res.place.id; gdRender(); gd.active = res.place.id; gdMark();
      const c = $(`[data-gdcard="${res.place.id}"]`); if (c) c.scrollIntoView({ block: "center", behavior: "smooth" });
      toast("Added to the book.");
    } catch (e) { toast(e.message, "warn"); }
  }
  async function gdRemove(p) {
    const v = await dialog(`Take ${p.name} out of the book?`,
      p.team ? "It leaves the list and the map for everyone at the desk. The record of it is kept."
        : "For a place that has closed or should no longer be recommended. It leaves the list and the map for everyone at the desk; its record is kept, and it can be restored from the line under the heading.",
      [{ label: "Remove it", kind: "primary", value: "yes" }, { label: "Keep it", kind: "quiet", value: null }]);
    if (!v) return;
    try {
      await api("/api/guide/" + encodeURIComponent(p.id), { method: "DELETE", body: JSON.stringify({ name: p.name }) });
      gd.editing = null; gd.active = null;
      await gdReload(); toast("Removed from the book.");
    } catch (e) { toast(e.message, "warn"); }
  }
  async function gdVerify(p) {
    const v = await dialog(`You called ${p.name}?`,
      "Marking it verified says you spoke with them and the card is right as it stands. Your name and today&rsquo;s date go on the listing. If something was wrong, use Edit and tick the box there instead.",
      [{ label: "Yes, verified by phone", kind: "primary", value: "yes" }, { label: "Not yet", kind: "quiet", value: null }]);
    if (v) gdPut(p, { action: "verify" }, "Marked verified by phone.");
  }

  document.addEventListener("change", ev => { if (ev.target.id === "s-guide" && ev.target.checked) gdBoot(); });
  document.addEventListener("input", ev => { if (ev.target.id === "gd-q" && gd) { gd.q = ev.target.value; gd.active = null; gdRender(); } });
  // Pointing at a card lights its place once the hand has rested there a
  // moment, so running down the list does not swing the map about.
  let gdHoverT = 0;
  document.addEventListener("mouseover", ev => {
    if (!gd || !ev.target.closest) return;
    const c = ev.target.closest("[data-gdcard]"), id = c ? c.dataset.gdcard : null;
    if (!c && ev.target.closest(".gdmap")) return;      // moving onto the map changes nothing
    if (id === gd.hoverWant) return;
    gd.hoverWant = id; clearTimeout(gdHoverT);
    gdHoverT = setTimeout(() => { if (gd.hover !== gd.hoverWant) { gd.hover = gd.hoverWant; gdMark(); } }, id ? 260 : 450);
  });
  document.addEventListener("click", ev => {
    if (!gd) return;
    if (gd.dragged && Date.now() - gd.dragged < 80) return;       // the end of a drag is not a click
    // setting the dot: the next click on the map is where the place stands
    const onMap = gd.placing && ev.target.closest(".gdsvg");
    if (onMap) {
      const pt = onMap.createSVGPoint(); pt.x = ev.clientX; pt.y = ev.clientY;
      const q = pt.matrixTransform(onMap.getScreenCTM().inverse()), m = gd.map[onMap.dataset.map];
      const lat = +(m.north - q.y / m.ky).toFixed(6), lon = +(q.x / m.kx + m.west).toFixed(6);
      const inp = $("#gde-latlon"); if (inp) inp.value = `${lat},${lon}`;
      gd.draft = { lat, lon }; gd.placing = false; gdPosLine(); gdMark();
      const c = $(`[data-gdcard="${gd.editing}"]`); if (c && window.matchMedia("(max-width: 900px)").matches) c.scrollIntoView({ block: "start", behavior: "smooth" });
      return;
    }
    const b = ev.target.closest("[data-gd]");
    if (b) {
      const [verb, arg, arg2] = b.dataset.gd.split("|");
      const p = gd.places.find(x => x.id === arg);
      if (verb === "quick") { const on = gdPlain(arg) === gdTokens(gd.q).join(" "); gd.q = on ? "" : arg; $("#gd-q").value = gd.q; gd.active = null; gdRender(); }
      else if (verb === "flag") { if (gd.flags.has(arg)) gd.flags.delete(arg); else gd.flags.add(arg); gd.active = null; gdRender(); }
      else if (verb === "zoom") gdZoom(arg);
      else if (verb === "map") { gd.pick = arg; gd.hover = null; gd.hoverWant = null; gd.framed = "~"; if (gd.active && !gdOnMap("near", gd.places.find(x => x.id === gd.active))) gd.active = arg === "near" ? null : gd.active; gdMark(); }
      else if (verb === "pick" && p) { gd.active = p.id; gd.hover = null; gdMark(); const c = $(`[data-gdcard="${p.id}"]`); if (c) c.scrollIntoView({ block: "center", behavior: "smooth" }); }
      else if (verb === "mail" && p) gdMail(p);
      else if (verb === "print" && p) gdPrint([p]);
      else if (verb === "print-all") gdPrint(gd.shown);
      else if (verb === "conn" && p) gdEditConn(p);
      else if (verb === "ptake" && p) gdSettle(p.id, true, "Taken. The card now reads what the check found.");
      else if (verb === "pkeep" && p) gdSettle(p.id, false, "Kept. The card stands, and the same finding will not come back.");
      else if (verb === "seen" && p) gdPut(p, { action: "seen" }, "Noted.");
      else if (verb === "open" && p) { const u = gdUrl(p.website); if (u) window.open(u, "_blank", "noopener"); }
      else if (verb === "sadd") { const a = gd.props.find(x => x.place === arg && x.field === "_add"); let r = {}; try { r = JSON.parse(a.now) || {}; } catch (e) {}
        gd.prefill = gdFlat(r); gd.addFrom = arg; gd.editing = "new"; gd.placing = false; gd.draft = null; gd.active = null; gdRender();
        const c = $('[data-gdcard="new"]'); if (c) c.scrollIntoView({ block: "start", behavior: "smooth" }); }
      else if (verb === "sno") gdSettle(arg, false, "Left out. It will not be suggested again.");
      else if (verb === "bring") gdBring();
      else if (verb === "look") gdLook(true);
      else if (verb === "gone") { gd.showGone = !gd.showGone; gdRender(); if (gd.showGone) { const g = $(".gdgone"); if (g) g.scrollIntoView({ block: "center", behavior: "smooth" }); } }
      else if (verb === "restore") { const r = gd.removed.find(x => x.id === arg); if (r) api("/api/guide/" + encodeURIComponent(arg), { method: "PUT", body: JSON.stringify({ action: "restore" }) }).then(() => gdReload()).then(() => toast("Back in the book.")).catch(e => toast(e.message, "warn")); }
      else if (verb === "add") { gd.prefill = null; gd.addFrom = null; gd.editing = "new"; gd.placing = false; gd.draft = null; gd.active = null; gdRender(); const c = $('[data-gdcard="new"]'); if (c) { c.scrollIntoView({ block: "start", behavior: "smooth" }); const n = $("#gde-name"); if (n) n.focus({ preventScroll: true }); } }
      else if (verb === "place") { gd.placing = !gd.placing; gdPosLine(); gdMark(); if (gd.placing && window.matchMedia("(max-width: 900px)").matches) $(".gdmap").scrollIntoView({ block: "start", behavior: "smooth" }); }
      else if (verb === "save" && arg === "new") gdAddSave();
      else if (verb === "remove" && p) gdRemove(p);
      else if (verb === "edit" && p) { gd.placing = false; gd.draft = null; gd.editing = p.id; gd.active = p.id; gdRender(); gd.active = p.id; gdMark(); const c = $(`[data-gdcard="${p.id}"]`); if (c) c.scrollIntoView({ block: "start", behavior: "smooth" }); }
      else if (verb === "cancel") { gd.editing = null; gd.placing = false; gd.draft = null; gd.prefill = null; gd.addFrom = null; const keep = gd.active; gdRender(); gd.active = keep; gdMark(); }
      else if (verb === "save" && p) gdSaveEdit(p);
      else if (verb === "verify" && p) gdVerify(p);
      else if (verb === "hist" && p) { gd.history = gd.history === p.id ? null : p.id; const keep = gd.active; gdRender(); gd.active = keep; gdMark(); }
      else if ((verb === "keep" || verb === "take") && p) {
        const c = p.conflicts.find(x => x.field === arg2);
        if (c) gdPut(p, { action: "resolve", field: arg2, take: verb === "take", base: c.theirs }, verb === "take" ? "Taken. The card now reads what the website says." : "Kept. The team's entry stands.");
      }
      return;
    }
    const c = ev.target.closest("[data-gdcard]");
    if (c && !gd.editing && !ev.target.closest("a, button, summary, details, input, textarea, select, label")) { gd.active = gd.active === c.dataset.gdcard ? null : c.dataset.gdcard; gdMark(); }
  });
  window.addEventListener("resize", () => { if (gd && $("#s-guide") && $("#s-guide").checked) { gd.framed = ""; gdMark(); } });

  async function boot() {
    try { status = await api("/api/status"); } catch (e) { status = {}; }
    let whoEmail = "";
    // Fail closed: if the identity check cannot answer, nobody is staff. The
    // shell shows nothing but a sign-in card until a real tier comes back.
    try { const w = await api("/api/whoami"); role = w.role || "none"; whoEmail = w.email || ""; }
    catch (e) { role = "none"; }
    if (role === "none") {
      document.querySelectorAll(".navbar, .subnav").forEach(n => { n.style.display = "none"; });
      // Signed in, but not on the team list: say so plainly, and who can fix it.
      document.querySelector(".body").innerHTML = whoEmail
        ? `<div class="wrap" style="max-width:520px;padding:70px 20px;text-align:center">
        <h1 style="font-size:21px">This address is not on the staff list</h1>
        <p style="color:var(--ink-soft);margin:12px 0 22px">You are signed in as <b>${esc(whoEmail)}</b>, and that address is not
        on the staff list for 181residents.com, so nothing is shown. An owner can add it under Settings, Team.</p></div>`
        : `<div class="wrap" style="max-width:520px;padding:70px 20px;text-align:center">
        <h1 style="font-size:21px">Sign in to continue</h1>
        <p style="color:var(--ink-soft);margin:12px 0 22px">This is the staff side of 181residents.com. Your sign-in
        did not carry through, so nothing is shown. Reload to try again, or sign out above and sign back in.</p>
        <button class="btn" onclick="location.reload()">Reload</button></div>`;
      $("#who").innerHTML = whoEmail ? `Not on the staff list<strong>${esc(whoEmail)}</strong>` : "Not signed in";
      const gbar = $("#sysbar"); if (gbar) gbar.textContent = whoEmail ? "Not on the staff list · nothing loads" : "Sign-in required · nothing loads without it";
      return;
    }
    meEmail = whoEmail;
    document.body.classList.add("role-" + role);
    const roleName = { owner: "owner", staff: "staff", desk: "front desk" }[role] || role;
    $("#who").innerHTML = `Signed in as ${esc(roleName)}<strong>${esc(whoEmail || "181 Fremont · Level 39")}</strong>`;
    const bar = $("#sysbar");
    if (status.mode === "local") bar.textContent = `Local preview · saving to this computer, publishing rebuilds the local calendar · signed in as ${role}`;
    else if (status.db) bar.textContent = "Connected · " + (status.publish ? "saves publish to 181residents.com within a couple of minutes" : "publishing not yet wired, changes stay in the database")
      + (status.signin ? "" : " · resident sign-in not switched on yet: set SESSION_SECRET in the Pages settings")
      + (role === "none" ? " · Access did not pass your email through, so nothing will load: reload the page, or use Sign out above and sign back in" : "");
    else bar.textContent = "Events database not linked yet · add the D1 binding named DB in the Pages settings";
    // Installed as an app, a healthy plumbing report is noise; hide it there.
    if (status.db && (status.signin || status.mode === "local") && role !== "none") bar.classList.add("quiet");

    // Every tier, the desk included, gets the dashboard and the RSVP work; the
    // server refuses event writes for the desk, and its tabs are hidden by CSS.
    try {
      let d = await api("/api/events"); events = d.events;
      if (!events.length && status.db && status.mode === "cloudflare") {
        const s = await api("/api/seed", { method: "POST" });
        if (s.seeded) { toast(`Loaded the opening calendar: ${s.count} events.`); d = await api("/api/events"); events = d.events; }
      }
    }
    catch (e) { evError = e.message; }
    try { rsvps = (await api("/api/rsvps")).rsvps; } catch (e) { rsvps = []; }
    rsvpCache = null;
    await loadAssets();
    loadPages();
    renderAll();
    loadAnalytics();
    loadResidents();
    loadMsgs();
    loadBookings();
    loadWindow();
    loadNotes();
    loadInventory();
    loadTeam();
    applyDashFold();
    // the sticky map sits just under the chrome, whatever its height today
    const chrome = document.querySelector(".chrome");
    const setChrome = () => { if (chrome) document.documentElement.style.setProperty("--chrome-h", chrome.offsetHeight + "px"); };
    setChrome(); window.addEventListener("resize", setChrome);
    document.addEventListener("change", ev => { if (ev.target.name === "scr") setTimeout(setChrome, 0); });
  }

  // The charts fold away so the desk lands nearer the RSVP work. Remembered
  // per browser; the desk starts folded, everyone else open.
  function applyDashFold(toggle) {
    const viz = $("#dash-viz"), btn = $("#dash-fold");
    if (!viz || !btn) return;
    let want;
    try { want = localStorage.getItem("dashviz"); } catch (e) { want = null; }
    if (!want) want = role === "desk" ? "closed" : "open";
    if (toggle) {
      want = want === "closed" ? "open" : "closed";
      try { localStorage.setItem("dashviz", want); } catch (e) {}
    }
    viz.style.display = want === "closed" ? "none" : "";
    btn.textContent = want === "closed" ? "Show the charts" : "Hide the charts";
  }

  // ---------------------------------------------------------------- neighbor notes
  // The oversight card: every active note with its raised hands, a Remove for
  // EVERY tier (the desk holds the third shift, and the archive holds everyone
  // to account), the board's standing open switch (staff and owner only), and
  // Past notes: the full record of what faded or came down, by whom, when,
  // with Restore for anything taken down before its natural fade.
  let nbOpen = true;
  let nbPastOpen = false;
  async function loadNotes() {
    const box = $("#nblist"); if (!box) return;
    let d;
    try { d = await api("/api/notes"); } catch (e) { box.innerHTML = `<div class="nodata">${esc(e.message)}</div>`; return; }
    nbOpen = d.open !== false;
    const wrap = $("#nb-openwrap");
    if (wrap && role !== "desk") { wrap.style.display = ""; $("#nb-open").checked = nbOpen; }
    const whenOf = t => new Date(t).toLocaleString([], { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" });
    const byName = v => v === "resident" ? "its author" : esc(String(v || "staff").split("@")[0]);
    let html = "";
    if (!nbOpen) {
      html = '<div class="nodata">The board is resting. Residents see a quiet note saying so; tick the switch to reopen.</div>';
    } else if (!d.notes.length) {
      html = '<div class="nodata">Nothing pinned right now. Notes fade on their own after three days.</div>';
    } else {
      html = d.notes.map(n => `<div class="srow"><span class="slab" style="white-space:nowrap">${esc(n.who)}</span>
        <span class="sgrow" style="color:var(--ink)">${esc(n.body)}${n.hands.length ? `<br><span style="font-size:12.5px;color:var(--ink-soft)">Joining: ${esc(n.hands.join(", "))}</span>` : ""}</span>
        <span class="sval" style="font-size:12px;color:var(--stone);white-space:nowrap">${esc(whenOf(n.created))}</span>
        <span class="eact"><button class="mini ghost" data-notedel="${n.id}" title="Comes down at once and keeps its record under Past notes, marked with your name">Remove</button></span></div>`).join("");
    }
    const past = d.past || [];
    if (past.length) {
      html += `<div class="srow" style="cursor:pointer" data-nbpast>
        <span class="sgrow" style="color:var(--stone)">Past notes &middot; ${past.length}</span>
        <span class="sval" style="color:var(--stone)">${nbPastOpen ? "Hide" : "Show"}</span></div>`;
      if (nbPastOpen) html += past.map(n => {
        const fadeMs = Date.parse(n.created) + 3 * 86400000;
        const state = n.deleted_at ? '<span class="pill unpublished">Taken down</span>' : '<span class="pill archived">Faded</span>';
        const bits = [`posted ${whenOf(n.created)}`];
        if (n.deleted_at) bits.push(`taken down ${whenOf(n.deleted_at)} by ${byName(n.deleted_by)}`);
        else bits.push(`faded ${whenOf(fadeMs)}`);
        if (n.restored_at) bits.push(`restored ${whenOf(n.restored_at)} by ${byName(n.restored_by)}`);
        if (n.hands.length) bits.push(`joining: ${esc(n.hands.join(", "))}`);
        const restorable = n.deleted_at && fadeMs > Date.now();
        return `<div class="srow" style="opacity:.85"><span class="slab" style="white-space:nowrap">${esc(n.who)}</span>
          <span class="sgrow" style="color:var(--ink-soft)">${esc(n.body)}<br><span style="font-size:12px;color:var(--stone)">${bits.join(" &middot; ")}</span></span>
          <span class="eact">${state}${restorable ? `<button class="mini ghost" data-noterestore="${n.id}" title="Back on the board with its original fade date">Restore</button>` : ""}</span></div>`;
      }).join("");
    }
    box.innerHTML = html;
  }

  async function deleteNote(id) {
    const ok = await dialog("Take this note down?",
      "It leaves the board at once and nothing is said to anyone. Its record stays under Past notes, marked with your name, and it can be restored any time before its natural fade date.",
      [{ label: "Take it down", kind: "primary", value: true }, { label: "Leave it", kind: "quiet", value: null }]);
    if (!ok) return;
    try { await api("/api/notes/" + encodeURIComponent(id), { method: "DELETE" }); loadNotes(); toast("Down, with its record kept under Past notes."); }
    catch (e) { toast(e.message, "warn"); }
  }

  async function restoreNote(id) {
    try { await api("/api/notes/" + encodeURIComponent(id), { method: "PATCH", body: JSON.stringify({ restore: true }) }); loadNotes(); toast("Back on the board, fading on its original date."); }
    catch (e) { toast(e.message, "warn"); }
  }

  async function saveNotesOpen(on) {
    try {
      await api("/api/settings", { method: "PUT", body: JSON.stringify({ notes_open: !!on }) });
      toast(on ? "The board is open again." : "The board is resting. Residents see a quiet note saying so.");
      loadNotes();
    } catch (e) { toast(e.message, "warn"); $("#nb-open").checked = nbOpen; }
  }

  document.addEventListener("click", ev => {
    const r = ev.target.closest("[data-mailcode],[data-printone],[data-rotate],[data-ends],[data-toggle],[data-rdelete],[data-resedit],[data-saveres],[data-cancelres],[data-edittoggle],[data-editdelete],[data-addres],[data-resopen],[data-bulkopen],[data-bulkclose],[data-addbulk],[data-bulkreportclose],[data-resupload],[data-ruapply],[data-printcards],[data-reslog],[data-printlog],[data-mreplied],[data-marchive],[data-wconfirm],[data-redit],[data-rcancel],[data-rarrive],[data-pastchev],[data-pastmail],[data-notedel],[data-noterestore],[data-nbpast],[data-rsvpprint],[data-addrsvp],[data-savearsvp],[data-closearsvp],[data-copylink],[data-copyshort],[data-aupload],[data-acanva],[data-adelete],[data-rsvpkey],[data-addbooking],[data-unbook],[data-bkchev],[data-bkpast],[data-bkreg],[data-bkcopy],[data-bkprint],[data-gadd],[data-garrive],[data-gdel],[data-gmail],[data-gedit],[data-bkedit],[data-savebk],[data-cancelbk],[data-bkopen]");
    if (r) {
      if (r.dataset.bkedit) {
        const b = bookings.find(x => String(x.id) === r.dataset.bkedit);
        if (b) enterBkEdit(b);
        return;
      }
      if (r.dataset.savebk !== undefined) { saveBkEdit(); return; }
      if (r.dataset.cancelbk !== undefined) { exitBkEdit(); return; }
      if (r.dataset.bkopen !== undefined) {
        exitBkEdit();
        fillBkLink("");
        $("#bk-card").style.display = "";
        $("#bk-open").style.display = "none";
        $("#bk-space").focus();
        return;
      }
      if (r.dataset.gmail) {
        const [gid, bid] = r.dataset.gmail.split("|");
        const b2 = bookings.find(x => String(x.id) === bid);
        const g = (guestsByBooking[bid] || []).find(x => String(x.id) === gid);
        if (g && g.email) openMail({
          to: g.email,
          subject: `${b2 && b2.event_name ? b2.event_name : "Your registration"} at 181 Fremont`,
          body: `Hello ${g.name},\n\nAbout your registration for ${b2 && b2.event_name ? b2.event_name : "the event"}${b2 && b2.date ? ` on ${fmt(b2.date)}` : ""}:\n\n\nWarmly,\nResident Experiences\n181 Fremont`,
          title: `Email ${g.name}?`,
          text: `To ${esc(g.email)}, the address they registered with, from your own mailbox.`,
        });
        return;
      }
      if (r.dataset.gedit) {
        const [gid, bid] = r.dataset.gedit.split("|");
        editGuestFlow(gid, bid);
        return;
      }
      if (r.dataset.bkchev) {
        const id = Number(r.dataset.bkchev);
        if (openGuestPanels.has(id)) openGuestPanels.delete(id);
        else {
          openGuestPanels.add(id);
          // Refetch on every open: another machine may have taken a
          // registration since this panel last looked.
          const b = bookings.find(x => x.id === id);
          if (b && b.event_name) loadGuests(id);
        }
        renderBookings();
        return;
      }
      if (r.dataset.bkreg) {
        const b = bookings.find(x => String(x.id) === r.dataset.bkreg); if (!b) return;
        api("/api/bookings/" + b.id, { method: "PATCH", body: JSON.stringify({ reg_open: !b.reg_open }) })
          .then(d => {
            Object.assign(b, d.booking); renderBookings();
            toast(b.reg_open
              ? "Registration is open. Copy the link and hand it to the host."
              : "Registration is closed. The list stands; the page politely turns latecomers to their host.");
          }).catch(e => toast(e.message, "warn"));
        return;
      }
      if (r.dataset.bkcopy) {
        const b = bookings.find(x => String(x.id) === r.dataset.bkcopy); if (!b) return;
        const link = "https://181residents.com" + regPath(b);
        (navigator.clipboard ? navigator.clipboard.writeText(link) : Promise.reject())
          .then(() => toast("Registration link copied. The host sends it to the invitees."))
          .catch(() => prompt("Copy the registration link:", link));
        return;
      }
      if (r.dataset.bkpast !== undefined) { pastBookingsOpen = !pastBookingsOpen; renderBookings(); return; }
      if (r.dataset.bkprint) {
        const b = bookings.find(x => String(x.id) === r.dataset.bkprint); if (!b) return;
        if (!guestsByBooking[b.id]) { toast("Open the Guests panel first, so the list is loaded."); return; }
        printGuestList(b);
        return;
      }
      if (r.dataset.gadd) {
        const id = Number(r.dataset.gadd);
        // The same guest panel renders on the Dashboard and on Spaces, so the
        // inputs' ids exist twice; read the pair sitting beside the pressed
        // button, never the first id in the document (which may be the other
        // screen's empty twin).
        const rowBox = r.parentElement;
        const name = rowBox.querySelector(`[id="g-name-${id}"]`).value.trim();
        if (!name) { toast("A guest name is needed.", "warn"); return; }
        api("/api/guests", { method: "POST", body: JSON.stringify({ booking_id: id, name, plus_one: rowBox.querySelector(`[id="g-plus-${id}"]`).value.trim() }) })
          .then(d => {
            (guestsByBooking[id] = guestsByBooking[id] || []).push(d.guest);
            const b = bookings.find(x => x.id === id);
            if (b) { b.guest_parties = (b.guest_parties || 0) + 1; b.guest_heads = (b.guest_heads || 0) + (d.guest.plus_one ? 2 : 1); }
            renderBookings();
            toast(`${d.guest.name} is on the list.`);
          }).catch(e => toast(e.message, "warn"));
        return;
      }
      if (r.dataset.garrive) {
        const [gid, bid] = r.dataset.garrive.split("|").map(Number);
        const row = (guestsByBooking[bid] || []).find(x => x.id === gid); if (!row) return;
        api("/api/guests/" + gid, { method: "PATCH", body: JSON.stringify({ arrived: !row.arrived }) })
          .then(d => {
            Object.assign(row, d.guest);
            const b = bookings.find(x => x.id === bid);
            if (b) b.guest_arrived = (guestsByBooking[bid] || []).filter(x => x.arrived).length;
            renderBookings();
          }).catch(e => toast(e.message, "warn"));
        return;
      }
      if (r.dataset.gdel) {
        const [gid, bid] = r.dataset.gdel.split("|").map(Number);
        const row = (guestsByBooking[bid] || []).find(x => x.id === gid);
        if (!row || !confirm(`Remove ${row.name}${row.plus_one ? " and " + row.plus_one : ""} from the list?`)) return;
        api("/api/guests/" + gid, { method: "DELETE" })
          .then(() => {
            guestsByBooking[bid] = (guestsByBooking[bid] || []).filter(x => x.id !== gid);
            const b = bookings.find(x => x.id === bid);
            if (b) { b.guest_parties = Math.max(0, (b.guest_parties || 0) - 1); b.guest_heads = Math.max(0, (b.guest_heads || 0) - (row.plus_one ? 2 : 1)); }
            renderBookings();
          }).catch(e => toast(e.message, "warn"));
        return;
      }
      if (r.dataset.mailcode) {
        const p = residents.find(x => String(x.id) === r.dataset.mailcode);
        if (p && p.email) openMail({
          to: p.email,
          subject: "Your 181 Fremont resident code",
          body: `Hello ${p.name},\n\nYour personal code for 181residents.com is:\n\n    ${p.code}\n\nTap RSVP on any event, enter the code once, and you stay signed in for a month on that device. Your RSVPs and notes to us save under your name.\n\nWarmly,\nResident Experiences\n181 Fremont`,
          title: `Email ${p.name} their code?`,
          text: `To ${esc(p.email)}, their address on file, from your own mailbox.`,
        });
        return;
      }
      if (r.dataset.rotate) {
        const p = residents.find(x => String(x.id) === r.dataset.rotate);
        if (p && confirm(`Rotate ${p.label}'s code? The old one stops working everywhere, on every device, right away.`))
          patchResident(r.dataset.rotate, { rotate: true }, u => `New code for ${u.label}: ${u.code}`);
      } else if (r.dataset.ends) {
        const p = residents.find(x => String(x.id) === r.dataset.ends);
        const v = prompt("Access ends on (YYYY-MM-DD), or blank for no end date:", p && p.ends || "");
        if (v !== null) {
          if (v && !/^\d{4}-\d{2}-\d{2}$/.test(v.trim())) { toast("Dates read as YYYY-MM-DD, like 2026-09-30.", "warn"); return; }
          patchResident(r.dataset.ends, { ends: v.trim() }, u => u.ends ? `${u.label}'s code works through ${u.ends}.` : `${u.label}'s code no longer has an end date.`);
        }
      } else if (r.dataset.toggle) {
        const p = residents.find(x => String(x.id) === r.dataset.toggle);
        if (p) patchResident(r.dataset.toggle, { status: p.status === "Active" ? "Disabled" : "Active" },
          u => u.status === "Active" ? `${u.label} is restored.` : `${u.label} is disabled and signed out everywhere.`);
      } else if (r.dataset.rdelete) {
        const p = residents.find(x => String(x.id) === r.dataset.rdelete);
        if (p && confirm(`Delete ${p.label} entirely? Their code and any RSVPs they made are removed for good. For someone who moved out, Disable is the better choice; it keeps their history.`)) {
          api("/api/residents/" + r.dataset.rdelete, { method: "DELETE" })
            .then(() => {
              residents = residents.filter(x => String(x.id) !== r.dataset.rdelete);
              renderResidents();
              toast(`${p.label} is deleted.`);
            })
            .catch(e => toast(e.message, "warn"));
        }
      } else if (r.dataset.resedit) {
        const p = residents.find(x => String(x.id) === r.dataset.resedit);
        if (p) enterResEdit(p);
      } else if (r.dataset.saveres !== undefined) saveResEdit();
      else if (r.dataset.cancelres !== undefined) exitResEdit();
      else if (r.dataset.edittoggle !== undefined) {
        const p = residents.find(x => String(x.id) === String(editingResId));
        if (p) patchResident(p.id, { status: p.status === "Active" ? "Disabled" : "Active" },
          u => u.status === "Active" ? `${u.label} is restored.` : `${u.label} is disabled and signed out everywhere.`)
          .then(() => {
            const t = document.querySelector("[data-edittoggle]");
            const q = residents.find(x => String(x.id) === String(editingResId));
            if (t && q) t.textContent = q.status === "Active" ? "Disable" : "Restore";
          });
      } else if (r.dataset.editdelete !== undefined) {
        const p = residents.find(x => String(x.id) === String(editingResId));
        if (p && confirm(`Delete ${p.label} entirely? Their code and any RSVPs they made are removed for good. For someone who moved out, Disable is the better choice; it keeps their history.`)) {
          api("/api/residents/" + p.id, { method: "DELETE" })
            .then(() => {
              residents = residents.filter(x => String(x.id) !== String(p.id));
              exitResEdit();
              renderResidents();
              toast(`${p.label} is deleted.`);
            })
            .catch(e => toast(e.message, "warn"));
        }
      } else if (r.dataset.addres !== undefined) addResident();
      else if (r.dataset.resopen !== undefined) {
        exitResEdit();
        showResCard();
        $("#r-unit").focus();
      }
      else if (r.dataset.bulkopen !== undefined) {
        exitResEdit();
        $("#res-bulk").style.display = "";
        $("#res-open").style.display = "none";
        $("#res-bulkopen").style.display = "none";
        $("#r-bulk").focus();
      }
      else if (r.dataset.bulkclose !== undefined) exitResEdit();
      else if (r.dataset.addbulk !== undefined) addBulk();
      else if (r.dataset.resupload !== undefined) $("#r-file").click();
      else if (r.dataset.ruapply !== undefined) ruApply();
      else if (r.dataset.bulkreportclose !== undefined) { $("#bulk-report").style.display = "none"; }
      else if (r.dataset.printone) {
        const p = residents.find(x => String(x.id) === r.dataset.printone);
        if (p) printCards(p);
      }
      else if (r.dataset.printcards !== undefined) printCards();
      else if (r.dataset.reslog !== undefined) {
        go("inst");
        loadFeedHits();
        loadChangeLog().then(() => { const s = $("#set-logsec"); if (s) s.scrollIntoView({ behavior: "smooth", block: "start" }); });
      }
      else if (r.dataset.printlog !== undefined) printChangeLog();
      else if (r.dataset.mreplied) {
        api("/api/messages/" + r.dataset.mreplied, { method: "PATCH", body: JSON.stringify({ state: "Replied" }) })
          .then(u => { const m = msgs.find(x => String(x.id) === String(u.id)); if (m) { m.state = u.state; m.replied = u.replied; } renderMsgs(); })
          .catch(e => toast(e.message, "warn"));
      } else if (r.dataset.marchive) {
        api("/api/messages/" + r.dataset.marchive, { method: "PATCH", body: JSON.stringify({ state: "Archived" }) })
          .then(u => { const m = msgs.find(x => String(x.id) === String(u.id)); if (m) m.state = u.state; renderMsgs(); })
          .catch(e => toast(e.message, "warn"));
      } else if (r.dataset.wconfirm) {
        patchRsvp(r.dataset.wconfirm, { status: "Confirmed" }, row => {
          toast("Confirmed. A note to the resident is opening; send it so they know their seats came through.");
          if (row) notifyRsvp(row, "confirm");
        });
      } else if (r.dataset.redit) {
        const row = rsvps.find(x => String(x.id) === r.dataset.redit);
        if (row) openRsvpEdit(row);
      } else if (r.dataset.rcancel) {
        const row = rsvps.find(x => String(x.id) === r.dataset.rcancel);
        if (!row) return;
        dialog(`Cancel ${row.name}'s RSVP?`,
          `${esc(row.event_title)}, ${esc(fmt(row.event_date))} &middot; ${row.count === 1 ? "party of 1" : "party of " + row.count}. Their seats free up for the waitlist, and nothing is sent unless you open the note offered next.`,
          [{ label: "Cancel the RSVP", kind: "primary", value: true }, { label: "Keep it", kind: "quiet", value: null }]
        ).then(ok => {
          if (!ok) return;
          patchRsvp(r.dataset.rcancel, { status: "Cancelled" }, () => {
            rsvps = rsvps.filter(x => String(x.id) !== r.dataset.rcancel);
            rsvpCache = null;
            renderDash(); renderEvents();
            toast("Cancelled. Their seats are free for the waitlist; use Confirm seats to hand them on.");
            // The note is offered, never assumed: sometimes the resident is
            // standing right there, and sometimes they asked for no fuss.
            if (row.email) notifyRsvp(row, "cancel");
            else toast(`No email on file for ${row.name}; a call or a word at the desk closes the loop.`);
          });
        });
      } else if (r.dataset.aupload) {
        const [st, slug] = r.dataset.aupload.split("|");
        uploadAsset(st, slug);
      } else if (r.dataset.acanva) {
        const [st, slug] = r.dataset.acanva.split("|");
        editCanva(st, slug);
      } else if (r.dataset.adelete) {
        const [st, slug] = r.dataset.adelete.split("|");
        const k = KITINFO.find(x => x.slug === slug);
        if (confirm(`Remove the uploaded ${k ? k.name : "file"} for ${st}? The Canva link, if any, stays.`)) {
          api(`/api/assets/${encodeURIComponent(st)}/${slug}`, { method: "DELETE" })
            .then(d => {
              assets = assets.filter(x => !(x.stem === st && x.kind === slug));
              if (d.asset) assets.push(d.asset);
              renderAssets(); renderEvents(); renderEditorKit(); renderBookings();
              toast("File removed.");
            })
            .catch(e => toast(e.message, "warn"));
        }
      } else if (r.dataset.copylink) {
        const url = "https://181residents.com/rsvp/" + r.dataset.copylink;
        navigator.clipboard.writeText(url)
          .then(() => toast("Copied: " + url))
          .catch(() => prompt("Copy the event link:", url));
      } else if (r.dataset.copyshort) {
        const url = "https://181residents.com/e/" + r.dataset.copyshort;
        navigator.clipboard.writeText(url)
          .then(() => toast("Copied: " + url + " — the standing address; it always lands on the next upcoming date."))
          .catch(() => prompt("Copy the short link:", url));
      } else if (r.dataset.addrsvp !== undefined) openAddRsvp();
      else if (r.dataset.savearsvp !== undefined) { if (editingRsvp) saveRsvpEdit(); else saveAddRsvp(); }
      else if (r.dataset.closearsvp !== undefined) exitRsvpEdit();
      else if (r.dataset.pastchev !== undefined) { pastRsvpsOpen = !pastRsvpsOpen; renderRsvps(); }
      else if (r.dataset.pastmail) emailPastGuests(r.dataset.pastmail);
      else if (r.dataset.rsvpprint) printRsvpList(r.dataset.rsvpprint);
      else if (r.dataset.notedel) deleteNote(r.dataset.notedel);
      else if (r.dataset.noterestore) restoreNote(r.dataset.noterestore);
      else if (r.dataset.nbpast !== undefined) { nbPastOpen = !nbPastOpen; loadNotes(); }
      else if (r.dataset.rarrive) {
        const row = rsvps.find(x => String(x.id) === r.dataset.rarrive);
        if (row) checkInFlow(row);
      }
      else if (r.dataset.rsvpkey) {
        // One event open at a time: opening the next closes the last, so the
        // list stays a list even on a night with fifty names.
        const k = r.dataset.rsvpkey;
        const wasOpen = openRsvpDetails.has(k);
        openRsvpDetails.clear();
        if (!wasOpen) {
          openRsvpDetails.add(k);
          // A resident-hosted row fetches its guest list on open, same as the
          // Spaces panel; loadGuests re-renders both surfaces when it lands.
          // A merged row (an event with a tied reservation) fetches it too, so
          // its outside-guest half is as fresh as its resident half.
          if (k.startsWith("bk:")) {
            const b = bookings.find(x => String(x.id) === k.slice(3));
            if (b && b.event_name) loadGuests(b.id);
          } else {
            const tb = bookings.find(x => x.event_key === k);
            if (tb) loadGuests(tb.id);
          }
        }
        renderRsvps();
      } else if (r.dataset.addbooking !== undefined) addBooking();
      else if (r.dataset.unbook) {
        const b2 = bookings.find(x => String(x.id) === r.dataset.unbook);
        if (b2 && confirm(`Remove the ${b2.space} reservation on ${fmt(b2.date)}? The room shows as open again.`))
          api("/api/bookings/" + r.dataset.unbook, { method: "DELETE" })
            .then(() => { bookings = bookings.filter(x => String(x.id) !== r.dataset.unbook); renderBookings(); })
            .catch(e => toast(e.message, "warn"));
      }
      return;
    }
    const b = ev.target.closest("[data-edit],[data-archive],[data-new],[data-edpublish],[data-edsavedraft],[data-eddiscard],[data-edarchive],[data-eddelete],[data-histload],[data-savewindow],[data-addloc],[data-addhost],[data-delloc],[data-delhost],[data-period],[data-publish],[data-fmt],[data-dates],[data-editrow],[data-rowdelete],[data-rowarchive],[data-export],[data-evdelete],[data-acal],[data-acev],[data-acalqv],[data-dashfold],[data-qview],[data-pgnew],[data-pgedit],[data-pgcopylink],[data-pbadd],[data-pbmove],[data-pbdel],[data-pgpublish],[data-pgsavedraft],[data-pgdiscard],[data-pgarchive],[data-pgdelete],[data-pgcopy]");
    if (!b) return;
    if (b.dataset.pgnew !== undefined) { openPageEditor(null); return; }
    if (b.dataset.pgedit) { openPageEditor(Number(b.dataset.pgedit)); return; }
    if (b.dataset.pgcopylink) {
      const p = pages.find(x => String(x.id) === b.dataset.pgcopylink);
      if (p) navigator.clipboard.writeText(pgUrl(p)).then(
        () => toast(`Copied. ${pgUrl(p)}${p.status === "Published" ? "" : " goes live when the page publishes."}`),
        () => toast(pgUrl(p)));
      return;
    }
    if (b.dataset.pbadd) {
      pgBlocks.push({ kind: b.dataset.pbadd });
      renderPgBlocks();
      const last = $("#pgblocks").querySelector(".pgblk:last-child .inp");
      if (last) last.focus();
      return;
    }
    if (b.dataset.pbmove) {
      const [i, d] = b.dataset.pbmove.split("|").map(Number);
      const j = i + d;
      if (j >= 0 && j < pgBlocks.length) { [pgBlocks[i], pgBlocks[j]] = [pgBlocks[j], pgBlocks[i]]; renderPgBlocks(); }
      return;
    }
    if (b.dataset.pbdel !== undefined && b.dataset.pbdel !== "") {
      pgBlocks.splice(Number(b.dataset.pbdel), 1);
      renderPgBlocks();
      return;
    }
    if (b.dataset.pgpublish !== undefined) { pgPublishClick(); return; }
    if (b.dataset.pgsavedraft !== undefined) { pgSaveDraftClick(); return; }
    if (b.dataset.pgdiscard !== undefined) { pgDiscardDraft(); return; }
    if (b.dataset.pgarchive !== undefined) { pgSave("Archived"); return; }
    if (b.dataset.pgdelete !== undefined) { pgDelete(); return; }
    if (b.dataset.pgcopy !== undefined) {
      const p = pgRow();
      if (p) navigator.clipboard.writeText(pgUrl(p)).then(() => toast("Copied. " + pgUrl(p)), () => toast(pgUrl(p)));
      return;
    }
    if (b.dataset.evdelete) { deleteDraftGroup(b.dataset.evdelete); return; }
    if (b.dataset.rowdelete) { const [k, id] = b.dataset.rowdelete.split("|"); deleteDraftRow(k, id); return; }
    if (b.dataset.rowarchive) { const [k, id] = b.dataset.rowarchive.split("|"); archiveRow(k, id); return; }
    if (b.dataset.eddelete !== undefined) {
      if (editing && editing.group && editing.row) deleteDraftRow(editing.group.key, editing.row.id);
      return;
    }
    if (b.dataset.dashfold !== undefined) { applyDashFold(true); return; }
    if (b.dataset.qview) {
      const d = document.querySelector(`[data-qview-for="${CSS.escape(b.dataset.qview)}"]`);
      if (d) d.style.display = d.style.display === "none" ? "" : "none";
      return;
    }
    if (b.dataset.acal !== undefined) { moveAdminCal(Number(b.dataset.acal)); return; }
    if (b.dataset.acev) {
      const row = events.find(e => String(e.id) === b.dataset.acev);
      if (row) openEditor(row.Series ? "s:" + (row.Slug || slugify(row.Title)) : "e:" + row.id, row.id);
      return;
    }
    if (b.dataset.acalqv) {
      const row = events.find(e => String(e.id) === b.dataset.acalqv);
      const qv = $("#acal-qv");
      if (row && qv) {
        const g = { head: row, rows: [row], upcoming: row.Date >= today() ? [row] : [], series: false,
                    status: row.Status || "Draft", mixed: false };
        qv.innerHTML = `<div class="flrow" style="margin:16px 0 6px"><span style="font-size:11px;letter-spacing:.12em;text-transform:uppercase;color:var(--stone);font-weight:600">${esc(row.Title)} &middot; ${esc(fmt(row.Date))}</span></div><div class="qv">${qvHtml(g)}</div>`;
        qv.style.display = "";
        qv.scrollIntoView({ behavior: "smooth", block: "nearest" });
      }
      return;
    }
    if (b.dataset.export !== undefined) { exportCsv(); return; }
    if (b.dataset.dates) {
      const d = document.querySelector(`[data-dates-for="${CSS.escape(b.dataset.dates)}"]`);
      if (d) d.style.display = d.style.display === "none" ? "" : "none";
      return;
    }
    if (b.dataset.editrow) {
      const [k, id] = b.dataset.editrow.split("|");
      openEditor(k, id);
      $("#f-scope").checked = false;   // editing one chosen date: default to just that date
      return;
    }
    if (b.dataset.fmt) {
      // The box is contenteditable: formatting applies live to the selection,
      // shown as residents will see it. descGet maps b/i back to strong/em,
      // lists back to "- " and "1. " lines, links back to <a href>.
      if (b.dataset.fmt === "link") { descLink(); return; }
      $("#f-desc").focus();
      document.execCommand({ strong: "bold", em: "italic", u: "underline", ul: "insertUnorderedList", ol: "insertOrderedList" }[b.dataset.fmt]);
      return;
    }
    if (b.dataset.edit) openEditor(b.dataset.edit);
    else if (b.dataset.archive) archiveGroup(b.dataset.archive);
    else if (b.dataset.new !== undefined) openEditor(null);
    else if (b.dataset.edpublish !== undefined) edPublishClick();
    else if (b.dataset.edsavedraft !== undefined) edSaveDraftClick();
    else if (b.dataset.eddiscard !== undefined) discardWorkingCopy();
    else if (b.dataset.edarchive !== undefined) edArchiveClick();
    else if (b.dataset.histload !== undefined) loadVersion(b.dataset.histload);
    else if (b.dataset.savewindow !== undefined) saveWindow(b);
    else if (b.dataset.addloc !== undefined) {
      const v = $("#loc-new").value.trim();
      if (!v) return;
      if (!listSettings.locations.includes(v)) { listSettings.locations.push(v); saveLists(); }
      $("#loc-new").value = "";
      toast("Location saved. The event editor offers it now.");
    } else if (b.dataset.addhost !== undefined) {
      const v = $("#host-new").value.trim();
      if (!v) return;
      if (!listSettings.hosts.includes(v)) { listSettings.hosts.push(v); saveLists(); }
      $("#host-new").value = "";
      toast("Host saved. The event editor offers them now.");
    } else if (b.dataset.delloc !== undefined) {
      listSettings.locations.splice(Number(b.dataset.delloc), 1); saveLists();
    } else if (b.dataset.delhost !== undefined) {
      listSettings.hosts.splice(Number(b.dataset.delhost), 1); saveLists();
    }
    else if (b.dataset.period) { days = Number(b.dataset.period); loadAnalytics(); }
    else if (b.dataset.publish !== undefined) { b.disabled = true; api("/api/publish", { method: "POST" }).then(r => toast(r.note || "Publishing.")).catch(e => toast(e.message, "warn")).finally(() => b.disabled = false); }
  });
  document.addEventListener("click", ev => {
    const b = ev.target.closest("#rp-picks .pick, #rp-days .pick, #rp-endpicks .pick");
    if (!b) return;
    if (b.dataset.rp) rp.mode = b.dataset.rp;
    else if (b.dataset.wd !== undefined) { const n = Number(b.dataset.wd); rp.days.has(n) ? rp.days.delete(n) : rp.days.add(n); }
    else if (b.dataset.en) rp.end = b.dataset.en;
    rpRefresh();
  });
  document.addEventListener("change", ev => {
    if (["rp-ord", "rp-wd", "rp-times", "rp-until", "f-date", "f-date2"].includes(ev.target.id)) {
      if (ev.target.id === "rp-ord") rp.ord = ev.target.value;
      if (ev.target.id === "rp-wd") rp.wd = Number(ev.target.value);
      if (ev.target.id === "rp-times") rp.times = Number(ev.target.value);
      if (ev.target.id === "rp-until") rp.until = ev.target.value;
      if (!editing || !editing.row) rpRefresh();
    }
  });
  document.addEventListener("change", ev => {
    if (ev.target.id === "nb-open") { saveNotesOpen(ev.target.checked); return; }
    if (ev.target.id === "f-occ" && editing && editing.group)
      openEditor(editing.group.key, ev.target.value === "__all" ? undefined : ev.target.value);
    if (ev.target.id === "f-title" || ev.target.id === "f-date" || ev.target.id === "f-slug") $("#f-stem").textContent = stem({ Date: $("#f-date").value, Slug: $("#f-slug").value.trim(), Title: $("#f-title").value });
  });
  document.addEventListener("input", ev => { if (ev.target.id === "f-title" && !editing.row) $("#f-slug").placeholder = slugify(ev.target.value); });
  document.addEventListener("change", ev => {
    if (ev.target.id === "afile" && pendingAsset && ev.target.files && ev.target.files[0]) {
      sendAssetFile(ev.target.files[0]);
    }
  });
  document.addEventListener("click", ev => {
    const b = ev.target.closest("#ed-cancel");
    if (b && !b.disabled) cancelEvent();
  });
  document.addEventListener("click", ev => {
    const head = ev.target.closest("[data-chev]");
    if (!head || ev.target.closest("button,a,.mini")) return;
    head.closest(".acard").classList.toggle("open");
  });

  // Typing in a page block edits the array in place; the DOM is the form.
  document.addEventListener("input", ev => {
    const el = ev.target.closest("[data-pb]");
    if (!el) return;
    const [i, k] = el.dataset.pb.split("|");
    if (pgBlocks[Number(i)]) pgBlocks[Number(i)][k] = el.dataset.rich !== undefined ? richGet(el) : el.value;
  });
  // the block toolbars act on the editor beside them
  document.addEventListener("click", ev => {
    const b = ev.target.closest("[data-pfmt]"); if (!b) return;
    const box = b.closest(".field").querySelector("[data-rich]"); if (!box) return;
    if (b.dataset.pfmt === "link") { descLink(box); return; }
    box.focus();
    document.execCommand({ strong: "bold", em: "italic", u: "underline", ul: "insertUnorderedList", ol: "insertOrderedList" }[b.dataset.pfmt]);
    box.dispatchEvent(new Event("input", { bubbles: true }));
  });
  document.addEventListener("change", ev => {
    const el = ev.target.closest("select[data-pb]");
    if (!el) return;
    const [i, k] = el.dataset.pb.split("|");
    if (pgBlocks[Number(i)]) pgBlocks[Number(i)][k] = el.value;
  });

  // The Link button: the selection becomes the link, or the address itself
  // is inserted as one. The selection is remembered across the dialog.
  async function descLink(which) {
    const box = which || $("#f-desc"); box.focus();
    const sel = window.getSelection();
    const range = sel.rangeCount && box.contains(sel.anchorNode) ? sel.getRangeAt(0).cloneRange() : null;
    const picked = range ? range.toString().trim() : "";
    const r = await dialog("Add a link", picked
      ? `The selected words become the link: <strong>${esc(picked)}</strong>`
      : "No words selected, so the address itself will appear as the link. Select text first to link it instead.",
      [{ label: "Add the link", kind: "primary", value: "yes" }, { label: "Cancel", kind: "quiet", value: null }],
      [{ id: "url", label: "Address", placeholder: "181residents.com/gala" }]);
    if (!r || !r.value) return;
    const href = safeHref(r.fields.url);
    if (!href) { toast("That does not read as a web address.", "warn"); return; }
    box.focus();
    if (range) { sel.removeAllRanges(); sel.addRange(range); }
    if (range && picked) document.execCommand("createLink", false, href);
    else document.execCommand("insertHTML", false, `<a href="${esc(href)}">${esc(r.fields.url.trim())}</a>`);
    box.dispatchEvent(new Event("input", { bubbles: true }));
  }

  // Paste into the description arrives as plain text, so a paragraph from
  // Word or an email never smuggles its fonts and markup into the record;
  // bold and italics are applied here, with the fmtbar.
  document.addEventListener("paste", ev => {
    if (!ev.target.closest(".desced")) return;
    ev.preventDefault();
    const t = (ev.clipboardData || window.clipboardData).getData("text/plain");
    if (t) document.execCommand("insertText", false, t);
  });

  // Sign out must clear BOTH Access sessions: this site's cookie, and the one
  // on the Access team domain, or Access quietly signs the same person back in.
  // The site cookie goes first in the background; then a real visit to the team
  // domain's logout ends the other and returns straight to the login screen.
  const so = document.querySelector(".signout");
  if (so) so.addEventListener("click", ev => {
    ev.preventDefault();
    const done = () => {
      if (window.location.hostname === "localhost") { window.location.href = "/admin.html"; return; }
      window.location.href = `https://${ACCESS_TEAM}/cdn-cgi/access/logout?returnTo=`
        + encodeURIComponent("https://181residents.com/admin");
    };
    fetch("/cdn-cgi/access/logout", { credentials: "same-origin" }).catch(() => {}).finally(done);
  });

/*__ADMIN_BAR__*/
  boot();
})();
