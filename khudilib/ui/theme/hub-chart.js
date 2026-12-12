/* hubChart — themed Chart.js for hub pages. Load after the vendored Chart.js:
     <script src="/theme/vendor/chartjs/chart.umd.min.js"></script><script src="/theme/hub-chart.js"></script>
   hubChart(canvas, config) → Chart. Every colour/font is a scriptable option that reads a palette taken from the
   --px-* theme variables; on the shell's "hub:theme" event (theme or mode change) the palette is re-read and charts update.
   Series colour per dataset: hub: "acc" | "alt" | "ink" | "mute" (default by index). Animations off under reduced motion. */
(function () {
  "use strict";
  var charts = [], ORDER = ["acc", "alt", "ink", "mute"], pal = {};
  function v(n, f) { return getComputedStyle(document.documentElement).getPropertyValue(n).trim() || f; }
  function read() {
    pal = { ink: v("--px-ink", "#222"), mute: v("--px-mute", "#666"), line: v("--px-line", "#999"), card: v("--px-card", "#fff"),
      rule: v("--px-rule", v("--px-line", "#ccc")), acc: v("--px-pink", "#c36"), alt: v("--px-orange", "#e80"),
      font: v("--px-font-body", "sans-serif"), mono: v("--px-font-mono", "monospace") };
    if (window.Chart) Chart.defaults.font.family = pal.font;
  }
  var P = function (k) { return function () { return pal[k]; }; };
  window.hubChart = function (el, cfg) {
    if (!pal.ink) read();
    var o = cfg.options = cfg.options || {}, reduce = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (o.responsive === undefined) o.responsive = true;
    if (o.maintainAspectRatio === undefined) o.maintainAspectRatio = false;
    if (reduce) o.animation = false;
    o.color = P("ink");
    o.plugins = o.plugins || {};
    var lg = o.plugins.legend = o.plugins.legend || {}; lg.labels = lg.labels || {}; lg.labels.color = P("ink");
    var tt = o.plugins.tooltip = o.plugins.tooltip || {};
    tt.backgroundColor = P("card"); tt.titleColor = P("ink"); tt.bodyColor = P("ink"); tt.borderColor = P("line"); tt.borderWidth = 1;
    Object.keys(o.scales || {}).forEach(function (k) {
      var s = o.scales[k]; s.ticks = s.ticks || {}; s.grid = s.grid || {}; s.border = s.border || {};
      s.ticks.color = P("mute"); s.ticks.font = function () { return { family: pal.mono }; };
      s.grid.color = P("rule"); s.border.color = P("line"); if (s.title) s.title.color = P("mute");
    });
    (cfg.data.datasets || []).forEach(function (d, i) {
      var k = d.hub || ORDER[i % ORDER.length];
      d.borderColor = P(k); d.backgroundColor = P(k); d.pointBackgroundColor = P(k); d.pointBorderColor = P("card");
    });
    var ch = new Chart(el, cfg); charts.push(ch); return ch;
  };
  window.hubChart.palette = function () { return Object.assign({}, pal); };
  window.hubChart.restyle = function () { read(); charts.forEach(function (c) { c.update("none"); }); };
  document.addEventListener("hub:theme", function () { requestAnimationFrame(window.hubChart.restyle); });
})();
