  // ---------------------------------------------------------------- happy hour
  // The Happy Hour log, under Operations. Tap who, tap the drink. Inlined into
  // admin_app.js by build_admin.py, so it shares $, api, toast, dialog, and the
  // rest. The server side is functions/api/bar; the tables are in
  // functions/_bar.js. Staff and owners only.
  const HH_TABS = [["bar", "Bar"], ["night", "The night"], ["patterns", "Patterns"], ["sheet", "Export"], ["drinks", "Drinks"]];
  const HH_SECTION = { cocktails: "Club cocktails", seasonal: "Seasonal", beer: "Beer and cider", wine: "Wine", request: "On request", none: "No alcohol" };
  const HH_FULL = ["cocktails", "seasonal", "beer", "wine", "request", "none"], HH_WINE = ["wine", "beer", "none"];
  let hh = null;                 // the night on screen: {night, today, drinks, people, visits}
  let hhTab = "bar", hhSel = null, hhPast = null, hhSheet = null, hhSheetTab = "log";
  let hhNights = "all", hhMonth = "all", hhUndoFn = null, hhUndoTimer = null, hhBusy = 0, hhLoadN = 0;

  const hhOn = () => { const r = $("#s-bar"); return !!(r && r.checked); };
  const hhTime = at => { const h = Number(at.slice(0, 2)); return `${h % 12 || 12}:${at.slice(3, 5)} ${h < 12 ? "AM" : "PM"}`; };
  const hhMins = at => Number(at.slice(0, 2)) * 60 + Number(at.slice(3, 5));
  const hhKind = iso => new Date(iso + "T12:00:00").getDay() === 2 ? "Wine & Beer" : "Full Bar";
  const hhClock = () => new Date().toLocaleTimeString("en-GB", { ...PT, hour: "2-digit", minute: "2-digit" });
  const hhVisit = () => hh && hh.visits.find(v => v.id === hhSel);
  const hhPct = (a, b) => b ? Math.round(100 * a / b) : 0;
  const hhTally = (list, of) => { const m = {}; for (const x of list) m[of(x)] = (m[of(x)] || 0) + 1; return m; };
  const hhTop = m => Object.entries(m).sort((a, b) => b[1] - a[1]);
  const hhSave = (path, method, body) => api("/api/bar/" + path, { method, body: JSON.stringify(body) });

  async function hhLoad(night) {
    const n = ++hhLoadN;
    const want = night || (hh && hh.night !== hh.today ? hh.night : "");
    const d = await api("/api/bar" + (want ? "?night=" + want : ""));
    if (n !== hhLoadN) return;                      // a newer load is on its way
    hh = d;
    if (!hhVisit()) hhSel = null;
  }
  async function hhOpen() {
    try { await hhLoad(); if (hhTab !== "bar") await hhTabData(); hhDraw(); }
    catch (e) { $("#hh").innerHTML = `<div class="card">${esc(e.message)} <button class="mini" data-bar="reload|">Try again</button></div>`; }
  }
  async function hhTabData() {
    if (hhTab === "night" || hhTab === "patterns") hhPast = await api("/api/bar/history");
    if (hhTab === "sheet") hhSheet = await api("/api/bar/sheet");
  }
  function hhDraw() {
    if (!hh) return;
    $("#hh-tabs").innerHTML = HH_TABS.map(([k, n]) => `<button class="hhtab" data-bar="tab|${k}" aria-pressed="${k === hhTab}">${n}</button>`).join("");
    $("#hh").innerHTML = { bar: hhBar, night: hhNight, patterns: hhPatterns, sheet: hhSheetView, drinks: hhDrinks }[hhTab]();
  }
  // Every change can be taken back from the strip at the foot of the screen.
  function hhSay(msg, undo) {
    const el = $("#hh-undo");
    el.firstElementChild.textContent = msg; hhUndoFn = undo; el.classList.add("show");
    clearTimeout(hhUndoTimer); hhUndoTimer = setTimeout(() => el.classList.remove("show"), 7000);
  }
  // A change, its redraw, and its way back. A refusal says why and shows the truth.
  async function hhDo(work, msg, undo) {
    hhBusy++;
    try { await work(); await hhLoad(hh.night); if (msg) hhSay(msg, undo); }
    catch (e) { toast(e.message, "warn"); try { await hhLoad(hh.night); } catch (e2) {} }
    finally { hhBusy--; hhDraw(); }
  }

  // ---- Bar
  function hhBar() {
    const v = hhVisit(), past = hh.night !== hh.today;
    const order = hhKind(hh.night) === "Wine & Beer" ? ["wine", "beer", "none", "cocktails", "seasonal", "request"] : HH_FULL;
    const poured = hh.visits.reduce((n, x) => n + x.orders.length, 0);
    const people = hh.visits.slice().reverse().map(x => `<button class="hhp" data-bar="sel|${x.id}" aria-pressed="${x.id === hhSel}"><span><b>${esc(x.name)}</b><small>${hhTime(x.at)} &middot; ${x.orders.length ? esc(x.orders[x.orders.length - 1].name) : "nothing yet"}</small></span><span class="n">${x.orders.length}</span></button>`).join("");
    const card = !v ? `<h3>Who is ordering?</h3><p>Tap a name, or add someone who just arrived.</p>`
      : `<div class="hhrow"><div><h3>${esc(v.name)}</h3><label>Arrived <input class="inp" type="time" id="hh-at" value="${v.at}"></label></div><div class="hhacts">
          ${v.orders.length ? '<button class="btn" data-bar="again|">Same again</button>' : ""}${v.host_id ? "" : '<button class="btn ghost" data-bar="guest|">Add their guest</button>'}<button class="btn ghost" data-bar="drop|">Remove</button></div></div>
        ${v.orders.length ? `<div class="hhhad">${v.orders.map(o => `<button data-bar="off|${o.id || ""}"${o.id ? "" : " disabled"} aria-label="Take off ${esc(o.name)}">${esc(o.name)} <small>${o.id ? hhTime(o.at) + " &#10005;" : "saving"}</small></button>`).join("")}</div>` : ""}`;
    const menu = order.map(s => {
      const l = hh.drinks.filter(d => d.active && d.section === s);
      if (!l.length && s !== "request") return "";
      return `<h3 class="hhsec">${HH_SECTION[s]}</h3><div class="hhgrid">${l.map(d => `<button class="hhd" data-bar="pour|${d.id}">${esc(d.name)}${d.base === d.name || s === "none" ? "" : `<small>${esc(d.base)}</small>`}</button>`).join("")}${s === "request" ? '<button class="hhd" data-bar="other|">Something else<small>Type it in</small></button>' : ""}</div>`;
    }).join("");
    return `${past ? `<div class="hhpast">You are writing up <b>${esc(fmt(hh.night))}</b>. <button class="mini" data-bar="tonight|">Back to tonight</button></div>` : ""}
      <div class="hhbar"><div class="hhwho"><button class="btn hharr" data-bar="arrive|">${past ? "Add someone" : "Someone arrived"}</button>
      <div class="hhn">${esc(fmt(hh.night))} &middot; ${hh.visits.length} ${hh.visits.length === 1 ? "person" : "people"}, ${poured} ${poured === 1 ? "drink" : "drinks"}${past ? "" : "<br>Saved as you go. The night closes itself at midnight."}</div>
      <div class="hhlist">${people || '<div class="hhnone">No one yet.</div>'}</div></div>
      <div><div class="card hhsel">${card}</div>${menu}</div></div>`;
  }
  // The tap shows at once and is sent behind it. The key makes a resend over a
  // weak signal the same drink, so it can be tried again without doubling.
  async function hhPour(drink) {
    const v = hhVisit();
    if (!v) { toast("Choose who is ordering first.", "warn"); return; }
    const key = Date.now().toString(36) + Math.random().toString(36).slice(2, 10);
    const o = { id: null, visit_id: v.id, name: drink.name, base: drink.base || "", at: hhClock() };
    v.orders.push(o); hhBusy++; hhDraw();
    const body = drink.id ? { visit_id: v.id, drink_id: drink.id, key } : { visit_id: v.id, name: drink.name, base: drink.base, key };
    try {
      for (let t = 0; ; t++) {
        try { Object.assign(o, (await hhSave("orders", "POST", body)).order); break; }
        catch (e) { if (t === 2) throw e; await new Promise(r => setTimeout(r, 1200 * (t + 1))); }
      }
      hhSay(`${o.name} for ${v.name}`, () => hhDo(() => hhSave("orders/" + o.id, "PATCH", { removed: true })));
    } catch (e) {
      v.orders.splice(v.orders.indexOf(o), 1);
      toast(`${drink.name} for ${v.name} was NOT saved. Tap it again. (${e.message})`, "warn");
    } finally {
      // a refresh that landed mid-tap may not have had this drink in it
      if (!hh.visits.includes(v)) { try { await hhLoad(hh.night); } catch (e) {} }
      hhBusy--; hhDraw();
    }
  }
  async function hhAdd(body, name) {
    let made;
    await hhDo(async () => {
      if (hh.night !== hh.today && !body.at) body.at = "17:30";
      made = (await hhSave("visits", "POST", { night: hh.night, ...body })).visit; hhSel = made.id;
    }, `${name} added`, () => hhDo(() => hhSave("visits/" + made.id, "PATCH", { removed: true })));
  }
  function hhArrive() {
    const d = $("#hh-dlg"), here = new Set(hh.visits.map(v => v.resident_id).filter(Boolean));
    d.innerHTML = `<h3>${hh.night === hh.today ? "Who just arrived?" : "Who was there?"}</h3><input class="inp" id="hh-q" type="search" placeholder="Name or unit" aria-label="Name or unit" autocomplete="off" autocapitalize="words" enterkeyhint="search"><div class="hhnames"></div><button class="btn ghost" data-hhx="">Cancel</button>`;
    const q = $("#hh-q");
    const fill = () => {
      const s = q.value.trim().toLowerCase();
      const l = hh.people.filter(p => !here.has(p.id) && `${p.name} ${p.unit}`.toLowerCase().includes(s));
      $(".hhnames", d).innerHTML = l.map(p => `<button data-hhp="${p.id}">${esc(p.name)} <small>${esc(p.unit)}</small></button>`).join("")
        + (s && !l.length ? `<button data-hhnew="">Add &ldquo;${esc(q.value.trim())}&rdquo;</button>` : "");
    };
    fill(); q.oninput = fill;
    d.onclick = ev => {
      const b = ev.target.closest("button"); if (!b) return;
      d.close();
      if (b.dataset.hhp) { const p = hh.people.find(x => String(x.id) === b.dataset.hhp); hhAdd({ resident_id: p.id }, p.name); }
      else if (b.dataset.hhnew !== undefined) hhAdd({ name: q.value.trim() }, q.value.trim());
    };
    d.showModal();
  }
  const hhBases = () => [...new Set([...hh.drinks.map(d => d.base), "Other"])];
  function hhOther() {
    if (!hhVisit()) { toast("Choose who is ordering first.", "warn"); return; }
    const d = $("#hh-dlg");
    d.innerHTML = `<h3>Something else</h3><form method="dialog"><input class="inp" name="n" required maxlength="60" placeholder="Drink" aria-label="Drink" autocapitalize="words" autocomplete="off"><select class="inp" name="b" aria-label="Type">${hhBases().map(b => `<option>${esc(b)}</option>`).join("")}</select><button class="btn">Add it</button></form><button class="btn ghost" data-hhx="">Cancel</button>`;
    d.onclick = ev => { if (ev.target.closest("[data-hhx]")) d.close(); };
    $("form", d).onsubmit = ev => { const n = ev.target.n.value.trim(); if (n) hhPour({ name: n, base: ev.target.b.value }); };
    d.showModal();
  }

  // ---- The night: the table as it was kept by hand
  function hhRows() {
    const wide = Math.max(4, ...hh.visits.map(v => v.orders.length));
    return [["Name", "Arrived", ...Array.from({ length: wide }, (_, i) => "Drink " + (i + 1))],
      ...hh.visits.map(v => [v.name, hhTime(v.at), ...Array.from({ length: wide }, (_, i) => v.orders[i] ? v.orders[i].name : "")])];
  }
  const hhTable = rows => `<div class="hhscroll"><table class="hht"><thead><tr>${rows[0].map(c => `<th>${esc(c)}</th>`).join("")}</tr></thead><tbody>${rows.slice(1).map(r => `<tr>${r.map(c => `<td${typeof c === "number" ? ' class="r"' : ""}>${esc(c)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
  function hhNight() {
    const nights = [...new Set([hh.today, hh.night, ...hhPast.visits.map(v => v.night)])].sort().reverse();
    return `<div class="hhtools"><label>Night <select class="inp" id="hh-night">${nights.map(n => `<option value="${n}"${n === hh.night ? " selected" : ""}>${n === hh.today ? "Tonight, " : ""}${esc(fmt(n))}, ${esc(hhKind(n))}</option>`).join("")}</select></label>
      <label>Another date <input class="inp" type="date" id="hh-date" max="${hh.today}"></label>
      <button class="btn ghost" data-bar="write|">Add or correct</button>${hh.visits.length ? '<button class="btn ghost" data-bar="copy|">Copy the table</button>' : ""}</div>
      ${hh.visits.length ? hhTable(hhRows()) : `<div class="hhnone">No one is logged for ${esc(fmt(hh.night))}.</div>`}`;
  }

  // ---- Patterns: the bar, never the person. The history it reads has no names.
  function hhPatterns() {
    const all = [...new Set(hhPast.visits.map(v => v.night))].sort(), months = [...new Set(all.map(n => n.slice(0, 7)))];
    const keep = n => (hhNights === "all" || hhKind(n) === hhNights) && (hhMonth === "all" || n.startsWith(hhMonth));
    const N = all.filter(keep), V = hhPast.visits.filter(v => keep(v.night)), O = hhPast.orders.filter(o => keep(o.night));
    const opt = (v, n, on) => `<option value="${esc(v)}"${on ? " selected" : ""}>${esc(n)}</option>`;
    const tools = `<div class="hhtools"><label>Nights <select class="inp" id="hh-fn">${opt("all", "Every night", hhNights === "all")}${["Wine & Beer", "Full Bar"].map(k => opt(k, k, k === hhNights)).join("")}</select></label>
      <label>Dates <select class="inp" id="hh-fm">${opt("all", "All dates", hhMonth === "all")}${months.map(m => opt(m, `${MONTHS[Number(m.slice(5)) - 1]} ${m.slice(0, 4)}`, m === hhMonth)).join("")}</select></label></div>`;
    if (!O.length) return tools + '<div class="hhnone">Nothing is logged for these dates yet. The charts fill in from the first drink.</div>';

    // a drink is only judged on the nights it was offered
    const menu = hh.drinks.filter(d => d.active && (hhNights === "Wine & Beer" ? HH_WINE : HH_FULL).includes(d.section));
    const count = hhTally(O, o => o.name);
    for (const d of menu) count[d.name] = count[d.name] || 0;
    const rank = hhTop(count), most = rank[0][1], types = hhTop(hhTally(O, o => o.base));
    const slow = menu.filter(d => !["request", "none"].includes(d.section) && count[d.name] <= 2).map(d => d.name);

    const say = [];
    const led = rank.filter(r => r[1]).slice(0, 3).map(r => r[0]);
    say.push(`${led[0]} is ordered most${led.length > 1 ? `, followed by ${led.slice(1).join(" and ")}` : ""}. By type, ${types[0][0].toLowerCase()} leads at ${hhPct(types[0][1], O.length)}% of all drinks.`);
    // what has moved: the earlier half of the nights against the later half,
    // and only once there are enough of them to mean something
    if (N.length >= 6) {
      const early = new Set(N.slice(0, Math.floor(N.length / 2))), a = O.filter(o => early.has(o.night)), b = O.filter(o => !early.has(o.night));
      const ca = hhTally(a, o => o.base), cb = hhTally(b, o => o.base);
      const m = types.map(([k]) => [k, hhPct(ca[k] || 0, a.length), hhPct(cb[k] || 0, b.length)]).sort((x, y) => Math.abs(y[2] - y[1]) - Math.abs(x[2] - x[1]))[0];
      if (a.length && b.length && m[1] !== m[2]) say.push(`The biggest change is ${m[0].toLowerCase()}, from ${m[1]}% of drinks in the earlier nights to ${m[2]}% in the later ones.`);
      if (slow.length) say.push(`Barely moving, two orders or fewer: ${slow.join(", ")}.`);
    }

    const slots = Array.from({ length: 8 }, (_, i) => 1050 + i * 15), slot = at => Math.max(0, Math.min(7, Math.floor((hhMins(at) - 1050) / 15)));
    const came = Array(8).fill(0), poured = Array(8).fill(0);
    V.forEach(v => came[slot(v.at)]++); O.forEach(o => poured[slot(o.at)]++);
    const clock = m => `${Math.floor(m / 60) - 12}:${String(m % 60).padStart(2, "0")}`, avg = x => Math.round(x / N.length * 10) / 10;
    say.push(`An average night brings ${avg(V.length)} people and ${avg(O.length)} drinks. The busiest quarter hour at the bar starts at ${clock(slots[poured.indexOf(Math.max(...poured))])} PM.`);
    const cols = (v, unit) => `<div class="hhvb">${v.map((x, i) => `<div title="${clock(slots[i])} PM: ${avg(x)} ${unit} on an average night">${avg(x)}<i style="height:${x / Math.max(1, ...v) * 118}px"></i></div>`).join("")}</div><div class="hhvl">${slots.map(s => `<span>${clock(s)}</span>`).join("")}</div>`;

    // by week while there are a dozen or fewer, by month after that
    const weekOf = n => addDays(n, -((new Date(n + "T12:00:00").getDay() + 6) % 7));
    const byMonth = new Set(N.map(weekOf)).size > 12, per = n => byMonth ? n.slice(0, 7) : weekOf(n);
    const spans = [...new Set(N.map(per))], cell = hhTally(O, o => o.base + "|" + per(o.night)), hot = Math.max(...Object.values(cell));
    const spanName = s => byMonth ? `${MONTHS[Number(s.slice(5, 7)) - 1]} ${s.slice(2, 4)}` : `${MONTHS[Number(s.slice(5, 7)) - 1]} ${Number(s.slice(8))}`;
    const shade = x => { const t = x / hot; return `background:rgb(${[251, 242, 238].map((p, i) => Math.round(p + ([122, 38, 44][i] - p) * t)).join()});color:${t > .5 ? "#fff" : "#16161a"}`; };
    return tools + `<div class="hhread">${say.map(s => `<p>${esc(s)}</p>`).join("")}</div>
      <div class="hhcharts"><div class="card"><h3>Every drink, most ordered first</h3><p>Orders across ${N.length} ${N.length === 1 ? "night" : "nights"}.</p>${rank.map(([n, x]) => `<div class="hhhb" title="${esc(n)}: ${x} orders, ${hhPct(x, O.length)}% of drinks"><span>${esc(n)}</span><i style="width:${x / most * 100}%"></i><span>${x}</span></div>`).join("")}</div>
      <div><div class="card"><h3>What kind, ${byMonth ? "month by month" : "week by week"}</h3><p>Orders by main spirit, wine or beer. Darker means more.</p><div style="overflow-x:auto"><table class="hhheat"><thead><tr><th>${byMonth ? "Month" : "Week of"}</th>${spans.map(s => `<th>${spanName(s)}</th>`).join("")}</tr></thead><tbody>${types.map(([k]) => `<tr><th>${esc(k)}</th>${spans.map(s => { const x = cell[k + "|" + s] || 0; return `<td title="${esc(k)}, ${spanName(s)}: ${x} orders" style="${shade(x)}">${x}</td>`; }).join("")}</tr>`).join("")}</tbody></table></div></div>
      <div class="card" style="margin-top:16px"><h3>When people arrive</h3><p>Average night, by quarter hour.</p>${cols(came, "arrivals")}<h3 style="margin:18px 0 6px">When drinks are ordered</h3>${cols(poured, "drinks")}</div></div></div>`;
  }

  // ---- Export: a Google Sheet reads three addresses on its own
  function hhSheetView() {
    const names = { log: "Log", nights: "Nights", drinks: "Drinks" }, k = hhSheet.key;
    const line = t => `=IMPORTDATA("https://181residents.com/bar/${k}/${t}")`;
    return `<div class="card hhlink">${!k ? `<h3>Connect a Google Sheet</h3><p>Make a private address for the log, then paste three lines into a Google Sheet. After that the sheet fills itself in; there is nothing to send.</p><button class="btn" data-bar="sheet|start">Make the address</button>`
      : `<h3>Connected by a private address</h3><p>In a Google Sheet, name three tabs Log, Nights and Drinks, and paste each line into cell A1 of its tab. The first time, press <b>Allow access</b> when Google asks. Google checks for new nights about once an hour.</p>
        ${Object.keys(names).map(t => `<div class="hhf"><b>${names[t]}</b><code>${esc(line(t))}</code><button class="mini" data-bar="line|${t}">Copy</button></div>`).join("")}
        <p>Anyone holding these lines can read the sheet, though never a name. If they travel too far, make a new address and paste the new lines.</p>
        <div class="hhacts"><button class="mini ghost" data-bar="sheet|renew">Make a new address</button><button class="mini ghost" data-bar="sheet|stop">Switch it off</button></div>`}</div>
      <div class="hhtools" style="margin-top:18px">${Object.keys(names).map(t => `<button class="hhtab" data-bar="stab|${t}" aria-pressed="${t === hhSheetTab}">${names[t]}</button>`).join("")}<span class="hhn">What the export holds. People are numbered fresh each night.</span></div>
      ${hhSheet.sheets[hhSheetTab].length > 1 ? hhTable([hhSheet.sheets[hhSheetTab][0], ...hhSheet.sheets[hhSheetTab].slice(1).reverse().slice(0, 200)]) : '<div class="hhnone">Nothing is logged yet.</div>'}`;
  }

  // ---- Drinks
  function hhDrinks() {
    return `<form class="hhtools" id="hh-add"><input class="inp" name="n" required maxlength="60" placeholder="New drink" aria-label="New drink" autocapitalize="words" autocomplete="off"><input class="inp" name="b" required maxlength="40" placeholder="Main spirit" aria-label="Main spirit" list="hh-bases" autocapitalize="words" autocomplete="off"><datalist id="hh-bases">${hhBases().map(b => `<option>${esc(b)}</option>`).join("")}</datalist><select class="inp" name="s" aria-label="Menu section">${HH_FULL.map(s => `<option value="${s}"${s === "seasonal" ? " selected" : ""}>${HH_SECTION[s]}</option>`).join("")}</select><button class="btn">Add</button></form>
      ${HH_FULL.map(s => `<h3 class="hhsec">${HH_SECTION[s]}</h3><div class="hhscroll"><table class="hht"><tbody>${hh.drinks.filter(d => d.section === s).map(d => `<tr${d.active ? "" : ' class="off"'}><td>${esc(d.name)}</td><td>${esc(d.base)}</td><td class="r"><button class="mini" data-bar="menu|${d.id}" aria-label="${d.active ? "Take off" : "Put on"} the menu: ${esc(d.name)}">${d.active ? "On the menu" : "Off"}</button></td></tr>`).join("")}</tbody></table></div>`).join("")}`;
  }

  async function hhCopy(text, said) {
    try { await navigator.clipboard.writeText(text); toast(said); }
    catch (e) { toast("This browser would not copy it.", "warn"); }
  }
  async function hhGoNight(night, tab) {
    try { hhSel = null; await hhLoad(night); if (tab) hhTab = tab; await hhTabData(); } catch (e) { toast(e.message, "warn"); }
    hhDraw();
  }
  document.addEventListener("click", async ev => {
    if (ev.target.closest("#hh-undo button")) { $("#hh-undo").classList.remove("show"); if (hhUndoFn) hhUndoFn(); hhUndoFn = null; return; }
    const b = ev.target.closest("[data-bar]"); if (!b) return;
    const [verb, arg] = b.dataset.bar.split("|"), v = hhVisit();
    if (verb === "reload") hhOpen();
    else if (verb === "tab") { hhTab = arg; try { await hhTabData(); hhDraw(); } catch (e) { toast(e.message, "warn"); } }
    else if (verb === "sel") { hhSel = Number(arg); hhDraw(); }
    else if (verb === "arrive") hhArrive();
    else if (verb === "other") hhOther();
    else if (verb === "pour") hhPour(hh.drinks.find(d => String(d.id) === arg));
    else if (verb === "again" && v && v.orders.length) { const o = v.orders[v.orders.length - 1]; hhPour({ name: o.name, base: o.base }); }
    else if (verb === "guest" && v) hhAdd({ host_id: v.id }, "Guest of " + v.name);
    else if (verb === "drop" && v) hhDo(() => hhSave("visits/" + v.id, "PATCH", { removed: true }), v.name + " removed", () => hhDo(() => hhSave("visits/" + v.id, "PATCH", { removed: false })));
    else if (verb === "off" && v && arg) { const o = v.orders.find(x => String(x.id) === arg); hhDo(() => hhSave("orders/" + arg, "PATCH", { removed: true }), o.name + " taken off", () => hhDo(() => hhSave("orders/" + arg, "PATCH", { removed: false }))); }
    else if (verb === "tonight") hhGoNight(today(), "bar");
    else if (verb === "write") { hhTab = "bar"; hhDraw(); }
    else if (verb === "copy") hhCopy(hhRows().map(r => r.join("\t")).join("\n"), "Copied. Paste it into any sheet.");
    else if (verb === "stab") { hhSheetTab = arg; hhDraw(); }
    else if (verb === "line") hhCopy(`=IMPORTDATA("https://181residents.com/bar/${hhSheet.key}/${arg}")`, "Copied. Paste it into cell A1.");
    else if (verb === "sheet") {
      if (arg !== "start") {
        const ok = await dialog(arg === "renew" ? "Make a new address?" : "Switch the address off?", "Any sheet using the current lines stops filling in. The log itself is not touched.",
          [{ label: arg === "renew" ? "Make a new one" : "Switch it off", kind: "primary", value: "yes" }, { label: "Leave it", kind: "quiet", value: null }]);
        if (!ok) return;
      }
      try { hhSheet.key = (await hhSave("sheet", "POST", { action: arg })).key; hhDraw(); } catch (e) { toast(e.message, "warn"); }
    }
    else if (verb === "menu") { const d = hh.drinks.find(x => String(x.id) === arg); hhDo(() => hhSave("drinks/" + arg, "PATCH", { active: !d.active })); }
  });
  document.addEventListener("change", ev => {
    const t = ev.target;
    if (t.id === "s-bar" && t.checked) hhOpen();
    else if (t.id === "hh-night" || t.id === "hh-date") { if (t.value) hhGoNight(t.value); }
    else if (t.id === "hh-fn") { hhNights = t.value; hhDraw(); }
    else if (t.id === "hh-fm") { hhMonth = t.value; hhDraw(); }
    else if (t.id === "hh-at") { const v = hhVisit(); if (v && t.value && t.value !== v.at) { const was = v.at; hhDo(() => hhSave("visits/" + v.id, "PATCH", { at: t.value }), `${v.name} arrived at ${hhTime(t.value)}`, () => hhDo(() => hhSave("visits/" + v.id, "PATCH", { at: was }))); } }
  });
  document.addEventListener("submit", ev => {
    if (ev.target.id !== "hh-add") return;
    ev.preventDefault();
    const f = ev.target, n = f.n.value.trim(), b = f.b.value.trim(), s = f.s.value;
    if (n && b) hhDo(async () => { await hhSave("drinks", "POST", { name: n, base: b, section: s }); toast(n + " is on the menu."); });
  });
  // Two people can work the bar at once: each screen catches up every 15
  // seconds, unless it is mid-tap, in a dialog, or the time box has the cursor.
  async function hhCatchUp() {
    if (!hh || !hhOn() || hhTab !== "bar" || document.hidden || hhBusy || $("#hh-dlg").open || (document.activeElement && document.activeElement.id === "hh-at")) return;
    const rolled = hh.night === hh.today && hh.today !== today();
    try { await hhLoad(rolled ? today() : hh.night); if (!hhBusy) hhDraw(); } catch (e) {}
  }
  setInterval(hhCatchUp, 15000);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) hhCatchUp(); });
