/* Shared SVG charts for the poster and the data page.
   Colours come from CSS custom properties so both pages (and both themes) work. */
(function (global) {
  "use strict";
  var NS = "http://www.w3.org/2000/svg";

  function el(tag, attrs, parent, text) {
    var n = document.createElementNS(NS, tag);
    for (var k in attrs) if (attrs[k] !== undefined) n.setAttribute(k, attrs[k]);
    if (text !== undefined) n.textContent = text;
    if (parent) parent.appendChild(n);
    return n;
  }
  function css(name) {
    return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  }
  function hexToRgb(h) {
    h = h.replace("#", "");
    if (h.length === 3) h = h.split("").map(function (c) { return c + c; }).join("");
    var n = parseInt(h, 16);
    return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
  }
  function mix(a, b, t) {
    var A = hexToRgb(a), B = hexToRgb(b);
    return "rgb(" + A.map(function (v, i) { return Math.round(v + (B[i] - v) * t); }).join(",") + ")";
  }
  function scale(d0, d1, r0, r1) {
    return function (v) { return r0 + (v - d0) / (d1 - d0) * (r1 - r0); };
  }
  function fmtTime(h) {
    var hh = Math.floor(h), mm = Math.round((h - hh) * 60);
    if (mm === 60) { hh += 1; mm = 0; }
    return (hh < 10 ? "0" : "") + hh + ":" + (mm < 10 ? "0" : "") + mm;
  }
  var GROUP_VAR = { compact: "--c-compact", open: "--c-open", tree: "--c-tree" };
  var SHORT = { "Compact High": "C-High", "Compact Mid": "C-Mid", "Compact Low": "C-Low",
                "Open High": "O-High", "Open Mid": "O-Mid", "Open Low": "O-Low", "Dense Tree": "Tree" };
  function groupOf(lcz) {
    return lcz.indexOf("Compact") === 0 ? "compact" : lcz.indexOf("Open") === 0 ? "open" : "tree";
  }
  function timeColour(hour) {
    var t = Math.max(0, Math.min(1, (hour - 7.75) / (12.4 - 7.75)));
    return mix(css("--t-early"), css("--t-late"), t);
  }
  function svgRoot(container, w, h, label) {
    container.innerHTML = "";
    return el("svg", { viewBox: "0 0 " + w + " " + h, width: "100%", role: "img",
                        "aria-label": label, preserveAspectRatio: "xMidYMid meet" }, container);
  }
  function txt(parent, x, y, s, o) {
    o = o || {};
    return el("text", { x: x, y: y, "text-anchor": o.anchor || "start",
      "font-size": o.size || 13, "font-weight": o.weight || 400,
      "font-family": o.mono ? "var(--font-mono)" : "var(--font-body)",
      fill: "var(" + (o.colour || "--ink2") + ")", "dominant-baseline": o.baseline }, parent, s);
  }
  function yAxis(g, y, x0, x1, ticks, showLabels) {
    ticks.forEach(function (t) {
      el("line", { x1: x0, x2: x1, y1: y(t), y2: y(t), stroke: "var(--grid)", "stroke-width": 1 }, g);
      if (showLabels) txt(g, x0 - 8, y(t) + 4, String(t), { anchor: "end", size: 12, mono: true, colour: "--muted" });
    });
  }

  /* Box plots: one panel per surface, classes along x. */
  function boxPlots(container, D, opts) {
    opts = opts || {};
    var surfaces = opts.surfaces || ["Paved", "Wall", "Soil"];
    var W = 1200, H = opts.height || 470, top = 34, bottom = 58, left = 46, gap = 26;
    var pw = (W - left - gap * (surfaces.length - 1)) / surfaces.length;
    var svg = svgRoot(container, W, H, "Box plots of surface temperature by Local Climate Zone");
    var y = scale(25.3, 36.2, H - bottom, top);
    var ticks = [26, 28, 30, 32, 34, 36];
    surfaces.forEach(function (s, si) {
      var x0 = left + si * (pw + gap);
      var g = el("g", {}, svg);
      yAxis(g, y, x0, x0 + pw, ticks, si === 0);
      txt(g, x0, 18, s + " surface", { size: 16, weight: 600, colour: "--ink" });
      var step = pw / D.order.length;
      D.order.forEach(function (lcz, i) {
        var c = D.classes[lcz], st = c.box[s], cx = x0 + step * (i + 0.5), bw = step * 0.56;
        var col = "var(" + GROUP_VAR[groupOf(lcz)] + ")";
        el("line", { x1: cx, x2: cx, y1: y(st.whi), y2: y(st.q3), stroke: "var(--ink2)", "stroke-width": 1.4 }, g);
        el("line", { x1: cx, x2: cx, y1: y(st.q1), y2: y(st.wlo), stroke: "var(--ink2)", "stroke-width": 1.4 }, g);
        [st.whi, st.wlo].forEach(function (v) {
          el("line", { x1: cx - bw * 0.25, x2: cx + bw * 0.25, y1: y(v), y2: y(v), stroke: "var(--ink2)", "stroke-width": 1.4 }, g);
        });
        el("rect", { x: cx - bw / 2, y: y(st.q3), width: bw, height: Math.max(1, y(st.q1) - y(st.q3)), rx: 3,
                     fill: col, "fill-opacity": 0.22, stroke: col, "stroke-width": 1.6 }, g);
        el("line", { x1: cx - bw / 2, x2: cx + bw / 2, y1: y(st.median), y2: y(st.median), stroke: "var(--ink)", "stroke-width": 2.6 }, g);
        c.readings.forEach(function (r, k) {
          var jit = (((k * 37 + i * 11) % 13) / 12 - 0.5) * bw * 0.62;
          el("circle", { cx: cx + jit, cy: y(r[s.toLowerCase()]), r: 4.2, fill: timeColour(r.hour),
                         stroke: "var(--surface)", "stroke-width": 1.2,
                         "data-tip": lcz + " · " + r.stop + "<br>Day " + r.day + " (" + r.date + "), " + r.time +
                                     "<br><b>" + r[s.toLowerCase()].toFixed(2) + " °C</b> " + s.toLowerCase() }, g);
        });
        var words = lcz.split(" ");
        txt(g, cx, H - bottom + 20, words[0], { anchor: "middle", size: 11.5, colour: "--ink2" });
        txt(g, cx, H - bottom + 35, words[1], { anchor: "middle", size: 11.5, colour: "--ink2" });
      });
    });
    txt(svg, 12, top - 12, "°C", { size: 12, mono: true, colour: "--muted" });
  }

  /* Route profile: one point per stop, in visiting order. */
  function routeProfile(container, route, opts) {
    opts = opts || {};
    var W = 1200, H = opts.height || 380, top = 30, bottom = 86, left = 46, right = 20;
    var svg = svgRoot(container, W, H, "Paved surface temperature at each stop in visiting order");
    var n = route.length;
    var x = scale(0, n - 1, left + 30, W - right - 30);
    var y = scale(25.3, 36.6, H - bottom, top);
    var g = el("g", {}, svg);
    yAxis(g, y, left, W - right, [26, 28, 30, 32, 34, 36], true);
    var band = route.map(function (r, i) { return x(i) + "," + y(r.paved_max); })
      .concat(route.slice().reverse().map(function (r, i) { return x(n - 1 - i) + "," + y(r.paved_min); }));
    el("polygon", { points: band.join(" "), fill: "var(--band)", stroke: "none" }, g);
    el("polyline", { points: route.map(function (r, i) { return x(i) + "," + y(r.paved); }).join(" "),
                     fill: "none", stroke: "var(--ink)", "stroke-width": 2, "stroke-linejoin": "round" }, g);
    route.forEach(function (r, i) {
      var col = "var(" + GROUP_VAR[groupOf(r.lcz)] + ")";
      el("circle", { cx: x(i), cy: y(r.paved), r: 8, fill: col, stroke: "var(--surface)", "stroke-width": 2.4,
                     "data-tip": (i + 1) + ". " + r.stop + " (" + r.lcz + ")<br>" + r.time +
                                 "<br>mean <b>" + r.paved.toFixed(2) + " °C</b>, range " + r.paved_min.toFixed(2) + "–" + r.paved_max.toFixed(2) }, g);
      var by = H - bottom + 26;
      el("circle", { cx: x(i), cy: by, r: 12, fill: col }, g);
      txt(g, x(i), by + 4.5, String(i + 1), { anchor: "middle", size: 12.5, weight: 700, colour: "--on-accent" });
      txt(g, x(i), by + 30, r.time, { anchor: "middle", size: 12, mono: true, colour: "--ink2" });
      txt(g, x(i), by + 46, SHORT[r.lcz], { anchor: "middle", size: 11.5, colour: "--muted" });
    });
    var hi = route.reduce(function (a, r, i) { return r.paved > route[a].paved ? i : a; }, 0);
    txt(g, x(hi) + 14, y(route[hi].paved) - 6, route[hi].paved.toFixed(1) + " °C · " + route[hi].stop,
        { size: 13, weight: 600, colour: "--ink" });
    txt(g, x(0) - 4, y(route[0].paved) + 26, route[0].paved.toFixed(1) + " °C", { size: 13, weight: 600, colour: "--ink", anchor: "middle" });
    txt(g, x(n - 1) + 4, y(route[n - 1].paved) - 16, route[n - 1].paved.toFixed(1) + " °C", { size: 13, weight: 600, colour: "--ink", anchor: "middle" });
    txt(svg, 12, top + 4, "°C", { size: 12, mono: true, colour: "--muted" });
  }

  /* Coefficient of variation: surfaces vs skin. */
  function cvBars(container, cv, opts) {
    opts = opts || {};
    var W = 560, H = opts.height || 330, top = 34, bottom = 40, left = 44;
    var svg = svgRoot(container, W, H, "Coefficient of variation of surface and skin temperature");
    var keys = [["Paved", "Paved"], ["Wall", "Wall"], ["Soil", "Soil"], ["Body", "Skin"]];
    var y = scale(0, 11, H - bottom, top);
    var g = el("g", {}, svg);
    yAxis(g, y, left, W - 10, [0, 2, 4, 6, 8, 10], true);
    var step = (W - left - 10) / 4;
    keys.forEach(function (k, i) {
      var v = cv[k[0]], cx = left + step * (i + 0.5), bw = step * 0.5;
      var skin = k[0] === "Body";
      el("rect", { x: cx - bw / 2, y: y(v), width: bw, height: y(0) - y(v), rx: 4,
                   fill: skin ? "var(--skin)" : "var(--ink)",
                   "data-tip": k[1] + ": CV = " + v.toFixed(2) + " %" }, g);
      txt(g, cx, y(v) - 8, v.toFixed(1) + " %", { anchor: "middle", size: 15, weight: 600, colour: "--ink" });
      txt(g, cx, H - bottom + 22, k[1], { anchor: "middle", size: 14, colour: "--ink2" });
    });
    txt(svg, 8, top - 12, "CV (%)", { size: 12, mono: true, colour: "--muted" });
  }

  /* Coney Island: same site at the start and end of the loop. */
  function coneySlope(container, rows, stats, opts) {
    opts = opts || {};
    var W = 560, H = opts.height || 330, top = 24, bottom = 44, left = 48;
    var svg = svgRoot(container, W, H, "Paved temperature at Coney Island at 07:50 and 12:20 on six days");
    var x0 = left + 50, x1 = W - 200;
    var y = scale(25.7, 30.1, H - bottom, top);
    var g = el("g", {}, svg);
    yAxis(g, y, left, W - 10, [26, 27, 28, 29, 30], true);
    rows.forEach(function (r) {
      el("line", { x1: x0, x2: x1, y1: y(r.start), y2: y(r.end), stroke: "var(--t-early)", "stroke-width": 2 }, g);
      [[x0, r.start, "07:50"], [x1, r.end, "12:20"]].forEach(function (p) {
        el("circle", { cx: p[0], cy: y(p[1]), r: 4.5, fill: "var(--t-early)", stroke: "var(--surface)", "stroke-width": 1.2,
                       "data-tip": "Day " + r.day + " (" + r.date + "), " + p[2] + ": <b>" + p[1].toFixed(2) + " °C</b>" }, g);
      });
    });
    el("line", { x1: x0, x2: x1, y1: y(stats.start), y2: y(stats.end), stroke: "var(--c-tree)", "stroke-width": 4.5, "stroke-linecap": "round" }, g);
    [[x0, stats.start], [x1, stats.end]].forEach(function (p) {
      el("circle", { cx: p[0], cy: y(p[1]), r: 7, fill: "var(--c-tree)", stroke: "var(--surface)", "stroke-width": 2 }, g);
    });
    txt(g, x1 + 16, y(stats.end) - 8, "mean +" + stats.rise.toFixed(2) + " °C", { size: 15, weight: 600, colour: "--ink" });
    txt(g, x1 + 16, y(stats.end) + 12, "≈ " + stats.slope.toFixed(2) + " °C per hour", { size: 13, colour: "--ink2" });
    txt(g, x1 + 16, y(stats.end) + 30, "r = " + stats.r.toFixed(2) + ", n = 12", { size: 13, mono: true, colour: "--ink2" });
    txt(g, x0, H - bottom + 24, "07:50 start", { anchor: "middle", size: 14, colour: "--ink2" });
    txt(g, x1, H - bottom + 24, "12:20 end", { anchor: "middle", size: 14, colour: "--ink2" });
    txt(svg, 8, top - 8, "°C", { size: 12, mono: true, colour: "--muted" });
  }

  /* Thermal ruler: class means placed on an infrared-style temperature scale. */
  function thermalRuler(container, items, opts) {
    opts = opts || {};
    var W = opts.width || 1400, H = opts.height || 150, left = 30, right = 30, barY = opts.barY || 92, barH = 20;
    var svg = svgRoot(container, W, H, "Mean paved temperature of each Local Climate Zone on a temperature scale");
    var d0 = 25.5, d1 = 37, x = scale(d0, d1, left, W - right);
    var defs = el("defs", {}, svg);
    var lg = el("linearGradient", { id: "ironbow" + (opts.id || ""), x1: "0", x2: "1", y1: "0", y2: "0" }, defs);
    ["#1b1035", "#4b1d79", "#9a1f73", "#d9374b", "#f2742c", "#fbb43a", "#fde68a"].forEach(function (c, i, a) {
      el("stop", { offset: (i / (a.length - 1) * 100) + "%", "stop-color": c }, lg);
    });
    el("rect", { x: left, y: barY, width: W - left - right, height: barH, rx: 10, fill: "url(#ironbow" + (opts.id || "") + ")" }, svg);
    for (var t = 26; t <= 37; t++) {
      el("line", { x1: x(t), x2: x(t), y1: barY + barH, y2: barY + barH + 7, stroke: "var(--muted)", "stroke-width": 1.2 }, svg);
      txt(svg, x(t), barY + barH + 24, t + "°", { anchor: "middle", size: 14, mono: true, colour: "--muted" });
    }
    var rows = [];
    items.slice().sort(function (a, b) { return a.value - b.value; }).forEach(function (it) {
      var cx = x(it.value), row = 0;
      while (rows[row] !== undefined && cx - rows[row] < 64) row++;
      rows[row] = cx;
      var ly = barY - 14 - row * 34;
      el("line", { x1: cx, x2: cx, y1: ly + 4, y2: barY + barH, stroke: "var(--ink)", "stroke-width": 1.5 }, svg);
      var col = it.group ? "var(" + GROUP_VAR[it.group] + ")" : "var(--skin)";
      el("circle", { cx: cx, cy: ly - 6, r: 14, fill: col, stroke: "var(--surface)", "stroke-width": 2,
                     "data-tip": it.name + ": <b>" + it.value.toFixed(2) + " °C</b>" }, svg);
      txt(svg, cx, ly - 1.5, it.code, { anchor: "middle", size: 13, weight: 700, colour: "--on-accent" });
      txt(svg, cx + 19, ly - 1.5, it.value.toFixed(1), { size: 13, mono: true, colour: "--ink2" });
    });
  }

  /* Hover tooltips for any element with data-tip (data page only). */
  function tooltips(root) {
    var tip = document.createElement("div");
    tip.className = "chart-tip";
    tip.hidden = true;
    document.body.appendChild(tip);
    root.addEventListener("mouseover", function (e) {
      var t = e.target.closest ? e.target.closest("[data-tip]") : null;
      if (!t) return;
      tip.innerHTML = t.getAttribute("data-tip");
      tip.hidden = false;
    });
    root.addEventListener("mousemove", function (e) {
      if (tip.hidden) return;
      var x = e.clientX + 14, y = e.clientY + 14;
      if (x + tip.offsetWidth > window.innerWidth - 8) x = e.clientX - tip.offsetWidth - 14;
      if (y + tip.offsetHeight > window.innerHeight - 8) y = e.clientY - tip.offsetHeight - 14;
      tip.style.left = x + "px";
      tip.style.top = y + "px";
    });
    root.addEventListener("mouseout", function (e) {
      if (e.target.closest && e.target.closest("[data-tip]")) tip.hidden = true;
    });
  }

  global.HeatCharts = { boxPlots: boxPlots, routeProfile: routeProfile, cvBars: cvBars,
                        coneySlope: coneySlope, thermalRuler: thermalRuler, tooltips: tooltips,
                        groupOf: groupOf, fmtTime: fmtTime };
})(window);
