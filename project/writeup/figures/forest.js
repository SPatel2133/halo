// Draws a forest plot (point estimate and 95% CI per row) into #plot from window.ROWS, in the figure kit's style.
// Row: [label, estimate, lo, hi]. Marks: white unless the interval excludes zero (green above, pink below) when
// window.SIGN_COLOURS is set. Value labels sit right of the interval, or left of it where that would cross zero.
(function () {
  const rows = window.ROWS, [xmin, xmax, step] = window.AXIS;
  const W = 1472, LABEL = 520, PADR = 40, RH = 72, TOP = 16;
  const x0 = LABEL + 30, x1 = W - PADR;
  const xs = (v) => x0 + ((v - xmin) / (xmax - xmin)) * (x1 - x0);
  const H = TOP + rows.length * RH + 56;
  const css = (n) => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("width", W); svg.setAttribute("height", H);
  const add = (tag, attrs, text) => {
    const e = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (text !== undefined) e.textContent = text;
    svg.appendChild(e); return e;
  };
  const fmt = (v) => (v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(v).toFixed(1);
  const axisY = TOP + rows.length * RH;
  add("line", { x1: x0, x2: x1, y1: axisY, y2: axisY, stroke: css("--line"), "stroke-width": 1 });
  for (let t = xmin; t <= xmax + 1e-9; t += step) {
    add("line", { x1: xs(t), x2: xs(t), y1: axisY, y2: axisY + 8, stroke: css("--tertiary"), "stroke-width": 1 });
    add("text", { x: xs(t), y: axisY + 34, "text-anchor": "middle", fill: css("--secondary"), "font-size": 22 }, fmt(t).replace("+0.0", "0").replace(".0", ""));
  }
  add("line", { x1: xs(0), x2: xs(0), y1: TOP - 6, y2: axisY, stroke: css("--tertiary"), "stroke-width": 2 });
  rows.forEach(([label, d, lo, hi], i) => {
    const y = TOP + i * RH + RH / 2;
    let col = css("--text");
    if (window.SIGN_COLOURS && lo > 0) col = css("--success");
    if (window.SIGN_COLOURS && hi < 0) col = css("--danger");
    add("text", { x: 0, y: y + 9, fill: css("--body"), "font-size": 25 }, label);
    add("line", { x1: xs(lo), x2: xs(hi), y1: y, y2: y, stroke: css("--body"), "stroke-width": 2.5 });
    for (const e of [lo, hi]) add("line", { x1: xs(e), x2: xs(e), y1: y - 7, y2: y + 7, stroke: css("--body"), "stroke-width": 2 });
    add("circle", { cx: xs(d), cy: y, r: 9, fill: col });
    const right = !(hi < 0 && xs(hi) + 12 + 80 > xs(0) - 6);
    add("text", { x: right ? xs(Math.max(hi, d)) + 16 : xs(Math.min(lo, d)) - 16, y: y + 9, "text-anchor": right ? "start" : "end",
      fill: col, "font-size": 25, "font-variant-numeric": "tabular-nums" }, fmt(d));
  });
  document.getElementById("plot").appendChild(svg);
})();
