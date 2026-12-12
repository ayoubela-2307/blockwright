// The 3D view: chunks of blocks, textures, camera, picking and highlights. No library.
"use strict";

const SIDES = ["up", "down", "north", "south", "east", "west"];
const NORMAL = [[0, 1, 0], [0, -1, 0], [0, 0, -1], [0, 0, 1], [1, 0, 0], [-1, 0, 0]];
const OPPOSITE = [1, 0, 3, 2, 5, 4];
const LIGHT = [1, 0.5, 0.8, 0.8, 0.6, 0.6];
const AO = [0.52, 0.68, 0.84, 1];
const SIZE = 16;                              // blocks per chunk side
const FOV = 60 * Math.PI / 180;

const BLOCK_VS = `#version 300 es
layout(location=0) in vec3 p; layout(location=1) in vec3 t; layout(location=2) in vec4 c;
uniform mat4 m; out vec3 vt; out vec4 vc;
void main() { gl_Position = m * vec4(p, 1.0); vt = t; vc = c; }`;
const BLOCK_FS = `#version 300 es
precision highp float; precision highp sampler2DArray;
in vec3 vt; in vec4 vc; uniform sampler2DArray s; uniform float cutoff; out vec4 o;
void main() {
  vec4 x = texture(s, vt);
  if (x.a < cutoff) discard;
  float a = cutoff > 0.1 ? 1.0 : x.a;
  o = vec4(x.rgb * vc.rgb * vc.a * a, a);
}`;
const MARK_VS = `#version 300 es
layout(location=0) in vec3 p; layout(location=1) in vec2 t;
uniform mat4 m; out vec2 vt;
void main() { gl_Position = m * vec4(p, 1.0); gl_Position.z -= 0.0002 * gl_Position.w; vt = t; }`;
const MARK_FS = `#version 300 es
precision highp float;
in vec2 vt; uniform vec4 color; uniform vec2 alpha; out vec4 o;
void main() {
  vec2 e = min(vt, 1.0 - vt) / max(fwidth(vt), vec2(1e-5));
  float a = min(e.x, e.y) < 1.6 ? alpha.x : alpha.y;
  o = vec4(color.rgb * a, a);
}`;
const LINE_FS = `#version 300 es
precision highp float; in vec2 vt; uniform vec4 color; out vec4 o;
void main() { float a = color.a * vt.x; o = vec4(color.rgb * a, a); }`;

const key = (x, y, z) => (x + 32768) * 4294967296 + (y + 32768) * 65536 + (z + 32768);

class Scene {
  constructor(canvas) {
    this.canvas = canvas;
    const gl = this.gl = canvas.getContext("webgl2", {antialias: true, alpha: true, premultipliedAlpha: true});
    if (!gl) throw new Error("webgl2");
    this.block = this.program(BLOCK_VS, BLOCK_FS);
    this.mark = this.program(MARK_VS, MARK_FS);
    this.line = this.program(MARK_VS, LINE_FS);
    gl.enable(gl.DEPTH_TEST);
    gl.depthFunc(gl.LEQUAL);
    gl.enable(gl.CULL_FACE);
    gl.frontFace(gl.CW);
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    this.yaw = -0.75; this.pitch = 0.5; this.dist = 40; this.target = [0, 0, 0];
    this.cut = Infinity;
    this.keys = new Set();
    this.speed = [0, 0, 0];                   // forward, right, up, in blocks per second
    this.marks = new Map();                   // name -> {buffer, count, color, born, life}
    this.onclick = this.onhover = () => {};
    this.reset();
    this.listen();
    new ResizeObserver(() => this.draw()).observe(canvas);
  }

  program(vs, fs) {
    const gl = this.gl, p = gl.createProgram();
    for (const [type, text] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) {
      const s = gl.createShader(type);
      gl.shaderSource(s, text);
      gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
      gl.attachShader(p, s);
    }
    gl.linkProgram(p);
    const out = {p};
    for (let i = 0; i < gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i++) {
      const name = gl.getActiveUniform(p, i).name;
      out[name] = gl.getUniformLocation(p, name);
    }
    return out;
  }

  reset() {
    for (const c of this.chunks?.values() ?? []) this.free(c);
    this.chunks = new Map();                  // key -> {at, cells: Uint16Array, used, mesh}
    this.stale = new Set();
    this.states = []; this.models = []; this.textures = [];
    this.lo = [0, 0, 0]; this.hi = [0, 0, 0];
    for (const n of [...this.marks.keys()]) this.setMark(n, null);
  }

  // --- blocks ------------------------------------------------------------------------------
  load(state) {
    this.reset();
    this.define({states: state.states.map((s, i) => [i, s, state.models[i]]), textures: state.textures.map((t, i) => [i, t])});
    const raw = Uint8Array.from(atob(state.blocks), c => c.charCodeAt(0));
    const v = new Int32Array(raw.buffer);
    for (let i = 0; i < v.length; i += 4) this.put(v[i], v[i + 1], v[i + 2], v[i + 3]);
    [this.lo, this.hi] = state.box;
    this.grid();
    this.home();
  }

  define({states, textures}) {
    if (textures.length) {
      for (const [i, t] of textures) {
        if (t.px) continue;
        t.px = Uint8Array.from(atob(t.rgba), c => c.charCodeAt(0));
        t.rgba = null;
        this.textures[i] = t;
      }
      this.upload(textures.map(([i]) => i));
    }
    for (const [i, name, model] of states) { this.states[i] = name; this.models[i] = this.prepare(model); }
  }

  prepare(m) {                                // the box a click touches
    let lo = [1, 1, 1], hi = [0, 0, 0];
    for (const q of m.q) for (let i = 0; i < 12; i++) {
      lo[i % 3] = Math.min(lo[i % 3], Math.max(0, q[0][i]));
      hi[i % 3] = Math.max(hi[i % 3], Math.min(1, q[0][i]));
    }
    if (!m.q.length) { lo = [0, 0, 0]; hi = [1, 1, 1]; }
    for (let i = 0; i < 3; i++) if (hi[i] - lo[i] < 0.14) { lo[i] = Math.max(0, lo[i] - 0.07); hi[i] = Math.min(1, hi[i] + 0.07); }
    m.lo = lo; m.hi = hi;
    return m;
  }

  upload(which) {
    const gl = this.gl;
    const want = Math.min(64, 2 ** Math.ceil(Math.log2(Math.max(16, ...this.textures.map(t => t?.size ?? 1)))));
    const max = gl.getParameter(gl.MAX_ARRAY_TEXTURE_LAYERS);
    if (!this.array || want > this.texSize || this.textures.length > this.layers) {
      if (this.array) gl.deleteTexture(this.array);
      this.array = gl.createTexture();
      this.texSize = want;
      this.layers = Math.min(max, Math.max(64, 2 ** Math.ceil(Math.log2(this.textures.length + 1))));
      gl.bindTexture(gl.TEXTURE_2D_ARRAY, this.array);
      gl.texStorage3D(gl.TEXTURE_2D_ARRAY, Math.log2(want) + 1, gl.RGBA8, want, want, this.layers);
      gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
      gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MIN_FILTER, gl.NEAREST_MIPMAP_LINEAR);
      gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MAX_LEVEL, 4);
      which = this.textures.map((_, i) => i);
    }
    gl.bindTexture(gl.TEXTURE_2D_ARRAY, this.array);
    const n = this.texSize, out = new Uint8Array(n * n * 4);
    for (const i of which) {
      const t = this.textures[i];
      if (!t || i >= this.layers) continue;
      for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
        const from = (Math.floor(y * t.size / n) * t.size + Math.floor(x * t.size / n)) * 4, to = (y * n + x) * 4;
        out[to] = t.px[from]; out[to + 1] = t.px[from + 1]; out[to + 2] = t.px[from + 2]; out[to + 3] = t.px[from + 3];
      }
      gl.texSubImage3D(gl.TEXTURE_2D_ARRAY, 0, 0, 0, i, n, n, 1, gl.RGBA, gl.UNSIGNED_BYTE, out);
    }
    gl.generateMipmap(gl.TEXTURE_2D_ARRAY);
  }

  chunk(x, y, z, make) {
    const cx = x >> 4, cy = y >> 4, cz = z >> 4, k = key(cx, cy, cz);
    let c = this.chunks.get(k);
    if (!c && make) this.chunks.set(k, c = {at: [cx * SIZE, cy * SIZE, cz * SIZE], cells: new Uint16Array(SIZE ** 3), used: 0});
    return c;
  }

  get(x, y, z) {
    const c = this.chunk(x, y, z);
    return c ? c.cells[(x & 15) | (y & 15) << 4 | (z & 15) << 8] : 0;
  }

  put(x, y, z, i) {
    const c = this.chunk(x, y, z, true), at = (x & 15) | (y & 15) << 4 | (z & 15) << 8;
    c.used += (i ? 1 : 0) - (c.cells[at] ? 1 : 0);
    c.cells[at] = i;
    this.stale.add(c);
    if ((x & 15) === 0) this.touch(x - 1, y, z); else if ((x & 15) === 15) this.touch(x + 1, y, z);
    if ((y & 15) === 0) this.touch(x, y - 1, z); else if ((y & 15) === 15) this.touch(x, y + 1, z);
    if ((z & 15) === 0) this.touch(x, y, z - 1); else if ((z & 15) === 15) this.touch(x, y, z + 1);
  }

  touch(x, y, z) { const c = this.chunk(x, y, z); if (c) this.stale.add(c); }

  edit(flat, defs) {
    this.define(defs);
    for (let i = 0; i < flat.length; i += 4) {
      this.put(flat[i], flat[i + 1], flat[i + 2], flat[i + 3]);
      if (flat[i + 3]) for (let a = 0; a < 3; a++) {
        this.lo[a] = Math.min(this.lo[a], flat[i + a]);
        this.hi[a] = Math.max(this.hi[a], flat[i + a]);
      }
    }
    this.draw();
  }

  setCut(y) {
    const old = this.cut;
    this.cut = y;
    const a = Math.min(old, y), b = Math.max(old, y);
    for (const c of this.chunks.values()) if (c.at[1] <= b + 1 && c.at[1] + SIZE >= a - 1) this.stale.add(c);
    this.draw();
  }

  free(c) {
    const gl = this.gl;
    for (const m of c.mesh ?? []) if (m) { gl.deleteVertexArray(m.vao); gl.deleteBuffer(m.vbo); gl.deleteBuffer(m.ibo); }
    c.mesh = null;
  }

  build(c) {
    this.free(c);
    if (!c.used) return;
    const out = [{v: [], n: 0, i: []}, {v: [], n: 0, i: []}], [ox, oy, oz] = c.at, cut = this.cut;
    const seen = (x, y, z) => y > cut ? 0 : this.get(x, y, z);
    const full = (x, y, z) => this.models[seen(x, y, z)].solid === 63 ? 1 : 0;
    const color = new Uint8Array(4), word = new Uint32Array(color.buffer);
    for (let i = 0; i < c.cells.length; i++) {
      const id = c.cells[i];
      if (!id) continue;
      const x = ox + (i & 15), y = oy + (i >> 4 & 15), z = oz + (i >> 8);
      if (y > cut) continue;
      const m = this.models[id];
      const drop = m.fluid && this.models[seen(x, y + 1, z)].join !== m.join;
      for (const [pos, uv, tex, tint, face, cull] of m.q) {
        let ao = null;
        if (cull >= 0) {
          const n = NORMAL[cull], other = this.models[seen(x + n[0], y + n[1], z + n[2])];
          if (other.solid >> OPPOSITE[cull] & 1 && !(drop && cull === 0)) continue;
          if (m.join && other.join === m.join) continue;
          if (m.solid === 63) ao = this.shadow(x + n[0], y + n[1], z + n[2], cull, pos, full);
        }
        const o = out[this.textures[tex].soft ? 1 : 0];
        color[0] = tint[0]; color[1] = tint[1]; color[2] = tint[2];
        for (let k = 0; k < 4; k++) {
          let py = pos[k * 3 + 1];
          if (drop && py > 0.99) py = 0.875;
          color[3] = 255 * LIGHT[face] * (ao ? ao[k] : 1);
          o.v.push(x + pos[k * 3], y + py, z + pos[k * 3 + 2], uv[k * 2], uv[k * 2 + 1], tex, word[0]);
        }
        const n = o.n;
        if (ao && ao[0] + ao[2] < ao[1] + ao[3]) o.i.push(n + 1, n + 2, n + 3, n + 1, n + 3, n);
        else o.i.push(n, n + 1, n + 2, n, n + 2, n + 3);
        o.n += 4;
      }
    }
    c.mesh = out.map(o => o.n ? this.mesh(o) : null);
  }

  shadow(x, y, z, side, pos, full) {
    const axis = side < 2 ? 1 : side < 4 ? 2 : 0, u = (axis + 1) % 3, v = (axis + 2) % 3, out = [];
    for (let k = 0; k < 4; k++) {
      const a = [0, 0, 0], b = [0, 0, 0];
      a[u] = pos[k * 3 + u] > 0.5 ? 1 : -1;
      b[v] = pos[k * 3 + v] > 0.5 ? 1 : -1;
      const s = full(x + a[0], y + a[1], z + a[2]), t = full(x + b[0], y + b[1], z + b[2]);
      out.push(AO[s && t ? 0 : 3 - s - t - full(x + a[0] + b[0], y + a[1] + b[1], z + a[2] + b[2])]);
    }
    return out;
  }

  mesh({v, n, i}) {
    const gl = this.gl, data = new ArrayBuffer(n * 28), f = new Float32Array(data), w = new Uint32Array(data);
    for (let k = 0; k < v.length; k++) if (k % 7 === 6) w[k] = v[k]; else f[k] = v[k];
    const vao = gl.createVertexArray(), vbo = gl.createBuffer(), ibo = gl.createBuffer();
    gl.bindVertexArray(vao);
    gl.bindBuffer(gl.ARRAY_BUFFER, vbo);
    gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 28, 0);
    gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 28, 12);
    gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 4, gl.UNSIGNED_BYTE, true, 28, 24);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ibo);
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint32Array(i), gl.STATIC_DRAW);
    gl.bindVertexArray(null);
    return {vao, vbo, ibo, count: i.length};
  }

  // --- highlights --------------------------------------------------------------------------
  /** Draw a skin around cells [[x, y, z], ...]; `life` in ms makes it fade away. */
  setMark(name, cells, color, {life = 0, boxes = null} = {}) {
    const gl = this.gl, old = this.marks.get(name);
    if (old) { gl.deleteBuffer(old.buffer); gl.deleteVertexArray(old.vao); this.marks.delete(name); }
    if (cells?.length) {
      const set = new Set(cells.map(c => key(...c))), v = [], g = 0.006;
      cells.forEach(([x, y, z], i) => {
        const [lo, hi] = boxes ? boxes[i] : [[0, 0, 0], [1, 1, 1]];
        for (let s = 0; s < 6; s++) {
          const n = NORMAL[s];
          if (!boxes && set.has(key(x + n[0], y + n[1], z + n[2]))) continue;
          const a = s < 2 ? 1 : s < 4 ? 2 : 0, u = (a + 1) % 3, w = (a + 2) % 3, at = [x, y, z];
          const flat = n[a] > 0 ? hi[a] + g : lo[a] - g, quad = [];
          for (const [p, q] of [[0, 0], [1, 0], [1, 1], [0, 1]]) {
            const c = [0, 0, 0];
            c[a] = at[a] + flat;
            c[u] = at[u] + (p ? hi[u] + (boxes ? g : 0) : lo[u] - (boxes ? g : 0));
            c[w] = at[w] + (q ? hi[w] + (boxes ? g : 0) : lo[w] - (boxes ? g : 0));
            quad.push([...c, p, q]);
          }
          for (const k of [0, 1, 2, 0, 2, 3]) v.push(...quad[k]);
        }
      });
      this.marks.set(name, {...this.plain(v), color, born: performance.now(), life});
    }
    this.draw();
  }

  plain(v) {
    const gl = this.gl, vao = gl.createVertexArray(), buffer = gl.createBuffer();
    gl.bindVertexArray(vao);
    gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(v), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 20, 0);
    gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 2, gl.FLOAT, false, 20, 12);
    gl.bindVertexArray(null);
    return {vao, buffer, count: v.length / 5};
  }

  grid() {
    const v = [], y = this.lo[1], m = 8;
    const [x0, x1, z0, z1] = [this.lo[0] - m, this.hi[0] + 1 + m, this.lo[2] - m, this.hi[2] + 1 + m];
    for (let x = x0; x <= x1; x++) v.push(x, y, z0, x & 15 ? 0.45 : 1, 0, x, y, z1, x & 15 ? 0.45 : 1, 0);
    for (let z = z0; z <= z1; z++) v.push(x0, y, z, z & 15 ? 0.45 : 1, 0, x1, y, z, z & 15 ? 0.45 : 1, 0);
    if (this.ground) { this.gl.deleteBuffer(this.ground.buffer); this.gl.deleteVertexArray(this.ground.vao); }
    this.ground = {...this.plain(v), y, x0, x1, z0, z1};
  }

  // --- camera ------------------------------------------------------------------------------
  home() {
    const s = [0, 1, 2].map(i => this.hi[i] - this.lo[i] + 1);
    this.target = [0, 1, 2].map(i => this.lo[i] + s[i] / 2);
    const narrow = Math.max(1, this.canvas.clientHeight / Math.max(1, this.canvas.clientWidth));
    this.dist = Math.hypot(...s) * 0.78 * narrow + 3;
    this.yaw = -0.75; this.pitch = 0.5;
    this.draw();
  }

  focus(cells) {
    const lo = [0, 1, 2].map(i => Math.min(...cells.map(c => c[i]))), hi = [0, 1, 2].map(i => Math.max(...cells.map(c => c[i])));
    this.target = lo.map((v, i) => (v + hi[i] + 1) / 2);
    this.dist = Math.max(6, Math.hypot(...lo.map((v, i) => hi[i] - v + 1)) * 1.6);
    this.draw();
  }

  basis() {
    const cy = Math.cos(this.yaw), sy = Math.sin(this.yaw), cp = Math.cos(this.pitch), sp = Math.sin(this.pitch);
    const f = [sy * cp, -sp, -cy * cp];  // where the camera looks
    const r = [cy, 0, sy], u = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]];
    return {f, r, u, eye: this.target.map((t, i) => t - f[i] * this.dist)};
  }

  looking() {
    const {f} = this.basis();
    return Math.abs(f[0]) > Math.abs(f[2]) ? (f[0] > 0 ? "east" : "west") : (f[2] > 0 ? "south" : "north");
  }

  matrix() {
    const {f, r, u, eye} = this.basis(), w = this.canvas.clientWidth || 1, h = this.canvas.clientHeight || 1;
    const t = 1 / Math.tan(FOV / 2), a = t * h / w, near = Math.max(0.04, this.dist * 0.004), far = this.dist * 4 + 1200;
    const A = (far + near) / (near - far), B = 2 * far * near / (near - far), d = v => -(v[0] * eye[0] + v[1] * eye[1] + v[2] * eye[2]);
    const row = (v, k) => [v[0] * k, v[1] * k, v[2] * k, d(v) * k];
    const X = row(r, a), Y = row(u, t), D = row(f, 1);          // D: distance in front of the camera
    const Z = D.map((v, i) => -A * v + (i === 3 ? B : 0));
    return new Float32Array([0, 1, 2, 3].flatMap(i => [X[i], Y[i], Z[i], D[i]]));
  }

  ray(px, py) {
    const {f, r, u, eye} = this.basis(), b = this.canvas.getBoundingClientRect(), t = Math.tan(FOV / 2);
    const x = ((px - b.left) / b.width * 2 - 1) * t * b.width / b.height, y = (1 - (py - b.top) / b.height * 2) * t;
    const d = f.map((v, i) => v + r[i] * x + u[i] * y), n = Math.hypot(...d);
    return [eye, d.map(v => v / n)];
  }

  /** Where a point of the build is on the page: [x, y], or null behind the camera. */
  project(p) {
    const m = this.matrix(), b = this.canvas.getBoundingClientRect();
    const [x, y, , w] = [0, 1, 2, 3].map(r => p[0] * m[r] + p[1] * m[4 + r] + p[2] * m[8 + r] + m[12 + r]);
    return w > 0.05 ? [b.left + (x / w + 1) / 2 * b.width, b.top + (1 - y / w) / 2 * b.height] : null;
  }

  /** How far along axis i, from point p, the pointer is: the place of that line nearest to its ray. */
  along(p, i, px, py) {
    const [o, d] = this.ray(px, py), w = p.map((v, k) => v - o[k]), dot = d[0] * w[0] + d[1] * w[1] + d[2] * w[2];
    const flat = 1 - d[i] * d[i];
    return flat < 1e-4 ? 0 : (d[i] * dot - w[i]) / flat;
  }

  /** What is under the pointer: {pos, face, frac, id} or, on the empty grid, id 0. */
  pick(px, py) {
    const [o, d] = this.ray(px, py), hi = [...this.hi];
    hi[1] = Math.min(hi[1], this.cut);
    let t0 = 0, t1 = Infinity;
    for (let i = 0; i < 3; i++) {
      const a = (this.lo[i] - 1 - o[i]) / d[i], b = (hi[i] + 2 - o[i]) / d[i];
      t0 = Math.max(t0, Math.min(a, b)); t1 = Math.min(t1, Math.max(a, b));
    }
    if (t0 < t1) {
      const p = o.map((v, i) => v + d[i] * (t0 + 1e-4)), c = p.map(Math.floor), step = d.map(Math.sign);
      const next = d.map((v, i) => v ? ((v > 0 ? c[i] + 1 - p[i] : c[i] - p[i]) / v) : Infinity), inc = d.map(v => v ? Math.abs(1 / v) : Infinity);
      for (let t = t0; t < t1 + 2;) {
        const id = c[1] <= this.cut ? this.get(...c) : 0;
        if (id) { const hit = this.touchBox(o, d, c, this.models[id]); if (hit) return {pos: [...c], id, ...hit}; }
        const a = next[0] < next[1] ? (next[0] < next[2] ? 0 : 2) : (next[1] < next[2] ? 1 : 2);
        t = t0 + next[a]; c[a] += step[a]; next[a] += inc[a];
      }
    }
    if (this.ground && d[1] < 0) {
      const t = (this.ground.y - o[1]) / d[1], x = o[0] + d[0] * t, z = o[2] + d[2] * t, g = this.ground;
      if (t > 0 && x >= g.x0 && x < g.x1 && z >= g.z0 && z < g.z1)
        return {pos: [Math.floor(x), g.y - 1, Math.floor(z)], id: 0, face: "up", frac: [x - Math.floor(x), 1, z - Math.floor(z)]};
    }
    return null;
  }

  touchBox(o, d, c, m) {
    let t0 = -Infinity, t1 = Infinity, side = 0;
    for (let i = 0; i < 3; i++) {
      let a = (c[i] + m.lo[i] - o[i]) / d[i], b = (c[i] + m.hi[i] - o[i]) / d[i], s = i === 0 ? 5 : i === 1 ? 1 : 2;
      if (a > b) { [a, b] = [b, a]; s = OPPOSITE[s]; }
      if (a > t0) { t0 = a; side = s; }
      t1 = Math.min(t1, b);
    }
    if (t0 > t1 || t1 < 0) return null;
    return {face: SIDES[side], frac: o.map((v, i) => Math.min(1, Math.max(0, v + d[i] * t0 - c[i])))};
  }

  listen() {
    const el = this.canvas;
    let down = null, last = 0;
    el.addEventListener("contextmenu", e => e.preventDefault());
    el.addEventListener("pointerdown", e => {
      el.focus({preventScroll: true});
      try { el.setPointerCapture(e.pointerId); } catch { /* a pointer already gone */ }
      down = {x: e.clientX, y: e.clientY, sx: e.clientX, sy: e.clientY, button: e.button, moved: false};
      if (e.button === 1) e.preventDefault();
    });
    el.addEventListener("pointermove", e => {
      if (!down) { this.pointer = [e.clientX, e.clientY]; this.hovering = true; this.draw(); return; }
      if (Math.hypot(e.clientX - down.sx, e.clientY - down.sy) > 4) down.moved = true;
      if (!down.moved) return;
      const dx = e.clientX - down.x, dy = e.clientY - down.y;
      down.x = e.clientX; down.y = e.clientY;
      if (down.button === 0) {
        const {eye} = this.basis(), flying = this.speed.some(v => v);
        this.yaw += dx * 0.006;
        this.pitch = Math.max(-1.55, Math.min(1.55, this.pitch + dy * 0.006));
        if (flying) {                          // look around from where you are, as in the game
          const {f} = this.basis();
          this.target = eye.map((v, i) => v + f[i] * this.dist);
        }
      } else {
        const {r, u} = this.basis(), k = this.dist * 2 * Math.tan(FOV / 2) / el.clientHeight;
        this.target = this.target.map((v, i) => v - r[i] * dx * k + u[i] * dy * k);
      }
      this.onhover(null);
      this.draw();
    });
    const up = e => {
      if (down && !down.moved && e.type === "pointerup") {
        const hit = this.pick(e.clientX, e.clientY), now = performance.now();
        if (down.button === 0 && now - last < 300 && e.altKey === false && this.ondouble?.(hit)) last = 0;
        else { last = now; this.onclick(hit, e, down.button); }
      }
      down = null;
    };
    el.addEventListener("pointerup", up);
    el.addEventListener("pointercancel", up);
    el.addEventListener("pointerleave", () => { this.pointer = null; this.onhover(null); this.draw(); });
    el.addEventListener("wheel", e => {
      e.preventDefault();
      const k = Math.exp(Math.max(-60, Math.min(60, e.deltaY * (e.deltaMode ? 30 : 1))) * 0.0025);
      const [, d] = this.ray(e.clientX, e.clientY), {f} = this.basis(), old = this.dist;
      const ahead = d[0] * f[0] + d[1] * f[1] + d[2] * f[2];
      this.dist = Math.max(1.5, Math.min(2000, this.dist * k));
      const go = old - this.dist || (k < 1 ? 0.6 : 0);     // zoom towards the pointer, then walk forward
      this.target = this.target.map((v, i) => v + (d[i] / ahead - f[i]) * (old - this.dist) + (old === this.dist ? f[i] * go : 0));
      this.draw();
    }, {passive: false});
    addEventListener("blur", () => { this.keys.clear(); this.onkeys?.(this.keys); this.draw(); });
  }

  /** Hold or release a movement key (named by its place on a QWERTY keyboard). */
  hold(code, on) {
    if (this.keys.has(code) === on) return;    // a held key repeats
    if (on) this.keys.add(code); else this.keys.delete(code);
    this.onkeys?.(this.keys);
    this.draw();
  }

  /** Move by dt seconds; speed builds up and dies down quickly rather than at once. */
  walk(dt) {
    const k = this.keys, full = Math.max(9, this.dist * 0.65);
    const want = [k.has("KeyW") - k.has("KeyS"), k.has("KeyD") - k.has("KeyA"), k.has("Space") - k.has("ShiftLeft")];
    const size = Math.hypot(...want) || 1, ease = 1 - Math.exp(-dt * 11);
    this.speed = this.speed.map((v, i) => v + (want[i] / size * full - v) * ease);
    if (!k.size && Math.hypot(...this.speed) < full * 0.01) {
      const stopped = this.speed.some(v => v);
      this.speed = [0, 0, 0];
      if (stopped) this.hovering = true;       // look again at what is under the pointer
      return false;
    }
    const {f, r} = this.basis(), n = Math.hypot(f[0], f[2]) || 1, [go, side, up] = this.speed.map(v => v * dt);
    this.target[0] += f[0] / n * go + r[0] * side;
    this.target[2] += f[2] / n * go + r[2] * side;
    this.target[1] += up;
    this.hovering = false;
    if (this.marks.has("hover")) this.onhover(null);
    return true;
  }

  // --- drawing -----------------------------------------------------------------------------
  /** Ask for one picture at the next refresh of the screen. */
  draw() {
    if (this.asked) return;
    this.asked = true;
    const go = now => {
      cancelAnimationFrame(next);
      clearTimeout(late);
      this.asked = false;
      this.frame(now);
    };
    const next = requestAnimationFrame(go);
    const late = setTimeout(() => go(performance.now()), 250);   // a page that is not shown still keeps up
  }

  frame(now = performance.now()) {
    const gl = this.gl, el = this.canvas;
    const dt = this.before === undefined ? 1 / 60 : Math.max(0, Math.min(0.1, (now - this.before) / 1000));
    this.before = now;
    const ratio = Math.min(2, devicePixelRatio || 1), w = Math.round(el.clientWidth * ratio), h = Math.round(el.clientHeight * ratio);
    if (!w || !h) return;
    if (el.width !== w || el.height !== h) { el.width = w; el.height = h; }
    const moving = this.walk(dt);
    if (this.hovering && this.pointer) { this.hovering = false; this.onhover(this.pick(...this.pointer)); }
    for (const c of this.stale) this.build(c);
    this.stale.clear();
    gl.viewport(0, 0, w, h);
    gl.clearColor(0, 0, 0, 0);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    const m = this.matrix(), {eye} = this.basis();
    const shown = [...this.chunks.values()].filter(c => c.mesh && this.inView(m, c.at));
    gl.useProgram(this.block.p);
    gl.uniformMatrix4fv(this.block.m, false, m);
    gl.bindTexture(gl.TEXTURE_2D_ARRAY, this.array);
    gl.uniform1f(this.block.cutoff, 0.35);
    gl.disable(gl.BLEND);
    for (const c of shown) if (c.mesh[0]) this.drawMesh(c.mesh[0]);
    gl.enable(gl.BLEND);
    if (this.ground) {
      gl.useProgram(this.line.p);
      gl.uniformMatrix4fv(this.line.m, false, m);
      gl.uniform4f(this.line.color, 0.1, 0.16, 0.2, 0.3);
      gl.bindVertexArray(this.ground.vao);
      gl.drawArrays(gl.LINES, 0, this.ground.count);
    }
    gl.useProgram(this.block.p);
    gl.uniform1f(this.block.cutoff, 0.02);
    gl.depthMask(false);
    const far = c => Math.hypot(...c.at.map((v, i) => v + 8 - eye[i]));
    for (const c of shown.filter(c => c.mesh[1]).sort((a, b) => far(b) - far(a))) this.drawMesh(c.mesh[1]);
    let fading = false;
    gl.disable(gl.CULL_FACE);
    gl.useProgram(this.mark.p);
    gl.uniformMatrix4fv(this.mark.m, false, m);
    for (const [name, k] of this.marks) {
      const left = k.life ? Math.min(1, 1 - (now - k.born) / k.life) : 1;
      if (left <= 0) { gl.deleteBuffer(k.buffer); gl.deleteVertexArray(k.vao); this.marks.delete(name); continue; }
      fading ||= k.life > 0;
      const see = Math.min(1, left * 2);
      gl.bindVertexArray(k.vao);
      gl.uniform4f(this.mark.color, ...k.color, 1);
      if (name !== "hover") {                  // what walls hide still shows faintly
        gl.disable(gl.DEPTH_TEST);
        gl.uniform2f(this.mark.alpha, 0.16 * see, 0.05 * see);
        gl.drawArrays(gl.TRIANGLES, 0, k.count);
        gl.enable(gl.DEPTH_TEST);
      }
      gl.uniform2f(this.mark.alpha, 0.95 * see, (name === "hover" ? 0.1 : 0.26) * see);
      gl.drawArrays(gl.TRIANGLES, 0, k.count);
    }
    gl.depthMask(true);
    gl.enable(gl.CULL_FACE);
    gl.bindVertexArray(null);
    this.onframe?.();
    if (moving || fading) this.draw(); else this.before = undefined;
  }

  drawMesh(m) {
    this.gl.bindVertexArray(m.vao);
    this.gl.drawElements(this.gl.TRIANGLES, m.count, this.gl.UNSIGNED_INT, 0);
  }

  inView(m, at) {
    const out = [0, 0, 0, 0, 0];
    for (let i = 0; i < 8; i++) {
      const p = [at[0] + (i & 1) * SIZE, at[1] + (i >> 1 & 1) * SIZE, at[2] + (i >> 2) * SIZE, 1];
      const [x, y, , w] = [0, 1, 2, 3].map(r => p.reduce((s, v, c) => s + v * m[c * 4 + r], 0));
      out[0] += x < -w; out[1] += x > w; out[2] += y < -w; out[3] += y > w; out[4] += w < 0;
    }
    return !out.includes(8);
  }

  // --- small pictures of blocks ------------------------------------------------------------
  icon(canvas, model) {
    const n = 48, ctx = canvas.getContext("2d");
    canvas.width = canvas.height = n;
    ctx.imageSmoothingEnabled = false;
    const at = (x, y, z) => [n / 2 + (x - z) * n * 0.43, n * 0.28 + ((x + z) * 0.25 - y * 0.5 + 0.22) * n];
    const quads = model.q.map(q => [q, q[0].reduce((s, v) => s + v, 0)]).sort((a, b) => a[1] - b[1]);
    for (const [[pos, uv, tex, tint, face, cull]] of quads) {
      if (cull === 1 || cull === 2 || cull === 5) continue;
      const p = [0, 1, 2, 3].map(k => at(pos[k * 3], pos[k * 3 + 1], pos[k * 3 + 2])), t = this.paint(tex, tint);
      const s = t.width, u = [0, 1, 3].map(k => [uv[k * 2] * s, uv[k * 2 + 1] * s]), q = [p[0], p[1], p[3]];
      const det = (u[1][0] - u[0][0]) * (u[2][1] - u[0][1]) - (u[2][0] - u[0][0]) * (u[1][1] - u[0][1]);
      if (Math.abs(det) < 1e-6) continue;
      const solve = i => {
        const a = ((q[1][i] - q[0][i]) * (u[2][1] - u[0][1]) - (q[2][i] - q[0][i]) * (u[1][1] - u[0][1])) / det;
        const b = ((q[2][i] - q[0][i]) * (u[1][0] - u[0][0]) - (q[1][i] - q[0][i]) * (u[2][0] - u[0][0])) / det;
        return [a, b, q[0][i] - a * u[0][0] - b * u[0][1]];
      };
      const [a, c, e] = solve(0), [b, d, f] = solve(1);
      ctx.save();
      ctx.beginPath();
      p.forEach(([x, y], k) => k ? ctx.lineTo(x, y) : ctx.moveTo(x, y));
      ctx.closePath();
      ctx.clip();
      ctx.transform(a, b, c, d, e, f);
      ctx.drawImage(t, 0, 0);
      ctx.restore();
      if (cull >= 0 && LIGHT[face] < 1) {
        ctx.save();
        ctx.globalCompositeOperation = "source-atop";
        ctx.fillStyle = `rgba(0,0,0,${(1 - LIGHT[face]) * 0.8})`;
        ctx.beginPath();
        p.forEach(([x, y], k) => k ? ctx.lineTo(x, y) : ctx.moveTo(x, y));
        ctx.fill();
        ctx.restore();
      }
    }
  }

  paint(tex, tint) {
    const name = tex + ":" + tint, t = this.textures[tex];
    this.painted ??= new Map();
    if (this.painted.has(name) && this.painted.get(name).source === t) return this.painted.get(name);
    const c = document.createElement("canvas"), data = new ImageData(t.size, t.size);
    c.width = c.height = t.size;
    for (let i = 0; i < t.px.length; i++) data.data[i] = i % 4 === 3 ? t.px[i] : t.px[i] * tint[i % 4] / 255;
    c.getContext("2d").putImageData(data, 0, 0);
    c.source = t;
    this.painted.set(name, c);
    return c;
  }
}
