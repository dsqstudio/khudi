/* khudi hub shell — runs in <head> before first paint to avoid theme flash, then mounts top bar + companion. */
(function () {
  "use strict";
  var D = document, H = D.documentElement, YEAR = 31536000;
  var me = D.currentScript && D.currentScript.src;
  var BASE = me ? me.replace(/[^/]*$/, "") : "/theme/";
  var DEFAULT = "nocturnal", MODES = ["light", "dark", "system"];
  var MODE_ICON = {light: "☀", dark: "☾", system: "◐"};
  function ck(n) { var m = D.cookie.match(new RegExp("(?:^|; )" + n + "=([^;]*)")); return m ? decodeURIComponent(m[1]) : null; }
  function setck(n, v) { D.cookie = n + "=" + encodeURIComponent(v) + "; Path=/; Max-Age=" + YEAR + "; SameSite=Lax" + (location.protocol === "https:" ? "; Secure" : ""); }
  var mq = window.matchMedia ? matchMedia("(prefers-color-scheme: dark)") : null;
  var st = {
    theme: /^[a-z0-9-]{1,32}$/.test(ck("khudi_theme") || "") ? ck("khudi_theme") : DEFAULT,
    mode: MODES.indexOf(ck("khudi_mode")) >= 0 ? ck("khudi_mode") : "dark",
    pet: ck("khudi_pet") !== "off"
  };
  function resolved() { return st.mode === "system" ? (mq && mq.matches ? "dark" : "light") : st.mode; }
  function paint() {
    H.setAttribute("data-theme", st.theme);
    H.setAttribute("data-mode", resolved());
    H.setAttribute("data-mode-pref", st.mode);
    H.classList.toggle("hub-pet-off", !st.pet);
    try { D.dispatchEvent(new CustomEvent("hub:theme", {detail: {theme: st.theme, mode: resolved(), pref: st.mode}})); } catch (e) {}
  }
  paint();
  if (mq) {
    var live = function () { if (st.mode === "system") { paint(); sync(); } };
    mq.addEventListener ? mq.addEventListener("change", live) : mq.addListener(live);
  }

  var themes = [{name: DEFAULT, label: "Nocturnal", pet: "none"}], ui = {};
  var PETS = {
    capy: ["....oo....oo....", "...obbo..obbo...", "..obbbbooobbbo..", ".obwbbbbbbbbbbo.", "obbbbbbbbbbbbbbo", "obbbebbbbbbebbbo",
           "obbbebbbbbbebbbo", "obccbbbnnbbbccbo", "obbbbbbbbbbbbbbo", ".obbbbbbbbbbbbo.", "..oooooooooooo..", "...oo......oo..."],
    slime: ["......oooo......", "....oobbbboo....", "...obbbbbbbbo...", "..obwbbbbbbbbo..", ".obbbbbbbbbbbbo.", ".obbbebbbbebbbo.",
            "obbbbebbbbebbbbo", "obbccbbbbbbccbbo", "obbbbbbbbbbbbbbo", ".oooooooooooooo."]
  };
  var SVG_PETS = {
    owl: '<svg viewBox="0 0 48 54" aria-hidden="true"><g class="bod">' +
      '<path class="ow-b" d="M24 9C33.5 9 38.5 16.5 38.5 27S33 45 24 45 9.5 37.5 9.5 27 14.5 9 24 9Z"/>' +
      '<path class="ow-s" d="M14.5 14 12.5 6.5 19.5 10.5M33.5 14 35.5 6.5 28.5 10.5"/>' +
      '<path class="ow-f" d="M24 15.2C19 12.6 12.8 15 12.8 21.2S18.8 29 24 26.2C29.2 29 35.2 27.4 35.2 21.2S29 12.6 24 15.2Z"/>' +
      '<g class="eyes"><circle class="ow-w" cx="18.6" cy="21" r="3.9"/><circle class="ow-w" cx="29.4" cy="21" r="3.9"/>' +
      '<circle class="ow-p" cx="19.2" cy="21.3" r="1.7"/><circle class="ow-p" cx="28.8" cy="21.3" r="1.7"/></g>' +
      '<path class="ow-c" d="M22.6 24.6 24 28.4 25.4 24.6Z"/>' +
      '<path class="ow-s ow-t" d="M18.5 33.5q1.5 1.6 3 0 1.5 1.6 3 0 1.5 1.6 3 0M20 37.5q1.5 1.6 3 0 1.5 1.6 3 0"/>' +
      '<path class="ow-s" d="M11.5 27.5C13 34.5 16 38.5 20 41M36.5 27.5C35 34.5 32 38.5 28 41"/></g>' +
      '<path class="ow-k" d="M9 46.5 24 48.8 39 46.5V51.2L24 53.4 9 51.2Z"/><path class="ow-s" d="M24 48.8V53.4"/>' +
      '<path class="ow-pg" d="M24 48.8 36.5 47V50.8L24 52.6Z"/></svg>'
  };
  function petSVG(kind) {
    if (SVG_PETS[kind]) return SVG_PETS[kind];
    var map = PETS[kind] || PETS.capy, r = [], e = [];
    map.forEach(function (row, y) {
      for (var x = 0; x < row.length; x++) {
        var c = row[x]; if (c === ".") continue;
        var px = '" x="' + x + '" y="' + y + '" width="1" height="1"/>';
        r.push('<rect class="' + (c === "e" ? "b" : c) + px);
        if (c === "e") e.push('<rect class="e' + px);
      }
    });
    return '<svg viewBox="0 -3 16 ' + (map.length + 3) + '" aria-hidden="true"><g class="bod">' + r.join("") + '<g class="eyes">' + e.join("") + "</g></g></svg>";
  }
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) { return {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]; }); }
  function curTheme() { for (var i = 0; i < themes.length; i++) if (themes[i].name === st.theme) return themes[i]; return themes[0]; }
  function sync() {
    if (!ui.mode) return;
    ui.mode.innerHTML = MODE_ICON[st.mode] + '<span class="hub-lbl"> ' + st.mode + "</span>";
    ui.mode.title = "Mode: " + st.mode + " (tap to cycle light → dark → system)";
    ui.theme.innerHTML = themes.map(function (t) { return '<option value="' + esc(t.name) + '"' + (t.name === st.theme ? " selected" : "") + ">" + esc(t.label) + "</option>"; }).join("");
    ui.pet.setAttribute("aria-pressed", String(st.pet));
    var k = curTheme().pet || "capy";
    if (ui.critter.getAttribute("data-kind") !== k) { ui.critter.setAttribute("data-kind", k); ui.critter.innerHTML = k === "none" ? "" : petSVG(k); }
  }
  function mount() {
    if (D.querySelector(".hub-bar")) return;
    var bar = D.createElement("nav");
    bar.className = "hub-bar"; bar.setAttribute("aria-label", "khudi");
    var p = (typeof location !== "undefined" ? location.pathname : "");
    var crumb = (p.indexOf("/wisdoms") === 0) ? "wisdoms" : ((p.indexOf("/codex") === 0) ? "codex" : ((p.indexOf("/social") === 0) ? "social" : "hub"));
    bar.innerHTML = '<a class="hub-home" href="/"><span class="px-heart" aria-hidden="true"></span>khudi</a><div class="hub-crumbs"><span class="sep">›</span><span aria-current="page">' + crumb + '</span></div>' +
      '<button type="button" class="hub-ctl" id="hub-mode"></button>' +
      '<select class="hub-ctl" id="hub-theme" aria-label="Theme"></select>' +
      '<button type="button" class="hub-ctl" id="hub-pet" title="Show or hide the companion">♥<span class="hub-lbl"> pet</span></button>';
    D.body.insertBefore(bar, D.body.firstChild);
    H.classList.add("hub-has-bar");
    ui.critter = D.createElement("div"); ui.critter.className = "hub-pet"; ui.critter.setAttribute("aria-hidden", "true");
    D.body.appendChild(ui.critter);
    ui.mode = bar.querySelector("#hub-mode"); ui.theme = bar.querySelector("#hub-theme"); ui.pet = bar.querySelector("#hub-pet");
    ui.mode.addEventListener("click", function () { st.mode = MODES[(MODES.indexOf(st.mode) + 1) % 3]; setck("khudi_mode", st.mode); paint(); sync(); });
    ui.theme.addEventListener("change", function () { st.theme = ui.theme.value; setck("khudi_theme", st.theme); paint(); sync(); });
    ui.pet.addEventListener("click", function () { st.pet = !st.pet; setck("khudi_pet", st.pet ? "on" : "off"); paint(); sync(); });
    sync();
    fetch(BASE + "themes.json", {cache: "no-cache"}).then(function (r) { return r.json(); }).then(function (list) {
      if (!Array.isArray(list) || !list.length) return;
      themes = list;
      if (!list.some(function (t) { return t.name === st.theme; })) { st.theme = list[0].name; paint(); }
      sync();
    }).catch(function () {});
  }
  if (D.readyState === "loading") D.addEventListener("DOMContentLoaded", mount); else mount();
  window.hubShell = {state: st};
})();
