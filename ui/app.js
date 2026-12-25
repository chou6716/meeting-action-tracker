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

function phase(i) {
  const nav = get("phase");
  nav.replaceChildren();
  ["Meeting", "Processing", "Review", "Follow-up"].forEach((s, j) => {
    if (j) make(nav, "span", "", "›")
    make(nav, i === j ? "b" : "span", "", (j + 1) + "  " + s)
  })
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

function focusCard(c) {
  chosen = c
  for (const row of items.children) row.classList.toggle("active", row.card === c)
  const spans = []
  for (const quote of c?.evidence || []) {
    const i = original.indexOf(quote)
    if (quote && i >= 0) spans.push([i, i + quote.length])
  }
  spans.sort((a, b) => a[0] - b[0])
  get("warn").hidden = !c || !!spans.length
  get("ref").textContent = spans.length ? (c.question ? "Review question" : "Source for task " + c.id) :
    ""
  const body = make(document.createDocumentFragment(), "div", "speech", "")
  let pos = 0
  for (const [a, b] of spans) {
    if (b <= pos) continue
    if (a > pos) body.append(original.slice(pos, a))
    make(body, "mark", "lit", original.slice(Math.max(pos, a), b))
    pos = b
  }
  body.append(original.slice(pos))
  talk.replaceChildren(body)
  const mark = body.querySelector("mark")
  if (mark) talk.scrollTop = mark.offsetTop - talk.clientHeight * .35
}

function showQuestions() {
  if (!questions.length) return
  make(items, "strong", "speech", "Outstanding questions")
  for (const q of questions) {
    const box = make(items, "article", "notice", "")
    box.card = q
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
    " will be excluded." + (removed.length ? " · " + removed.length + " removed" : "")
  get("summary").disabled = !included || !!editing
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
  make(sheet, "p", "", "Confirmed action items")
  const table = make(sheet, "div", "", "")
  const entries = [
    ["Task", "Owner", "Deadline"], ...cards.filter(c => c.done).map(c => [c.task, c.owner ||
      "Unassigned", c.deadline || "No deadline"
    ])
  ]
  for (const row of entries) {
    const line = make(table, "div", "entry", "")
    for (const value of row) make(line, "span", "", value)
  }
  if (questions.length) {
    make(sheet, "strong", "", "Outstanding questions");
    for (const q of questions) make(sheet, "p", "", q.question)
  }
  make(sheet, "p", "", "Prepared with AI assistance. Only tasks marked resolved are included.")
  const tools = make(sheet, "div", "tools", "")
  const text = [title() + " · Meeting follow-up", info, "Confirmed action items", ...entries.slice(1)
    .map((r, i) => (i + 1) + ". " + r.join(" · ")), ...(questions.length ? ["Outstanding questions",
      ...questions.map(q => q.question)
    ] : []), "Prepared with AI assistance."
  ].join(String.fromCharCode(10))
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
          items: cards.filter(c => c.done).map(c => ({
            task: c.task,
            owner: c.owner,
            deadline: c.deadline,
            resolved: true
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
  cards = null
  previous = ""
  dirty = false
  original = ""
  fileName = null
  error()
  count()
  screen(0)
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
  get("resume").hidden = !cards
  get("mode").textContent = sample ? "Saved sample" : "Live mode"
  get("disclosure").textContent = sample ? "Saved example · No API calls" :
    "Live extraction sends the transcript to OpenAI and uses API credits."
  get("run").textContent = sample ? "Extract action items →" : "Extract with OpenAI →"
  get("run").disabled = !transcript || !sample
  get("download").disabled = !cards || transcript !== original
  get("tokens").textContent = "Counting tokens…"
  get("warning").hidden = true
  timer = setTimeout(async () => {
    try {
      const r = await post("/token-count", {
        transcript,
        include_participants: true
      })
      const data = await r.json()
      if (version !== countVersion) return
      if (!r.ok) throw Error()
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
      if (version === countVersion) get("tokens").textContent = "Token count unavailable"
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
  chosen = null
  editing = null
  removed = []
  filter.value = "All"
  items.scrollTop = 0
  review()
}
get("run").onclick = async () => {
  if (running) return
  if (!sample && !confirm("Send this transcript to OpenAI? API charges apply.")) return
  if (dirty && !confirm("Start another review? Unsaved edits to the old review will be lost."))
    return
  running = true
  error()
  try {
    const transcript = notes.value.trim()
    const result = sample ? saved : await extract(transcript)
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
    meeting: metadata(),
    transcript: original,
    cards,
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
  if (data.version !== 1 || !validText(data.transcript) || !data.transcript.trim() ||
    !Object.keys(ids).every(k => validText(data.meeting[k])) ||
    !Array.isArray(data.cards) || !data.cards.every(c => [c.task, c.owner, c.deadline, c.note].every(
        validText) && c.task.trim() &&
      Number.isSafeInteger(c.id) && typeof c.done === "boolean" && evidence(c)) ||
    !Array.isArray(data.questions) || !data.questions.every(q => validText(q.question) && evidence(q)))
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
    cards = data.cards
    questions = data.questions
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
