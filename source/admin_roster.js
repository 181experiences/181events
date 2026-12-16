  // ----------------------------------------- the BuildingLink Excel, uploaded
  // BuildingLink exports the whole residence list as an Excel file. It is read
  // here in the browser: the file itself is never sent or kept. The names and
  // emails are set against the roster, the differences are laid out to be
  // ticked, and only the ticked ones go to POST /api/residents/upload, which
  // saves them together with their change log lines. Inlined into admin_app.js
  // by build_admin.py; blNames, blAssign and the rest live there, so the file
  // and the paste read a name the same way.

  // An .xlsx is a zip of XML. These two read just enough of one: no library.
  async function zipEntries(file) {
    const buf = await file.arrayBuffer(), dv = new DataView(buf), td = new TextDecoder();
    let end = buf.byteLength - 22;
    while (end >= 0 && dv.getUint32(end, true) !== 0x06054b50) end--;
    if (end < 0) throw new Error("not a zip");
    const out = new Map();
    let p = dv.getUint32(end + 16, true);
    for (let n = dv.getUint16(end + 10, true); n > 0; n--) {
      const method = dv.getUint16(p + 10, true), size = dv.getUint32(p + 20, true);
      const nameLen = dv.getUint16(p + 28, true), at = dv.getUint32(p + 42, true);
      const name = td.decode(new Uint8Array(buf, p + 46, nameLen));
      out.set(name, async () => {
        const start = at + 30 + dv.getUint16(at + 26, true) + dv.getUint16(at + 28, true);
        const bytes = new Uint8Array(buf, start, size);
        if (method === 0) return td.decode(bytes);
        return new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream("deflate-raw"))).text();
      });
      p += 46 + nameLen + dv.getUint16(p + 30, true) + dv.getUint16(p + 32, true);
    }
    return out;
  }
  async function xlsxRows(file) {
    const zip = await zipEntries(file);
    const xml = async name => zip.has(name) ? new DOMParser().parseFromString(await zip.get(name)(), "application/xml") : null;
    const tags = (el, t) => [...el.getElementsByTagNameNS("*", t)];
    // the first sheet, wherever the workbook says it lives
    const book = await xml("xl/workbook.xml"), rels = await xml("xl/_rels/workbook.xml.rels");
    const rid = [...tags(book, "sheet")[0].attributes].find(a => a.localName === "id" && a.prefix).value;
    const target = tags(rels, "Relationship").find(r => r.getAttribute("Id") === rid).getAttribute("Target");
    const sheet = await xml(target.startsWith("/") ? target.slice(1) : "xl/" + target);
    const words = el => tags(el, "t").filter(t => t.parentNode.localName !== "rPh").map(t => t.textContent).join("");
    const sst = await xml("xl/sharedStrings.xml"), shared = sst ? tags(sst, "si").map(words) : [];
    return tags(sheet, "row").map(row => {
      const cells = [];
      for (const c of tags(row, "c")) {
        const ref = (c.getAttribute("r") || "").match(/^[A-Z]+/);
        const col = ref ? [...ref[0]].reduce((n, l) => n * 26 + l.charCodeAt(0) - 64, 0) - 1 : cells.length;
        const type = c.getAttribute("t"), v = tags(c, "v")[0];
        cells[col] = (type === "inlineStr" ? words(c) : type === "s" ? shared[Number(v && v.textContent)] : v && v.textContent) || "";
      }
      return Array.from(cells, x => (x || "").trim());
    });
  }

  // The rows of the export, one entry per person. Units with nobody named in
  // them are passed over. Emails sit in one list in the order of the names; a
  // list shorter than the names is paired by name, and the rest stay blank.
  function ruPeople(rows) {
    const col = (head, re) => head.findIndex(h => re.test(h));
    const at = rows.findIndex(r => col(r, /^unit\s*(number|no\.?|#)?$/i) >= 0 && col(r, /^contact name$/i) >= 0);
    if (at < 0) throw new Error("This file has no Unit number and Contact name columns, so it is not the BuildingLink residence list.");
    const cu = col(rows[at], /^unit\s*(number|no\.?|#)?$/i), cn = col(rows[at], /^contact name$/i), ce = col(rows[at], /^e-?mail/i);
    const people = new Map();
    for (const r of rows.slice(at + 1)) {
      const m = (r[cu] || "").match(/^(?:Unit|Suite)?\s*(\d+)\s*([A-Za-z])?/i);
      if (!m || !r[cn]) continue;
      const unit = (m[1] + (m[2] || "")).toUpperCase(), names = blNames(r[cn], unit);
      const emails = blAssign(names.map(x => x.n), ce < 0 ? [] : (r[ce] || "").split(/[,;\s]+/).filter(e => e.includes("@")));
      names.forEach((x, i) => {
        const k = resKey(unit, x.n);
        if (!people.has(k)) people.set(k, { unit, name: x.n, email: emails[i] || "", tenure: x.tenant ? "tenant" : "" });
      });
    }
    if (!people.size) throw new Error("No people were found in that file.");
    return [...people.values()];
  }

  // The file against the roster. A person is the same person by unit and name,
  // or failing that by unit and email, so a corrected spelling never makes a
  // second row and nobody loses their code or their history. Someone who moved
  // to another unit keeps their row too.
  function ruCompare(people) {
    const low = s => String(s || "").trim().toLowerCase();
    const roster = residents.filter(r => r.kind !== "role").sort((a, b) => (a.status === "Active" ? 0 : 1) - (b.status === "Active" ? 0 : 1));
    const left = new Set(roster), pair = new Map();
    for (const p of people) {
      const r = roster.find(x => left.has(x) && resKey(x.unit, x.name) === resKey(p.unit, p.name));
      if (r) { pair.set(p, r); left.delete(r); }
    }
    for (const p of people) {
      if (pair.has(p) || !p.email) continue;
      const r = roster.find(x => left.has(x) && low(x.unit) === low(p.unit) && low(x.email) === low(p.email));
      if (r) { pair.set(p, r); left.delete(r); }
    }
    // left over on both sides under the same name: they moved within the building
    for (const p of people) {
      if (pair.has(p)) continue;
      const r = [...left].find(x => x.status === "Active" && resKey("", x.name) === resKey("", p.name));
      if (r) { pair.set(p, r); left.delete(r); }
    }
    const out = { add: [], fill: [], differ: [], back: [], gone: [] };
    for (const p of people) {
      const r = pair.get(p);
      if (!r) {
        out.add.push({ who: p, note: [p.email || "no email", p.tenure], send: { do: "add", ...p } });
        continue;
      }
      if (r.status !== "Active") out.back.push({ who: r, note: ["disabled on the roster"], send: { do: "restore", id: r.id } });
      const say = (f, o, n) => (o ? out.differ : out.fill).push({ who: r, from: o, to: n, send: { do: "set", id: r.id, [f]: n } });
      if (p.email && low(p.email) !== low(r.email)) say("email", r.email, p.email);
      // the roster has them under an address the file gives to someone else at home
      const owner = !p.email && r.email && people.find(x => x !== p && x.unit === p.unit && low(x.email) === low(r.email));
      if (owner && blGiven(owner.name, r.email) && !blGiven(r.name, r.email)) {
        out.differ.push({ who: r, from: r.email, to: `no email; the file gives this one to ${owner.name}`, send: { do: "set", id: r.id, email: "" } });
      }
      if (p.tenure && p.tenure !== r.tenure) say("tenure", r.tenure, p.tenure);
      if (resKey("", p.name) !== resKey("", r.name)) say("name", r.name, p.name);
      if (low(p.unit) !== low(r.unit)) say("unit", `Unit ${r.unit}`, p.unit);
    }
    for (const r of left) {
      if (r.status !== "Active") continue;
      out.gone.push({ who: r, note: [r.email || "no email", r.ends ? `access ends ${r.ends}` : ""], send: { do: "disable", id: r.id } });
    }
    const byUnit = (a, b) => a.who.unit.localeCompare(b.who.unit, undefined, { numeric: true });
    for (const k in out) out[k].sort(byUnit);
    return out;
  }

  let ru = null;    // the upload on screen: {file, read, items}
  const RU_PARTS = [
    ["add", "New people", true, "Each gets a code."],
    ["fill", "Blanks the file can fill", true, ""],
    ["differ", "The file says something different", false, "Tick to take BuildingLink&rsquo;s version."],
    ["back", "In the file, disabled here", false, "Tick to restore. Their old code returns."],
    ["gone", "On the roster, not in the file", false, "Tick to disable. They are signed out and their history is kept."],
  ];
  async function ruChosen(file) {
    if (!file) return;
    const box = $("#bulk-report");
    try {
      if (!/\.xlsx$/i.test(file.name)) throw new Error("Choose the Excel file BuildingLink saved, the one ending in .xlsx.");
      let rows;
      try { rows = await xlsxRows(file); }
      catch (e) { throw new Error("That Excel file could not be read. Download it from BuildingLink again and try once more."); }
      const people = ruPeople(rows);
      residents = (await api("/api/residents")).residents;    // against the roster as it stands now
      renderResidents();
      ru = { file: file.name, read: people.length, parts: ruCompare(people) };
    } catch (e) { ru = null; box.style.display = "none"; toast(e.message, "warn"); return; }
    ru.items = RU_PARTS.flatMap(([k]) => ru.parts[k]);
    const line = (it, on) => `<label class="rurow"><input type="checkbox" data-ru="${ru.items.indexOf(it)}"${on ? " checked" : ""}>
      <span><b>${esc(it.who.unit)} &middot; ${esc(it.who.name)}</b><small>${"to" in it
        ? (it.from ? `${esc(it.from)} &rarr; ` : "") + esc(it.to) : it.note.filter(Boolean).map(esc).join(" &middot; ")}</small></span></label>`;
    box.innerHTML = `<h3 class="ruhead">${esc(file.name)}</h3>
      <div class="hint">${ru.read} people read. ${ru.items.length ? "Nothing is saved until you apply it." : "The roster already matches."}</div>`
      + RU_PARTS.map(([k, head, on, hint]) => !ru.parts[k].length ? "" : `<fieldset class="rupart"><legend>${head} &middot; ${ru.parts[k].length}</legend>
        ${hint ? `<div class="hint">${hint}</div>` : ""}${ru.parts[k].map(it => line(it, on)).join("")}</fieldset>`).join("")
      + `<div class="ruacts">${ru.items.length ? '<button class="btn" data-ruapply></button>' : ""}<button class="mini ghost" data-bulkreportclose>Close</button></div>`;
    box.style.display = "";
    ruCount();
    box.scrollIntoView({ behavior: "smooth", block: "start" });
  }
  const ruTicked = () => [...document.querySelectorAll("#bulk-report [data-ru]:checked")].map(x => ru.items[x.dataset.ru]);
  function ruCount() {
    const b = $("#bulk-report [data-ruapply]"); if (!b) return;
    const n = ruTicked().length;
    b.disabled = !n;
    b.textContent = n ? `Apply ${n} ${n === 1 ? "change" : "changes"}` : "Nothing ticked";
  }
  async function ruApply() {
    const b = $("#bulk-report [data-ruapply]"), picked = ruTicked();
    if (!ru || !picked.length || b.disabled) return;
    b.disabled = true; b.textContent = "Saving";
    try {
      const d = await api("/api/residents/upload", { method: "POST",
        body: JSON.stringify({ file: ru.file, read: ru.read, changes: picked.map(x => x.send) }) });
      ru = null;
      $("#bulk-report").innerHTML = `<h3 class="ruhead">Roster updated</h3><div class="hint">${esc(d.summary)}</div>
        <div class="ruacts"><button class="mini" data-reslog>See it in the change log</button><button class="mini ghost" data-bulkreportclose>Close</button></div>`;
      toast("The roster is updated.");
      await loadResidents();
    } catch (e) { toast(`Nothing was saved. ${e.message}`, "warn"); ruCount(); }
  }
  document.addEventListener("change", ev => {
    if (ev.target.id === "r-file") { const f = ev.target.files[0]; ev.target.value = ""; ruChosen(f); }
    else if (ev.target.dataset && ev.target.dataset.ru !== undefined) ruCount();
  });
