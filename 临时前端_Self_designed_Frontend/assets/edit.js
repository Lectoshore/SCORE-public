"use strict";

(() => {
  const labels = {
    "step-up": "上移一个音级", "step-down": "下移一个音级", sharp: "升高半音", flat: "降低半音",
    "octave-up": "升高八度", "octave-down": "降低八度", rest: "改为休止符", sound: "改为音符（调内第 1 级）",
    whole: "改为全音符时值", half: "改为二分时值", quarter: "改为四分时值", eighth: "改为八分时值", "16th": "改为十六分时值"
  };
  const beats = { "4": "全", "3": "附点二分", "2": "二分", "3/2": "附点四分", "1": "四分",
    "3/4": "附点八分", "1/2": "八分", "3/8": "附点十六分", "1/4": "十六分", "1/8": "三十二分", "0": "倚音" };
  for (let degree = 1; degree <= 7; degree++) labels["degree-" + degree] = "改为调内第 " + degree + " 级";
  const beams = { eighth: 1, "16th": 2, "32nd": 3, "64th": 4, "128th": 5 };
  const instrumentOctaves = [
    ["instrument-low", -1, "低八度（吉他、低音提琴等）"],
    ["instrument-unison", 0, "与记谱同高"],
    ["instrument-high", 1, "高八度（短笛等）"]
  ];
  // 编号只在生成它的那版谱面内有效，不能拿旧页的 scnote ID 修改新母谱。
  let model, owner;
  let view = "staff";
  let selected = 0;
  let renderedUrl = "";
  let resume = null;
  let loading = 0;
  const noteId = n => "scnote-" + n;
  const option = (name, value) => new Option(name, String(value));
  const frame = el("edit-sheet");

  function locationFields() {
    const n = model.notes[selected], part = model.parts[n.p];
    el("edit-part").value = String(n.p);
    if (el("edit-bar").dataset.part !== String(n.p)) {
      el("edit-bar").replaceChildren(...part.bars.map((bar, i) => option("第 " + bar + " 小节", i)));
      el("edit-bar").dataset.part = String(n.p);
    }
    el("edit-bar").value = String(n.b);
    if (n.page) el("edit-page").value = String(n.page);
  }

  function focusGlyph(scroll) {
    const doc = frame.contentDocument;
    if (!doc || !owner) return;
    const old = doc.querySelector("[data-selected]");
    if (old) { old.removeAttribute("data-selected"); old.setAttribute("tabindex", "-1"); }
    const glyph = doc.getElementById(noteId(selected));
    if (glyph) {
      glyph.setAttribute("data-selected", "1");
      glyph.setAttribute("tabindex", "0");
      if (scroll) glyph.scrollIntoView({ block: "nearest", inline: "nearest" });
    }
  }

  frame.addEventListener("load", () => {
    const doc = frame.contentDocument;
    const svg = doc?.documentElement;
    if (!model || owner !== currentResult?.id || svg?.localName !== "svg" || doc.location.pathname !== renderedUrl) return;
    const style = doc.createElementNS("http://www.w3.org/2000/svg", "style");
    style.textContent = 'svg{width:100%;min-width:540px;height:auto;background:white} [id^="scnote-"]{cursor:pointer;pointer-events:bounding-box} [data-selected], [data-selected] *{color:#a50070!important;fill:#a50070!important} [id^="scnote-"]:focus-visible{outline:3px solid #a50070}';
    svg.prepend(style);
    for (const node of svg.querySelectorAll('[id^="scnote-"]')) {
      const n = model.notes[Number(node.id.slice(7))];
      if (!n) continue;
      node.setAttribute("role", "button");
      node.setAttribute("tabindex", "-1");
      node.setAttribute("aria-label", model.parts[n.p].name + " 第 " + model.parts[n.p].bars[n.b] + " 小节 " + n.written);
    }
    function choose(event) {
      const node = event.target.closest?.('[id^="scnote-"]');
      if (!node || busy || owner !== currentResult?.id) return;
      selectNote(Number(node.id.slice(7)));
    }
    svg.addEventListener("click", choose);
    svg.addEventListener("keydown", event => {
      if (event.key === "Enter" || event.key === " ") { event.preventDefault(); choose(event); }
      if (event.key === "ArrowRight" || event.key === "ArrowLeft") {
        event.preventDefault(); move(event.key === "ArrowRight" ? 1 : -1);
        frame.contentDocument?.getElementById(noteId(selected))?.focus();
      }
    });
    focusGlyph(true);
  });

  function drawNumbers() {
    // 逐个分声部排列，和弦音共用一个横向位置。级数与八度使用后端的实音调号换算结果。
    const active = model.notes[selected], area = el("number-notes");
    const first = model.notes.find(n => n.p === active.p && n.b === active.b);
    el("number-caption").textContent = (first.key || "未声明调号") + "　·　第 " + model.parts[active.p].bars[active.b] + " 小节";
    area.replaceChildren();
    const voices = new Map();
    model.notes.forEach((n, i) => {
      if (n.p !== active.p || n.b !== active.b) return;
      if (!voices.has(n.voice)) voices.set(n.voice, []);
      voices.get(n.voice).push([n, i]);
    });
    voices.forEach((rows, voice) => {
      const lane = document.createElement("div");
      lane.className = "digit-lane";
      lane.setAttribute("role", "group");
      lane.setAttribute("aria-label", "分声部 " + voice);
      if (voices.size > 1) {
        const name = document.createElement("span");
        name.className = "voice-label"; name.textContent = "分声部 " + voice; lane.append(name);
      }
      let lastKey = rows[0][0].key, stack;
      for (const [note, index] of rows) {
        if (note.key !== lastKey) {
          const change = document.createElement("strong");
          change.className = "inline-key"; change.textContent = note.key || "未声明调号";
          lane.append(change); lastKey = note.key;
        }
        if (!note.chord || !stack) {
          stack = document.createElement("div");
          stack.className = "digit-chord"; lane.append(stack);
        }
        const token = note.degree || "—";
        const button = document.createElement("button");
        button.className = "digit-note"; button.type = "button"; button.dataset.note = String(index);
        button.setAttribute("aria-pressed", String(index === selected));
        button.setAttribute("aria-label", (note.chord ? "和弦音 " : "") + token + "，" + note.written + "，" + note.beats + " 个四分音符时值");
        const above = document.createElement("span"), below = document.createElement("span");
        above.className = below.className = "dots";
        above.textContent = "•".repeat((token.match(/'/g) || []).length);
        below.textContent = "•".repeat((token.match(/,/g) || []).length);
        const digit = document.createElement("b"), length = document.createElement("small");
        digit.textContent = token.replace(/[',]/g, "").replace("b", "♭").replace("#", "♯").replace("n", "♮");
        const rhythm = document.createElement("span"); rhythm.className = "digit-rhythm";
        for (let k = 0; k < (beams[note.type] || 0); k++) rhythm.append(document.createElement("i"));
        const face = document.createElement("span"); face.className = "digit-face"; face.append(digit);
        const [num, den = 1] = note.beats.split("/").map(Number);
        const value = num / den;
        const dotted = note.dots || 0;
        const tails = document.createElement("span"); tails.className = "digit-tail";
        tails.textContent = value >= 2 ? " –".repeat(Math.min(7, Math.floor(value) - 1)) : "·".repeat(dotted);
        face.append(tails);
        if (note.tie) { const tie = document.createElement("span"); tie.className = "digit-tie"; tie.textContent = "⌒"; face.append(tie); }
        if (note.tuplet) { const tuplet = document.createElement("sup"); tuplet.textContent = note.tuplet; face.append(tuplet); }
        length.textContent = (note.chord ? "和弦·" : "") + (beats[note.beats] || note.beats + " 个四分时值");
        button.title = note.written + " · " + length.textContent;
        length.className = "digit-length";
        button.append(above, face, rhythm, below, length);
        button.addEventListener("click", () => { if (!busy) selectNote(index, true, true); });
        stack.append(button);
      }
      area.append(lane);
    });
  }

  function selectNote(id, scroll = false, refocus = false) {
    if (!model || owner !== currentResult?.id || !model.notes[id]) return;
    selected = id;
    const n = model.notes[id], part = model.parts[n.p];
    locationFields();
    el("selected-note").textContent = n.written + (n.degree ? "　·　简谱 " + n.degree : "");
    el("edit-position").textContent = part.name + " · 第 " + part.bars[n.b] + " 小节 · 分声部 " + n.voice + (n.key ? " · " + n.key : "");
    const ops = el("edit-op"), previous = ops.value;
    ops.replaceChildren(...Object.entries(labels).filter(([op]) => n.actions.includes(op)).map(([op, label]) => option(label, op)));
    // 只有识读出的固定八度分谱允许整轨移调。旧编辑索引缺此字段时保留原行为。
    if (currentResult?.info.optical?.kind === "staff" && Number.isInteger(part.instrumentOctave) && n.actions.includes("sharp")) {
      const group = document.createElement("optgroup");
      group.label = "整条乐器分谱的实音八度";
      for (const [op, octave, label] of instrumentOctaves) {
        if (octave !== part.instrumentOctave) group.append(option(label, op));
      }
      ops.append(group);
    }
    if (Array.from(ops.options).some(item => item.value === previous)) ops.value = previous;
    ops.disabled = busy || !ops.length;
    el("save-edit").disabled = busy || !ops.length;
    el("prev-note").disabled = busy || id === 0;
    el("next-note").disabled = busy || id === model.notes.length - 1;
    el("edit-message").textContent = ops.length ? "" : "此音符的记法需要保留，可继续点选其他音符。";
    explainInterval();
    if (view === "numbered") {
      drawNumbers();
      if (refocus) el("number-notes").querySelector('[aria-pressed="true"]')?.focus();
    } else {
      const url = pageUrl(owner, "sheet", n.page || Number(el("edit-page").value) || 1);
      if (url !== renderedUrl) {
        renderedUrl = url;
        frame.src = url;
      } else {
        focusGlyph(scroll);
      }
    }
  }

  function explainInterval() {
    const op = el("edit-op").value;
    if (op.startsWith("instrument-")) {
      el("edit-message").textContent = "将按这个八度生成所选乐器整条分谱的实音和简谱，五线谱沿用原稿写法。";
    } else if (op) {
      el("edit-message").textContent = "";
    }
  }
  el("edit-op").addEventListener("change", explainInterval);

  function move(delta) {
    if (busy || !model) return;
    selectNote(Math.max(0, Math.min(model.notes.length - 1, selected + delta)), true);
  }
  el("prev-note").addEventListener("click", () => move(-1));
  el("next-note").addEventListener("click", () => move(1));
  for (const field of ["part", "bar", "page"]) el("edit-" + field).addEventListener("change", () => {
    if (busy || !model) return;
    const p = Number(el("edit-part").value), b = Number(el("edit-bar").value), page = Number(el("edit-page").value);
    const id = model.notes.findIndex(n => field === "page" ? n.page === page : n.p === p && (field === "part" || n.b === b));
    if (id >= 0) selectNote(id, true); else locationFields();
  });

  function mode(which) {
    view = which;
    for (const v of ["staff", "numbered"]) el("edit-" + v).setAttribute("aria-pressed", String(v === which));
    frame.hidden = which !== "staff";
    el("page-field").hidden = which !== "staff";
    el("number-stage").hidden = which !== "numbered";
  }

  async function open(which, restore = null) {
    const job = currentResult;
    if (!job || busy) return;
    const token = ++loading;
    el("edit-panel").hidden = false;
    el("edit-panel").scrollIntoView({ block: "start" });
    mode(which);
    try {
      if (owner !== job.id) {
        // 连续切换两种视图时只接收最后一次返回的数据，加载期间隐藏旧版本。
        el("save-edit").disabled = true;
        el("number-notes").replaceChildren();
        el("number-caption").textContent = "";
        frame.removeAttribute("src");
        renderedUrl = "";
        owner = model = null;
        el("edit-message").textContent = "正在载入可编辑谱面…";
        const reply = await fetch(fileUrl(job.id, "editor"));
        if (!reply.ok) throw new Error();
        const data = await reply.json();
        if (token !== loading || job !== currentResult) return;
        model = data;
        owner = job.id;
        el("edit-part").replaceChildren(...model.parts.map((p, i) => option(p.name, i)));
        el("edit-page").replaceChildren(...Array.from({ length: model.pages }, (_, i) => option(i + 1, i + 1)));
        delete el("edit-bar").dataset.part;
        selected = 0;
        if (restore) {
          // 改时值会增删休止符，按分谱、小节和小节内顺序定位，不能照搬旧的全曲序号。
          const candidates = model.notes.map((n, i) => n.p === restore.p && n.b === restore.b ? i : -1).filter(i => i >= 0);
          selected = candidates[Math.min(restore.ordinal, candidates.length - 1)] ?? 0;
        }
      }
      el("edit-version").textContent = job.parent ? "当前为修订版" : "当前为初次转换";
      selectNote(selected, true);
    } catch {
      if (token === loading && job === currentResult) el("edit-message").textContent = "无法载入编辑谱面，请重新打开。";
    }
  }
  for (const which of ["staff", "numbered"]) {
    el("open-" + which).addEventListener("click", () => open(which));
    el("edit-" + which).addEventListener("click", () => open(which));
  }
  el("save-edit").addEventListener("click", async () => {
    if (busy || !currentResult || owner !== currentResult.id) return;
    const parent = currentResult;
    const note = model.notes[selected];
    const data = new FormData();
    data.set("parent", parent.id);
    data.set("format", parent.format);
    // 服务端会检查排版版本，并用自己的索引查回母谱音符与延音链。
    data.set("renderVersion", parent.info.renderVersion || "");
    data.set("note", noteId(selected));
    data.set("operation", el("edit-op").value);
    const ordinal = model.notes.slice(0, selected).filter(n => n.p === note.p && n.b === note.b).length;
    resume = { p: note.p, b: note.b, ordinal, view, parent: parent.id };
    const ticket = ++generation;
    controls(true);
    for (const id of ["save-edit", "edit-op", "prev-note", "next-note", "edit-part", "edit-bar", "edit-page"]) el(id).disabled = true;
    el("edit-message").textContent = "正在保存新版本并重新排谱…";
    try {
      await submitJob(data, ticket);
    } catch (err) {
      if (ticket !== generation) return;
      resume = null;
      controls(false);
      selectNote(selected);
      el("edit-message").textContent = err instanceof TypeError ? "网络中断，请重试。" : err.message;
    } finally {
      for (const id of ["edit-part", "edit-bar", "edit-page"]) el(id).disabled = false;
    }
  });
  document.addEventListener("score-ready", event => {
    const saved = resume;
    resume = null;
    if (saved && saved.parent === event.detail.parent) open(saved.view, saved);
    else el("edit-panel").hidden = true;
  });
  document.addEventListener("score-failed", () => { resume = null; el("edit-panel").hidden = true; });
})();
