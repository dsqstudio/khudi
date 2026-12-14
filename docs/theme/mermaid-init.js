/* Render fenced ```mermaid blocks cleanly in mdBook, matched to Desert Sand & Sea Night editorial palettes. */
(function () {
  "use strict";
  var CDN = "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs";

  function isDark() {
    var cl = document.documentElement.classList;
    return cl.contains("coal") || cl.contains("navy") || cl.contains("ayu");
  }

  function themeVars(dark) {
    return dark
      ? {
          darkMode: true,
          background: "#121d2e",
          primaryColor: "#0d1522",
          primaryTextColor: "#efeae0",
          primaryBorderColor: "#dfb36b",
          lineColor: "#6bb8b3",
          secondaryColor: "#121d2e",
          tertiaryColor: "#0d1522",
          fontFamily: '"Plus Jakarta Sans", system-ui, sans-serif',
          fontSize: "14px"
        }
      : {
          darkMode: false,
          background: "#efe9dc",
          primaryColor: "#f7f3eb",
          primaryTextColor: "#141923",
          primaryBorderColor: "#9e4427",
          lineColor: "#1e5d66",
          secondaryColor: "#f7f3eb",
          tertiaryColor: "#efe9dc",
          fontFamily: '"Plus Jakarta Sans", system-ui, sans-serif',
          fontSize: "14px"
        };
  }

  var nodes = [];
  function collect() {
    var codes = document.querySelectorAll("pre > code.language-mermaid");
    codes.forEach(function (code) {
      var pre = code.parentElement;
      if (!pre || !pre.parentElement) return;
      var src = code.textContent || "";
      var host = document.createElement("div");
      host.className = "mermaid kh-mermaid";
      host.setAttribute("data-mermaid-src", src);
      host.textContent = src;
      pre.parentElement.replaceChild(host, pre);
      nodes.push({ el: host, src: src });
    });
  }

  var mLib = null;
  function renderAll() {
    if (!mLib || !nodes.length) return;
    var dark = isDark();
    nodes.forEach(function (n) {
      n.el.removeAttribute("data-processed");
      n.el.textContent = n.src;
    });
    mLib.initialize({
      startOnLoad: false,
      theme: "base",
      themeVariables: themeVars(dark),
      flowchart: { curve: "basis", htmlLabels: true }
    });
    mLib.run({ nodes: nodes.map(function (n) { return n.el; }) }).catch(function () {});
  }

  function boot() {
    collect();
    if (!nodes.length) return;
    import(CDN)
      .then(function (mod) {
        mLib = mod.default || mod;
        renderAll();
        var lastDark = isDark();
        new MutationObserver(function () {
          var now = isDark();
          if (now !== lastDark) {
            lastDark = now;
            renderAll();
          }
        }).observe(document.documentElement, { attributes: true, attributeFilter: ["class"] });
      })
      .catch(function () {
        nodes.forEach(function (n) {
          var pre = document.createElement("pre");
          var code = document.createElement("code");
          code.className = "language-mermaid";
          code.textContent = n.src;
          pre.appendChild(code);
          if (n.el.parentElement) n.el.parentElement.replaceChild(pre, n.el);
        });
      });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
