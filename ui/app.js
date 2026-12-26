"use strict"
const get = id => document.getElementById(id),
  root = get("mat")
const talk = get("talk"),
  items = get("items"),
  filter = get("filter"),
  output = get("output")
const make = (p, tag, cls, text) => {
  const n = document.createElement(tag);
  n.className = cls;
  n.textContent = text;
  p.append(n);
  return n
}
const action = (p, cls, text, fn) => {
  const b = make(p, "button", cls, text);
  b.onclick = e => {
    e.stopPropagation();
    fn()
  };
  return b
}

const title = () => get("mtitle").value.trim() || "Untitled meeting"

let estimatedCost = "", actualCost = null, extractionMs = null

function dollars(value) {
  return value === 0 ? "$0.00" : value < 0.0001 ? "<$0.0001" :
    "$" + value.toFixed(4).replace(/0$/, "")
}

function validCost(value) {
  return Number.isFinite(value) && value >= 0
}

function showCost() {
  const nav = get("phase")
  const reviewStage = !get("workspace").hidden
  nav.querySelector(".metrics")?.remove()
  if (!reviewStage && (get("entry").hidden || !notes.value.trim())) return
  const metrics = make(nav, "div", "metrics", "")
  if (reviewStage) {
    const time = make(metrics, "div", "time", "")
    make(time, "span", "", "Extraction time")
    const duration = extractionMs === null ? "Unavailable" :
      extractionMs < 100 && extractionMs > 0 ? "<0.1 s" : (extractionMs / 1000).toFixed(1) + " s"
    make(time, "b", "", duration)
    time.title = "Time from starting extraction to receiving results, including network time."
  }
  const group = make(metrics, "div", "cost", "")
  group.setAttribute("aria-live", "polite")
  const label = reviewStage ? "Actual extraction cost" : "Estimated extraction cost"
  make(group, "span", "", label)
  const price = reviewStage ? (validCost(actualCost) ? dollars(actualCost) : "Unavailable") : estimatedCost
  make(group, "b", "", price)
  group.title = reviewStage ? "USD from recorded token usage at configured rates. Your invoice may differ." :
    "Estimated USD for this meeting. Actual cost can fall outside the range."
}

function phase(i) {
  const nav = get("phase");
  nav.replaceChildren();
  ["Meeting", "Processing", "Review", "Follow-up"].forEach((s, j) => {
    if (j) make(nav, "span", "", "›")
    make(nav, i === j ? "b" : "span", "", (j + 1) + "  " + s)
  })
  showCost()
}

function screen(i) {
  ;
  ["entry", "wait", "workspace"].forEach((id, j) => get(id).hidden = i !== j)
  phase(i)
}

let cards, chosen, removed = [],
  editing = null,
  questions = [],
  running = false
let original = "",
  sample = false,
  customPeople = false,
  countVersion = 0,
  timer
const notes = get("notes")
const demo = [
  "Anna: We need to finish the factory retrofit before the inspection.",
  "Theo: I'll send the revised floor plan by Tuesday.",
  "Iris: I'll book the safety inspection by Friday.",
  "Anna: Should we invite the contractor to the walkthrough?",
  "Theo: Let's leave that open until we have the inspection date.",
  "Anna: I'll circulate the access list tomorrow."
]
const saved = {
  actions: [
      ["Send the revised floor plan", "Theo", "Tuesday", 1],
      ["Book the safety inspection", "Iris", "Friday", 2],
      ["Circulate the access list", "Anna", "Tomorrow", 5]
    ]
    .map(([task, owner, deadline, i]) => ({
      task,
      owner,
      deadline,
      evidence: [demo[i]]
    })),
  questions: [{
    question: "Should the contractor attend the walkthrough?",
    passage: demo[3]
  }]
}

// Build the source text once per review. Shared endpoints let overlapping
// evidence use the same text without inserting duplicate passages.
let references = new WeakMap()
let highlighted = []
function prepareTranscript() {
  references = new WeakMap()
  highlighted = []
  const ranges = new Map()
  const edges = new Set([0, original.length])
  for (const card of [...cards, ...questions, ...removed.map(r => r.c)]) {
    const spans = []
    for (const quote of card.evidence) {
      if (!quote) continue
      const start = original.indexOf(quote)
      if (start < 0) continue
      const end = start + quote.length
      edges.add(start)
      edges.add(end)
      spans.push([start, end])
    }
    ranges.set(card, spans)
  }
  const body = document.createElement("div")
  body.className = "speech"
  const offsets = [...edges].sort((a, b) => a - b)
  const positions = new Map(offsets.map((offset, i) => [offset, i]))
  const segments = []
  for (const [card, spans] of ranges) {
    const matches = new Set()
    for (const [start, end] of spans) {
      for (let i = positions.get(start); i < positions.get(end); i++) {
        segments[i] ??= document.createElement("span")
        matches.add(i)
      }
    }
    references.set(card, [...matches].sort((a, b) => a - b).map(i => segments[i]))
  }
  for (let i = 0; i + 1 < offsets.length; i++) {
    const text = original.slice(offsets[i], offsets[i + 1])
    if (segments[i]) segments[i].textContent = text
    body.append(segments[i] || text)
  }
  talk.replaceChildren(body)
  talk.scrollTop = 0
}

function focusCard(c) {
  chosen = c
  for (const row of items.children) row.classList.toggle("active", !!c && row.card === c)
  const matches = references.get(c) || []
  if (highlighted !== matches) {
    for (const node of highlighted) node.classList.remove("lit")
    for (const node of matches) node.classList.add("lit")
    highlighted = matches
  }
  get("warn").hidden = !c || !!matches.length
  const label = matches.length ? (c.question ? "Review question" : "Source for task " + c.id) : ""
  if (get("ref").textContent !== label) get("ref").textContent = label
  if (matches.length) talk.scrollTop = matches[0].offsetTop - talk.clientHeight * .35
}

function showQuestions() {
  if (!questions.length) return
  make(items, "strong", "speech", "Outstanding questions")
  for (const q of questions) {
    const box = make(items, "article", "notice", "")
    box.card = q
    box.onclick = () => focusCard(q)
    action(box, "task", q.question, () => focusCard(q))
    const tools = make(box, "div", "tools", "")
    action(tools, "", "Edit", () => {
      const answer = prompt("Outstanding question", q.question)?.trim()
      if (answer) {
        q.question = answer;
        paint()
      }
    })
    action(tools, "remove", "Remove", () => remove(questions, q))
  }
}

function remove(list, c) {
  const index = list.indexOf(c)
  removed.push({
    list,
    c,
    index
  })
  list.splice(index, 1)
  paint()
}

function paint() {
  phase(2)
  save()
  const pending = cards.filter(c => !c.done).length
  const included = cards.length - pending
  get("ready").textContent = included + " resolved " + (included === 1 ? "task" : "tasks") + " included"
  get("excluded").textContent = pending + " pending " + (pending === 1 ? "task" : "tasks") +
    (pending ? " listed separately in the export." : ".") + (removed.length ? " · " + removed.length + " removed (included in export)" : "")
  get("summary").disabled = (!cards.length && !questions.length && !removed.length) || !!editing
  get("summary").textContent = "Preview export →"
  root.querySelector("main").hidden = false
  root.querySelector("footer").hidden = false
  get("progress").textContent = (cards.length - pending) + " resolved · " + pending + " pending"
  get("total").textContent = "Action items (" + cards.length + ")"
  get("undo").disabled = !removed.length
  output.hidden = true
  const list = cards.filter(c => filter.value === "All" || c.done === (filter.value === "Resolved"))
  if (!list.includes(chosen) && !questions.includes(chosen)) chosen = list[0]
  const top = items.scrollTop;
  items.replaceChildren()
  showQuestions()
  if (!list.length) make(items, "div", "speech", cards.length ? "No items in this view." :
    "No action items found. Check the transcript for missed commitments.")
  for (const c of list) {
    const box = make(items, "article", "", "");
    box.card = c
    box.onclick = e => {
      if (e.target.tagName !== "INPUT") focusCard(c)
    }
    const head = make(box, "div", "row", "")
    make(head, "span", "num", String(c.id).padStart(2, "0"))
    action(head, "task", c.task, () => focusCard(c))
    if (c.done) make(head, "small", "", "✓ Resolved")
    if (editing === c) {
      const fields = make(box, "div", "fields", "")
      const inputs = ["task", "owner", "deadline"].map(k => {
        const l = make(fields, "label", "", k[0].toUpperCase() + k.slice(1));
        const input = make(l, "input", "", "");
        input.value = c[k];
        return input
      })
      action(box, "primary", "Save", () => {
        if (!inputs[0].value.trim()) return inputs[0].focus();
        [c.task, c.owner, c.deadline] = inputs.map(i => i.value.trim());
        c.done = false;
        editing = null;
        paint()
      })
      action(box, "", "Cancel", () => {
        editing = null;
        paint()
      })
      continue
    }
    make(box, "div", "meta", (c.owner || "Unassigned") + "  ·  " + (c.deadline ? "Due " + c.deadline :
      "No deadline"))
    const tools = make(box, "div", "tools", "")
    action(tools, c.done ? "" : "primary", c.done ? "Mark pending" : "Resolve", () => {
      chosen = c;
      c.done = !c.done;
      paint()
    })
    action(tools, "", "Edit", () => {
      chosen = c;
      editing = c;
      paint()
    })
    action(tools, "remove", "Remove", () => {
      remove(cards, c)
    });
    {
      const reason = make(box, "div", "reason", ""),
        input = make(reason, "input", "", "");
      input.placeholder = "Reason (optional)";
      input.setAttribute("aria-label", "Reason for task " + c.id)
      const save = () => {
        if (input.value.trim()) {
          c.note = [c.note, input.value].filter(Boolean).join("\n");
          chosen = c;
          paint()
        }
      }
      action(reason, "", "Enter", save);
      input.onkeydown = e => {
        if (e.key === "Enter") save()
      }
    }
    if (c.note) {
      const comment = make(box, "div", "comment", c.note)
      comment.title = c.note
    }
  }
  items.scrollTop = top;
  focusCard(chosen)
}
filter.onchange = () => {
  items.scrollTop = 0;
  editing = null;
  paint()
}
get("undo").onclick = () => {
  const {
    list,
    c,
    index
  } = removed.pop();
  chosen = c;
  list.splice(index, 0, c);
  filter.value = "All";
  paint();
  const row = items.querySelector(".active");
  if (row) items.scrollTop = row.offsetTop - 8
}
get("summary").onclick = () => {
  if (!output.hidden) {
    paint();
    return
  }
  output.replaceChildren();
  output.hidden = false
  root.querySelector("main").hidden = true
  root.querySelector("footer").hidden = true
  get("summary").textContent = "← Back to review"
  const sheet = make(output, "div", "sheet", "")
  make(sheet, "small", "", "MEETING FOLLOW-UP")
  phase(3)
  make(sheet, "h2", "", title())
  const info = ["mdate", "mwho", "mdept", "mpeople"].map(id => get(id).value.trim()).filter(Boolean)
    .join(" · ")
  make(sheet, "small", "", info)
  const lines = [title() + " · Meeting follow-up", info]
  const removedItems = removed.map(({list, c}) => list === cards ? c :
    {task: "Question – " + c.question, owner: "—", deadline: "—"})
  function taskSection(entries, heading, cls) {
    const rows = entries.map(c =>
      [c.task, c.owner || "Unassigned", c.deadline || "No deadline"])
    if (!rows.length) return
    const section = make(sheet, "div", cls, "")
    make(section, "h3", "", heading)
    const table = make(section, "div", "", "")
    for (const row of [["Task", "Owner", "Deadline"], ...rows]) {
      const line = make(table, "div", "entry", "")
      for (const value of row) make(line, "span", "", value)
    }
    lines.push("", heading, ...rows.map((r, i) => (i + 1) + ". " + r.join(" · ")))
  }
  taskSection(cards.filter(c => c.done), "Confirmed action items", "confirmed")
  if (questions.length) {
    make(sheet, "h3", "", "Outstanding questions")
    for (const q of questions) make(sheet, "p", "", q.question)
    lines.push("", "Outstanding questions", ...questions.map(q => q.question))
  }
  taskSection(removedItems, "Removed items", "removed")
  taskSection(cards.filter(c => !c.done), "Unresolved items", "unresolved")
  make(sheet, "p", "", "Prepared with AI assistance.")
  const tools = make(sheet, "div", "tools", "")
  const text = [...lines, "", "Prepared with AI assistance."].join("\n")
  const copy = action(tools, "primary", "Copy follow-up", async () => {
    try {
      await navigator.clipboard.writeText(text);
      copy.textContent = "Copied"
    } catch {
      manual.hidden = false;
      manual.select();
      copy.textContent = "Select and copy below"
    }
  })
  const manual = make(sheet, "textarea", "", "");
  manual.hidden = true;
  manual.readOnly = true;
  manual.rows = 6;
  manual.style.width = "100%";
  manual.value = text;
  manual.setAttribute("aria-label", "Follow-up text")
  if (cards.some(c => !c.done)) action(tools, "", "Review pending tasks", () => {
    filter.value = "Pending";
    filter.onchange()
  })

  const formats = make(sheet, "div", "tools", "")
  formats.style.marginTop = "14px"
  for (const [label, ext] of Object.entries({
      Word: "docx",
      Excel: "xlsx",
      PDF: "pdf"
    }))
    action(formats, "", "Download " + label, async () => {
      try {
        const data = {
          ...metadata(),
          items: [...cards, ...removedItems].map((c, i) => ({
            task: c.task,
            owner: c.owner,
            deadline: c.deadline,
            removed: i >= cards.length,
            resolved: i < cards.length && c.done
          })),
          questions: questions.map(q => q.question)
        }
        const r = await post("/follow-up/" + ext, data)
        if (!r.ok) throw Error()
        download(await r.blob(), "Meeting follow-up." + ext)
      } catch {
        error("Export failed. Check your fields or copy the follow-up.")
      }
    })
}


function error(message = "") {
  get("error").textContent = message
  get("error").hidden = !message
}

function post(path, data, headers = {}) {
  return fetch(path, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...headers
    },
    body: JSON.stringify(data)
  })
}
const ids = {
  title: "mtitle",
  date: "mdate",
  organizer: "mwho",
  department: "mdept",
  participants: "mpeople"
}

function metadata() {
  return {
    ...Object.fromEntries(Object.entries(ids).map(([k, id]) => [k, get(id).value.trim()])),
    title: title()
  }
}
for (const id of Object.values(ids)) get(id).oninput = () => {
  if (id === "mpeople") customPeople = true
  if (cards && original === notes.value.trim()) save()
}

function setup(useDemo) {
  if (dirty && !confirm("Leave the current meeting? Save a meeting file first if needed.")) return
  const now = new Date()
  get("mdate").value = new Date(now.getTime() - now.getTimezoneOffset() * 60000).toISOString().slice(0,
    10)
  get("mtitle").value = useDemo ? "Factory retrofit" : ""
  get("mdept").value = useDemo ? "Operations" : ""
  get("mwho").value = ""
  get("mpeople").value = useDemo ? "Anna, Theo, Iris" : ""
  customPeople = false
  notes.value = useDemo ? demo.join("\n\n") : ""
  sample = useDemo
  actualCost = null
  extractionMs = null
  cards = null
  highlighted = []
  references = new WeakMap()
  talk.replaceChildren()
  removed = []
  previous = ""
  dirty = false
  original = ""
  fileName = null
  error()
  count()
  screen(0)
}
const resetDialog = get("resetDialog")
get("resetSession").onclick = () => {
  if (running) return
  resetDialog.returnValue = "cancel"
  resetDialog.showModal()
}
resetDialog.onclose = () => {
  if (resetDialog.returnValue !== "reset" || running) return
  // Only forget this tracker's fingerprints. Saved files and folder access are independent.
  extracted.clear()
  try {
    for (const key of Object.keys(sessionStorage)) {
      if (key.startsWith("tracker:extracted:")) sessionStorage.removeItem(key)
    }
  } catch { /* Storage can be disabled. */ }
  dirty = false
  chosen = editing = null
  questions = []
  filter.value = "All"
  output.hidden = historyPanel.hidden = true
  for (const node of [talk, items, output, get("archive"), get("reviewtitle"), get("source"),
      get("ready"), get("excluded"), get("progress"), get("total")]) node.replaceChildren()
  get("file").value = ""
  get("undo").disabled = true
  storage.textContent = folder ? "Connected · " + folder.name : "Session only"
  setup(false)
  get("mtitle").focus()
}
get("sample").onclick = () => setup(true)
get("new").onclick = () => setup(false)
get("back").onclick = () => {
  screen(0);
  count()
}
get("resume").onclick = () => {
  if (notes.value.trim() !== original && !confirm(
      "Restore the transcript used in this review? This replaces your draft.")) return
  notes.value = original
  sample = original === demo.join("\n\n")
  count()
  review()
}
notes.oninput = () => {
  sample = notes.value.trim() === demo.join("\n\n");
  count()
}

function count() {
  const version = ++countVersion,
    transcript = notes.value.trim()
  clearTimeout(timer)
  estimatedCost = sample ? "$0.00" : "Calculating..."
  showCost()
  get("resume").hidden = !cards
  get("mode").textContent = sample ? "Saved sample" : "Live mode"
  get("disclosure").textContent = sample ? "Saved example · No API calls" :
    "Live extraction sends the transcript to OpenAI and uses API credits."
  get("run").textContent = sample ? "Extract action items →" : "Extract"
  get("run").disabled = !transcript || !sample
  get("download").disabled = !cards || transcript !== original
  get("tokens").textContent = "Counting tokens…"
  get("warning").hidden = true
  timer = setTimeout(async () => {
    try {
      const r = await post("/token-count", {
        transcript,
        include_participants: true, include_cost: !sample
      })
      const data = await r.json()
      if (version !== countVersion) return
      if (!r.ok) throw Error()
      if (!sample) {
        const range = data.cost_range_usd
        estimatedCost = validCost(range?.low) && validCost(range.high) && range.high >= range.low ?
          dollars(range.low) + "\u2013" + dollars(range.high) : "Unavailable"
        showCost()
      }
      get("tokens").textContent = data.input_tokens.toLocaleString() + " input tokens"
      get("warning").hidden = !data.over_limit
      if (!customPeople) {
        get("mpeople").value = data.participants.join(", ");
        if (cards && original === transcript) save()
      }
      get("run").disabled = !transcript
      if (cards && original === transcript && !get("workspace").hidden) get("source").textContent =
        get("tokens").textContent
    } catch {
      if (version !== countVersion) return
      get("tokens").textContent = "Token count unavailable"
      if (!sample) estimatedCost = "Unavailable"
      showCost()
    }
  }, 200)
}

function review() {
  screen(2)
  get("historyPanel").hidden = true
  get("download").disabled = false
  get("reviewtitle").textContent = title()
  get("source").textContent = get("tokens").textContent
  paint()
}

function stages(index) {
  const host = get("stages")
  if (host.dataset.stage === String(index)) return
  host.dataset.stage = index
  host.replaceChildren()
  const percent = [5, 20, 55, 80, 95][index]
  get("meter").style.width = percent + "%"
  get("estimate").textContent = percent + "% estimated";
  ["Reading the transcript", "Identifying commitments", "Reviewing action items",
    "Checking for duplicates", "Preparing your follow-up"
  ].forEach((s, j) =>
    make(host, "div", "step" + (index === j ? " on" : ""), (j < index ? "✓  " : j === index ? "◉  " :
      "○  ") + s))
}
async function extract(transcript) {
  const headers = {
    "X-Meeting-Progress": crypto.randomUUID().replaceAll("-", "")
  }
  stages(0)
  screen(1)
  let busy = false,
    finished = false
  const poll = setInterval(async () => {
    if (busy) return
    busy = true
    try {
      const r = await fetch("/progress", {
        headers
      })
      const {
        step
      } = await r.json()
      if (!finished && Number.isInteger(step)) stages(step)
    } catch {
      /* Extraction continues if a progress update is lost. */ } finally {
      busy = false
    }
  }, 500)
  try {
    const r = await post("/extract", {
      transcript,
      model: "gpt-4.1-mini",
      second_model: "gpt-4.1",
      weighted_matching: true,
      review_model: "gpt-6.2-sol"
    }, headers)
    const data = await r.json()
    if (!r.ok) throw Error(data.error || "Processing failed. Please retry.")
    return data
  } finally {
    finished = true;
    clearInterval(poll)
  }
}

function resetReview() {
  prepareTranscript()
  chosen = null
  editing = null
  filter.value = "All"
  items.scrollTop = 0
  review()
}
// Remember only fingerprints in this tab, never transcript text in web storage.
const extracted = new Set()
async function transcriptKey(text) {
  const normalized = text.trim().replace(/\s+/g, " ")
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(normalized))
  return "tracker:extracted:" + Array.from(new Uint8Array(digest), b => b.toString(16).padStart(2, "0")).join("")
}

function remember(key) {
  extracted.add(key)
  try { sessionStorage.setItem(key, "1") } catch { /* Memory still works. */ }
}

function alreadyExtracted(key) {
  if (extracted.has(key)) return true
  try { return sessionStorage.getItem(key) === "1" } catch { return false }
}

function approveExtraction(repeat) {
  const dialog = get("repeat")
  get("repeatTitle").textContent = repeat ? "Extract this transcript again?" : "OpenAI API charges apply"
  get("repeatMessage").textContent =
    (repeat ? "This transcript has already been processed. " : "") +
    (sample ? "This saved sample is free." :
      repeat ? "Sending it to OpenAI again may incur additional API charges." :
        "This will send your transcript to OpenAI and use your paid API credits.") +
    (dirty ? " Unsaved changes to the current review will be lost." : "")
  get("chargeEstimate").hidden = sample
  get("chargeRange").textContent = sample ? "" : estimatedCost
  get("chargeNote").hidden = sample || !estimatedCost.startsWith("$")
  get("approveExtraction").textContent = repeat ? "Extract again" : "Confirm extraction"
  dialog.returnValue = "cancel"
  return new Promise(resolve => {
    dialog.addEventListener("close", () => resolve(dialog.returnValue === "approve"), {once: true})
    dialog.showModal()
  })
}

get("run").onclick = async () => {
  if (running) return
  const transcript = notes.value.trim()
  if (!transcript) return
  running = true
  try {
    const key = await transcriptKey(transcript)
    if (transcript !== notes.value.trim()) return
    const repeat = alreadyExtracted(key)
    if (!sample || repeat) {
      if (!await approveExtraction(repeat)) return
    } else if (dirty && !confirm("Start another review? Unsaved edits to the old review will be lost.")) {
      return
    }
    if (transcript !== notes.value.trim()) return
    error()
    const started = performance.now()
    const result = sample ? saved : await extract(transcript)
    const duration = sample ? 0 : performance.now() - started
    const next = result.actions.map((a, i) => ({
      id: i + 1,
      task: a.task,
      owner: a.owner || "",
      deadline: a.deadline_display || a.deadline || "",
      evidence: [...new Set([...(a.evidence || []), ...Object.values(a.predictions || {})
        .flatMap(p => p?.evidence || []), a.compound?.quote
      ].filter(Boolean))],
      done: false,
      note: ""
    }))
    questions = [...(result.questions || []).map(q => ({
        question: q.question,
        evidence: q.passage ? [q.passage] : []
      })),
      ...(result.manual_questions || []).map(question => ({
        question,
        evidence: []
      }))
    ]
    if (Object.keys(result.question_warnings || {}).length) error(
      "Some questions lacked verified evidence. Check the transcript for unresolved issues.")
    remember(key)
    extractionMs = duration
    actualCost = sample ? 0 : validCost(result.extraction_usd) ? result.extraction_usd : null
    removed = []
    cards = next
    original = transcript
    fileName = null
    previous = ""
    resetReview()
  } catch (e) {
    screen(0);
    error(e.message || "Processing failed. Your transcript is unchanged.")
  } finally {
    running = false
  }
}


let folder = null,
  fileName = null,
  writes = Promise.resolve(),
  previous = "",
  dirty = false
const storage = get("storage"),
  historyPanel = get("historyPanel")

function download(blob, name) {
  const link = document.createElement("a")
  link.href = URL.createObjectURL(blob)
  link.download = name
  link.click()
  setTimeout(() => URL.revokeObjectURL(link.href), 30000)
}

function snapshot() {
  return JSON.stringify({
    version: 1,
    extraction_usd: actualCost,
    extraction_ms: extractionMs,
    meeting: metadata(),
    transcript: original,
    cards,
    removed: removed.map(({list, c, index}) => ({kind: list === cards ? "task" : "question", c, index})),
    questions
  })
}
get("download").onclick = () => {
  download(new Blob([snapshot()], {
    type: "application/json"
  }), fileName || crypto.randomUUID() + ".meeting.json")
  dirty = false
}

function save() {
  const data = snapshot()
  if (data === previous) return
  if (!folder) storage.textContent = "Session only"
  previous = data
  dirty = true
  if (!folder) return
  fileName ??= crypto.randomUUID() + ".meeting.json"
  const target = folder,
    name = fileName
  storage.textContent = "Saving…"
  writes = writes.then(async () => {
    const file = await target.getFileHandle(name, {
      create: true
    })
    const stream = await file.createWritable()
    await stream.write(data)
    await stream.close()
    if (target === folder && name === fileName && previous === data) {
      dirty = false
      storage.textContent = "Saved in " + target.name
    }
  }).catch(() => {
    previous = ""
    storage.textContent = "Save failed"
    error("Folder access failed. Save a meeting file to keep your changes.")
  })
}
addEventListener("beforeunload", e => {
  if (dirty || running) {
    e.preventDefault();
    e.returnValue = true
  }
})

function validate(data) {
  const validText = s => typeof s === "string"
  const evidence = c => Array.isArray(c.evidence) && c.evidence.every(validText)
  const task = c => [c.task, c.owner, c.deadline, c.note].every(validText) && c.task.trim() &&
    Number.isSafeInteger(c.id) && typeof c.done === "boolean" && evidence(c)
  const question = q => validText(q.question) && evidence(q)
  data.removed ??= []
  if (data.version !== 1 || !validText(data.transcript) || !data.transcript.trim() ||
    !Object.keys(ids).every(k => validText(data.meeting[k])) ||
    !Array.isArray(data.cards) || !data.cards.every(task) ||
    !Array.isArray(data.questions) || !data.questions.every(question) ||
    !Array.isArray(data.removed) || !data.removed.every(r =>
      Number.isSafeInteger(r.index) && r.index >= 0 &&
      (r.kind === "task" ? task(r.c) : r.kind === "question" && question(r.c))))
    throw Error()
  return data
}
async function openMeeting(file, name = null) {
  try {
    const data = validate(JSON.parse(await file.text()))
    if (running) {
      preview(data);
      return
    }
    if (dirty && !confirm("Leave the current review? Unsaved edits will be lost.")) return
    error()
    for (const [key, id] of Object.entries(ids)) get(id).value = data.meeting[key]
    customPeople = true
    original = notes.value = data.transcript
    sample = original === demo.join("\n\n")
    extractionMs = validCost(data.extraction_ms) ? data.extraction_ms : null
    remember(await transcriptKey(original))
    actualCost = validCost(data.extraction_usd) ? data.extraction_usd : null
    cards = data.cards
    questions = data.questions
    removed = data.removed.map(({kind, c, index}) => ({
      list: kind === "task" ? cards : questions, c, index
    }))
    fileName = name
    previous = snapshot()
    dirty = false
    count()
    resetReview()
  } catch {
    error("Unable to open this meeting. Choose a valid tracker meeting file.")
  }
}

function preview(data) {
  const panel = get("archive")
  panel.replaceChildren()
  make(panel, "strong", "", data.meeting.title + " · Read only while processing")
  for (const c of data.cards) make(panel, "p", "", (c.done ? "Resolved" : "Pending") + " · " + c.task +
    " · " + c.owner + " · " + c.deadline)
  action(panel, "", "Back to history", listMeetings)
}
get("open").onclick = () => get("file").click()
get("file").onchange = e => {
  const file = e.target.files[0]
  if (file) openMeeting(file)
  e.target.value = ""
}
async function listMeetings() {
  const panel = get("archive")
  panel.replaceChildren()
  if (!folder) return
  try {
    await writes
    const files = []
    for await (const handle of folder.values()) {
      if (handle.kind !== "file" || !handle.name.endsWith(".meeting.json")) continue
      const file = await handle.getFile()
      try {
        const data = validate(JSON.parse(await file.text()))
        files.push({
          file,
          label: data.meeting.date + " · " + data.meeting.title + " · " + data.cards.length +
            " tasks"
        })
      } catch {
        /* Skip unrelated or damaged files. */ }
    }
    panel.replaceChildren()
    for (const {
        file,
        label
      }
      of files.sort((a, b) => b.file.lastModified - a.file.lastModified)) {
      const row = make(panel, "div", "step", "")
      action(row, "", label, async () => {
        try {
          await writes
          const handle = await folder.getFileHandle(file.name)
          await openMeeting(await handle.getFile(), file.name)
        } catch {
          error("Unable to read this file. Reconnect the folder.")
        }
      })
    }
    if (!files.length) make(panel, "small", "", "No saved meetings yet.")
  } catch {
    error("Unable to read this folder. Reconnect it or open a meeting file.")
  }
}
get("history").onclick = () => {
  historyPanel.hidden = !historyPanel.hidden
  if (!historyPanel.hidden) listMeetings()
}
const connect = get("connect")
if (!window.showDirectoryPicker) {
  connect.hidden = true
  get("hint").textContent =
    "Folder access unavailable here. Save and reopen meeting files manually. Files include transcripts and comments."
}
connect.onclick = async () => {
  if (folder) {
    await writes
    folder = null
    fileName = null
    storage.textContent = "Session only"
    connect.textContent = "Connect folder"
  } else {
    try {
      folder = await window.showDirectoryPicker({
        mode: "readwrite"
      })
      connect.textContent = "Disconnect folder"
      storage.textContent = "Connected · " + folder.name
      previous = ""
      if (cards && notes.value.trim() === original) save()
    } catch (e) {
      if (e.name !== "AbortError") error(
        "Folder permission unavailable. Use Save meeting file instead.")
      return
    }
  }
  listMeetings()
}
setup(true)
