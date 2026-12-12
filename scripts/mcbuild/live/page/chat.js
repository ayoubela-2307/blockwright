// The chat beside the build: what is said in the session, and messages written here for Claude.
"use strict";

const SAY = {
  title: "Chat with Claude", open: "Chat (T)", hide: "Hide the chat", write: "Ask Claude for a change…", send: "Send (Enter)",
  empty: "Write here: Claude sees your selection and answers in this panel.",
  listening: "Claude is listening", busy: "Claude is working…", away: "Claude will read this at your next message in the session",
  waiting: "Waiting for Claude", read: "Read", about: n => `About the ${n} selected block${n > 1 ? "s" : ""}`, copied: "Copied",
};

/** Markdown to nodes, without ever reading it as HTML. */
function prose(text) {
  const out = document.createDocumentFragment(), lines = text.replace(/\r/g, "").split("\n");
  const el = (tag, ...kids) => { const e = document.createElement(tag); e.append(...kids); return e; };
  const inline = s => {
    const nodes = [], re = /`([^`]+)`|\*\*(.+?)\*\*|\[([^\]]+)\]\(([^)\s]+)\)|(https?:\/\/[^\s<>)\]]+)|(?<![\w*])\*([^*\s][^*]*)\*(?![\w*])/g;
    let at = 0;
    for (const m of s.matchAll(re)) {
      nodes.push(s.slice(at, m.index));
      at = m.index + m[0].length;
      const url = m[4] ?? m[5];
      if (m[1]) nodes.push(el("code", m[1]));
      else if (m[2]) nodes.push(el("strong", ...inline(m[2])));
      else if (m[6]) nodes.push(el("em", m[6]));
      else if (/^https?:\/\//.test(url)) {
        const a = el("a", m[3] ?? url);
        a.href = url; a.target = "_blank"; a.rel = "noopener noreferrer";
        nodes.push(a);
      } else nodes.push(el("code", m[3]));       // a file of the project: nothing to open from here
    }
    nodes.push(s.slice(at));
    return nodes.filter(n => n !== "");
  };
  const cells = l => l.trim().replace(/^\||\|$/g, "").split("|").map(c => c.trim());
  for (let i = 0; i < lines.length;) {
    const l = lines[i], item = /^\s*(?:[-*+]|(\d+)[.)])\s+(.*)/;
    if (!l.trim()) { i++; continue; }
    if (/^\s*```/.test(l)) {
      const code = [];
      for (i++; i < lines.length && !/^\s*```/.test(lines[i]); i++) code.push(lines[i]);
      i++;
      out.append(el("pre", el("code", code.join("\n"))));
    } else if (/^#{1,6}\s/.test(l)) {
      out.append(el("h3", ...inline(l.replace(/^#+\s*/, ""))));
      i++;
    } else if (/^\s*([-*_])\s*(\1\s*){2,}$/.test(l)) {
      out.append(el("hr"));
      i++;
    } else if (item.test(l)) {
      const list = el(l.match(item)[1] ? "ol" : "ul");
      if (l.match(item)[1]) list.start = +l.match(item)[1];
      for (let m; i < lines.length && (m = lines[i].match(item)); i++) {
        const li = el("li", ...inline(m[2]));
        while (i + 1 < lines.length && /^\s{2,}\S/.test(lines[i + 1]) && !item.test(lines[i + 1])) li.append(" ", ...inline(lines[++i].trim()));
        list.append(li);
      }
      out.append(list);
    } else if (/^\s*\|.*\|/.test(l) && /^\s*\|?[\s:|-]+\|?\s*$/.test(lines[i + 1] ?? "")) {
      const table = el("table", el("tr", ...cells(l).map(c => el("th", ...inline(c)))));
      for (i += 2; i < lines.length && /^\s*\|/.test(lines[i]); i++) table.append(el("tr", ...cells(lines[i]).map(c => el("td", ...inline(c)))));
      out.append(el("div", table));
      out.lastChild.className = "wide";
    } else {
      const p = [];
      for (; i < lines.length && lines[i].trim() && !/^\s*(```|#{1,6}\s)/.test(lines[i]) && !(p.length && item.test(lines[i])); i++) p.push(lines[i].replace(/^>\s?/, ""));
      out.append(el("p", ...p.flatMap((x, k) => k ? [el("br"), ...inline(x)] : inline(x))));
    }
  }
  return out;
}

class ChatPanel {
  /** say(text) sends a message and resolves to false when it could not; onmove() follows a change of layout. */
  constructor({say, onmove}) {
    this.say = say; this.onmove = onmove;
    this.box = $("chat"); this.list = $("talk"); this.input = $("words");
    this.shown = new Map();                    // id -> element
    this.flags = {listening: false, busy: false, linked: false};
    this.missed = 0;
    $("chatTitle").textContent = SAY.title;
    $("send").setAttribute("aria-label", SAY.send); $("send").dataset.tipText = SAY.send;
    $("chatHide").setAttribute("aria-label", SAY.hide); $("chatHide").dataset.tipText = SAY.hide;
    $("chatOpen").setAttribute("aria-label", SAY.open); $("chatOpen").dataset.tipText = SAY.open;
    this.input.placeholder = SAY.write;
    this.input.setAttribute("aria-label", SAY.write);
    $("chatOpen").onclick = () => this.show(!this.open, true);
    $("chatHide").onclick = () => this.show(false);
    $("chatForm").onsubmit = e => { e.preventDefault(); this.post(); };
    this.input.oninput = () => this.fit();
    this.input.onkeydown = e => {
      e.stopPropagation();
      if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); this.post(); }
      if (e.key === "Escape") { this.input.blur(); $("view").focus(); }
    };
    let wide = null;
    try { wide = localStorage.getItem("blockwright.chat"); } catch { /* private window */ }
    this.show(wide === null ? innerWidth >= 1150 : wide === "1", false, false);
    this.badge();
    this.status();
  }

  show(on, write = false, keep = true) {
    this.open = on;
    this.box.hidden = !on;
    document.body.classList.toggle("chatting", on);
    $("chatOpen").setAttribute("aria-pressed", on);
    if (keep) try { localStorage.setItem("blockwright.chat", on ? "1" : "0"); } catch { /* private window */ }
    if (on) { this.missed = 0; this.badge(); this.bottom(); }
    this.onmove();
    if (on && write) this.input.focus(); else if (!on) $("view").focus({preventScroll: true});
  }

  load(state) {
    this.list.replaceChildren();
    this.shown.clear();
    state.entries.forEach(e => this.add(e, false));
    if (!state.entries.length) this.hint();
    this.set(state);
    this.bottom();
  }

  hint() {
    const p = document.createElement("li");
    p.className = "hint";
    p.textContent = SAY.empty;
    this.list.append(p);
  }

  add(e, fresh = true) {
    if (this.shown.has(e.id)) return;
    const near = this.list.scrollHeight - this.list.scrollTop - this.list.clientHeight < 80;
    this.list.querySelector(".hint")?.remove();
    const li = document.createElement("li"), body = document.createElement("div");
    li.className = e.who === "claude" ? "claude" : "you";
    body.className = "prose";
    body.append(prose(e.text));
    li.append(body);
    const foot = document.createElement("small"), when = new Date(typeof e.at === "number" ? e.at * 1000 : e.at);
    const time = isNaN(when) ? "" : when.toLocaleTimeString([], {hour: "2-digit", minute: "2-digit"});
    const picked = e.picked ? SAY.about(e.picked) : "";
    foot.dataset.base = [time, picked].filter(Boolean).join(" · ");
    li.append(foot);
    this.shown.set(e.id, li);
    this.mark(li, e.where === "page" && e.who === "user" ? (e.read ? SAY.read : SAY.waiting) : "");
    this.list.append(li);
    if (fresh && !this.open && e.who === "claude") { this.missed++; this.badge(); }
    if (fresh && (near || e.who === "user")) this.bottom();
  }

  mark(li, word) {
    const foot = li.querySelector("small");
    foot.textContent = [foot.dataset.base, word].filter(Boolean).join(" · ");
  }

  read(ids) { for (const i of ids) if (this.shown.has(i)) this.mark(this.shown.get(i), SAY.read); }

  set({listening, busy, linked}) { this.flags = {listening, busy, linked}; this.status(); }

  status() {
    const {busy, listening} = this.flags, s = $("chatState");
    s.className = busy ? "busy" : listening ? "on" : "";
    s.textContent = busy ? SAY.busy : listening ? SAY.listening : SAY.away;
  }

  about(n) {
    $("about").textContent = n ? SAY.about(n) : "";
    $("about").hidden = !n;
  }

  badge() { $("chatOpen").dataset.count = this.missed || ""; }
  bottom() { this.list.scrollTop = this.list.scrollHeight; }

  fit() {
    this.input.style.height = "auto";
    this.input.style.height = Math.min(150, this.input.scrollHeight + 2) + "px";
  }

  async post() {
    const text = this.input.value.trim();
    if (!text || this.posting) return;
    this.posting = true;
    const done = await this.say(text);
    this.posting = false;
    if (done && this.input.value.trim() === text) { this.input.value = ""; this.fit(); }
  }
}
