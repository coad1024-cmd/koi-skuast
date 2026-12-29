/* The rotatable growing tree.
 *
 * Same mechanics as a growing behaviour tree rendered in 2D canvas: every node
 * holds (angle, pitch, radius); projectSph applies yaw and pitch and a weak
 * perspective divide; draw order is z-sorted so provider clouds behind the
 * branches are drawn first, branches far-to-near, clouds in front last.
 *
 * Written for this project. No charting or 3D library.
 */

const TAU = Math.PI * 2;

/* One shape per evidence kind, so a patent never reads as a person.
   Shapes carry meaning: closed solids are assets the university owns, open
   rings are money, the cross is a human being. */
export const GLYPH = {
  patent:         { shape: 'square',   tone: 'ink',    label: 'Patent' },
  publication:    { shape: 'dot',      tone: 'mute',   label: 'Publication' },
  technology:     { shape: 'triangle', tone: 'ink',    label: 'Technology (TRL)' },
  startup:        { shape: 'star',     tone: 'accent', label: 'Startup' },
  staff:          { shape: 'cross',    tone: 'accent', label: 'Named person' },
  station:        { shape: 'diamond',  tone: 'ink',    label: 'Station / centre' },
  grant:          { shape: 'ring',     tone: 'warn',   label: 'Programme' },
  funded_project: { shape: 'ring',     tone: 'warn',   label: 'Funded project' },
  // the ecosystem axis: money you can still apply for, the commercial chain,
  // and the institutions that govern it
  funding_programme: { shape: 'ring', tone: 'accent', label: 'Funding programme' },
  enterprise:        { shape: 'hex',  tone: 'mute',   label: 'Enterprise' },
  department:        { shape: 'bar',  tone: 'ink',    label: 'Government body' },
  institution_group: { shape: 'hex',  tone: 'accent', label: 'Institutional network' },
};

function drawGlyph(ctx, x, y, r, shape, col, filled) {
  ctx.beginPath();
  if (shape === 'square') {
    ctx.rect(x - r, y - r, r * 2, r * 2);
  } else if (shape === 'triangle') {
    ctx.moveTo(x, y - r * 1.2);
    ctx.lineTo(x + r * 1.1, y + r * 0.85);
    ctx.lineTo(x - r * 1.1, y + r * 0.85);
    ctx.closePath();
  } else if (shape === 'diamond') {
    ctx.moveTo(x, y - r * 1.3); ctx.lineTo(x + r * 1.1, y);
    ctx.lineTo(x, y + r * 1.3); ctx.lineTo(x - r * 1.1, y);
    ctx.closePath();
  } else if (shape === 'star') {
    for (let i = 0; i < 10; i++) {
      const a = -Math.PI / 2 + i * Math.PI / 5;
      const rr = i % 2 ? r * 0.5 : r * 1.35;
      const px = x + Math.cos(a) * rr, py = y + Math.sin(a) * rr;
      i ? ctx.lineTo(px, py) : ctx.moveTo(px, py);
    }
    ctx.closePath();
  } else if (shape === 'cross') {
    const w = r * 0.42;
    ctx.rect(x - w, y - r * 1.25, w * 2, r * 2.5);
    ctx.rect(x - r * 1.25, y - w, r * 2.5, w * 2);
  } else if (shape === 'hex') {
    for (let i = 0; i < 6; i++) {
      const a = Math.PI / 6 + i * Math.PI / 3;
      const px = x + Math.cos(a) * r * 1.2, py = y + Math.sin(a) * r * 1.2;
      i ? ctx.lineTo(px, py) : ctx.moveTo(px, py);
    }
    ctx.closePath();
  } else if (shape === 'bar') {
    ctx.rect(x - r * 1.5, y - r * 0.62, r * 3, r * 1.24);
  } else if (shape === 'ring') {
    ctx.arc(x, y, r * 1.1, 0, TAU);
    ctx.strokeStyle = col; ctx.lineWidth = Math.max(1, r * 0.55);
    ctx.stroke();
    return;
  } else {
    ctx.arc(x, y, r, 0, TAU);
  }
  if (filled === false) {
    ctx.strokeStyle = col; ctx.lineWidth = 1.2; ctx.stroke();
  } else {
    ctx.fillStyle = col; ctx.fill();
  }
}

export class Tree {
  constructor(canvas) {
    this.cv = canvas;
    this.ctx = canvas.getContext('2d');
    this.yaw = 0.6;
    this.pitch = 0.22;
    this.zoom = 1;
    this.spin = 0.055;          // idle drift, radians/sec
    this.drag = null;
    this.vis = new Map();       // key -> visual node
    this.nodes = new Map();     // key -> model node
    this.leaves = {};
    this.focus = null;
    this.hover = null;
    this.onPick = () => {};
    this.onHover = () => {};
    this.hidden = new Set();   // evidence kinds switched off in the legend
    this.hiddenAxes = new Set(); // axes switched off in #layer-controls
    this.compact = false;      // hide individual depth-4 item leaves when true
    this.born = new Map();      // key -> time it first appeared
    this.t = 0;
    this._bind();
    this.resize();
  }

  _bind() {
    const c = this.cv;
    const pos = e => {
      const r = c.getBoundingClientRect();
      const p = e.touches ? e.touches[0] : e;
      return { x: p.clientX - r.left, y: p.clientY - r.top };
    };
    const down = e => {
      this.drag = { ...pos(e), yaw: this.yaw, pitch: this.pitch, moved: 0 };
    };
    const move = e => {
      const p = pos(e);
      const was = this.hover;
      this.hover = this.pick(p.x, p.y);
      if (this.hover !== was || this.hover) {
        this.onHover(this.hover, p.x, p.y, this.nodes.get(this.hover));
      }
      c.style.cursor = this.hover ? 'pointer' : (this.drag ? 'grabbing' : 'grab');
      if (!this.drag) return;
      const dx = p.x - this.drag.x, dy = p.y - this.drag.y;
      this.drag.moved += Math.abs(dx) + Math.abs(dy);
      this.yaw = this.drag.yaw + dx * 0.006;
      this.pitch = Math.max(-0.65, Math.min(0.65, this.drag.pitch - dy * 0.004));
      if (e.cancelable) e.preventDefault();
    };
    const up = e => {
      if (this.drag && this.drag.moved < 6) {
        const p = pos(e.changedTouches ? { touches: e.changedTouches } : e);
        const hit = this.pick(p.x, p.y);
        if (hit) { this.focus = hit; this.onPick(hit); }
      }
      this.drag = null;
    };
    c.addEventListener('pointerdown', down);
    window.addEventListener('pointermove', move);
    window.addEventListener('pointerup', up);
    c.addEventListener('pointerleave', () => { this.hover = null; });
    c.addEventListener('wheel', e => {
      e.preventDefault();
      this.setZoom(this.zoom * Math.exp(-e.deltaY * 0.001));
    }, { passive: false });
    window.addEventListener('resize', () => this.resize());
    if (window.ResizeObserver) new ResizeObserver(() => this.resize()).observe(c);
  }

  setZoom(value) {
    this.zoom = Math.max(0.35, Math.min(4, value));
    if (this.onZoom) this.onZoom(this.zoom);
  }

  resize() {
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    const r = this.cv.getBoundingClientRect();
    this.cw = r.width; this.ch = r.height;
    this.cv.width = Math.round(r.width * dpr);
    this.cv.height = Math.round(r.height * dpr);
    this.ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  /* --- projection ---------------------------------------------------- */

  project(X, Y, Z, out) {
    const cy = Math.cos(this.yaw), sy = Math.sin(this.yaw);
    const cp = Math.cos(this.pitch), sp = Math.sin(this.pitch);
    const x1 = X * cy - Z * sy, z1 = X * sy + Z * cy;
    const y1 = Y * cp - z1 * sp, z2 = Y * sp + z1 * cp;
    const scale = Math.min(this.cw, this.ch) * 0.42 * this.zoom;
    const persp = 1 / (1 + z2 * 0.28);
    out.x = this.cw / 2 + x1 * scale * persp;
    out.y = this.ch / 2 + y1 * scale * persp;
    out.z = z2;
    out.s = persp;
    return out;
  }

  projectSph(a, p, r, out) {
    const c = Math.cos(p);
    return this.project(r * c * Math.cos(a), r * Math.sin(p), r * c * Math.sin(a), out);
  }

  /* --- layout --------------------------------------------------------- */

  setData(data, now) {
    this.leaves = data.leaves || {};
    const incoming = new Map();
    for (const n of data.nodes) incoming.set(n.key, n);
    for (const [k, n] of incoming) {
      if (!this.born.has(k)) this.born.set(k, now);
      this.nodes.set(k, n);
    }
    for (const k of [...this.nodes.keys()]) {
      if (!incoming.has(k)) { this.nodes.delete(k); this.vis.delete(k); this.born.delete(k); }
    }
    this.layout();
  }

  layout() {
    const kids = new Map();
    for (const n of this.nodes.values()) {
      if (n.parent === null) continue;
      if (!kids.has(n.parent)) kids.set(n.parent, []);
      kids.get(n.parent).push(n.key);
    }
    for (const list of kids.values()) list.sort();

    // A branch leaves its parent heading outward and the children fan inside a
    // cone around that heading, the cone narrowing with depth. Slicing the whole
    // circle at every level instead makes a pie, not a tree.
    const R = [0, 0.42, 0.72, 0.95, 1.16];
    const SPREAD = [TAU, 1.15, 0.72, 0.46];

    const place = (key, a, p) => {
      const n = this.nodes.get(key);
      if (!n) return;
      let v = this.vis.get(key);
      if (!v) {
        const parent = this.vis.get(n.parent);
        v = { key, a: parent ? parent.a : a, p: parent ? parent.p : p,
              r: parent ? parent.r : 0, x: 0, y: 0, z: 0, s: 1,
              h: (hash(key) % 2000) / 1000 - 1, grow: 0 };
        this.vis.set(key, v);
      }
      v.ta = a; v.tp = p; v.tr = R[Math.min(4, n.depth)];
      v.depth = n.depth; v.label = n.label; v.kind = n.kind;

      const ch = kids.get(key) || [];
      if (!ch.length) return;
      const d = Math.min(3, n.depth);
      const spread = SPREAD[d];
      ch.forEach((c, i) => {
        let ca, cp;
        if (n.depth === 0) {
          // the root sends its domains all the way round, and tilts each one a
          // little so the whole thing reads as a sphere rather than a disc
          ca = (i / ch.length) * TAU;
          cp = -0.34 + 0.68 * ((i % 3) / 2);
        } else {
          const t = ch.length === 1 ? 0 : (i / (ch.length - 1)) - 0.5;
          ca = a + t * spread;
          // a small deterministic tilt per child keeps siblings off one plane
          const jitter = ((hash(c) % 1000) / 1000 - 0.5);
          cp = p + t * spread * 0.45 + jitter * 0.12;
        }
        cp = Math.max(-0.72, Math.min(0.72, cp));
        place(c, ca, cp);
      });
    };
    place('', 0, 0);
  }

  animate(dt) {
    this.t += dt;
    if (!this.drag) this.yaw += this.spin * dt;
    const k = 1 - Math.exp(-dt * 3.2);
    const o = { x: 0, y: 0, z: 0, s: 1 };
    for (const v of this.vis.values()) {
      if (v.ta === undefined) continue;
      v.a += Math.atan2(Math.sin(v.ta - v.a), Math.cos(v.ta - v.a)) * k;
      v.p += (v.tp - v.p) * k;
      v.r += (v.tr - v.r) * k;
      v.grow = Math.min(1, v.grow + dt * 1.6);
      this.projectSph(v.a, v.p, v.r, o);
      v.x = o.x; v.y = o.y; v.z = o.z; v.s = o.s;
    }
  }

  /* --- provider cloud -------------------------------------------------- */

  cloud(key) {
    // Items are nodes on the tree in their own right, so there is no synthetic
    // haze to scatter around a leaf. Kept as a hook for counted-but-unnamed data.
    const leaf = this.leaves[key];
    if (!leaf || !leaf.providers) return null;
    let g = this._clouds && this._clouds.get(key);
    if (!g) {
      const named = leaf.providers ? leaf.providers.length : 0;
      // an unnamed count still shows as a haze, capped so one district with 124
      // nurseries does not swamp the frame
      const ghost = leaf.counted ? Math.min(48, Math.round(leaf.counted.count)) : 0;
      const n = named + ghost;
      const rnd = mulberry(hash('cloud:' + key));
      const pts = new Float32Array(n * 3);
      for (let i = 0; i < n; i++) {
        const top = i < Math.min(3, named);
        const spread = top ? 0.035 : 0.085;
        const m = spread * Math.sqrt(-2 * Math.log(Math.max(1e-6, rnd())));
        const th = rnd() * TAU;
        pts[i * 3] = m * Math.cos(th);
        pts[i * 3 + 1] = m * Math.sin(th) * 0.8;
        pts[i * 3 + 2] = top ? 0.05 + rnd() * 0.04 : 0.07 + rnd() * 0.14;
      }
      g = { n, named, ghost, pts };
      (this._clouds || (this._clouds = new Map())).set(key, g);
    }
    return g;
  }

  cloudPoint(v, g, i, out) {
    const cl = 1 / Math.max(0.35, Math.cos(v.p)), j = i * 3;
    return this.projectSph(v.a + g.pts[j] * cl, v.p + g.pts[j + 1],
                           v.r + g.pts[j + 2] * v.grow, out);
  }

  /* --- picking ---------------------------------------------------------- */

  axisOf(key) {
    if (!key) return null;
    const top = key.split('\u203a')[0];
    if (top === 'institutions') return 'institutions';
    if (top === 'funding' || top === 'market') return 'funding_market';
    return 'research';
  }

  isNodeVisible(n) {
    if (!n) return false;
    if (n.ekind && this.hidden.has(n.ekind)) return false;
    if (this.compact && n.kind === 'item') return false;
    const ax = this.axisOf(n.key);
    if (ax && this.hiddenAxes.has(ax)) return false;
    return true;
  }

  pick(x, y) {
    let best = null, bd = 16 * 16;
    for (const v of this.vis.values()) {
      if (!v.depth) continue;
      const nn = this.nodes.get(v.key);
      if (!this.isNodeVisible(nn)) continue;
      const dx = v.x - x, dy = v.y - y, d = dx * dx + dy * dy;
      if (d < bd) { bd = d; best = v.key; }
    }
    return best;
  }

  /* --- drawing ----------------------------------------------------------- */

  draw(theme) {
    const ctx = this.ctx;
    ctx.clearRect(0, 0, this.cw, this.ch);
    const ink = theme.ink, faint = theme.faint, accent = theme.accent,
          warn = theme.warn;

    const near = new Set();
    const sel = this.focus || this.hover;
    if (sel) {
      let k = sel;
      while (k !== undefined && k !== null) {
        near.add(k);
        const n = this.nodes.get(k);
        k = n ? n.parent : null;
        if (k === '') { near.add(''); break; }
      }
    }

    const order = [...this.vis.values()].sort((a, b) => b.z - a.z);
    const o = { x: 0, y: 0, z: 0, s: 1 };

    // provider clouds behind
    for (const v of order) {
      if (v.z <= 0) continue;
      this._cloud(v, o, theme, near, sel);
    }
    // edges
    for (const v of order) {
      const n = this.nodes.get(v.key);
      if (!n || (!n.parent && n.parent !== '')) continue;
      if (!v.depth) continue;
      const pv = this.vis.get(n.parent);
      if (!pv) continue;
      const pn = this.nodes.get(n.parent);
      if (!this.isNodeVisible(n) || (pn && pn.depth > 0 && !this.isNodeVisible(pn))) continue;
      const on = sel && (near.has(v.key) || this._under(sel, v.key));
      ctx.strokeStyle = on ? accent : faint;
      ctx.lineWidth = on ? 1.6 : 0.9;
      ctx.globalAlpha = on ? 1 : (sel ? 0.22 : 0.5);
      ctx.beginPath();
      const steps = 10;
      for (let i = 0; i <= steps; i++) {
        const t = i / steps;
        const a = pv.a + Math.atan2(Math.sin(v.a - pv.a), Math.cos(v.a - pv.a)) * ease(t)
                  + 0.04 * v.h * Math.sin(Math.PI * t);
        const p = pv.p + (v.p - pv.p) * ease(t);
        const r = pv.r + (v.r - pv.r) * t * v.grow;
        this.projectSph(a, p, r, o);
        i ? ctx.lineTo(o.x, o.y) : ctx.moveTo(o.x, o.y);
      }
      ctx.stroke();
    }
    ctx.globalAlpha = 1;
    // clouds in front
    for (const v of order) {
      if (v.z > 0) continue;
      this._cloud(v, o, theme, near, sel);
    }
    // nodes
    for (const v of order) {
      const n = this.nodes.get(v.key);
      if (!this.isNodeVisible(n)) continue;
      const dim = sel && !near.has(v.key) && !this._under(sel, v.key);
      ctx.globalAlpha = dim ? 0.22 : 1;
      const rad = [7.5, 5, 3.8, 2.6, 3.1][Math.min(4, v.depth)] * v.s * v.grow;
      let col = ink, shape = 'dot', filled = true;

      if (n.kind === 'root') {
        col = ink; shape = 'dot';
      } else if (n.kind === 'discipline' || n.kind === 'sector') {
        col = ink; shape = 'dot';
      } else if (n.kind === 'line') {
        // the research line carries the verdict, so it keeps the outcome colour
        col = (n.outcome === 'gap' || n.outcome === 'dark') ? warn
            : n.outcome === 'answered' ? accent : theme.mute;
        shape = 'dot';
        filled = n.outcome !== 'no-funder-on-record';
      } else {
        const g = GLYPH[n.ekind] || { shape: 'dot', tone: 'mute' };
        shape = g.shape;
        col = g.tone === 'accent' ? accent : g.tone === 'warn' ? warn
            : g.tone === 'ink' ? ink : theme.mute;
        if (n.kind === 'kind') filled = false;   // the branch, not the item
      }
      drawGlyph(ctx, v.x, v.y, Math.max(0.7, rad), shape, col, filled);

      if (v.key === sel) {
        ctx.beginPath();
        ctx.arc(v.x, v.y, rad + 6, 0, TAU);
        ctx.strokeStyle = accent; ctx.lineWidth = 1.3; ctx.stroke();
      }
    }
    ctx.globalAlpha = 1;
    this._labels(theme, near, sel);
  }

  _cloud(v, o, theme, near, sel) {
    if (!this.isNodeVisible(this.nodes.get(v.key))) return;
    const g = this.cloud(v.key);
    if (!g || !g.n) return;
    const ctx = this.ctx;
    const dim = sel && !near.has(v.key);
    for (let i = 0; i < g.n; i++) {
      this.cloudPoint(v, g, i, o);
      const named = i < g.named;
      ctx.globalAlpha = (dim ? 0.12 : (named ? 0.95 : 0.3)) * Math.min(1, v.grow);
      ctx.beginPath();
      ctx.arc(o.x, o.y, Math.max(0.5, (named ? 2.2 : 1.3) * o.s), 0, TAU);
      ctx.fillStyle = named ? theme.accent : theme.faint;
      ctx.fill();
    }
    ctx.globalAlpha = 1;
  }

  _under(sel, key) {
    let k = key;
    let guard = 0;
    while (k && guard++ < 8) {
      if (k === sel) return true;
      const n = this.nodes.get(k);
      k = n ? n.parent : null;
    }
    return false;
  }

  _labels(theme, near, sel) {
    const ctx = this.ctx;
    const boxes = [];
    const cand = [...this.vis.values()]
      .filter(v => {
        const n = this.nodes.get(v.key);
        return v.depth > 0 && this.isNodeVisible(n);
      })
      .map(v => {
        let pri = 0;
        if (v.depth === 1) pri = 90;
        else if (v.key === sel) pri = 100;
        else if (near.has(v.key)) pri = 80;
        else if (v.depth === 2) pri = 55;
        else if (v.depth === 3) pri = 38;
        // individual patents and papers only caption when their branch is held;
        // drawn always, they bury the disciplines under their own titles
        else pri = 10;
        return { v, pri: pri + v.z * 4 };
      })
      .sort((a, b) => b.pri - a.pri);

    ctx.font = '11.5px "Instrument Sans", system-ui, sans-serif';
    ctx.textBaseline = 'middle';
    let drawn = 0;
    for (const { v, pri } of cand) {
      if (drawn > 26 || pri < 24) break;
      const text = v.label;
      const w = ctx.measureText(text).width;
      const bx = v.x + 8, by = v.y - 6, bw = w + 6, bh = 13;
      if (bx + bw > this.cw || bx < 0 || by < 0 || by + bh > this.ch) continue;
      let clash = false;
      for (const b of boxes) {
        if (bx < b.x + b.w && bx + bw > b.x && by < b.y + b.h && by + bh > b.y) {
          clash = true; break;
        }
      }
      if (clash) continue;
      boxes.push({ x: bx, y: by, w: bw, h: bh });
      const on = v.key === sel || near.has(v.key);
      ctx.globalAlpha = on ? 1 : (sel ? 0.4 : 0.82);
      ctx.fillStyle = on ? theme.ink : theme.mute;
      ctx.fillText(text, bx, v.y);
      drawn++;
    }
    ctx.globalAlpha = 1;
  }
}

function ease(t) { return t * t * (3 - 2 * t); }

export function hash(s) {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); }
  return h >>> 0;
}

function mulberry(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
