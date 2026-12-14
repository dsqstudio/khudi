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
  h = h.replace(/\(((?:from|overrules|distinguishes):[^)]*)\)/g, '<span class="cite">($1)</span>');
  h = h.replace(ID, (m, id) => IDS.has(id) ? idlink(id) : m);
  return h.replace(/\u0000(\d+)\u0000/g, (m, i) => `<code>${IDS.has(code[i]) ? idlink(code[i]) : code[i]}</code>`);
}

function md(t, opts = {}) {
  const out = [], para = [];
  let list = null;
  const flush = () => {
    if (para.length) out.push(`<p>${inline(para.join(" "))}</p>`);
    para.length = 0;
    if (list) { out.push(`</${list}>`); list = null; }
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
    if ((m = l.match(/^(\d+)\. (.*)/)) || (m = l.match(/^[-*] (.*)/))) {
      const kind = /^\d/.test(l) ? "ol" : "ul";
      if (para.length) { out.push(`<p>${inline(para.join(" "))}</p>`); para.length = 0; }
      if (list !== kind) { if (list) out.push(`</${list}>`); out.push(`<${kind}>`); list = kind; }
      const body = m[m.length - 1];
      out.push(`<li>${opts.li ? opts.li(body) : inline(body)}</li>`);
      continue;
    }
    if (l.startsWith(">")) { flush(); out.push(`<blockquote>${inline(l.replace(/^>\s?/, ""))}</blockquote>`); continue; }
    if (list) { out.push(`</${list}>`); list = null; }
    para.push(l.trim());
  }
  flush();
  return out.join("\n");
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
  const href = id ? `/codex/#/p/${encodeURIComponent(id)}` : "/codex/#/people";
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
  let q = "";
  if (e.quote.length) {
    const txt = e.quote.join(" "), mm = txt.match(/^(.*?)\s+—\s*(.+?)\s*$/);
    const body = mm ? mm[1] : txt;
    const who = mm ? mm[2] : "Your words";
    q = `<blockquote class="user-voice">${inline(body)}<span class="who">— ${esc(who)}</span></blockquote>`;
  } else if (/none/i.test(e.qnote)) q = `<p class="nq">No quote on file.</p>`;
  const f = e.fields.map(([k, v]) =>
    k === "Read" ? `<div class="read"><span class="lbl">Agent's read</span>${inline(v)}</div>`
    : k === "Memo text" ? `<div class="house"><span class="lbl">House text · not your words</span>${inline(v)}</div>`
    : `<p class="f"><b>${esc(k)}:</b> ${inline(v)}</p>`).join("");
  return `<article class="e${st === "superseded" ? " sup" : ""}" id="e-${esc(e.id)}"><details class="hl-row"><summary><b>${esc(e.id.slice(0, 10))}</b> · ${inline(e.head)} <span class="chip-s st-${esc(st)}">${esc(e.m.type || "?")} · ${esc(st)}</span></summary>
<div class="id">${esc(e.id)}</div>
${repl ? `<p class="repl">Superseded by ${idlink(repl)}</p>` : st === "superseded" ? `<p class="repl">Superseded</p>` : ""}
<div class="meta">${chip("", "type", e.m.type || "?")}${chip("st-" + st, "status", st)}${e.m.task.map(x => chip("", "task", x)).join("")}${e.m.lanes.map(x => chip("", "lane", x)).join("")}${e.m.tags.map(x => chip("t", "tag", x)).join("")}</div>
${q}${f}
<p class="by">by ${esc(e.by)}${e.m.people.length ? " · people: " + e.m.people.map(personLink).join(", ") : ""}${e.via ? " · via " + esc(e.via) : ""}${e.sup.length ? " · supersedes " + e.sup.map(idlink).join(", ") : ""} · source: ${inline(e.source)}</p>
</details></article>`;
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
    $("#entries").innerHTML = `<p class="empty">Your log is ready for its first entry.</p>`;
    return;
  }
  const newest = E[E.length - 1], recent = E.filter(e => ago(day(e.id)) <= 14).length;
  const act = shown.filter(e => e.m.status === "active").length;
  const f = ["task", "lane", "tag", "type", "status"].filter(k => F[k]).map(k => `${k} ${esc(F[k])}`).concat(F.q ? [`"${esc(F.q)}"`] : []);
  $("#log-answer").innerHTML = `<b>${recent}</b> decided in the last 14 days (newest ${esc(day(newest.id))}) · <b>${act}</b> active` +
    (f.length ? ` for ${f.join(", ")}` : " overall") + `<span class="hl-why">Pick a task or lane below to see what applies; entries are newest first, open one for the detail.</span>`;
  $("#count").textContent = `${shown.length} of ${E.length} entries` + (shown.length < E.length ? " (filtered)" : "");
  const TOP = 12, filtered = shown.length < E.length;
  $("#entries").innerHTML = !shown.length ? `<p class="empty">No entries match.</p>` : filtered || shown.length <= TOP ? shown.map(entryHTML).join("")
    : shown.slice(0, TOP).map(entryHTML).join("") + `<details class="hl-all"><summary>show all ${shown.length}</summary>${shown.slice(TOP).map(entryHTML).join("")}</details>`;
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
  if (el) { const d = el.querySelector("details"), all = el.closest("details.hl-all"); if (all) all.open = true; if (d) d.open = true; el.scrollIntoView({block: "start"}); }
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
    const cx = await fetch("/api/codex.json", {cache: "no-cache"}).then(r => r.ok ? r.json() : null);
    if (cx && cx.present && Array.isArray(cx.people)) {
      CODEX_PEOPLE = new Map();
      for (const p of cx.people) if (p && p.id && p.name) CODEX_PEOPLE.set(String(p.name).trim().toLowerCase(), p.id);
    }
  } catch (e) {}
  const log = parseLog(Lg);
  E = log.entries;
  E.forEach((e, i) => { e.raw = Lg.split(/^(?=### )/m)[i + 1]; IDS.add(e.id); e.m.tags.forEach(t => TAGS.add(t)); e.sup.forEach(s => BY[s] = e.id); });
  const uniq = k => new Set(E.flatMap(e => [].concat(e.m[k] || [])));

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
  const L0 = (W.match(/^\s*(\d+\.|[-*]) /gm) || []).length, pbN = Math.max(pbParts.length - 1, 0), pbLines = (P.match(/^- /gm) || []).length;
  const tagsN = (I.match(/^- \*\*/gm) || []).length, lastPass = dBlocks.length ? (dBlocks[0] || "").split("\n")[0].replace(/^## /, "") : "none yet";
  const loops = parseOpenLoops(OL);
  const loopsBody = (loops.activeRows.length ? renderLoopsTable(loops.liveHeaders, loops.activeRows, true) : '<p class="empty">No active open loops.</p>')
    + (loops.doneRows.length ? `<details class="hl-sub"><summary>Done (recent) <span class="px-mute">(${loops.doneRows.length})</span></summary>${renderLoopsTable(loops.doneHeaders, loops.doneRows, false)}</details>` : "");
  let lint = null; try { lint = await fetch("/lint.json", {cache: "no-cache"}).then(r => r.ok ? r.json() : null); } catch (e) {}
  const sec = (id, title, answer, body, cls = "") => `<section class="px-card hl-sec ${cls}" id="${id}"><h2>${title}</h2><p class="hl-answer"${id === "log" ? ' id="log-answer"' : ""}>${answer}</p>${body}</section>`;
  app.innerHTML = `<div class="hl-grid">
${sec("log", "Log · what was decided", "", `
  <div class="filters"><input id="f-q" type="search" placeholder="search the log" aria-label="search">
  ${opts("task", uniq("task"))}${opts("lane", uniq("lanes"))}${opts("tag", TAGS)}${opts("type", uniq("type"))}${opts("status", uniq("status"))}</div>
  <p class="count" id="count"></p><div id="entries"></div>
  <details class="hl-sub"><summary>About the log</summary><div class="md intro">${md(log.intro, {skipH1: true})}</div></details>`, "hl-wide")}
${sec("open-loops", "Live tasks · open loops", `<b>${loops.activeRows.length}</b> active loop${loops.activeRows.length === 1 ? "" : "s"} in <code>open-loops.md</code>` + (loops.doneRows.length ? ` · <b>${loops.doneRows.length}</b> recently closed` : ""), loopsBody, "hl-wide")}
${sec("corrections", "Superseded &amp; corrected", `<b>${pairs.length}</b> corrections on file, <b>${supN}</b> entries superseded` + (pairs[0] ? `; latest: <a href="#e-${esc(pairs[0].id)}">${inline(pairs[0].head)}</a> (${esc(day(pairs[0].id))})` : ""),
  pairs.length ? `<table class="hl-table"><thead><tr><th class="hl-w-d">Date</th><th>Now</th><th>Replaces</th></tr></thead><tbody>${pairs.slice(0, 12).map(e =>
    `<tr><td data-label="">${esc(day(e.id))}</td><td data-label="Now">${idlink(e.id)} ${inline(e.head)}</td><td data-label="Replaces">${e.sup.length ? e.sup.map(idlink).join(", ") : '<span class="px-mute">correction</span>'}</td></tr>`).join("")}</tbody></table>` : '<p class="empty">None yet.</p>')}
${sec("health", "Dreams &amp; lint", `<b>${lint && lint.warnings != null ? lint.warnings : "—"}</b> open lint warnings · <b>${dBlocks.length}</b> dreaming passes; latest: ${inline(lastPass)}`,
  `<p class="hl-note">Lint = <code>khudi lint</code>, count only (run in terminal for details). Dreams = synthesis changelog, newest first.</p>
  <details class="hl-sub"><summary>Dreams changelog</summary><div class="md dreams">${md(dIntro, {skipH1: true})}${dBlocks.map(b => md(b)).join("")}</div></details>`)}
${sec("principles", "Principles · L0", `<b>${L0}</b> principles that hold everywhere`, `<div class="md">${md(W, {skipH1: true}).replace("<p>", '<p class="intro">')}</div>`)}
${sec("playbooks", "Playbooks · L1", `<b>${pbN}</b> task-type playbooks, <b>${pbLines}</b> lines`, `<div class="md intro">${md(pbParts[0], {skipH1: true})}</div>${pb || '<p class="empty">No playbook sections yet.</p>'}`)}
${sec("index", "Index · tag → ids", `<b>${tagsN}</b> tags; a tag filters the log`, `<details class="hl-sub"><summary>All tags</summary><div class="md idx">${md(I, {skipH1: true, li: idxLi})}</div></details>`, "hl-wide")}
</div>`;
  drawLog();
  $("#f-q").addEventListener("input", ev => { F.q = ev.target.value; drawLog(); });
  ["tag", "lane", "type", "status", "task"].forEach(k => $(`#f-${k}`).addEventListener("change", ev => { F[k] = ev.target.value; drawLog(); }));
  app.addEventListener("click", ev => { const b = ev.target.closest("button.chip"); if (b) setFilter(b.dataset.k, b.dataset.v); });
  window.addEventListener("hashchange", reveal);
  reveal();
}
main();
