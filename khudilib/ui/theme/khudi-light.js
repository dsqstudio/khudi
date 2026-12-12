/* AIP-0010 Living Light: still horizon, thin-film lustreware & najeonchilgi lacquer WebGL backdrop. */
(function () {
  "use strict";
  function mount() {
    if (document.getElementById("khudi-light-bg")) return;
    var cv = document.createElement("canvas");
    cv.id = "khudi-light-bg";
    cv.setAttribute("aria-hidden", "true");
    cv.style.cssText =
      "position:fixed;inset:0 0 auto 0;width:100%;height:380px;pointer-events:none;z-index:0;" +
      "mask-image:linear-gradient(to bottom,rgba(0,0,0,.78) 0%,rgba(0,0,0,.28) 62%,transparent 100%);" +
      "-webkit-mask-image:linear-gradient(to bottom,rgba(0,0,0,.78) 0%,rgba(0,0,0,.28) 62%,transparent 100%);" +
      "transition:opacity .35s ease;";
    function syncOpacity() {
      var h = document.documentElement;
      var light = h.getAttribute("data-mode") === "light" || h.classList.contains("light") || h.classList.contains("rust");
      cv.style.opacity = light ? "0.18" : "0.62";
    }
    syncOpacity();
    document.body.insertBefore(cv, document.body.firstChild);

    var gl = cv.getContext("webgl", {alpha: true, antialias: true, powerPreference: "low-power"});
    if (!gl) { cv.remove(); return; }

    var vsSrc = "attribute vec2 p;void main(){gl_Position=vec4(p,0.,1.);}";
    var fsSrc =
      "precision mediump float;" +
      "uniform vec2 u_res;uniform float u_t;uniform vec2 u_ptr;" +
      "vec3 film(float nd){" +
      "  float opd=420.+160.*(1.-nd)+55.*sin(u_t*.22);" +
      "  return .5+.5*cos(6.28318*opd/vec3(650.,535.,455.));" +
      "}" +
      "void main(){" +
      "  vec2 uv=gl_FragCoord.xy/u_res;" +
      "  float x=(uv.x-.5)*(u_res.x/max(u_res.y,1.));" +
      "  float y=uv.y;" +
      "  float horizon=.44+.055*sin(x*1.35+u_t*.18)+.028*cos(x*2.7-u_t*.11)+u_ptr.y*.04;" +
      "  float dy=y-horizon;" +
      "  float glow=exp(-abs(dy)*11.);" +
      "  float nd=clamp(abs(dy)*3.2,0.,1.);" +
      "  vec3 irid=mix(vec3(.87,.69,.42),film(nd),.52);" +
      "  vec3 col=vec3(.031,.051,.086);" +
      "  col+=irid*glow*.46;" +
      "  float moon=exp(-length(vec2(x-.38-u_ptr.x*.12,y-.74))*5.8);" +
      "  col+=vec3(.92,.85,.72)*moon*.28;" +
      "  gl_FragColor=vec4(col,clamp(glow*.85+moon*.5+.15,0.,1.));" +
      "}";

    function sh(type, src) {
      var s = gl.createShader(type);
      gl.shaderSource(s, src);
      gl.compileShader(s);
      return gl.getShaderParameter(s, gl.COMPILE_STATUS) ? s : null;
    }
    var vs = sh(gl.VERTEX_SHADER, vsSrc), fs = sh(gl.FRAGMENT_SHADER, fsSrc);
    if (!vs || !fs) { cv.remove(); return; }
    var prog = gl.createProgram();
    gl.attachShader(prog, vs); gl.attachShader(prog, fs); gl.linkProgram(prog);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) { cv.remove(); return; }
    gl.useProgram(prog);

    var buf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1,-1, 1,-1, -1,1, 1,1]), gl.STATIC_DRAW);
    var loc = gl.getAttribLocation(prog, "p");
    gl.enableVertexAttribArray(loc);
    gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);

    var uRes = gl.getUniformLocation(prog, "u_res");
    var uT = gl.getUniformLocation(prog, "u_t");
    var uPtr = gl.getUniformLocation(prog, "u_ptr");
    var px = 0, py = 0, tx = 0, ty = 0;

    function resize() {
      var dpr = Math.min(window.devicePixelRatio || 1, 1.5);
      cv.width = Math.max(1, Math.floor(cv.clientWidth * dpr));
      cv.height = Math.max(1, Math.floor(cv.clientHeight * dpr));
      gl.viewport(0, 0, cv.width, cv.height);
    }
    resize();
    window.addEventListener("resize", resize, {passive: true});
    window.addEventListener("pointermove", function (e) {
      tx = (e.clientX / Math.max(window.innerWidth, 1) - 0.5) * 2;
      ty = (e.clientY / Math.max(window.innerHeight, 1) - 0.5) * 2;
    }, {passive: true});
    document.addEventListener("hub:theme", syncOpacity);
    if (window.MutationObserver) new MutationObserver(syncOpacity).observe(document.documentElement, {attributes: true, attributeFilter: ["class", "data-mode"]});

    var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    var t0 = performance.now();
    function frame(now) {
      px += (tx - px) * 0.04; py += (ty - py) * 0.04;
      gl.uniform2f(uRes, cv.width, cv.height);
      gl.uniform1f(uT, ((now - t0) / 1000) % 180.0);
      gl.uniform2f(uPtr, px, py);
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
      if (!reduce) requestAnimationFrame(frame);
    }
    requestAnimationFrame(frame);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", mount); else mount();
})();
