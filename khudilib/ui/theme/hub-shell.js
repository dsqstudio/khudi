/* khudi hub shell — runs before first paint to prevent theme flash; mounts quiet Swiss top bar & Desert Sand / Sea Night toggle. */
(function () {
  "use strict";
  var D = document, H = D.documentElement, YEAR = 31536000;
  var THEME = "nocturnal", MODES = ["light", "dark"];
  var MODE_LABEL = { light: "☀ Desert Sand", dark: "☾ Sea Night" };
  function ck(n) {
    var m = D.cookie.match(new RegExp("(?:^|; )" + n + "=([^;]*)"));
    return m ? decodeURIComponent(m[1]) : null;
  }
  function setck(n, v) {
    D.cookie = n + "=" + encodeURIComponent(v) + "; Path=/; Max-Age=" + YEAR + "; SameSite=Lax" + (location.protocol === "https:" ? "; Secure" : "");
  }
  var mq = window.matchMedia ? matchMedia("(prefers-color-scheme: dark)") : null;
  var savedMode = ck("khudi_mode");
  var st = {
    theme: THEME,
    mode: MODES.indexOf(savedMode) >= 0 ? savedMode : (mq && mq.matches ? "dark" : "light")
  };

  function paint() {
    H.setAttribute("data-theme", st.theme);
    H.setAttribute("data-mode", st.mode);
    H.setAttribute("data-mode-pref", st.mode);
    try {
      D.dispatchEvent(new CustomEvent("hub:theme", { detail: { theme: st.theme, mode: st.mode, pref: st.mode } }));
    } catch (e) {}
  }
  paint();

  var ui = {};
  function sync() {
    if (!ui.mode) return;
    ui.mode.textContent = MODE_LABEL[st.mode];
    ui.mode.title = st.mode === "light" ? "Desert Sand — switch to Sea Night" : "Sea Night — switch to Desert Sand";
    ui.mode.setAttribute("aria-pressed", st.mode === "dark" ? "true" : "false");
  }

  function mount() {
    if (D.querySelector(".hub-bar")) return;
    var bar = D.createElement("nav");
    bar.className = "hub-bar";
    bar.setAttribute("aria-label", "Khudi editorial bar");
    var p = typeof location !== "undefined" ? location.pathname : "";
    var crumb = p.indexOf("/wisdoms") === 0 ? "wisdoms" : (p.indexOf("/codex") === 0 ? "codex" : (p.indexOf("/social") === 0 ? "social" : (p.indexOf("/layers") === 0 ? "layers" : "hub")));
    var navLinks = [
      ["/", "Hub"],
      ["/wisdoms/", "Wisdoms"],
      ["/codex/", "Codex"],
      ["/social/", "Social Loop"]
    ].map(function (item) {
      var active = (item[0] === "/" && p === "/") || (item[0] !== "/" && p.indexOf(item[0].slice(0, -1)) === 0);
      return '<a class="hub-nav-link' + (active ? " is-active" : "") + '" href="' + item[0] + '">' + item[1] + "</a>";
    }).join("");
    bar.innerHTML =
      '<a class="hub-home" href="/">خودی · khudi</a>' +
      '<div class="hub-crumbs"><span class="sep">/</span><span aria-current="page">' + crumb + "</span></div>" +
      '<div class="hub-links">' + navLinks + "</div>" +
      '<button type="button" class="hub-ctl" id="hub-mode"></button>';
    D.body.insertBefore(bar, D.body.firstChild);
    H.classList.add("hub-has-bar");
    ui.mode = bar.querySelector("#hub-mode");
    ui.mode.addEventListener("click", function () {
      st.mode = st.mode === "light" ? "dark" : "light";
      setck("khudi_mode", st.mode);
      paint();
      sync();
    });
    sync();
  }

  if (D.readyState === "loading") D.addEventListener("DOMContentLoaded", mount);
  else mount();
  window.hubShell = { state: st };
})();
