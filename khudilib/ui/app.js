/* Khudi Two-Voice Wisdoms Hub — read-only live view of brain/ Markdown files. Zero build, zero CDN. */
"use strict";
const $ = (s, r = document) => r.querySelector(s);
const esc = s => String(s).replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
const ID = /\b(\d{4}-\d\d-\d\d-[a-z0-9]+(?:-[a-z0-9]+)*)\b/g;
let IDS = new Set(), TAGS = new Set(), E = [], BY = {}, CODEX_PEOPLE = null, F = {q: "", tag: "", lane: "", type: "", status: "", task: ""};

const get = n => fetch("/md/" + n, {cache: "no-cache"}).then(r => { if (!r.ok) throw new Error(`${n}: HTTP ${r.status}`); return r.text(); });
const idlink = id => IDS.has(id) ? `<a href="#e-${id}">${id}</a>` : `<span class="err" title="not in log.md">${id}</span>`;

function inline(s) {
  const code = [];
  let h = esc(s)
    .replace(/`([^`]+)`/g, (m, c) => `\u0000${code.push(c) - 1}\u0000`)
    .replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>")
    .replace(/(^|[^*\w])\*([^*\s][^*]*)\*/g, "$1<i>$2</i>")
    .replace(/\[([^\]]+)\]\((https?:[^)\s]+|#[^)\s]*)\)/g, '<a href="$2">$1</a>');
  h = h.replace(/\(((?:from|overrules|distinguishes):[^)]*)\)/gi, '<span class="cite">($1)</span>');
  h = h.replace(ID, (m, id) => IDS.has(id) ? idlink(id) : m);
  return h.replace(/\u0000(\d+)\u0000/g, (m, i) => `<code>${IDS.has(code[i]) ? idlink(code[i]) : code[i]}</code>`);
}

function md(t, opts = {}) {
  const out = [], para = [];
  let list = null, inLi = false;
  const closeLi = () => { if (inLi) { out.push("</li>"); inLi = false; } };
  const closeList = () => { closeLi(); if (list) { out.push(`</${list}>`); list = null; } };
  const flush = () => {
    if (para.length) { out.push(`<p>${inline(para.join(" "))}</p>`); para.length = 0; }
    closeList();
  };
  for (const raw of t.split("\n")) {
    const l = raw.replace(/\s+$/, "");
    let m;
    if (!l.trim()) { flush(); continue; }
    if ((m = l.match(/^(#{1,4}) (.*)/))) {
      flush();
      const n = m[1].length;
      if (n > 1 || !opts.skipH1) out.push(`<h${n + 1}>${inline(m[2])}</h${n + 1}>`);
      continue;
    }
    if (inLi && (m = l.match(/^\s{2,}[-*] (.*)/))) {
      out.push(`<div class="sub-item">${opts.li ? opts.li(m[1]) : inline(m[1])}</div>`);
      continue;
    }
    if ((m = l.match(/^(\d+)\. (.*)/)) || (m = l.match(/^[-*] (.*)/))) {
      const kind = /^\d/.test(l) ? "ol" : "ul";
      if (para.length) { out.push(`<p>${inline(para.join(" "))}</p>`); para.length = 0; }
      if (list !== kind) { closeList(); out.push(`<${kind}>`); list = kind; }
      else { closeLi(); }
      const body = m[m.length - 1];
      out.push(`<li>${opts.li ? opts.li(body) : inline(body)}`);
      inLi = true;
      continue;
    }
    if (l.startsWith(">")) { flush(); out.push(`<blockquote>${inline(l.replace(/^>\s?/, ""))}</blockquote>`); continue; }
    closeList();
    para.push(l.trim());
  }
  flush();
  return out.join("\n");
}

function parseWisdomL0(W) {
  const intro = [];
  const items = [];
  let cur = null;
  for (const raw of String(W || "").split("\n")) {
    const l = raw.replace(/\s+$/, "");
    const m = l.match(/^(\d+)\.\s+(.*)$/);
    if (m) {
      cur = {num: Number(m[1]), raw: m[2].trim(), limits: "", counterexample: "", extras: []};
      items.push(cur);
      continue;
    }
    if (!cur) {
      intro.push(l);
      continue;
    }
    const sub = l.match(/^\s+[-*]\s+(.*)$/);
    if (sub) {
      const body = sub[1].trim();
      const lm = body.match(/^\*\*Limits:\*\*\s*(.*)$/i);
      const cm = body.match(/^\*\*Counterexample:\*\*\s*(.*)$/i);
      if (lm) cur.limits = lm[1].trim();
      else if (cm) cur.counterexample = cm[1].trim();
      else cur.extras.push(body);
      continue;
    }
    if (l.trim() && cur) {
      if (cur.extras.length) cur.extras[cur.extras.length - 1] += " " + l.trim();
      else cur.raw += " " + l.trim();
    }
  }
  const parsed = items.map(it => {
    let text = it.raw;
    let citeRaw = "";
    const cm = text.match(/\s*\(((?:from|overrules|distinguishes):[^)]*)\)\s*$/i);
    if (cm) {
      citeRaw = cm[1].trim();
      text = text.slice(0, cm.index).trim();
    }
    const cites = [...new Set(citeRaw.match(ID) || [])];
    let title = text, body = "";
    const hm = text.match(/^\*\*(.+?)\*\*\s*(.*)$/);
    if (hm) {
      title = hm[1].replace(/[.\s]+$/, "").trim();
      body = hm[2].trim();
    } else {
      const sp = text.match(/^(.+?[.!?])\s+(.*)$/);
      if (sp) { title = sp[1].trim(); body = sp[2].trim(); }
    }
    return {num: it.num, title, body, citeRaw, cites, limits: it.limits, counterexample: it.counterexample, extras: it.extras};
  });
  return {intro: intro.join("\n").trim(), items: parsed};
}

function renderPrinciplesL0(W) {
  const {intro, items} = parseWisdomL0(W);
  const introHtml = intro ? `<div class="md intro l0-intro">${md(intro, {skipH1: true})}</div>` : "";
  if (!items.length) return {count: 0, html: `${introHtml}<p class="empty">No Core Principles (L0) distilled yet.</p>`};
  const cards = items.map(it => {
    const num = String(it.num).padStart(2, "0");
    const citeHtml = it.cites.length
      ? `<span class="l0-cites"><span class="l0-cites-lbl">From</span> ${it.cites.map(idlink).join(" ")}</span>`
      : (it.citeRaw ? `<span class="l0-cites">${inline("(" + it.citeRaw + ")")}</span>` : "");
    const metaRows = [];
    if (it.limits) metaRows.push(`<div><dt>Limits</dt><dd>${inline(it.limits)}</dd></div>`);
    if (it.counterexample) {
      const emptyCe = /^none\b/i.test(it.counterexample);
      metaRows.push(`<div><dt>Counterexample</dt><dd class="${emptyCe ? "is-empty" : ""}">${inline(it.counterexample)}</dd></div>`);
    }
    for (const ex of it.extras) metaRows.push(`<div><dt>Note</dt><dd>${inline(ex)}</dd></div>`);
    return `<article class="l0-card">
      <header class="l0-top">
        <span class="l0-num">${esc(num)}</span>
        <span class="l0-kicker">Core Principle (L0)</span>
        ${citeHtml}
      </header>
      <h3 class="l0-head">${inline(it.title)}</h3>
      ${it.body ? `<p class="l0-body">${inline(it.body)}</p>` : ""}
      ${metaRows.length ? `<dl class="l0-meta">${metaRows.join("")}</dl>` : ""}
    </article>`;
  }).join("");
  return {count: items.length, html: `${introHtml}<div class="l0-grid">${cards}</div>`};
}

function parseLog(t) {
  const parts = t.split(/^(?=### )/m);
  const entries = parts.slice(1).map(p => {
    const L = p.split("\n"), h = L[0].slice(4).split(" · ");
    const e = {id: h[0].trim(), head: h.slice(1).join(" · "), m: {}, quote: [], qnote: "", fields: [], by: "", source: "", sup: []};
    for (const l of L.slice(1)) {
      let m;
      if (l.startsWith("meta:")) {
        l.slice(5).split(" · ").forEach((tok, i) => {
          const kv = tok.match(/^\s*([a-z]+):\s*(.*)$/);
          if (i === 0 && !kv) e.m.type = tok.trim();
          else if (kv) e.m[kv[1]] = kv[2].trim();
        });
        ["task", "lanes", "tags", "people"].forEach(k => e.m[k] = (e.m[k] || "").split(",").map(x => x.trim()).filter(x => x && x !== "—"));
      } else if (l.startsWith("by:")) {
        l.slice(3).split(" · ").forEach((tok, i) => {
          const kv = tok.match(/^\s*(source|supersedes):\s*(.*)$/);
          if (i === 0 && !kv) e.by = tok.trim();
          else if (kv && kv[1] === "source") e.source = kv[2];
          else if (kv) e.sup = (kv[2].match(ID) || []);
        });
      } else if (l.startsWith(">")) e.quote.push(l.replace(/^>\s?/, ""));
      else if ((m = l.match(/^quote:\s*(.*)/))) e.qnote = m[1].trim();
      else if ((m = l.match(/^via:\s*(.*)/))) e.via = m[1].trim();
      else if ((m = l.match(/^\*\*([^*]+?):\*\*\s*(.*)/))) e.fields.push([m[1], m[2]]);
      else if (l.trim() && e.fields.length) e.fields[e.fields.length - 1][1] += " " + l.trim();
    }
    return e;
  });
  return {intro: parts[0], entries};
}

function personLink(name) {
  if (!CODEX_PEOPLE) return esc(name);
  const id = CODEX_PEOPLE.get(String(name).trim().toLowerCase());
  const href = id ? `/people/#/p/${encodeURIComponent(id)}` : "/people/#/people";
  return `<a href="${href}">${esc(name)}</a>`;
}

function parseTable(block) {
  const lines = block.split("\n").map(l => l.trim()).filter(l => l.startsWith("|"));
  if (lines.length < 2) return {headers: [], rows: []};
  const split = l => l.replace(/^\|/, "").replace(/\|$/, "").split("|").map(c => c.trim());
  const headers = split(lines[0]);
  const rows = [];
  for (const l of lines.slice(1)) {
    const cells = split(l);
    if (cells.every(c => /^[-:\s]*$/.test(c))) continue;
    if (!cells.some(Boolean)) continue;
    rows.push(cells);
  }
  return {headers, rows};
}

function parseOpenLoops(t) {
  const secs = {};
  for (const part of String(t || "").split(/^(?=## )/m).slice(1)) {
    const nl = part.indexOf("\n");
    const heading = (nl === -1 ? part : part.slice(0, nl)).slice(3).trim().toLowerCase();
    secs[heading] = nl === -1 ? "" : part.slice(nl + 1);
  }
  const liveTbl = parseTable(secs["live"] || "");
  const activeRows = liveTbl.rows.filter(r => {
    const st = (r[0] || "").replace(/[`*]/g, "").trim().toUpperCase();
    return st !== "DONE" && st !== "QUALIFIED OUT";
  });
  const doneKey = Object.keys(secs).find(k => k.startsWith("done"));
  const doneTbl = doneKey ? parseTable(secs[doneKey]) : {headers: [], rows: []};
  return {liveHeaders: liveTbl.headers, activeRows, doneHeaders: doneTbl.headers, doneRows: doneTbl.rows};
}

function renderLoopsTable(headers, rows, firstBadge) {
  if (!rows.length) return '<p class="empty">None yet.</p>';
  const th = headers.map(h => `<th>${esc(h)}</th>`).join("");
  const tb = rows.map(r => `<tr>${headers.map((h, i) => {
    const v = r[i] || "";
    const cell = firstBadge && i === 0 && v ? `<span class="chip-s">${esc(v.replace(/`/g, ""))}</span>` : inline(v);
    return `<td data-label="${esc(h)}">${cell}</td>`;
  }).join("")}</tr>`).join("");
  return `<table class="hl-table"><thead><tr>${th}</tr></thead><tbody>${tb}</tbody></table>`;
}

function entryHTML(e) {
  const st = e.m.status || "?", repl = BY[e.id];
  const chip = (cls, k, v) => `<button class="chip ${cls}" data-k="${k}" data-v="${esc(v)}" title="filter ${k}: ${esc(v)}">${esc(v)}</button>`;
  const memoField = e.fields.find(([k]) => k === "Memo text");
  const readField = e.fields.find(([k]) => k === "Read");
  const secondaryKeys = new Set(["Roads not taken", "Watch for", "Origin", "Precedent"]);
  const primaryFields = [];
  const secondaryFields = [];
  for (const [k, v] of e.fields) {
    if (k === "Read" || k === "Memo text") continue;
    if (secondaryKeys.has(k)) secondaryFields.push([k, v]);
    else primaryFields.push([k, v]);
  }

  let voice1 = "", voiceTag = "";
  if (e.quote.length) {
    const txt = e.quote.join(" "), mm = txt.match(/^(.*)\s+—\s*([^—]+?)\s*$/);
    const body = mm ? mm[1] : txt;
    const who = mm ? mm[2] : "User";
    voiceTag = `<span class="v-user">Your words</span>`;
    voice1 = `<blockquote class="user-voice">${inline(body)}<span class="who">— ${esc(who)}</span></blockquote>`;
  } else if (memoField) {
    voiceTag = `<span class="v-house">House baseline</span>`;
    voice1 = `<div class="house"><span class="lbl">House text · starter baseline — not your words</span>${inline(memoField[1])}</div>`;
  } else if (/none/i.test(e.qnote)) {
    voice1 = `<p class="nq">No verbatim quote on file.</p>`;
  }

  const renderFieldList = rows => rows.length
    ? `<dl class="cl-fields">${rows.map(([k, v]) => `<div><dt>${esc(k)}</dt><dd>${inline(v)}</dd></div>`).join("")}</dl>`
    : "";

  const extraHtml = secondaryFields.length
    ? `<details class="cl-extra"><summary>Roads not taken &amp; watch-fors (${secondaryFields.length})</summary>${renderFieldList(secondaryFields)}</details>`
    : "";

  const readHtml = readField
    ? `<div class="read"><span class="lbl">Agent's read · interpretation, not your words</span>${inline(readField[1])}</div>`
    : "";

  const scopeBadge = e.m.scope ? `<span class="chip-s scope-b">${esc(e.m.scope)}</span>` : "";

  return `<article class="cl-card e${st === "superseded" ? " sup" : ""}${e.quote.length ? " is-user" : " is-house"}" id="e-${esc(e.id)}">
    <header class="cl-head">
      <div class="cl-idline">
        <span class="cl-date">${esc(day(e.id))}</span>
        <code class="cl-id">${esc(e.id)}</code>
      </div>
      <div class="cl-badges">
        ${voiceTag}
        ${scopeBadge}
        <span class="chip-s st-${esc(st)}">${esc(e.m.type || "?")} · ${esc(st)}</span>
      </div>
    </header>
    <h3 class="cl-title">${inline(e.head)}</h3>
    ${repl ? `<p class="repl">Superseded by ${idlink(repl)}</p>` : st === "superseded" ? `<p class="repl">Superseded</p>` : ""}
    <div class="cl-voices">
      ${voice1}
      ${renderFieldList(primaryFields)}
      ${extraHtml}
      ${readHtml}
    </div>
    <footer class="cl-foot">
      <div class="meta">${chip("", "type", e.m.type || "?")}${chip("st-" + st, "status", st)}${e.m.task.map(x => chip("", "task", x)).join("")}${e.m.lanes.map(x => chip("", "lane", x)).join("")}${e.m.tags.map(x => chip("t", "tag", x)).join("")}</div>
      <p class="by">by ${esc(e.by)}${e.m.people.length ? " · people: " + e.m.people.map(personLink).join(", ") : ""}${e.via ? " · via " + esc(e.via) : ""}${e.sup.length ? " · supersedes " + e.sup.map(idlink).join(", ") : ""} · source: ${inline(e.source)}</p>
    </footer>
  </article>`;
}

function match(e) {
  const has = (arr, v) => !v || arr.includes(v);
  if (!has(e.m.tags, F.tag) || !has(e.m.lanes, F.lane) || !has(e.m.task, F.task)) return false;
  if (F.type && e.m.type !== F.type) return false;
  if (F.status && e.m.status !== F.status) return false;
  return !F.q || e.raw.toLowerCase().includes(F.q.toLowerCase());
}

const day = id => id.slice(0, 10);
const ago = d => Math.round((Date.parse(new Intl.DateTimeFormat("en-CA").format(new Date())) - Date.parse(d)) / 864e5);
function drawLog() {
  const shown = E.filter(match).reverse();
  if (!E.length) {
    $("#log-answer").innerHTML = `<b>0</b> entries yet <span class="hl-why">Run <code>khudi append</code> or talk to your agent to capture your first decision.</span>`;
    $("#count").textContent = "0 entries";
    $("#entries").innerHTML = `<p class="empty">Your case-law log is ready for its first entry.</p>`;
    return;
  }
  const newest = E[E.length - 1], recent = E.filter(e => ago(day(e.id)) <= 14).length;
  const act = shown.filter(e => e.m.status === "active").length;
  const userN = shown.filter(e => e.quote.length > 0).length;
  const houseN = shown.length - userN;
  const f = ["task", "lane", "tag", "type", "status"].filter(k => F[k]).map(k => `${k} ${esc(F[k])}`).concat(F.q ? [`"${esc(F.q)}"`] : []);
  $("#log-answer").innerHTML = `<b>${recent}</b> decided in the last 14 days (newest ${esc(day(newest.id))}) · <b>${act}</b> active (${userN} your words, ${houseN} house baseline)` +
    (f.length ? ` for ${f.join(", ")}` : " overall") + `<span class="hl-why">Source of truth retrieved on demand via <code>khudi hydrate</code> (L2 means context cadence, never lower priority).</span>`;
  $("#count").textContent = `${shown.length} of ${E.length} case-law entries` + (shown.length < E.length ? " (filtered)" : "");
  const TOP = 6, filtered = shown.length < E.length;
  if (!shown.length) {
    $("#entries").innerHTML = `<p class="empty">No entries match.</p>`;
  } else if (filtered || shown.length <= TOP) {
    $("#entries").innerHTML = `<div class="cl-list">${shown.map(entryHTML).join("")}</div>`;
  } else {
    $("#entries").innerHTML =
      `<div class="cl-list">${shown.slice(0, TOP).map(entryHTML).join("")}</div>` +
      `<details class="hl-all"><summary>Show all ${shown.length} case-law entries (${shown.length - TOP} older)</summary><div class="cl-list">${shown.slice(TOP).map(entryHTML).join("")}</div></details>`;
  }
  ["tag", "lane", "type", "status", "task"].forEach(k => { $(`#f-${k}`).value = F[k]; });
}

function opts(k, vals) {
  return `<select id="f-${k}" aria-label="${k}"><option value="">all ${k === "status" ? "statuses" : k + "s"}</option>${[...vals].sort().map(v => `<option>${esc(v)}</option>`).join("")}</select>`;
}

function setFilter(k, v) { F[k] = v; drawLog(); $("#log").scrollIntoView({block: "start"}); }

function reveal() {
  const m = location.hash.match(/^#e-(.+)/);
  if (!m || !IDS.has(m[1])) return;
  if (!document.getElementById("e-" + m[1])) { F = {q: "", tag: "", lane: "", type: "", status: "", task: ""}; $("#f-q").value = ""; drawLog(); }
  const el = document.getElementById("e-" + m[1]);
  if (el) {
    const all = el.closest("details.hl-all");
    if (all) all.open = true;
    const d = el.querySelector("details");
    if (d && d.classList.contains("hl-row")) d.open = true;
    el.scrollIntoView({block: "start"});
  }
}

async function main() {
  const app = $("#app");
  let W, P, Lg, I, D, OL;
  try {
    [W, P, Lg, I, D] = await Promise.all(["WISDOM.md", "playbooks.md", "log.md", "index.md", "dreams.md"].map(get));
  }
  catch (err) { app.innerHTML = `<p class="err">Could not load: ${esc(err.message)}</p>`; return; }
  OL = await get("open-loops.md").catch(() => "");
  try {
    const cx = await fetch("/api/people.json", {cache: "no-cache"}).then(r => r.ok ? r.json() : null);
    if (cx && cx.present && Array.isArray(cx.people)) {
      CODEX_PEOPLE = new Map();
      for (const p of cx.people) if (p && p.id && p.name) CODEX_PEOPLE.set(String(p.name).trim().toLowerCase(), p.id);
    }
  } catch (e) {}
  const log = parseLog(Lg);
  E = log.entries;
  E.forEach((e, i) => { e.raw = Lg.split(/^(?=### )/m)[i + 1]; IDS.add(e.id); e.m.tags.forEach(t => TAGS.add(t)); e.sup.forEach(s => BY[s] = e.id); });
  const uniq = k => new Set(E.flatMap(e => [].concat(e.m[k] || [])));

  const l0 = renderPrinciplesL0(W);
  const pbParts = P.split(/^(?=## )/m);
  const pb = pbParts.slice(1).map(s => {
    const name = s.split("\n")[0].slice(3), n = (s.match(/^- /gm) || []).length;
    return `<details class="pb hl-sub"><summary>${esc(name)} <span class="px-mute">(${n})</span></summary><div class="md">${md(s.split("\n").slice(1).join("\n"))}</div></details>`;
  }).join("");

  const idxLi = body => {
    const m = body.match(/^\*\*([^*]+)\*\*:\s*(.*)$/);
    if (!m) return inline(body);
    const k = TAGS.has(m[1]) ? "tag" : uniq("task").has(m[1]) ? "task" : "";
    const label = k ? `<button class="chip t" data-k="${k}" data-v="${esc(m[1])}">${esc(m[1])}</button>` : `<b>${inline(m[1])}</b>`;
    return `${label} <span class="ids">${inline(m[2])}</span>`;
  };
  const dreams = D.split(/^(?=## )/m), dIntro = dreams[0], dBlocks = dreams.slice(1).reverse();

  const pairs = E.filter(e => e.sup.length || e.m.type === "correction").slice().reverse();
  const supN = E.filter(e => e.m.status === "superseded").length;
  const pbN = Math.max(pbParts.length - 1, 0), pbLines = (P.match(/^- /gm) || []).length;
  const tagsN = (I.match(/^- \*\*/gm) || []).length, lastPass = dBlocks.length ? (dBlocks[0] || "").split("\n")[0].replace(/^## /, "") : "none yet";
  const loops = parseOpenLoops(OL);
  const loopsBody = (loops.activeRows.length ? renderLoopsTable(loops.liveHeaders, loops.activeRows, true) : '<p class="empty">No active open loops.</p>')
    + (loops.doneRows.length ? `<details class="hl-sub"><summary>Done (recent) <span class="px-mute">(${loops.doneRows.length})</span></summary>${renderLoopsTable(loops.doneHeaders, loops.doneRows, false)}</details>` : "");
  let lint = null; try { lint = await fetch("/lint.json", {cache: "no-cache"}).then(r => r.ok ? r.json() : null); } catch (e) {}
  const sec = (id, title, answer, body, cls = "") => `<section class="px-card hl-sec ${cls}" id="${id}"><h2>${title}</h2><p class="hl-answer"${id === "log" ? ' id="log-answer"' : ""}>${answer}</p>${body}</section>`;
  app.innerHTML = `<div class="hl-grid">
${sec("principles", "Core Principles (L0)", `<b>${l0.count}</b> universal principles always loaded into every prompt; distilled from Case Law (precedent, not dogma; click any <code>From</code> link to jump to its card below)`, l0.html, "hl-wide")}
${sec("log", "Case Law (L2)", "", `
  <div class="filters"><input id="f-q" type="search" placeholder="search case law (quote, read, call, tags)" aria-label="search">
  ${opts("task", uniq("task"))}${opts("lane", uniq("lanes"))}${opts("tag", TAGS)}${opts("type", uniq("type"))}${opts("status", uniq("status"))}</div>
  <p class="count" id="count"></p><div id="entries"></div>
  <details class="hl-sub"><summary>About Case Law (L2)</summary><div class="md intro">${md(log.intro, {skipH1: true})}</div></details>`, "hl-wide")}
${sec("playbooks", "Topic Playbooks (L1)", `<b>${pbN}</b> personal topic playbooks, <b>${pbLines}</b> settled lines · loaded by topic (distinct from shareable Skills &amp; Layers)`, `<div class="md intro">${md(pbParts[0], {skipH1: true})}</div>${pb ? `<div class="pb-grid">${pb}</div>` : '<p class="empty">No topic playbooks yet.</p>'}`, "hl-wide")}
${sec("corrections", "Superseded &amp; corrected", `<b>${pairs.length}</b> corrections on file, <b>${supN}</b> entries superseded` + (pairs[0] ? `; latest: <a href="#e-${esc(pairs[0].id)}">${inline(pairs[0].head)}</a> (${esc(day(pairs[0].id))})` : ""),
  pairs.length ? `<table class="hl-table"><thead><tr><th class="hl-w-d">Date</th><th>Now</th><th>Replaces</th></tr></thead><tbody>${pairs.slice(0, 12).map(e =>
    `<tr><td data-label="">${esc(day(e.id))}</td><td data-label="Now">${idlink(e.id)} ${inline(e.head)}</td><td data-label="Replaces">${e.sup.length ? e.sup.map(idlink).join(", ") : '<span class="px-mute">correction</span>'}</td></tr>`).join("")}</tbody></table>` : '<p class="empty">None yet.</p>')}
${sec("health", "Dreams &amp; lint", `<b>${lint && lint.warnings != null ? lint.warnings : "—"}</b> open lint warnings · <b>${dBlocks.length}</b> dreaming passes; latest: ${inline(lastPass)}`,
  `<p class="hl-note">Lint = <code>khudi lint</code>, count only (run in terminal for details). Dreams = synthesis changelog, newest first.</p>
  <details class="hl-sub"><summary>Dreams changelog</summary><div class="md dreams">${md(dIntro, {skipH1: true})}${dBlocks.map(b => md(b)).join("")}</div></details>`)}
${sec("open-loops", "Live tasks · open loops", `<b>${loops.activeRows.length}</b> active loop${loops.activeRows.length === 1 ? "" : "s"} in <code>open-loops.md</code>` + (loops.doneRows.length ? ` · <b>${loops.doneRows.length}</b> recently closed` : ""), loopsBody, "hl-wide")}
${sec("index", "Index · tag → case law", `<b>${tagsN}</b> tags; a tag filters Case Law`, `<details class="hl-sub"><summary>All tags</summary><div class="md idx">${md(I, {skipH1: true, li: idxLi})}</div></details>`, "hl-wide")}
</div>`;
  drawLog();
  $("#f-q").addEventListener("input", ev => { F.q = ev.target.value; drawLog(); });
  ["tag", "lane", "type", "status", "task"].forEach(k => $(`#f-${k}`).addEventListener("change", ev => { F[k] = ev.target.value; drawLog(); }));
  app.addEventListener("click", ev => { const b = ev.target.closest("button.chip"); if (b) setFilter(b.dataset.k, b.dataset.v); });
  window.addEventListener("hashchange", reveal);
  reveal();
}
main();
