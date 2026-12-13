// The editor around the 3D view: tools, hotbar, block list, selection, journal, live link.
"use strict";

const T = {
  save: "Save", saved: "Saved", unsaved: "Unsaved changes", lost: "Connection lost, trying again…", undo: "Undo (Ctrl+Z)", redo: "Redo (Ctrl+Y)",
  select: "Select (V): click a block, right click to extend the selection up to another, Ctrl+click to add one", place: "Place (B)", break: "Break (X)",
  swap: "Replace with the chosen block, same orientation (G)", home: "See the whole build (H)", layers: "Hide the layers above, to see inside",
  selection: "Selection", journal: "Changes", panel: "Show the panel", close: "Close", search: "Search a block",
  doSwap: "Replace", doFill: "Fill the box", doRotate: "Rotate", doRemove: "Delete", doClear: "Clear",
  pins: "Your notes", toChange: "To change…", toChangeTip: "Say what you want here (N)", likeIt: "I like it", likeTip: "Claude will leave it as it is",
  add: "Add", pinHint: "What should change here?", doPins: "Ask Claude to do them", unpin: "Remove this note", liked: "Keep as it is",
  pinsMessage: n => n > 1 ? `Please do the ${n} changes I marked in the build.` : "Please do the change I marked in the build.",
  only: "Only", onlyTip: b => `Keep only ${b}`, drop: "−", dropTip: b => `Leave out ${b}`,
  before: "Previous selection", beforeTip: "Go back to the selection before this one (P)",
  byClaude: "Claude selected this", adjust: "Adjust it: drag the arrows, Ctrl+click a block to add or remove it.",
  pointed: n => `Claude selected ${n} block${n > 1 ? "s" : ""}. Press F to go there.`,
  sides: {east: "Move the east side", west: "Move the west side", up: "Move the top", down: "Move the bottom", south: "Move the south side", north: "Move the north side"},
  tooBig: "That zone is too big to select.", nothing: "Click a block to select it, right click to extend, then drag the arrows to adjust. Claude sees your selection: just say what you want there.", none: "No change yet.",
  cells: (n, a) => `${n} block${n > 1 ? "s" : ""}, zone ${a.join("×")}`, you: "You", claude: "Claude",
  placed: (b, n) => `placed ${b}${n > 1 ? ` ×${n}` : ""}`, removed: (a, n) => `removed ${a}${n > 1 ? ` ×${n}` : ""}`,
  changed: (a, b, n) => a === b ? `turned ${a}${n > 1 ? ` ×${n}` : ""}` : `${a} → ${b}${n > 1 ? ` ×${n}` : ""}`,
  undone: n => `undid a change (${n})`, redone: n => `redid a change (${n})`, blocks: n => `${n} block${n > 1 ? "s" : ""}`,
  more: "All blocks (E)", empty: "No block with that name.", savedTo: f => `Saved: ${f}`, losing: "Chest contents, signs and entities of this file are not kept in the saved copy. The original is untouched.",
  forward: "Forward (or arrow keys)", back: "Back", left: "Left", right: "Right", up: "Up (Space)", down: "Down (Shift)", 
  needs: v => `Minecraft ${v ?? "1.20.1"}+`, needsWhy: (v, blocks, plays) => v ? `This schematic needs Minecraft ${v} or later, because of: ${blocks.join(", ")}.${plays ? ` You play ${plays}.` : ""}` : "Every block of this schematic exists since 1.20.1.",
  tooNew: (b, v, plays) => `${b} needs Minecraft ${v}, and you play ${plays}: it will be missing in your world.`, since: v => `Since Minecraft ${v}`, webgl: "This browser cannot show 3D (WebGL 2 is missing).",
};
const $ = id => document.getElementById(id);
const YOU = [0.42, 0.75, 0.94], CLAUDE = [0.9, 0.54, 0.41];
const pretty = s => s.replace(/^minecraft:/, "").replace(/\[.*/, "").replaceAll("_", " ");
const bare = s => s.replace(/^minecraft:/, "").replace(/\[.*/, "");

for (const el of document.querySelectorAll("[data-text]")) el.textContent = T[el.dataset.text];
for (const el of document.querySelectorAll("[data-tip]")) el.setAttribute("aria-label", T[el.dataset.tip]);
$("search").placeholder = T.search;

let scene, session = null, last = 0, tool = "select", slot = 0, hover = null;
let selection = new Map();                     // key -> [x, y, z]
let selectedBy = "user", selectedLabel = "", earlier = [];
let bar = [], icons = new Map(), link = null, chat = null, version = null;
const PAGE = Math.random().toString(36).slice(2);

// --- talking to the server -------------------------------------------------------------------
async function ask(path, body) {
  const r = await fetch("/api/" + path, body === undefined ? {} :
    {method: "POST", headers: {"Content-Type": "application/json", "X-Gablecraft": "1"}, body: JSON.stringify(body)});
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(data.error || r.status);
  return data;
}
const send = (path, body) => ask(path, body).catch(e => { toast(e.message); return null; });

function toast(text, ms = 3500) {
  $("toast").textContent = text;
  $("toast").classList.add("on");
  clearTimeout(toast.t);
  toast.t = setTimeout(() => $("toast").classList.remove("on"), ms);
}

async function start() {
  const s = await ask("state");
  if (version && s.page !== version) return location.reload();      // the skill was updated
  version = s.page;
  const again = session === s.id;
  session = s.id; last = s.event;
  const view = again && {yaw: scene.yaw, pitch: scene.pitch, dist: scene.dist, target: scene.target, cut: scene.cut};
  scene.load(s);
  Object.assign(scene, view || {cut: Infinity});
  icons.clear();
  $("name").textContent = s.name;
  document.title = s.name + " · Gablecraft";
  flags(s);
  layers();
  $("log").replaceChildren();
  s.log.forEach(entry);
  if (!s.log.length) { const li = document.createElement("li"); li.className = "none"; li.textContent = T.none; $("log").append(li); }
  if (!again) earlier = [];
  setSelection(s.selection, {by: s.selected_by, label: s.selected_label, quiet: true});
  chat.load(s.chat);
  showPins(s.pins);
  if (!bar.length) fillBar();
  drawBar();
  if (s.notes.length && !again) toast(T.losing, 9000);
  listen();
}

function listen() {
  link?.close();
  link = new EventSource("/api/events?since=" + last);
  link.onmessage = m => {
    const e = JSON.parse(m.data);
    if (e.type === "reload") { link.close(); return retry(); }
    last = e.n;
    if (e.type === "edit") edited(e);
    if (e.type === "select" && e.page !== PAGE && !pull) {
      setSelection(e.cells, {by: e.by, label: e.label, quiet: true});
      if (e.by === "claude" && e.cells.length) toast(T.pointed(e.cells.length));
    }
    if (e.type === "pins") showPins(e.pins);
    if (e.type === "chat") chat.add(e.entry);
    if (e.type === "chat-read") chat.read(e.ids);
    if (e.type === "chat-state") chat.set(e);
    if (e.type === "saved") { toast(T.savedTo(e.path)); if (e.copy) setTimeout(() => toast(T.savedTo(e.copy)), 1800); }
    if ("dirty" in e) flags(e);
  };
  link.onerror = () => { link.close(); $("state").textContent = T.lost; $("state").className = "lost"; retry(1500); };
}

function retry(wait = 50) {
  clearTimeout(retry.t);
  retry.t = setTimeout(() => start().catch(() => retry(1500)), wait);
}

function edited(e) {
  scene.edit(e.changes, e.defs);
  const cells = [];
  for (let i = 0; i < e.changes.length && cells.length < 6000; i += 4) cells.push(e.changes.slice(i, i + 3));
  if (e.author === "claude") scene.setMark("flash", cells, CLAUDE, {life: 3500});
  $("log").querySelector(".none")?.remove();
  entry(e);
  layers();
  showSelection();
}

function flags(f) {
  $("undo").disabled = !f.undo;
  $("redo").disabled = !f.redo;
  $("save").disabled = !f.dirty;
  $("state").className = "";
  showNeeds(f.needs, f.plays);
  $("state").textContent = f.dirty ? T.unsaved : f.saved_to ? T.saved : "";
}

// --- versions --------------------------------------------------------------------------------
const later = (a, b) => {
  const [x, y] = [a, b].map(v => v.split(".").map(Number));
  for (let i = 0; i < Math.max(x.length, y.length); i++) if ((x[i] ?? 0) !== (y[i] ?? 0)) return (x[i] ?? 0) > (y[i] ?? 0);
  return false;
};
let plays = null, needed = null;

function showNeeds([version, blocks], mine) {
  const el = $("needs"), bad = version && mine && later(version, mine);
  el.textContent = T.needs(version);
  el.className = bad ? "warn" : "";
  el.dataset.tipText = T.needsWhy(version, blocks.slice(0, 8).map(pretty), mine);
  el.setAttribute("aria-label", el.dataset.tipText);
  if (bad && version !== needed && needed !== null) toast(T.tooNew(pretty(blocks[0]), version, mine), 6000);
  needed = version ?? "";
  plays = mine;
}

// --- journal ---------------------------------------------------------------------------------
function describe(e) {
  if (e.op === "undo") return T.undone(e.count);
  if (e.op === "redo") return T.redone(e.count);
  if (e.label) return `${e.label} (${T.blocks(e.count)})`;
  const [a, b, n] = e.summary[0], x = pretty(a), y = pretty(b);
  return a === "air" ? T.placed(y, n) : b === "air" ? T.removed(x, n) : T.changed(x, y, n);
}

function entry(e) {
  const li = document.createElement("li"), who = document.createElement("b");
  li.className = e.author === "claude" ? "claude" : "you";
  who.textContent = e.author === "claude" ? T.claude : T.you;
  li.append(who, " " + describe(e));
  li.onclick = () => scene.focus([e.at]);
  $("log").prepend(li);
  while ($("log").children.length > 80) $("log").lastChild.remove();
}

// --- selection -------------------------------------------------------------------------------
/** quiet: do not tell the server (it comes from there, or a drag is not over). */
function setSelection(cells, {by = "user", label = "", quiet = false, keep = true} = {}) {
  const next = new Map(cells.map(c => [c.join(), c]));
  const same = next.size === selection.size && [...next.keys()].every(k => selection.has(k));
  if (keep && !same && selection.size) {
    earlier.push({cells: [...selection.values()], by: selectedBy, label: selectedLabel});
    if (earlier.length > 30) earlier.shift();
  }
  selection = next; selectedBy = by; selectedLabel = label;
  scene.setMark("selection", cells, by === "claude" ? CLAUDE : YOU);
  showSelection();
  if (!quiet) tellSelection();
}

const tellSelection = () => send("select", {cells: [...selection.values()], page: PAGE});

function previous() {
  const was = earlier.pop();
  if (was) setSelection(was.cells, {by: was.by, label: was.label, keep: false});
}

// --- notes on places: to change, liked --------------------------------------------------------
let pins = [];
const pinCells = p => p.cells.filter(c => scene.get(...c)).length ? p.cells : p.cells.slice(0, 1);

function showPins(list) {
  pins = list ?? [];
  $("pinned").hidden = !pins.length;
  $("pinList").replaceChildren(...pins.map(p => {
    const li = document.createElement("li"), n = document.createElement("i"), what = document.createElement("div"), x = document.createElement("button");
    li.className = p.done ? "done" : p.kind;
    n.textContent = p.id;
    what.textContent = p.text || (p.kind === "like" ? T.liked : T.toChange.replace("…", ""));
    if (p.answer) { const s = document.createElement("small"); s.textContent = "✓ " + p.answer; what.append(s); }
    x.textContent = "×";
    x.setAttribute("aria-label", T.unpin); x.dataset.tipText = T.unpin;
    x.onclick = e => { e.stopPropagation(); send("unpin", {id: p.id}); };
    li.append(n, what, x);
    li.onclick = () => goToPin(p);
    return li;
  }));
  $("doPins").hidden = !pins.some(p => p.kind === "change" && !p.done);
  $("flags").replaceChildren(...pins.map(p => {
    const f = document.createElement("i");
    f.className = p.done ? "done" : p.kind;
    f.textContent = p.id;
    f.dataset.tipText = p.text || (p.kind === "like" ? T.liked : T.toChange.replace("…", ""));
    f.onclick = () => goToPin(p);
    return f;
  }));
  scene.draw();
}

function goToPin(p) { setSelection(pinCells(p)); scene.focus(p.cells); }

function placeFlags() {
  pins.forEach((p, i) => {
    const [lo, hi] = extent(p.cells), at = scene.project([(lo[0] + hi[0] + 1) / 2, hi[1] + 1.3, (lo[2] + hi[2] + 1) / 2]), f = $("flags").children[i];
    f.hidden = !at;
    if (at) f.style.transform = `translate(calc(${at[0]}px - 50%), calc(${at[1]}px - 50%))`;
  });
}

function askPin(open = true) {
  $("pinForm").hidden = !open || !selection.size;
  if (open && selection.size) { $("side").classList.add("open"); $("pinText").value = ""; $("pinText").placeholder = T.pinHint; $("pinText").focus(); }
}

async function addPin(kind, text = "") {
  if (!selection.size) return;
  if (await send("pin", {kind, text, cells: [...selection.values()]})) askPin(false);
}

// --- arrows on the six sides of the selection ------------------------------------------------
const AXES = [["east", 0, 1], ["west", 0, -1], ["up", 1, 1], ["down", 1, -1], ["south", 2, 1], ["north", 2, -1]];
let pull = null;                               // the side being dragged

function makeHandles() {
  for (const [name, i, way] of AXES) {
    const b = document.createElement("button");
    b.innerHTML = '<svg viewBox="0 0 16 16"><path d="M3 8h10M9 4l4 4-4 4"/></svg>';
    b.setAttribute("aria-label", T.sides[name]);
    b.dataset.side = name;
    b.onpointerdown = e => {
      if (e.button || !selection.size) return;
      e.preventDefault();
      b.setPointerCapture(e.pointerId);
      const cells = [...selection.values()], [lo, hi] = extent(cells), p = middle(lo, hi, i, way);
      pull = {b, i, way, cells, lo, hi, p, from: scene.along(p, i, e.clientX, e.clientY), n: 0, by: selectedBy, label: selectedLabel};
      b.classList.add("held");
      b.dataset.by = "0";
    };
    b.onpointermove = e => {
      if (pull?.b !== b) return;
      const {lo, hi, p, from} = pull, size = hi[i] - lo[i] + 1;
      const room = Math.max(0, way > 0 ? scene.hi[i] - hi[i] : lo[i] - scene.lo[i]);
      const n = Math.max(1 - size, Math.min(room, Math.round((scene.along(p, i, e.clientX, e.clientY) - from) * way)));
      if (n !== pull.n) resize(n);
    };
    const done = () => {
      if (pull?.b !== b) return;
      const was = pull;
      pull = null;
      b.classList.remove("held");
      if (was.n) {
        earlier.push({cells: was.cells, by: was.by, label: was.label});
        tellSelection();
      }
      showSelection();
      scene.draw();
    };
    b.onpointerup = b.onpointercancel = b.onlostpointercapture = done;
    b.onkeydown = e => {                       // the same with the keyboard
      const n = {ArrowRight: 1, ArrowUp: 1, ArrowLeft: -1, ArrowDown: -1}[e.key];
      if (!n || !selection.size) return;
      e.preventDefault(); e.stopPropagation();
      const cells = [...selection.values()], [lo, hi] = extent(cells);
      if (n < 0 && hi[i] === lo[i]) return;
      pull = {b, i, way, cells, lo, hi, n: 0, by: selectedBy, label: selectedLabel};
      resize(n);
      done();
    };
    $("handles").append(b);
  }
  scene.onframe = () => { placeHandles(); placeFlags(); };
}

const middle = (lo, hi, i, way) => lo.map((v, k) => k === i ? (way > 0 ? hi[k] + 1 : v) : (v + hi[k] + 1) / 2);

/** Move the side by n blocks: what was selected stays as it was, only the new layers are added whole. */
function resize(n) {
  const {i, way, cells, lo, hi, b} = pull, a = [...lo], z = [...hi];
  if (way > 0) z[i] += n; else a[i] -= n;
  const out = cells.filter(c => c[i] >= a[i] && c[i] <= z[i]);
  if (n > 0) {
    const from = [...lo], to = [...hi];
    if (way > 0) { from[i] = hi[i] + 1; to[i] = z[i]; } else { from[i] = a[i]; to[i] = lo[i] - 1; }
    if (from.reduce((s, v, k) => s * (to[k] - v + 1), 1) > 3e6) return;
    for (let x = from[0]; x <= to[0]; x++) for (let y = from[1]; y <= Math.min(to[1], scene.cut); y++) for (let w = from[2]; w <= to[2]; w++)
      if (scene.get(x, y, w)) out.push([x, y, w]);
  }
  if (!out.length || out.length > 60000) return;
  pull.n = n;
  pull.box = [a, z];
  b.dataset.by = (n > 0 ? "+" : "") + n;
  setSelection(out, {quiet: true, keep: false});
}

function placeHandles() {
  const on = tool === "select" && selection.size > 0;
  const [lo, hi] = pull?.box ?? (on ? extent([...selection.values()]) : []);
  for (const b of $("handles").children) {
    const [, i, way] = AXES.find(a => a[0] === b.dataset.side);
    const p = on && middle(lo, hi, i, way), q = p && p.map((v, k) => k === i ? v + way : v);
    const at = p && scene.project(p), to = q && scene.project(q);
    const dx = at && to ? to[0] - at[0] : 0, dy = at && to ? to[1] - at[1] : 0, len = Math.hypot(dx, dy);
    b.hidden = pull?.b !== b && (!at || !to || len < 2.5);        // an arrow that points at you cannot be dragged
    if (!at || !len) continue;
    b.style.transform = `translate(${at[0] + dx / len * 24}px, ${at[1] + dy / len * 24}px)`;
    b.firstChild.style.transform = `rotate(${Math.atan2(dy, dx)}rad)`;
    b.style.setProperty("--mine", selectedBy === "claude" ? "var(--claude)" : "var(--you)");
  }
}

function extent(cells) {
  const lo = [0, 1, 2].map(i => cells.reduce((m, c) => Math.min(m, c[i]), Infinity));
  const hi = [0, 1, 2].map(i => cells.reduce((m, c) => Math.max(m, c[i]), -Infinity));
  return [lo, hi];
}

function showSelection() {
  const cells = [...selection.values()];
  $("actions").hidden = !cells.length;
  $("opinions").hidden = !cells.length;
  if (!cells.length) $("pinForm").hidden = true;
  $("actions").style.display = cells.length ? "" : "none";
  $("pickedBlocks").replaceChildren();
  $("before").hidden = !earlier.length;
  $("pickedBy").hidden = !(cells.length && selectedBy === "claude");
  if (selectedBy === "claude") {
    const who = document.createElement("b"), how = document.createElement("small");
    who.textContent = T.byClaude;
    how.textContent = T.adjust;
    $("pickedBy").replaceChildren(who, selectedLabel ? ": " + selectedLabel : "", how);
  }
  chat?.about(cells.length);
  $("toggle").dataset.count = cells.length || "";
  if (!cells.length) { $("pickedWhat").textContent = T.nothing; return; }
  const [lo, hi] = extent(cells), held = new Map();
  for (const c of cells) { const i = scene.get(...c); if (i) held.set(i, (held.get(i) ?? 0) + 1); }
  const total = [...held.values()].reduce((a, b) => a + b, 0);
  $("pickedWhat").textContent = `${T.cells(total, lo.map((v, i) => hi[i] - v + 1))} · ${lo.join(" ")}`;
  const groups = new Map();
  for (const [i, n] of held) {
    const name = held.size === 1 ? scene.states[i] : scene.states[i].replace(/\[.*/, "");
    groups.set(name, (groups.get(name) ?? 0) + n);
  }
  for (const [name, n] of [...groups].sort((a, b) => b[1] - a[1]).slice(0, 12)) {
    const li = document.createElement("li"), b = document.createElement("b"), count = document.createElement("span");
    b.textContent = pretty(name);
    const props = name.match(/\[(.*)\]/);
    if (props) { const s = document.createElement("small"); s.textContent = props[1].replaceAll(",", ", "); b.append(s); }
    count.textContent = n > 1 ? "×" + n : "";
    li.append(b, count);
    if (groups.size > 1) {
      const of = c => scene.states[scene.get(...c)]?.replace(/\[.*/, "") === name;
      for (const [text, tip, keep] of [[T.only, T.onlyTip, of], [T.drop, T.dropTip, c => !of(c)]]) {
        const k = document.createElement("button");
        k.textContent = text;
        k.dataset.tipText = tip(pretty(name));
        k.setAttribute("aria-label", k.dataset.tipText);
        k.onclick = () => setSelection([...selection.values()].filter(keep));
        li.append(k);
      }
    }
    $("pickedBlocks").append(li);
  }
}

function clickSelect(hit, e) {
  const adding = e.ctrlKey || e.metaKey;
  if (!hit?.id) { if (!adding && selection.size) setSelection([]); return; }
  if (!adding) return setSelection([hit.pos]);
  const all = new Map(selection), k = hit.pos.join();
  if (!all.delete(k)) all.set(k, hit.pos);
  setSelection([...all.values()]);
}

/** Grow the box around the whole selection until it holds the block that was clicked. */
function extend(hit) {
  if (!hit?.id) return;
  const [lo, hi] = extent([...selection.values(), hit.pos]), cells = [];
  if (lo.reduce((n, v, i) => n * (hi[i] - v + 1), 1) > 3e6) return toast(T.tooBig);
  for (let x = lo[0]; x <= hi[0]; x++) for (let y = lo[1]; y <= Math.min(hi[1], scene.cut); y++) for (let z = lo[2]; z <= hi[2]; z++)
    if (scene.get(x, y, z)) cells.push([x, y, z]);
  if (cells.length > 60000) return toast(T.tooBig);
  setSelection(cells);
}

function act(what) {
  const cells = [...selection.values()];
  if (!cells.length) return;
  if (what === "clear") return setSelection([]);
  send("edit", {op: what, cells, state: bar[slot]});
}

// --- tools -----------------------------------------------------------------------------------
function setTool(t) {
  tool = t;
  for (const b of $("tools").querySelectorAll("[data-tool]")) b.setAttribute("aria-pressed", b.dataset.tool === t);
  scene.draw();
  $("view").style.cursor = t === "select" ? "default" : "crosshair";
  showHover(hover);
}

function onClick(hit, e, button) {
  if (button === 1 || button === 0 && e.altKey) { if (hit?.id) choose(scene.states[hit.id]); return; }
  if (button === 2) {                          // as in the game, the right button places
    if (tool === "select") extend(hit); else if (hit) place(hit);
    return;
  }
  if (tool === "select") clickSelect(hit, e);
  else if (tool === "place") { if (hit) place(hit); }
  else if (hit?.id) send("edit", {op: tool === "break" ? "remove" : "swap", cells: [hit.pos], state: bar[slot]});
}

const place = hit => send("place", {pos: hit.pos, face: hit.face, frac: hit.frac, looking: scene.looking(), state: bar[slot]});

function showHover(hit) {
  hover = hit;
  const tip = $("tip");
  if (!hit) { scene.setMark("hover", null); tip.textContent = ""; return; }
  if (hit.id) {
    const m = scene.models[hit.id], s = scene.states[hit.id];
    scene.setMark("hover", [hit.pos], [1, 1, 1], {boxes: [[m.lo, m.hi]]});
    const small = document.createElement("small");
    small.textContent = " " + hit.pos.join(" ");
    tip.replaceChildren(pretty(s), small);
  } else {
    scene.setMark("hover", tool === "place" ? [[hit.pos[0], hit.pos[1] + 1, hit.pos[2]]] : null, [1, 1, 1], {boxes: [[[0, 0, 0], [1, 0.02, 1]]]});
    tip.textContent = "";
  }
}

function layers() {
  const c = $("cut"), top = scene.hi[1], whole = scene.cut === Infinity || scene.cut >= top;
  c.min = scene.lo[1]; c.max = top; c.value = whole ? top : scene.cut;
  $("cutAt").textContent = whole ? "" : scene.cut;
}

// --- hotbar and block list -------------------------------------------------------------------
function fillBar() {
  try { bar = JSON.parse(localStorage.getItem("gablecraft.bar")) ?? []; } catch { bar = []; }
  if (bar.length === 9) return;
  const seen = new Map();
  for (const c of scene.chunks.values()) for (const i of c.cells) if (i) { const n = bare(scene.states[i]); seen.set(n, (seen.get(n) ?? 0) + 1); }
  const dull = /^(dirt|stone|grass_block|water|lava|sand|gravel|short_grass|tall_grass|fern)$|leaves|_door$/;
  bar = [...seen].filter(([n]) => !dull.test(n)).sort((a, b) => b[1] - a[1]).map(([n]) => n).slice(0, 8);
  for (const n of ["stone_bricks", "oak_planks", "oak_log", "oak_stairs", "glass_pane", "lantern", "spruce_slab", "bookshelf", "grass_block"])
    if (bar.length < 9 && !bar.includes(n)) bar.push(n);
}

async function icon(canvas, names) {           // names -> pictures, asking the server for unknown ones
  const list = [].concat(names), need = list.filter(n => !icons.has(n));
  if (need.length) {
    const d = await send("preview", {states: need, textures: scene.textures.length});
    if (!d) return;
    scene.define({states: [], textures: d.textures.filter(([i]) => !scene.textures[i])});
    for (const [n, m] of Object.entries(d.models)) icons.set(n, m);
  }
  [].concat(canvas).forEach((c, i) => { const m = icons.get(list[i]); if (m) scene.icon(c, m); });
}

function drawBar() {
  const box = $("hotbar");
  box.replaceChildren();
  const pics = bar.map((name, i) => {
    const b = document.createElement("button"), c = document.createElement("canvas"), k = document.createElement("kbd");
    k.textContent = i + 1;
    b.append(c, k);
    b.setAttribute("aria-label", pretty(name));
    b.dataset.tipText = pretty(name);
    b.setAttribute("aria-pressed", i === slot);
    b.onclick = () => hold(i);
    box.append(b);
    return c;
  });
  const more = document.createElement("button");
  more.className = "more";
  more.textContent = "+";
  more.setAttribute("aria-label", T.more);
  more.dataset.tipText = T.more;
  more.onclick = openBlocks;
  box.append(more);
  icon(pics, bar);
}

function hold(i) {
  slot = i;
  [...$("hotbar").children].forEach((b, k) => b.classList.contains("more") || b.setAttribute("aria-pressed", k === i));
  if (tool === "select" && !selection.size) setTool("place");
}

function choose(state) {
  const name = bare(state), at = bar.indexOf(name);
  if (at >= 0) slot = at; else bar[slot] = name;
  try { localStorage.setItem("gablecraft.bar", JSON.stringify(bar)); } catch { /* private window */ }
  drawBar();
}

let names = null, seeing = null;
async function openBlocks() {
  $("blocks").showModal();
  $("search").value = "";
  $("search").focus();
  names ??= await send("ids");
  listBlocks();
}

function listBlocks() {
  const words = $("search").value.toLowerCase().split(/[\s_]+/).filter(Boolean), box = $("list");
  const found = (names ?? []).filter(([n]) => words.every(w => n.includes(w)));
  found.sort(([a], [b]) => words.length ? a.length - b.length || a.localeCompare(b) : 0);
  box.replaceChildren();
  seeing?.disconnect();
  let wait = [];
  seeing = new IntersectionObserver(list => {
    for (const x of list) if (x.isIntersecting) { seeing.unobserve(x.target); wait.push(x.target); }
    clearTimeout(seeing.t);
    seeing.t = setTimeout(() => { const w = wait; wait = []; for (let i = 0; i < w.length; i += 60) { const p = w.slice(i, i + 60); icon(p.map(b => b.firstChild), p.map(b => b.name)); } }, 30);
  }, {root: box, rootMargin: "200px"});
  for (const [n, version] of found) {
    const b = document.createElement("button"), t = document.createElement("span");
    b.name = n;
    t.textContent = pretty(n);
    b.append(document.createElement("canvas"), t);
    if (version) {
      const tag = document.createElement("small");
      tag.textContent = version;
      tag.title = T.since(version);
      if (plays && later(version, plays)) tag.className = "warn";
      b.append(tag);
    }
    b.onclick = () => { choose(n); $("blocks").close(); if (tool === "select" && !selection.size) setTool("place"); $("view").focus(); };
    box.append(b);
    seeing.observe(b);
  }
  if (!found.length && names) { const p = document.createElement("p"); p.textContent = T.empty; box.append(p); }
}

// --- movement keys on screen -----------------------------------------------------------------
const MOVES = ["KeyW", "KeyA", "KeyS", "KeyD", "Space", "ShiftLeft"];
const ARROWS = {ArrowUp: "KeyW", ArrowLeft: "KeyA", ArrowDown: "KeyS", ArrowRight: "KeyD"};

async function keypad() {
  const keys = [...document.querySelectorAll("#keys button")];
  let map = null;                              // the letters printed on this keyboard: WASD or ZQSD
  try { map = await navigator.keyboard.getLayoutMap(); } catch { /* not every browser tells */ }
  const guess = /^fr/.test(navigator.language) ? {KeyW: "z", KeyA: "q"} : {};
  for (const b of keys) {
    const c = b.dataset.key;
    if (c.startsWith("Key")) b.textContent = (map?.get(c) ?? guess[c] ?? c[3]).toUpperCase();
    b.onpointerdown = e => { e.preventDefault(); b.setPointerCapture(e.pointerId); scene.hold(c, true); };
    b.onpointerup = b.onpointercancel = b.onlostpointercapture = () => scene.hold(c, false);
  }
  scene.onkeys = held => { for (const b of keys) b.classList.toggle("on", held.has(b.dataset.key)); };
}

// --- wiring ----------------------------------------------------------------------------------
/** Small places: what counts is the width left beside the chat. */
function layout() {
  const covered = innerWidth < 720, left = innerWidth - (document.body.classList.contains("chatting") && !covered ? 350 : 0);
  document.body.classList.toggle("covered", covered);
  document.body.classList.toggle("narrow", left <= 760);
  document.body.classList.toggle("tight", left <= 860);
}

function wire() {
  chat = new ChatPanel({say: text => send("say", {text}), onmove: layout});
  addEventListener("resize", layout);
  layout();
  makeHandles();
  $("before").onclick = previous;
  $("toChange").onclick = () => askPin($("pinForm").hidden);
  $("likeIt").onclick = () => addPin("like");
  $("pinForm").onsubmit = e => { e.preventDefault(); const t = $("pinText").value.trim(); if (t) addPin("change", t).then(() => $("view").focus()); };
  $("pinText").onkeydown = e => { 
    e.stopPropagation();
    if (e.key === "Enter" && !e.isComposing) { e.preventDefault(); $("pinForm").requestSubmit(); }
    if (e.key === "Escape") { askPin(false); $("view").focus(); }
  };
  $("doPins").onclick = () => { chat.show(true); send("say", {text: T.pinsMessage(pins.filter(p => p.kind === "change" && !p.done).length)}); };
  $("words").onfocus = () => { for (const k of MOVES) scene.hold(k, false); };
  for (const b of $("tools").querySelectorAll("[data-tool]")) b.onclick = () => setTool(b.dataset.tool);
  for (const b of $("actions").children) b.onclick = () => act(b.dataset.act);
  $("home").onclick = () => scene.home();
  $("undo").onclick = () => send("undo", {});
  $("redo").onclick = () => send("redo", {});
  $("save").onclick = () => send("save", {});
  $("toggle").onclick = () => $("side").classList.toggle("open");
  $("close").onclick = () => $("blocks").close();
  $("search").oninput = listBlocks;
  $("search").onkeydown = e => { if (e.key === "Enter") $("list").querySelector("button")?.click(); };
  $("blocks").onclick = e => { if (e.target === $("blocks")) $("blocks").close(); };
  $("cut").oninput = () => { const v = +$("cut").value; scene.setCut(v >= scene.hi[1] ? Infinity : v); layers(); };
  scene.onclick = onClick;
  scene.onhover = showHover;
  scene.ondouble = hit => { if (!hit || tool !== "select") return false; scene.focus([hit.pos]); return true; };

  addEventListener("keydown", e => {
    if ($("blocks").open || e.target.tagName === "TEXTAREA" || e.target.tagName === "INPUT" && e.target.type !== "range") return;
    const k = e.key.toLowerCase();
    if (e.ctrlKey || e.metaKey) {
      const go = {z: e.shiftKey ? "redo" : "undo", y: "redo", s: "save"}[k];
      if (go) { e.preventDefault(); send(go, {}); }
      return;
    }
    if (/^Digit[1-9]$/.test(e.code)) return hold(+e.code[5] - 1);
    const move = ARROWS[e.code] ?? e.code;
    if (MOVES.includes(move)) {
      if (e.code === "Space" && e.target.tagName === "BUTTON") e.target.blur();
      if (e.target.type === "range" && ARROWS[e.code]) return;
      if (move !== "ShiftLeft") e.preventDefault();
      return scene.hold(move, true);
    }
    const t = {v: "select", b: "place", x: "break", g: "swap"}[k];
    if (t) setTool(t);
    else if (k === "e") { e.preventDefault(); openBlocks(); }
    else if (k === "t") { e.preventDefault(); chat.show(true, true); }
    else if (k === "p") previous();
    else if (k === "n" && selection.size) { e.preventDefault(); askPin(); }
    else if (k === "h") scene.home();
    else if (k === "f" && selection.size) scene.focus([...selection.values()]);
    else if (k === "r") act("rotate");
    else if (k === "delete" || k === "backspace") act("remove");
    else if (k === "escape") setSelection([]);
  });
  addEventListener("keyup", e => scene.hold(ARROWS[e.code] ?? e.code, false));
  keypad();

  let bubble = null;                           // labels for buttons that only show a picture
  const show = e => {
    const el = e.target.closest?.("[data-tip], [data-tip-text]");
    bubble?.remove();
    bubble = null;
    if (!el) return;
    bubble = document.createElement("div");
    bubble.className = "float";
    bubble.textContent = el.dataset.tipText ?? T[el.dataset.tip];
    document.body.append(bubble);
    const r = el.getBoundingClientRect(), b = bubble.getBoundingClientRect();
    const beside = el.closest(".tools, .layers"), above = r.top > innerHeight / 2;
    bubble.style.left = Math.max(6, Math.min(innerWidth - b.width - 6, beside ? r.right + 10 : r.left + r.width / 2 - b.width / 2)) + "px";
    bubble.style.top = (beside ? Math.min(r.top, innerHeight - b.height - 6) : above ? r.top - b.height - 10 : r.bottom + 10) + "px";
  };
  addEventListener("pointerover", show);
  addEventListener("pointerdown", () => { bubble?.remove(); bubble = null; });
}

try {
  scene = new Scene($("view"));
  wire();
  setTool("select");
  start().catch(() => retry(1000));
} catch (e) {
  $("state").textContent = e.message === "webgl2" ? T.webgl : e.message;
  document.body.style.display = "block";
  toast($("state").textContent, 1e9);
}
