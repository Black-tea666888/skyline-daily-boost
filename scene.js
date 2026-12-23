/* The city behind the glass: a small 3D city drawn once per place and time of day.
   Every building is a box with a front, a side and a roof, seen in true perspective, lit from the sun's side and fading into haze.
   This file also runs as a background worker, which does the drawing so taps and animations are never held up.
   Browsers without that draw it on the page in short slices instead. */
var CityScene = (() => {
  const inWorker = typeof document === "undefined";
  const LOOK = {
    day: { sky: ["#2467b4", "#4f97d8", "#9ccbec", "#dcebf0"], haze: [196, 218, 234], fog: 1500, ground: "#6d7682", road: "#59616d", cloud: [[255, 255, 255], [150, 172, 200]], cover: .5,
      front: "rgba(18,34,66,.2)", lit: "rgba(255,244,216,.3)", dark: "rgba(10,20,48,.56)", roof: [176, 180, 186], glow: "255,246,214", on: 0, tint: "#7fa6c9", ridge: [104, 132, 150] },
    dawn: { sky: ["#22305f", "#6c5a8c", "#d58a92", "#ffc9a0"], haze: [224, 164, 152], fog: 1500, ground: "#4b4058", road: "#3d3449", cloud: [[255, 196, 168], [116, 86, 130]], cover: .46,
      front: "rgba(48,34,84,.34)", lit: "rgba(255,186,130,.44)", dark: "rgba(24,18,56,.66)", roof: [146, 112, 124], glow: "255,206,150", on: .2, tint: "#a98ea8", ridge: [122, 88, 124] },
    dusk: { sky: ["#191a45", "#59336f", "#c65a68", "#ffa468"], haze: [214, 118, 100], fog: 1450, ground: "#38283f", road: "#2b1f34", cloud: [[255, 150, 108], [86, 48, 98]], cover: .46,
      front: "rgba(34,20,66,.46)", lit: "rgba(255,146,78,.5)", dark: "rgba(16,10,44,.74)", roof: [124, 80, 92], glow: "255,170,104", on: .4, tint: "#946c8c", ridge: [94, 54, 92] },
    night: { sky: ["#040714", "#0a1330", "#18264e", "#33426c"], haze: [44, 56, 96], fog: 1500, ground: "#0a0f1f", road: "#0d1222", cloud: [[74, 88, 128], [16, 22, 46]], cover: .55,
      front: "rgba(4,8,24,.18)", lit: "rgba(96,124,196,.12)", dark: "rgba(2,4,16,.46)", roof: [28, 35, 58], glow: "214,222,255", on: .42, tint: "#24345c", ridge: [22, 30, 58] }
  };
  const WALLS = ["#6f8ea8", "#b9b1a4", "#8c97a3", "#a5785f", "#7d8794", "#cbc3b4", "#5d7284"];
  const WARM = ["255,214,150", "255,196,120", "255,236,200", "206,226,255", "255,224,170"];
  const rand = s => () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  const rgb = (c, a = 1) => `rgba(${c[0] | 0},${c[1] | 0},${c[2] | 0},${a})`, mix = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t);
  const make = (w, h) => { if (inWorker) return new OffscreenCanvas(Math.max(1, Math.round(w)), Math.max(1, Math.round(h))); const c = document.createElement("canvas"); c.width = Math.max(1, Math.round(w)); c.height = Math.max(1, Math.round(h)); return c; };

  /* ---- wall textures: 24 windows wide, 48 floors high ---- */
  const CW = 16, CH = 20, COLS = 24, ROWS = 48, texCache = {};
  function* textures(period, L) {
    if (texCache[period]) return texCache[period];
    const out = [];
    for (let k = 0; k < WALLS.length; k++) {
      const r = rand(900 + k * 17), c = make(CW * COLS, CH * ROWS), x = c.getContext("2d"), glass = k === 0 || k === 6 || k === 4;
      x.fillStyle = WALLS[k]; x.fillRect(0, 0, c.width, c.height);
      if (period !== "day") { x.globalAlpha = period === "night" ? .82 : .24; x.fillStyle = L.tint; x.fillRect(0, 0, c.width, c.height); x.globalAlpha = 1; }
      for (let i = 0; i < 500; i++) { x.fillStyle = r() < .5 ? "rgba(255,255,255,.025)" : "rgba(0,0,0,.035)"; x.fillRect(r() * c.width, r() * c.height, 4 + r() * 50, 2 + r() * 26); }
      const wx = glass ? 1 : k === 2 ? 0 : 4, wy = glass ? 2 : 5, ww = glass ? CW - 2 : k === 2 ? CW : CW - 8, wh = glass ? CH - 4 : CH - 9;
      for (let f = 0; f < ROWS; f++) {
        const office = r() < L.on * .28;
        for (let q = 0; q < COLS; q++) {
          const X = q * CW + wx, Y = f * CH + wy, lit = L.on && (office ? r() < .85 : r() < L.on * .72);
          if (lit) {
            x.fillStyle = `rgba(${WARM[Math.floor(r() * WARM.length)]},${.5 + r() * .5})`; x.fillRect(X, Y, ww, wh);
            x.fillStyle = "rgba(60,30,10,.28)"; if (r() < .5) x.fillRect(X, Y, ww, wh * (.2 + r() * .4)); // blinds
          } else {
            const v = r(); x.fillStyle = period === "day" ? `rgba(${40 + v * 70 | 0},${74 + v * 80 | 0},${112 + v * 86 | 0},.86)` : period === "night" ? `rgba(${8 + v * 14 | 0},${14 + v * 18 | 0},${34 + v * 26 | 0},.9)` : `rgba(${54 + v * 60 | 0},${40 + v * 36 | 0},${72 + v * 40 | 0},.86)`;
            x.fillRect(X, Y, ww, wh);
            if (period !== "night") { x.fillStyle = `rgba(255,255,255,${.05 + v * .13})`; x.fillRect(X, Y, ww, 2.5); }
          }
        }
        x.fillStyle = "rgba(0,0,0,.2)"; x.fillRect(0, f * CH + CH - 1.5, c.width, 1.5);
        x.fillStyle = "rgba(255,255,255,.1)"; x.fillRect(0, f * CH, c.width, 1);
      }
      if (k === 1 || k === 5) for (let q = 0; q < COLS; q += 3) { x.fillStyle = "rgba(0,0,0,.14)"; x.fillRect(q * CW, 0, 2, c.height); x.fillStyle = "rgba(255,255,255,.1)"; x.fillRect(q * CW + 2, 0, 1.5, c.height); }
      out.push(c); yield;
    }
    return texCache[period] = out;
  }

  /* ---- sky with lit clouds ---- */
  const perm = (() => { const r = rand(77), a = new Float32Array(65536); for (let i = 0; i < a.length; i++) a[i] = r(); return a; })();
  const noise = (x, y) => { const X = Math.floor(x), Y = Math.floor(y); let u = x - X, v = y - Y; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v); const at = (i, j) => perm[(i & 255) + ((j & 255) << 8)]; const a = at(X, Y), b = at(X + 1, Y), c = at(X, Y + 1), d = at(X + 1, Y + 1); return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v; };
  const fbm = (x, y) => noise(x, y) * .5 + noise(x * 2.1 + 9, y * 2.1) * .26 + noise(x * 4.3, y * 4.3 + 5) * .14 + noise(x * 8.7 + 3, y * 8.7) * .1;
  function* paintSky(W, H, hy, L, seed, sun) {
    const c = make(W / 1.5, H / 1.5), x = c.getContext("2d"), s = c.width / W; x.scale(s, s);
    const g = x.createLinearGradient(0, 0, 0, hy); L.sky.forEach((k, i) => g.addColorStop([0, .38, .78, 1][i], k)); x.fillStyle = g; x.fillRect(0, 0, W, H);
    const R = Math.max(W, H) * .62, gl = x.createRadialGradient(sun[0], sun[1], 0, sun[0], sun[1], R); gl.addColorStop(0, `rgba(${L.glow},.55)`); gl.addColorStop(.12, `rgba(${L.glow},.26)`); gl.addColorStop(.45, `rgba(${L.glow},.07)`); gl.addColorStop(1, `rgba(${L.glow},0)`);
    x.fillStyle = gl; x.fillRect(0, 0, W, H); yield;
    const q = 3, w = Math.ceil(W / q), h = Math.ceil(hy / q), cl = make(w, h), cx = cl.getContext("2d"), im = cx.createImageData(w, h), off = seed * 3.7 % 97;
    for (let j = 0; j < h; j++) {
      const d = 1 / (1.06 - j / h), v = d * 1.7 + off, k = d * .0042 * q; // clouds get smaller and flatter toward the horizon
      for (let i = 0; i < w; i++) {
        const u = (i - w / 2) * k + off * 2, n = fbm(u, v); let a = (n - L.cover) / .2; if (a <= 0) continue; if (a > 1) a = 1; a = a * a * (3 - 2 * a);
        const lit = Math.max(0, Math.min(1, .5 + (n - fbm(u + .16, v - .12)) * 4.2)), o = (j * w + i) * 4, m = mix(L.cloud[1], L.cloud[0], lit);
        im.data[o] = m[0]; im.data[o + 1] = m[1]; im.data[o + 2] = m[2]; im.data[o + 3] = a * 205 * Math.min(1, (1 - j / h) * 5 + .15);
      }
      if (j % 6 === 5) yield;
    }
    cx.putImageData(im, 0, 0); x.imageSmoothingQuality = "high"; x.drawImage(cl, 0, 0, w * q, h * q);
    return c;
  }

  const CAM = 128; // meters above the street
  function* paintCity(W, H, hy, dpr, cfg, period, L, tex, mark) {
    const F = Math.max(H * .92, W * .5), cx = W * .46, r = rand(cfg.seed * 7919 + 13), far = make(W * dpr, H * dpr), near = make(W * dpr, H * dpr);
    let x = far.getContext("2d"); x.scale(dpr, dpr); const nx = near.getContext("2d"); nx.scale(dpr, dpr);
    const sx = (X, z) => cx + F * X / z, sy = (y, z) => hy + F * (CAM - y) / z;
    const poly = (p, f) => { x.fillStyle = f; x.beginPath(); p.forEach((q, i) => i ? x.lineTo(q[0], q[1]) : x.moveTo(q[0], q[1])); x.closePath(); x.fill(); };
    /* distant hills */
    if (cfg.terrain !== "flat") for (let k = 0; k < 3; k++) {
      const amp = (cfg.terrain === "mountains" ? .17 : .07) * H * (1 - k * .24), o = cfg.seed * 1.3 + k * 31, rough = cfg.terrain === "mountains" ? 1 : .5;
      x.beginPath(); x.moveTo(0, hy + 4);
      for (let i = 0; i <= W; i += 3) { const u = i / 150 + o; let n = 0, a = 1, f = 1; for (let t = 0; t < 5; t++) { const v = noise(u * f, o + t * 7); n += a * (rough === 1 ? 1 - Math.abs(2 * v - 1) : v); a *= .46; f *= 2.05; } x.lineTo(i, hy - amp * n * .56); }
      x.lineTo(W, hy + 4); x.closePath(); const g = x.createLinearGradient(0, hy - amp, 0, hy); g.addColorStop(0, rgb(mix(L.haze, L.ridge, .34 + k * .24))); g.addColorStop(1, rgb(L.haze)); x.fillStyle = g; x.fill();
    }
    /* ground and streets */
    const g = x.createLinearGradient(0, hy, 0, H); g.addColorStop(0, rgb(L.haze)); g.addColorStop(.16, L.ground); g.addColorStop(1, L.ground); x.fillStyle = g; x.fillRect(0, hy - .5, W, H - hy + 1);
    const BL = 84, DEP = 60, Z0 = 176, N = 19, AV = 15, CELL = 88, zEnd = Z0 + N * BL;
    const road = (X, w, z0, z1) => poly([[sx(X - w, z1), sy(0, z1)], [sx(X + w, z1), sy(0, z1)], [sx(X + w, z0), sy(0, z0)], [sx(X - w, z0), sy(0, z0)]], L.road);
    road(0, AV, 150, 4200);
    if (L.on) { // traffic: white toward you, red going away
      x.globalCompositeOperation = "lighter";
      for (let i = 0; i < 230; i++) { const z = 190 + Math.pow(r(), 1.7) * 2300, side = r() < .5 ? -1 : 1, X = side * (3 + Math.floor(r() * 3) * 3.4), a = sx(X, z), b = sy(.8, z), s = F * 1.1 / z, c = side < 0 ? "255,236,206" : "255,72,48";
        const h = x.createRadialGradient(a, b, 0, a, b, s * 3.4); h.addColorStop(0, `rgba(${c},.95)`); h.addColorStop(.25, `rgba(${c},.4)`); h.addColorStop(1, `rgba(${c},0)`); x.fillStyle = h; x.fillRect(a - s * 4, b - s * 4, s * 8, s * 8); }
      x.globalCompositeOperation = "source-over";
    } else for (let z = 190; z < 1500; z += 14) { x.fillStyle = "rgba(255,255,255,.45)"; x.fillRect(sx(-.3, z), sy(0, z), Math.max(.4, F * .6 / z), Math.max(.4, F * CAM / z - F * CAM / (z + 6))); }
    yield;
    /* one box: front, visible side, roof */
    function box(x0, x1, z0, z1, y0, y1, t, tu, tv) {
      const T = tex[t], a = sx(x0, z0), b = sx(x1, z0), top = sy(y1, z0), bot = Math.min(H + 60, sy(y0, z0)); if (b < -40 || a > W + 40) return;
      const sideX = x0 > 0 ? x0 : x1 < 0 ? x1 : null, cols = Math.max(2, Math.min(COLS, Math.round((x1 - x0) / 3.3))), fl = Math.max(2, Math.min(ROWS, Math.round((y1 - y0) / 3.7)));
      const vis = Math.min(1, (bot - top) / (sy(y0, z0) - top)), su = Math.min(tu, COLS - cols) * CW, sv = Math.min(tv, ROWS - fl) * CH;
      if (sideX !== null) {
        const p = sx(sideX, z1), n = sx(sideX, z0), wpx = Math.abs(n - p);
        if (wpx > .4) {
          const m = Math.max(1, Math.min(26, Math.ceil(wpx / 2.4))), dcols = Math.max(2, Math.min(COLS, Math.round((z1 - z0) / 3.3))), du = Math.min(tu, COLS - dcols) * CW, step = (n - p) / m, right = sideX < 0;
          for (let i = 0; i < m; i++) {
            const s0 = p + step * i, s1 = s0 + step, zm = F * sideX / ((s0 + s1) / 2 - cx), tt = sy(y1, zm), bb = sy(y0, zm), uu = (zm - z0) / (z1 - z0) * dcols * CW;
            const dw = Math.max(1, dcols * CW / m); x.drawImage(T, du + Math.max(0, Math.min(dcols * CW - dw, uu - dw / 2)), sv, dw, fl * CH, Math.min(s0, s1) - .3, tt, Math.abs(step) + .6, bb - tt);
          }
          const q = [[p, sy(y1, z1)], [n, top], [n, sy(y0, z0)], [p, sy(y0, z1)]]; poly(q, right ? L.lit : L.dark);
          const ao = x.createLinearGradient(0, sy(y0 + 26, z0), 0, sy(y0, z0)); ao.addColorStop(0, "rgba(0,0,0,0)"); ao.addColorStop(1, "rgba(0,0,0,.3)"); if (!y0) poly(q, ao);
        }
      }
      x.drawImage(T, su, sv, cols * CW, fl * CH * vis, a, top, b - a, bot - top);
      const f = x.createLinearGradient(a, top, b, bot); f.addColorStop(0, L.front); f.addColorStop(1, L.dark); x.fillStyle = f; x.fillRect(a, top, b - a, bot - top);
      if (period !== "night") { const s = x.createLinearGradient(0, top, 0, top + (b - a) * 1.6); s.addColorStop(0, rgb(L.haze, .3)); s.addColorStop(1, rgb(L.haze, 0)); x.fillStyle = s; x.fillRect(a, top, b - a, bot - top); }
      if (!y0 && bot < H + 50) { const o = x.createLinearGradient(0, sy(24, z0), 0, bot); o.addColorStop(0, "rgba(0,0,10,0)"); o.addColorStop(1, "rgba(0,0,10,.38)"); x.fillStyle = o; x.fillRect(a, sy(24, z0), b - a, bot - sy(24, z0)); }
      if (y1 < CAM) { // roof, parapet and plant boxes
        const zt = sy(y1, z1), q = [[sx(x0, z1), zt], [sx(x1, z1), zt], [b, top], [a, top]], v = .86 + (tu % 5) * .05, rg = x.createLinearGradient(a, 0, b, 0); rg.addColorStop(0, rgb(L.roof.map(k => k * v * .82))); rg.addColorStop(1, rgb(L.roof.map(k => Math.min(255, k * v * 1.1))));
        poly(q, rg); x.strokeStyle = period === "night" ? "rgba(130,150,210,.32)" : "rgba(255,255,255,.42)"; x.lineWidth = Math.max(.5, F * .5 / z0); x.stroke();
      }
    }
    const small = (X, w, z, d, y, h) => { const v = L.roof, a = sx(X, z), b = sx(X + w, z), t = sy(y + h, z), o = sy(y, z); poly([[a, t], [b, t], [sx(X + w, z + d), sy(y + h, z + d)], [sx(X, z + d), sy(y + h, z + d)]], rgb(v.map(k => Math.min(255, k * 1.14)))); x.fillStyle = rgb(v.map(k => k * .62)); x.fillRect(a, t, b - a, o - t); };
    const beacon = (a, b, s) => { const h = x.createRadialGradient(a, b, 0, a, b, s); h.addColorStop(0, "rgba(255,90,70,1)"); h.addColorStop(.3, "rgba(255,60,50,.45)"); h.addColorStop(1, "rgba(255,60,50,0)"); x.fillStyle = h; x.fillRect(a - s, b - s, s * 2, s * 2); };
    const mz = mark ? mark.z : 0, ma = mark ? sx(mark.x - mark.w / 2, mz) : 0, mb = mark ? sx(mark.x + mark.w / 2, mz) : 0;
    let placed = !mark, count = 0;
    for (let k = N - 1; k >= 0; k--) {
      const z = Z0 + k * BL; if (z < 520) { if (x !== nx) x = nx; }
      if (!placed && z < mz) { placed = true; const p = F / mz, w = mark.w * p, h = mark.h * p, a = sx(mark.x, mz) - w / 2; x.drawImage(mark.img, a, sy(0, mz) - h, w, h); }
      const reach = (W * .54 + 60) * (z + DEP) / F, cells = Math.ceil(reach / CELL);
      for (let q = cells; q >= 0; q--) for (const sd of [-1, 1]) { // outside in, so inner walls cover outer ones
        const c0 = AV + 7 + q * CELL, lots = 1 + Math.floor(r() * 2.6), lw = (CELL - 16) / lots, bs = [];
        for (let i = 0; i < lots; i++) {
          const w = lw * (.8 + r() * .16), X = c0 + i * lw, u = r(), core = Math.exp(-Math.pow((z - 820) / 420, 2)) * Math.exp(-Math.pow(X / (W > H ? 620 : 330), 2));
          let h = 13 + r() * 30 + core * cfg.h * (cfg.n / 22) * Math.pow(u, 1.7) * 330; if (z < 440) h = Math.min(h, 24 + r() * 44);
          const X0 = sd > 0 ? X : -X - w, zz = z + r() * 10, d = DEP * (.7 + r() * .22), t = Math.floor(r() * tex.length), tu = Math.floor(r() * 12), tv = Math.floor(r() * 20), e = r(), e2 = r();
          if (mark && z < mz && sx(X0 + w, zz) > ma && sx(X0, zz) < mb) h = Math.min(h, 34);
          bs.push([X0, w, zz, d, h, t, tu, tv, e, e2]);
        }
        for (const [X0, w, zz, d, h, t, tu, tv, e, e2] of bs.reverse()) {
          if (period !== "night" && sd > 0 && q === 0 && X0 < c0 + 4) { const far2 = Math.max(-AV, X0 - h * (period === "day" ? .5 : 1.4)); poly([[sx(X0, zz), sy(0, zz)], [sx(X0, zz + d), sy(0, zz + d)], [sx(far2, zz + d + 8), sy(0, zz + d + 8)], [sx(far2, zz + 8), sy(0, zz + 8)]], "rgba(8,10,34,.34)"); } // shadow across the street
          if (h > 90 && e < .62) { // tall towers step back
            const cut = h * (.58 + e2 * .24), i = w * (.1 + e2 * .1); box(X0, X0 + w, zz, zz + d, 0, cut, t, tu, tv); box(X0 + i, X0 + w - i, zz + i, zz + d - i, cut, h, t, tu, tv);
          } else box(X0, X0 + w, zz, zz + d, 0, h, t, tu, tv);
          if (h < CAM && zz < 760) for (let i = 0; i < 3; i++) small(X0 + w * (.12 + .26 * i + e * .08), w * (.12 + e2 * .08), zz + d * (.25 + (i * 7 + tu) % 4 * .14), 3.5, h, 2.2 + e * 2.6);
          if (h > 150 && (cfg.spire || e2 > .72)) { const a = sx(X0 + w / 2, zz + d / 2), t0 = sy(h, zz + d / 2), l = F * (16 + e * 34) / zz, lw2 = Math.max(.8, F * 1.1 / zz); x.fillStyle = rgb(mix(L.roof, L.haze, .3)); x.fillRect(a - lw2 / 2, t0 - l, lw2, l + 2); if (L.on) beacon(a, t0 - l, 5); }
          if (++count % 5 === 0) yield;
        }
      }
      /* trees along the avenue */
      if (z < 1100) for (const sd of [-1, 1]) for (let i = 3; i >= 0; i--) {
        const zt = z + i * 20, X = sd * (AV + 2.5), a = sx(X, zt), b = sy(0, zt), s = F * (2.7 + r() * 1.3) / zt;
        if (mark && mark.palm) { const h = F * 17 / zt; x.drawImage(mark.palm, a - h * .42, b - h, h * .84, h); continue; }
        const base = period === "day" ? [70, 112, 66] : period === "night" ? [16, 30, 34] : [70, 58, 62];
        for (let j = 0; j < 5; j++) { x.fillStyle = rgb(base.map(v => v * (.72 + j * .14))); x.beginPath(); x.arc(a + (r() - .4 + j * .07) * s, b - s * (1 + j * .22), s * (.95 - j * .13), 0, 7); x.fill(); }
      }
      /* street glow between the rows, then a thin veil of haze over everything drawn so far */
      x.globalCompositeOperation = "source-atop";
      if (L.on) { const t = sy(30, z), b = sy(0, z), gg = x.createLinearGradient(0, t, 0, b); gg.addColorStop(0, "rgba(255,170,90,0)"); gg.addColorStop(1, `rgba(255,170,90,${L.on * .34})`); x.fillStyle = gg; x.fillRect(0, t, W, b - t); }
      x.fillStyle = rgb(L.haze, 1 - Math.exp(-BL / L.fog)); if (k) x.fillRect(0, 0, W, H);
      x.globalCompositeOperation = "source-over"; yield;
    }
    return [far, near];
  }

  /* ---- landmark: the outline becomes a lit, rounded form ---- */
  const load = svg => new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = no; i.src = "data:image/svg+xml," + encodeURIComponent(svg); });
  async function landmark(lm, id, L, period) {
    const [c0, c1] = lm.clear, pad = 24, w = c1 - c0 + pad * 2, k = 2;
    const pic = (col, a, b, wd, h) => load(`<svg xmlns="http://www.w3.org/2000/svg" width="${wd * k}" height="${h * k}" viewBox="${a} ${b} ${wd} ${h}"><g fill="${col}">${lm.svg(col)}</g></svg>`);
    if (id === "palms") return { palm: await load(`<svg xmlns="http://www.w3.org/2000/svg" width="220" height="262" viewBox="1100 166 200 238"><g>${lm.one(period === "day" ? "#3f6b45" : period === "night" ? "#0e1a22" : "#3a2a3c")}</g></svg>`) };
    const col = period === "day" ? "#aab4be" : period === "night" ? "#3d4a70" : period === "dusk" ? "#8a5f78" : "#a07c90", im = await pic(id === "goldengate" ? (period === "night" ? "#7a3a34" : "#c0503c") : col, c0 - pad, 0, w, 402), c = make(w * k, 402 * k), x = c.getContext("2d");
    x.drawImage(im, 0, 0); x.globalCompositeOperation = "source-atop";
    if (id !== "goldengate" && id !== "opera") for (let y = 0; y < 402; y += 5) { x.fillStyle = "rgba(0,0,0,.16)"; x.fillRect(0, y * k, c.width, 2.2); if (L.on && id !== "eiffel" && id !== "needle") for (let q = 0; q < w; q += 5) if (perm[(y * 311 + q * 17) & 65535] < L.on * .8) { x.fillStyle = "rgba(255,218,158,.75)"; x.fillRect(q * k, (y + 1.6) * k, 4.4, 4.4); } }
    if (id === "eiffel" || id === "tower") { x.strokeStyle = "rgba(0,0,12,.42)"; x.lineWidth = 2.6; const g = id === "eiffel" ? 15 : 9; for (let y = -w; y < 402 + w; y += g) { x.beginPath(); x.moveTo(0, y * k); x.lineTo(w * k, (y + w) * k); x.moveTo(w * k, y * k); x.lineTo(0, (y + w) * k); x.stroke(); } }
    const narrow = Math.min(w, 90), mid = w / 2, gr = x.createLinearGradient((mid - narrow / 2) * k, 0, (mid + narrow / 2) * k, 0); const square = ["empire", "willis", "taipei101", "bigben", "capitol"].includes(id);
    (square ? [[0, "rgba(0,0,22,.62)"], [.36, "rgba(0,0,22,.5)"], [.365, `rgba(${L.glow},.2)`], [1, `rgba(${L.glow},.06)`]] : [[0, "rgba(0,0,18,.6)"], [.42, "rgba(0,0,18,.22)"], [.74, `rgba(${L.glow},.34)`], [1, `rgba(${L.glow},.08)`]]).forEach(q => gr.addColorStop(...q));
    x.fillStyle = gr; x.fillRect(0, 0, c.width, c.height);
    if (L.on) { const u = x.createLinearGradient(0, 402 * k, 0, 60 * k); const gold = id === "eiffel" ? 1.7 : 1; u.addColorStop(0, `rgba(255,190,110,${.24 * gold})`); u.addColorStop(1, `rgba(255,190,110,${.08 * gold})`); x.fillStyle = u; x.fillRect(0, 0, c.width, c.height); }
    const wide = w > 260, z = wide ? 1000 : 640; return { img: c, w: w * (id === "opera" ? .5 : .86), h: 402 * (id === "opera" ? .3 : .86), z: id === "opera" ? 460 : z, x: wide ? 60 : 78 };
  }

  /* ---- run in slices, then fade in ---- */
  let job = 0; const kept = new Map();
  const run = (gen, id) => new Promise((ok, no) => { const go = () => { try { const t = performance.now(); let s; do { if (id !== job) return ok(null); s = gen.next(); } while (!s.done && performance.now() - t < (inWorker ? 40 : 4)); s.done ? ok(s.value) : setTimeout(go, inWorker ? 0 : 14); } catch (e) { no(e); } }; go(); });
  function show(el, c, still) {
    if (el.lastChild === c) return; const old = [...el.children]; c.style.cssText = "position:absolute;inset:0;width:100%;height:100%;opacity:" + (still ? 1 : 0); el.append(c);
    if (still) { old.forEach(o => o.remove()); return; }
    requestAnimationFrame(() => requestAnimationFrame(() => { c.style.transition = "opacity .7s ease"; c.style.opacity = 1; })); setTimeout(() => old.forEach(o => o.remove()), 760);
  }
  async function paint({ W, H, hy, dpr, cfg, period, sun, mark }, me) {
    const L = LOOK[period], tex = await run(textures(period, L), me); if (!tex) return null;
    const sky = await run(paintSky(W, H, hy, L, cfg.seed, sun), me); if (!sky) return null;
    const city = await run(paintCity(W, H, hy, dpr, cfg, period, L, tex, mark), me); return city && [sky, ...city];
  }
  if (inWorker) {
    self.onmessage = async e => {
      const { me, o } = e.data; job = me;
      try { const p = await paint(o, me), b = p && p.map(c => c.transferToImageBitmap()); self.postMessage({ me, b }, b || []); } catch (x) { self.postMessage({ me, failed: true }); }
    };
    return null;
  }
  let worker; const waiting = new Map();
  function helper() {
    if (worker !== undefined) return worker;
    try {
      if (!window.OffscreenCanvas || !window.createImageBitmap || !new OffscreenCanvas(1, 1).getContext("2d") || !document.createElement("canvas").getContext("bitmaprenderer")) return worker = null;
      worker = new Worker("scene.js");
      worker.onmessage = e => { const { me, b, failed } = e.data, w = waiting.get(me); waiting.delete(me); if (!w) return; failed ? w.redo() : w.ok(b && b.map(m => { const c = make(m.width, m.height); c.getContext("bitmaprenderer").transferFromImageBitmap(m); return c; })); };
      worker.onerror = () => { worker = null; const all = [...waiting.values()]; waiting.clear(); all.forEach(w => w.redo()); };
    } catch (e) { worker = null; }
    return worker;
  }
  async function ask(me, o) {
    const mark = o.mark && { ...o.mark }; for (const k of ["img", "palm"]) if (mark && mark[k]) { const c = make(mark[k].width, mark[k].height); c.getContext("2d").drawImage(mark[k], 0, 0); mark[k] = await createImageBitmap(c); }
    return new Promise((ok, no) => { waiting.forEach(w => w.ok(null)); waiting.clear(); waiting.set(me, { ok, redo: () => paint(o, me).then(ok, no) }); worker ? worker.postMessage({ me, o: { ...o, mark } }) : waiting.get(me).redo(); });
  }
  /* els: {sky, far, near}; returns false when the browser can't draw it, and the flat skyline stays */
  async function draw(els, cfg, period, lm, id, still) {
    const me = ++job; if (els.far.firstElementChild && !still) { await new Promise(r => setTimeout(r, 380)); if (me !== job) return true; } // let the card finish moving first
    const W = Math.round(els.far.offsetWidth), H = els.far.offsetHeight, VW = innerWidth, L = LOOK[period]; if (!W || !H) return false;
    const key = [cfg.seed, period, W, H].join(), put = k => { show(els.sky, k[0], still); show(els.far, k[1], still); show(els.near, k[2], still); api.shown = { seed: cfg.seed, period, W, H, sun, pics: k }; return true; };
    const hy = H * .56, dpr = Math.min(devicePixelRatio || 1, 2, Math.sqrt(2600000 / (W * H))), sun = [(W - VW) / 2 + VW * .88 - 45, H * (period === "day" ? .09 : period === "night" ? .11 : .26) + 45];
    if (kept.has(key)) return put(kept.get(key));
    const mark = lm ? await landmark(lm, id, L, period).catch(() => null) : null; if (me !== job) return true;
    const o = { W, H, hy, dpr, cfg: { seed: cfg.seed, n: cfg.n, h: cfg.h, spire: cfg.spire, terrain: cfg.terrain }, period, sun, mark };
    const pics = await (helper() ? ask(me, o) : paint(o, me)); if (!pics || me !== job) return true;
    kept.set(key, pics); if (kept.size > 3) kept.delete(kept.keys().next().value);
    return put(kept.get(key));
  }
  const api = { draw, shown: null }; // shown: the finished picture on screen, reused for the share image
  return api;
})();
