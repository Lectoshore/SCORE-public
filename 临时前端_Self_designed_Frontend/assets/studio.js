"use strict";

const el = id => document.getElementById(id);
const form = el("convert-form");
const formatNames = { musicxml: "五线谱 MusicXML", "123": "首调简谱 .123", abc: "ABC 乐谱", jianpu: "简谱 MusicXML" };
const hints = {
  musicxml: "保留原谱的声部、节奏与记谱信息，可继续在打谱软件中编辑。",
  "123": "按原谱调号写出级数和八度点。单文件附带恢复母谱所需的记谱信息。",
  abc: "网页可查看 ABC 正文。下载后可用文本编辑器修改，请保留文件内的记谱补充信息。",
  jianpu: "用 MusicXML 4.0 简谱谱号保存，内含恢复原五线谱谱号的信息。"
};
const opticalFile = /\.(pdf|png|jpe?g|webp|tiff?)$/i;
const midiFile = /\.midi?$/i;
const maxFile = 8 * 1024 * 1024;
// 两个脚本按顺序加载。编辑器和预览共用任务路径，页码从 1 开始。
const jobsUrl = "/api/jobs";
const jobIdPattern = /^[a-f0-9]{32}$/;
const jobUrl = id => `${jobsUrl}/${id}`;
const fileUrl = (id, kind) => `${jobUrl(id)}/file/${kind}`;
const pageUrl = (id, kind, page) => `${jobUrl(id)}/${kind}/${page}`;

let picked = null;
let busy = false;
let currentResult = null;
// 每次切换任务都换一个序号。迟到的提交响应和轮询结果不能覆盖新任务。
let generation = 0;

// 同一索引的大、小调使用相同调号，简谱小调以关系大调的主音作为 1。
const majors = "Cb Gb Db Ab Eb Bb F C G D A E B F# C#".split(" ");
const minors = "Abm Ebm Bbm Fm Cm Gm Dm Am Em Bm F#m C#m G#m D#m A#m".split(" ");
const glyphs = name => name.replace(/b/g, "♭").replace(/#/g, "♯");
function keyName(name) {
  const i = minors.indexOf(name);
  return i < 0 ? glyphs(name) + " 大调（1=" + glyphs(name) + "）"
    : glyphs(name.slice(0, -1)) + " 小调（1=" + glyphs(majors[i]) + "）";
}
for (const group of [majors, minors]) {
  const optgroup = document.createElement("optgroup");
  for (const name of group) optgroup.append(new Option(keyName(name), name));
  el("key-choice").append(optgroup);
}

function resetKeyChoice(printed = false) {
  const choice = el("key-choice");
  choice.value = "auto";
  const groups = choice.querySelectorAll("optgroup");
  groups[0].label = printed ? "手动确认原件调号（大调）" : "全曲指定大调";
  groups[1].label = printed ? "手动确认原件调号（小调）" : "全曲指定小调";
}
resetKeyChoice();

function tell(id, message) {
  const node = el(id);
  node.textContent = message || "";
  node.hidden = !message;
}

function controls(locked) {
  busy = locked;
  for (const id of ["choose", "source-file", "companion", "use-demo", "key-choice", "voices", "source-kind", "compare-edition"]) {
    el(id).disabled = locked;
  }
  form.querySelector("fieldset").disabled = locked;
  el("run").disabled = locked || !picked;
  el("run").firstChild.textContent = locked ? "转换中 " : "开始转换 ";
}

function steps(current, done = false) {
  Array.from(document.querySelectorAll(".steps li")).forEach((node, index) => {
    node.className = done || index < current ? "complete" : index === current ? "current" : "";
    if (!done && index === current) node.setAttribute("aria-current", "step");
    else node.removeAttribute("aria-current");
  });
}

function clearResult(keepEditor = false) {
  currentResult = null;
  tell("warning", "");
  tell("result-meta", "");
  el("downloads").replaceChildren();
  el("downloads").hidden = el("preview").hidden = true;
  for (const id of ["edit-launch", "previous", "abc-read"]) el(id).hidden = true;
  if (!keepEditor) el("edit-panel").hidden = true;
  el("preview-image").removeAttribute("src");
  el("source-review").hidden = true;
  el("source-review").open = false;
  el("edition-source").hidden = true;
  el("original-image").removeAttribute("src");
  steps(-1);
}

function selectSource(source, name, detail) {
  if (busy) return;
  picked = source;
  el("voices").value = "auto";
  el("voices-field").hidden = !source.file || !midiFile.test(name);
  el("drop-zone").classList.toggle("has-source", Boolean(source.file));
  el("source-kind-field").hidden = !source.file || !opticalFile.test(name);
  el("source-kind").value = "auto";
  const printed = !el("source-kind-field").hidden;
  el("edition-field").hidden = !printed;
  el("compare-edition").checked = false;
  resetKeyChoice(printed);
  generation++;
  clearResult();
  history.replaceState(null, "", location.pathname);
  tell("source-error", "");
  el("source-name").textContent = name;
  el("source-detail").textContent = detail;
  el("choose").firstChild.textContent = "更换文件 ";
  el("supplement").hidden = !source.file || !/\.(abc|123)$/i.test(name);
  el("input-abc").hidden = !source.file || !/\.abc$/i.test(name);
  el("input-abc").open = false;
  el("input-abc-text").textContent = "";
  el("companion").value = "";
  el("status").textContent = "原谱已选好，可选择格式并开始转换。";
  controls(false);
}

function selectFile(file) {
  if (!file || busy) return;
  if (!/\.(mid|midi|musicxml|xml|abc|123|pdf|png|jpe?g|webp|tiff?)$/i.test(file.name) || !file.size || file.size > maxFile) {
    tell("source-error", "请选择非空的图片、PDF 或可编辑谱文件，每份最多 8 MiB。");
    return;
  }
  selectSource({ file }, file.name, "已选择 · " + Math.max(1, Math.round(file.size / 1024)) + " KiB");
  if (opticalFile.test(file.name)) el("source-detail").textContent += " · 印刷谱识读，完成后可对照原页逐音校正";
  if (midiFile.test(file.name)) el("source-detail").textContent += " · MIDI 演奏文件，按节拍转录并核对调号";
  if (/\.abc$/i.test(file.name)) el("source-detail").textContent += " · 支持项目单文件与多声部 ABC";
}

el("input-abc").addEventListener("toggle", async () => {
  const file = picked?.file;
  if (!file || !el("input-abc").open) return;
  try {
    const text = await file.text();
    if (picked?.file === file) el("input-abc-text").textContent = text.split(/\r?\n/).filter(line => !line.startsWith("% SCORES ")).join("\n");
  } catch {
    if (picked?.file === file) el("input-abc-text").textContent = "无法读取文件，请重新选择。";
  }
});

el("choose").addEventListener("click", () => el("source-file").click());
el("source-file").addEventListener("change", event => {
  selectFile(event.target.files[0]);
  event.target.value = "";
});
// 页内导航不改写 #job，防止用户浏览示例说明后刷新丢失当前任务。
el("jump-to-demo").addEventListener("click", event => {
  event.preventDefault();
  el("examples").scrollIntoView({ block: "nearest" });
  el("use-demo").focus({ preventScroll: true });
});
el("use-demo").addEventListener("click", event => {
  selectSource({ demo: event.currentTarget.value }, "D-G.123", "内置谱例 · 首调简谱 · 4 小节");
});
form.addEventListener("change", () => { el("format-hint").textContent = hints[form.elements.format.value]; });
const drop = el("drop-zone");
for (const type of ["dragover", "drop"]) {
  document.addEventListener(type, event => {
    if (event.dataTransfer && Array.from(event.dataTransfer.types).includes("Files")) event.preventDefault();
  });
}
drop.addEventListener("dragover", event => { event.preventDefault(); if (!busy) drop.classList.add("drag"); });
drop.addEventListener("dragleave", event => { if (!drop.contains(event.relatedTarget)) drop.classList.remove("drag"); });
drop.addEventListener("drop", event => {
  event.preventDefault();
  drop.classList.remove("drag");
  if (busy) return;
  if (event.dataTransfer.files.length !== 1) tell("source-error", "一次请选择一份主谱。需要时可另外附加 notation.json。");
  else selectFile(event.dataTransfer.files[0]);
});

function staffPages(job) {
  // 历史任务可能只有编辑器 SVG。分页 PNG 的显示页码与连续的接口页码也可能不同。
  if (job.info.staffPages?.length) return job.info.staffPages;
  return job.files.includes("editor") ? Array.from({ length: job.info.editorPages }, (_, i) => i + 1) : [];
}

function preview(kind) {
  const job = currentResult;
  if (!job) return;
  const staff = kind === "staff";
  const pages = staffPages(job);
  const page = Number(el("staff-page").value) || 1;
  el("staff-page-field").hidden = !staff || pages.length < 2;
  el("view-staff").setAttribute("aria-pressed", String(staff));
  el("view-numbered").setAttribute("aria-pressed", String(!staff));
  const image = el("preview-image");
  const full = el("full-view");
  if (staff) {
    const sheet = pageUrl(job.id, "sheet", page);
    const hasPdf = job.files.includes("staff");
    image.alt = `${job.name} · 五线谱第 ${pages[page - 1] || 1} 页`;
    image.src = job.info.staffPages?.length ? pageUrl(job.id, "staff-page", page)
      : pages.length ? sheet : fileUrl(job.id, "page");
    full.href = hasPdf ? fileUrl(job.id, "staff") : image.src;
    full.textContent = hasPdf ? "打开完整五线谱 PDF ↗" : "打开这页五线谱 ↗";
  } else {
    image.alt = job.name + " · 首调简谱";
    image.src = fileUrl(job.id, "numbered");
    full.href = image.src;
    full.textContent = "打开完整首调简谱 SVG ↗";
  }
  image.parentElement.scrollTop = 0;
}
el("view-staff").addEventListener("click", () => preview("staff"));
el("view-numbered").addEventListener("click", () => preview("numbered"));
el("staff-page").addEventListener("change", () => preview("staff"));
el("preview-image").addEventListener("error", () => {
  const img = el("preview-image");
  if (currentResult?.files.includes("editor") && img.src.includes("/staff-page/")) {
    img.src = pageUrl(currentResult.id, "sheet", 1);
    img.alt = currentResult.name + " · 五线谱编辑版首页";
    tell("warning", [...(currentResult.warnings || []), "这页印刷预览加载失败，已显示编辑版首页。"].join(" "));
  }
});

function showOriginal() {
  if (!currentResult?.info.optical || !el("source-review").open) return;
  const page = el("original-page").value;
  const url = pageUrl(currentResult.id, "original-page", page);
  el("original-image").src = url;
  el("original-link").href = url;
}
el("original-page").addEventListener("change", showOriginal);
el("source-review").addEventListener("toggle", showOriginal);

function showOriginalControls(job) {
  const optical = job.info.optical;
  const status = el("status");
  el("source-review").hidden = !optical;
  const editionLink = el("edition-source");
  editionLink.hidden = !optical?.edition;
  if (!optical) {
    status.textContent = "转换完成，可编辑文件已通过回读校验。";
    return;
  }
  // 成品能回读只说明编码完整，识谱结果仍需与上传原页逐音核对。
  status.textContent = "识读草稿已生成，请对照原页校正音高、节奏和声部。";
  if (optical.edition) {
    const edition = optical.edition;
    status.textContent = job.parent ? "当前版本已保存，可对照上传原页查看。"
      : "上传的每一页都已核对，可编辑谱取自下方标注的公开版本。";
    editionLink.href = edition.url;
    editionLink.textContent = edition.title + " · 公开谱源第 " + edition.firstPage + "–" + edition.lastPage + " 页 ↗";
  }
  el("original-page").replaceChildren(...Array.from({ length: optical.pages }, (_, i) =>
    new Option(`第 ${i + 1} 页`, String(i + 1))));
  showOriginal();
}

function showFacts(job) {
  const { optical, tonality: tone, midi } = job.info;
  const facts = [job.name, job.info.parts + " 个声部", job.info.bars + " 小节"];
  if (optical?.editionUnmatched) facts.push("公开版本未匹配，全谱按上传原页识读");
  if (optical) {
    facts.push(optical.pages + " 页" + (optical.kind === "staff" ? "五线谱" : "简谱") + " · " + optical.engine);
    for (const [part, octave] of Object.entries(optical.instrumentOctaves || {})) {
      facts.push("第 " + part + " 条乐器分谱 · 已指定实音" + (octave === 0 ? "与记谱同高" : octave < 0 ? "低八度" : "高八度"));
    }
    if (optical.keyMarks?.length) {
      const marks = optical.keyMarks.map(({ bar, key }) => {
        const signature = key.endsWith("m") ? "6=" + glyphs(key.slice(0, -1)) : "1=" + glyphs(key);
        return `第 ${bar} 小节 ${signature}`;
      });
      facts.push("原件调号 · " + marks.join(" → "));
    }
  }
  // 只有五线谱的升降号时，关系大调与小调仍有歧义，避免把识读出的调号当成确定的调式。
  if (optical?.kind === "staff" && !optical.edition && tone?.method === "原谱标注" && tone.keys?.length) {
    const signatures = tone.keys.map(([, name]) => "1=" + glyphs(minors.includes(name) ? majors[minors.indexOf(name)] : name));
    facts.push("识读调号 · " + signatures.join(" → ") + "（大小调式请对照原谱）");
  } else if (tone?.method === "调性待确认") {
    facts.push("音符不足以判定调性，暂以 1=C 记谱，可手动选调");
  } else if (tone?.method === "无固定音高") {
    facts.push("打击乐 · 无固定音高");
  } else if (tone?.keys?.length) {
    const keyLabels = tone.keys.map((k, i) => i === 0 && tone.method === "原始 MIDI 调号（开头暂用参照调）"
      ? "开头暂按 1=C 记谱" : keyName(k[1]));
    facts.push((tone.method || "原谱调号") + " · " + keyLabels.join(" → "));
    if (tone.method?.includes("推断") && tone.confidence?.alternative && tone.confidence.margin < 0.12) {
      facts.push("调式待确认，另一候选为 " + keyName(tone.confidence.alternative));
    }
    if (tone.method === "原始 MIDI 调号" && tone.confidence?.candidate) {
      facts.push("音符分布也支持 " + keyName(tone.confidence.candidate) + "，可手动确认");
    }
  } else if (job.info.keys?.length) facts.push((tone?.method || "原谱调号") + " · " + job.info.keys.join(" → "));
  if (midi) {
    facts.push("MIDI 原件 " + midi.sourceNotes + " 个起音，成谱 " + midi.scoreNotes + " 个");
    facts.push("其中 " + midi.matchedEighthBeat + " 个按同声部、同音高对齐（允许相差 ⅛ 个四分音符）");
  }
  tell("result-meta", facts.join(" · "));
  tell("warning", job.warnings?.join(" "));
}

function showOutputs(job) {
  // 仅展示服务端已确认生成的产物。某一路排版失败时，其他下载和编辑入口仍可用。
  const links = el("downloads");
  links.replaceChildren();
  const labels = { editable: "下载" + formatNames[job.format], staff: "五线谱 PDF", numbered: "首调简谱 SVG" };
  for (const kind of ["editable", "staff", "numbered"]) {
    if (!job.files.includes(kind)) continue;
    const link = document.createElement("a");
    link.className = "button";
    link.href = fileUrl(job.id, kind) + "?download=1";
    link.textContent = labels[kind] + " ↓";
    links.append(link);
  }
  links.hidden = !links.childElementCount;
  const staff = job.files.includes("page") || job.files.includes("editor");
  el("staff-page").replaceChildren(...staffPages(job).map((n, i) =>
    new Option("第 " + n + " 页", String(i + 1))));
  const numbered = job.files.includes("numbered");
  el("view-staff").hidden = !staff;
  el("view-numbered").hidden = !numbered;
  el("preview").hidden = !(staff || numbered);
  if (staff || numbered) preview(staff ? "staff" : "numbered");
  el("edit-launch").hidden = !job.files.includes("editor");
  el("open-numbered").hidden = el("edit-numbered").hidden = !job.files.includes("numbered");
  el("abc-read").hidden = !job.files.includes("abc-text");
  el("abc-read").open = false;
  el("abc-body").textContent = "";
}

function showResult(job) {
  currentResult = job;
  picked = { revision: job.id };
  // 当前母谱已经记录指定调号和中途转调。回退、换格式时不可套用上一次的手动选择。
  resetKeyChoice();
  el("drop-zone").classList.add("has-source");
  form.elements.format.value = job.format;
  el("format-hint").textContent = hints[job.format];
  el("source-name").textContent = job.name;
  el("source-kind-field").hidden = true;
  el("edition-field").hidden = true;
  el("voices-field").hidden = !(job.info.voicing || job.info.midi);
  el("voices").value = job.info.voicing || "auto";
  el("source-detail").textContent = "当前版本已载入，可继续修改或换格式导出。";
  el("supplement").hidden = true;
  el("input-abc").hidden = true;
  el("input-abc").open = false;
  el("input-abc-text").textContent = "";
  el("companion").value = "";
  controls(false);
  steps(3, true);
  showOriginalControls(job);
  showFacts(job);
  showOutputs(job);
  parentLink(job.parent);
  document.dispatchEvent(new CustomEvent("score-ready", { detail: job }));
}

function parentLink(parent) {
  const valid = jobIdPattern.test(parent);
  el("previous").hidden = !valid;
  if (valid) el("previous").href = "#job=" + parent;
}
el("previous").addEventListener("click", event => {
  event.preventDefault();
  if (busy) return;
  history.replaceState(null, "", el("previous").hash);
  openSavedJob();
});
el("abc-read").addEventListener("toggle", async () => {
  const job = currentResult;
  if (!el("abc-read").open || !job || !job.files.includes("abc-text")) return;
  try {
    const reply = await fetch(fileUrl(job.id, "abc-text"));
    if (!reply.ok) throw new Error();
    const text = await reply.text();
    if (currentResult === job) el("abc-body").textContent = text;
  } catch {
    if (currentResult === job) el("abc-body").textContent = "暂时无法载入正文，请重新展开。";
  }
});

// 新转换、换格式和编辑都只提交一次。断线时只重试查询，避免重复排队或重复应用修改。
async function submitJob(data, ticket) {
  const response = await fetch(jobsUrl, {
    method: "POST",
    headers: { "X-Scores-Client": "web" },
    body: data
  });
  const reply = await response.json().catch(() => null);
  if (ticket !== generation) return;
  if (!response.ok || !jobIdPattern.test(reply?.id)) {
    throw new Error(reply?.error || "未收到任务编号，请检查连接后重试。");
  }
  history.replaceState(null, "", "#job=" + reply.id);
  // 换格式或编辑都要等到新任务被接受后再收起当前版本。编辑期间保留编辑面板。
  if (currentResult) clearResult(data.has("parent"));
  await follow(reply.id, ticket);
}

function showFailure(message, warning, parent) {
  controls(false);
  steps(-1);
  el("status").textContent = message;
  tell("warning", warning);
  parentLink(parent);
  document.dispatchEvent(new Event("score-failed"));
}

const pause = ms => new Promise(resolve => setTimeout(resolve, ms));
async function follow(id, ticket) {
  const pollMs = 900;
  let delay = pollMs;
  while (ticket === generation) {
    let job;
    try {
      const response = await fetch(jobUrl(id), { cache: "no-store" });
      if (ticket !== generation) return;
      if (response.status === 404) {
        showFailure("未找到此任务，可以重新上传。");
        return;
      }
      if (!response.ok) throw new Error("unavailable");
      job = await response.json();
    } catch {
      if (ticket !== generation) return;
      el("status").textContent = "暂时无法读取进度，恢复连接后会自动继续。";
      delay = Math.min(delay * 2, 8000);
      await pause(delay);
      continue;
    }
    if (ticket !== generation) return;
    delay = pollMs;
    if (job.state === "done") {
      showResult(job);
      return;
    }
    if (job.state === "failed") {
      showFailure("这份谱未能完成转换。", job.error, job.parent);
      return;
    }
    const index = job.step === "绘制展示谱" ? 2 : job.step === "转换并回读校验" ? 1 : 0;
    steps(index);
    el("status").textContent = job.state === "queued" ? "已进入转换队列。" : (job.step || "读取原谱") + "…";
    await pause(delay);
  }
}

el("source-kind").addEventListener("change", () => { el("edition-field").hidden = el("source-kind").value === "numbered"; });
form.addEventListener("submit", async event => {
  event.preventDefault();
  if (!picked || busy) return;
  const companion = el("companion").files[0];
  if (!el("supplement").hidden && companion && (!/\.json$/i.test(companion.name) || !companion.size || companion.size > maxFile)) {
    tell("source-error", "请选择非空的 notation.json，文件最多 8 MiB。");
    return;
  }
  const data = new FormData();
  data.set("format", form.elements.format.value);
  if (!el("source-kind-field").hidden) data.set("sourceKind", el("source-kind").value);
  if (!el("edition-field").hidden && el("compare-edition").checked) data.set("compareEdition", "on");
  data.set("key", el("key-choice").value);
  if (!el("voices-field").hidden) data.set("voicing", el("voices").value);
  // 主输入四选一。换格式时传 from，以已编辑的母谱为准。编辑操作另传 parent。
  if (picked.file) data.set("source", picked.file);
  else if (picked.revision) data.set("from", picked.revision);
  else data.set("demo", picked.demo);
  if (!el("supplement").hidden && companion) data.set("notation", companion);
  const ticket = ++generation;
  if (!currentResult) clearResult();
  tell("source-error", "");
  controls(true);
  steps(0);
  el("status").textContent = "正在提交原谱…";
  el("result").scrollIntoView({ block: "nearest" });
  try {
    await submitJob(data, ticket);
  } catch (error) {
    if (ticket !== generation) return;
    controls(false);
    steps(-1);
    el("status").textContent = currentResult ? "提交未完成。仍可查看、编辑或下载当前版本。" : "提交未完成。";
    const message = error instanceof TypeError ? "网络连接中断，请稍后重试。" : error.message;
    tell("warning", [message, ...(currentResult?.warnings || [])].join(" "));
  }
});

function openSavedJob() {
  if (!location.hash.startsWith("#job=")) return;
  const id = location.hash.slice(5);
  if (!jobIdPattern.test(id) || currentResult?.id === id) return;
  picked = null;
  clearResult();
  controls(true);
  follow(id, ++generation);
}
window.addEventListener("hashchange", openSavedJob);
openSavedJob();
