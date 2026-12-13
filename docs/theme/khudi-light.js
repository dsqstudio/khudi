/* Nocturnal Lunar Mirror-Sea WebGL Shader — echoes assets/khudi-hero.png & AIP-0010 (stillness, moonlight, horizon). */
(function () {
  "use strict";
  function mount() {
    if (document.getElementById("khudi-light-bg")) return;
    var cv = document.createElement("canvas");
    cv.id = "khudi-light-bg";
    cv.setAttribute("aria-hidden", "true");
    cv.style.cssText =
      "position:fixed;inset:0 0 auto 0;width:100%;height:320px;pointer-events:none;z-index:0;" +
      "mask-image:linear-gradient(to bottom,rgba(0,0,0,.85) 0%,rgba(0,0,0,.35) 68%,transparent 100%);" +
      "-webkit-mask-image:linear-gradient(to bottom,rgba(0,0,0,.85) 0%,rgba(0,0,0,.35) 68%,transparent 100%);" +
      "transition:opacity .35s ease;";
    function syncOpacity() {
      var h = document.documentElement;
      var light = h.getAttribute("data-mode") === "light" || h.classList.contains("light") || h.classList.contains("rust");
      cv.style.opacity = light ? "0.14" : "0.62";
    }
    syncOpacity();
    document.body.insertBefore(cv, document.body.firstChild);

    var gl = cv.getContext("webgl", {alpha: true, antialias: true, powerPreference: "low-power"});
    if (!gl) { cv.remove(); return; }

    var vsSrc = "attribute vec2 p;void main(){gl_Position=vec4(p,0.,1.);}";
    var fsSrc =
      "precision mediump float;" +
      "uniform vec2 u_res;uniform float u_t;uniform vec2 u_ptr;" +
      "float hash(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453123);}" +
      "vec3 film(float nd){" +
      "  float opd=440.+150.*(1.-nd)+36.*sin(u_t*.18);" +
      "  return .5+.5*cos(6.28318*opd/vec3(650.,535.,455.));" +
      "}" +
      "void main(){" +
      "  vec2 uv=gl_FragCoord.xy/u_res;" +
      "  float asp=u_res.x/max(u_res.y,1.);" +
      "  vec2 p=vec2((uv.x-.5)*asp,uv.y);" +
      "  float horizon=.42+.018*cos(p.x*.8-.25)+.008*sin(p.x*1.9+.6);" +
      "  vec2 mpos=vec2(.34*asp,.74)+u_ptr*vec2(.04,.02);" +
      "  vec3 base=vec3(.027,.039,.063);" +
      "  vec3 col=base;" +
      "  if(uv.y>=horizon){" +
      "    float skyGrad=smoothstep(horizon,1.,uv.y);" +
      "    col=mix(vec3(.048,.070,.112),base,skyGrad);" +
      "    vec2 sg=floor(uv*vec2(190.,95.));" +
      "    float sh=hash(sg);" +
      "    if(sh>.9945){" +
      "      float tw=.65+.35*sin(u_t*.7+sh*80.);" +
      "      col+=vec3(.88,.84,.76)*tw*smoothstep(.45,.0,length(fract(uv*vec2(190.,95.))-.5))*.38;" +
      "    }" +
      "    float md=length(p-mpos);" +
      "    float disc=smoothstep(.085,.074,md);" +
      "    float halo=exp(-md*4.8);" +
      "    col+=vec3(.92,.85,.70)*halo*.26;" +
      "    col=mix(col,vec3(.96,.92,.83),disc*.75);" +
      "  }else{" +
      "    float depth=horizon-uv.y;" +
      "    float rip=sin(depth*125.-u_t*.55)*.012*(.3+depth*2.);" +
      "    float mcol=exp(-abs(p.x-mpos.x+rip)*9.5);" +
      "    float wave=smoothstep(-.2,.85,sin(depth*160.-u_t*.7+sin(p.x*5.)*.5));" +
      "    col=mix(vec3(.022,.032,.054),vec3(.042,.064,.105),exp(-depth*4.));" +
      "    col+=vec3(.84,.69,.44)*mcol*wave*.22;" +
      "  }" +
      "  float seam=exp(-abs(uv.y-horizon)*34.);" +
      "  vec3 rim=mix(vec3(.84,.69,.44),film(smoothstep(0.,.18,abs(p.x-mpos.x))),.38);" +
      "  col+=rim*seam*.24;" +
      "  gl_FragColor=vec4(col,.92);" +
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
      px += (tx - px) * 0.03; py += (ty - py) * 0.03;
      gl.uniform2f(uRes, cv.width, cv.height);
      gl.uniform1f(uT, ((now - t0) / 1000) % 240.0);
      gl.uniform2f(uPtr, px, py);
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
      if (!reduce) requestAnimationFrame(frame);
    }
    requestAnimationFrame(frame);
  }
  function setFavicon() {
    var script = document.querySelector('script[src*="khudi-light.js"]');
    if (!script) return;
    var href = new URL("../assets/khudi-icon.png", script.src).href;
    document.querySelectorAll('link[rel="icon"], link[rel="shortcut icon"]').forEach(function (el) {
      el.href = href;
      el.type = "image/png";
    });
  }
  function boot() {
    setFavicon();
    mount();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot); else boot();
})();
