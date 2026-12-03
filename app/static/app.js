"use strict";

const $ = (selector) => document.querySelector(selector);
const view = $("#view");
const state = { user: null, token: "", conversation: null, search: "", route: 0 };
const titles = {
  overview: "Overview", assistant: "AI Assistant", knowledge: "Knowledge Base", collections: "Collections",
  analytics: "RAG Analytics", evaluation: "Evaluation", system: "System Status", users: "Users", settings: "Settings",
};
const icons = {
  overview: "layout-dashboard", assistant: "messages-square", knowledge: "library-big", collections: "folders",
  analytics: "chart-no-axes-combined", evaluation: "flask-conical", system: "activity", users: "users", settings: "settings",
};
$("#nav").querySelectorAll("a").forEach((anchor) => {
  const image = document.createElement("img");
  image.src = "/static/icons/" + icons[anchor.hash.slice(1)] + ".svg";
  image.alt = "";
  image.width = image.height = 16;
  anchor.prepend(image);
});

function node(tag, attrs = {}, ...children) {
  const element = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (key === "class") element.className = value;
    else if (key.startsWith("on")) element.addEventListener(key.slice(2), value);
    else if (value !== null && value !== false) element.setAttribute(key, value === true ? "" : value);
  }
  element.append(...children.flat().filter((child) => child !== null && child !== undefined));
  return element;
}

let noticeTimer;
function notify(message) {
  const notice = $("#notice");
  notice.textContent = message;
  notice.hidden = false;
  clearTimeout(noticeTimer);
  noticeTimer = setTimeout(() => { notice.hidden = true; }, 5500);
}

async function api(path, method = "GET", body) {
  const headers = {};
  if (method !== "GET") headers["X-CSRF-Token"] = state.token;
  if (body !== undefined && !(body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(body);
  }
  const response = await fetch("/api/v1" + path, { method, headers, body });
  if (response.status === 204) return null;
  const data = await response.json();
  if (!response.ok && !Array.isArray(data.errors)) {
    if (response.status === 401 && state.user && path !== "/auth/login") {
      showLogin(await api("/auth/session"));
    }
    throw new Error(data.error?.message || "Request failed.");
  }
  return data;
}

function action(label, callback, style = "") {
  return node("button", { type: "button", class: style, onclick: async (event) => {
    const button = event.currentTarget;
    button.disabled = true;
    try { await callback(); } catch (error) { notify(error.message); }
    finally { button.disabled = false; }
  } }, label);
}

function submit(form, callback) {
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const button = form.querySelector('[type="submit"]');
    button.disabled = true;
    try { await callback(new FormData(form)); } catch (error) { notify(error.message); }
    finally { button.disabled = false; }
  });
  return form;
}

const card = (...content) => node("section", { class: "card" }, ...content);
const empty = (message) => node("p", { class: "muted" }, message);
const field = (name, control) => node("label", {}, name, control);
const send = (label) => node("button", { type: "submit", class: "primary" }, label);
const date = (value) => new Date(value.endsWith("Z") || value.includes("+") ? value : value + "Z").toLocaleDateString();
const number = (value, suffix = "") => value === null ? "—" : Number(value).toLocaleString(undefined, { maximumFractionDigits: 2 }) + suffix;
const pct = (value) => value === null ? "—" : number(value * 100, "%");
const metric = (label, value) => card(node("span", { class: "muted" }, label), node("strong", { class: "metric" }, value));

function title(name, detail) {
  return node("header", { class: "page-head" }, node("h1", {}, name), detail && node("p", { class: "subtitle" }, detail));
}

function select(name, entries, first) {
  return node("select", { name }, first !== undefined ? node("option", { value: "" }, first) : null,
    entries.map(([value, label]) => node("option", { value }, label)));
}

function table(headings, rows) {
  return node("div", { class: "table-wrap" }, node("table", {},
    node("thead", {}, node("tr", {}, headings.map((heading) => node("th", { scope: "col" }, heading)))),
    node("tbody", {}, rows.map((row) => node("tr", {}, row.map((cell) => node("td", {}, cell)))))));
}

const charts = new Set();

function bars(title, entries) {
  if (entries.length && window.Chart) {
    const canvas = node("canvas", { role: "img", "aria-label": title + ": " + entries.map(([label, value]) => label + " " + number(value)).join(", ") });
    requestAnimationFrame(() => {
      if (!canvas.isConnected) return;
      charts.add(new window.Chart(canvas, {
        type: "bar",
        data: { labels: entries.map(([label]) => label), datasets: [{ data: entries.map(([, value]) => value),
          backgroundColor: "#8b719e", borderRadius: 4 }] },
        options: { animation: false, plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true } } },
      }));
    });
    return card(node("h2", {}, title), canvas);
  }
  const maximum = Math.max(1, ...entries.map(([, value]) => value));
  return card(node("h2", {}, title), entries.length
    ? node("div", { class: "stack" }, entries.map(([label, value]) => node("div", {},
      node("div", { class: "row split" }, label, node("strong", {}, number(value))),
      node("meter", { min: Math.min(0, value), max: maximum, value, "aria-label": label }))))
    : empty("No activity yet."));
}

async function dashboard(technical = false) {
  const d = await api(technical ? "/analytics" : "/dashboard/kpis");
  if (technical) return node("div", {}, title(titles.analytics, "Measured retrieval and response performance"),
    node("div", { class: "grid" },
      metric("Retrieval latency", number(d.metrics.retrieval_ms, " ms")), metric("Generation latency", number(d.metrics.generation_ms, " ms")),
      metric("Total response latency", number(d.metrics.total_ms, " ms")), metric("Retrieved chunks per question", number(d.metrics.retrieved)),
      metric("Mean cosine similarity", number(d.metrics.similarity)), metric("Feedback rate", pct(d.feedback_rate)),
      metric("Indexed documents", d.indexed), metric("Indexed chunks", d.chunks)),
    node("div", { class: "grid wide" }, bars("Response latency by configuration · ms", d.configurations.map((item) => [item.label, item.latency])),
      bars("Recent response times · ms", d.latency.map((value, index) => ["Question " + (index + 1), value])),
      bars("Feedback by day · mean vote", Object.entries(d.votes))));
  const run = d.evaluations[0]?.results?.semantic;
  return node("div", {}, title(titles.overview, "Knowledge base activity and assistant performance"),
    node("div", { class: "grid" }, metric("Total documents", d.documents), metric("Indexed documents", d.indexed),
      metric("Total chunks", d.chunks), metric("Total conversations", d.conversations), metric("Questions answered", d.answered),
      metric("Average response time", number(d.metrics.total_ms, " ms")), metric("Recall@5", pct(run?.recall_at_5 ?? null)),
      metric("Positive feedback", d.positive_feedback)),
    node("div", { class: "grid wide" }, bars("Questions by day", Object.entries(d.days)),
      bars("Document formats", Object.entries(d.kinds)), bars("Documents retrieved most", d.top_documents.map((item) => [item.filename, item.count])),
      card(node("h2", {}, "Recent uploads"), d.activity.length
        ? table(["Document", "Status", "Date"], d.activity.map((item) => [item.title, item.status, date(item.created)]))
        : empty("Import documents to begin.")),
      card(node("h2", {}, "System status"), node("a", { href: "#system" }, "View service status"))));
}

function sourceLocation(source) {
  if (source.page !== null) return "Page " + source.page;
  return source.section || "Chunk " + (source.chunk_id ?? source.id);
}

function downloadLink(id) {
  return node("a", { href: "/api/v1/documents/" + id + "/download", class: "button" }, "Download original");
}

async function preview(id) {
  const d = await api("/documents/" + id);
  $("#dialog-content").replaceChildren(node("h2", {}, d.filename),
    empty(d.kind.toUpperCase() + " · " + number(d.size, " bytes") + " · " + date(d.created)),
    downloadLink(id), d.error ? node("p", { class: "error" }, d.error) : null,
    ...d.chunks.map((c) => node("section", { class: "source" },
      node("h3", {}, sourceLocation(c)), node("p", { class: "passage" }, c.text))));
  $("#dialog").showModal();
}

async function knowledge() {
  const [d, collections] = await Promise.all([api("/documents"), api("/collections")]);
  const collectionNames = new Map(collections.map((c) => [c.id, c.name]));
  const search = node("input", { placeholder: "Find a document…", value: state.search, "aria-label": "Filter documents" });
  const status = select("status", ["Indexed", "Failed", "Pending", "Processing"].map((name) => [name, name]), "All statuses");
  status.setAttribute("aria-label", "Document status");
  const categoryFilter = select("category", [...new Set(d.map((item) => item.category).filter(Boolean))].map((name) => [name, name]), "All categories");
  categoryFilter.setAttribute("aria-label", "Category");
  const filter = select("collection", collections.map((c) => [c.id, c.name]), "All collections");
  filter.setAttribute("aria-label", "Collection");
  const results = node("div");
  function draw() {
    const rows = d.filter((item) => (!status.value || item.status === status.value)
      && (!filter.value || String(item.collection_id) === filter.value)
      && (!categoryFilter.value || item.category === categoryFilter.value)
      && [item.filename, item.category, ...item.tags].join(" ").toLowerCase().includes(search.value.toLowerCase().trim()));
    results.replaceChildren(rows.length ? table(
      ["Document", "Status", "Collection", "Pages / chunks", "Uploaded", "Owner", "Actions"],
      rows.map((item) => {
        const canEdit = state.user.role === "ADMIN" || (state.user.role === "MEMBER" && item.owner_id === state.user.id);
        return [node("div", {}, node("strong", {}, item.filename), node("div", { class: "muted" },
          [item.kind.toUpperCase(), number(item.size, " B"), item.category, ...item.tags].filter(Boolean).join(" · "))),
        node("span", { class: "status " + item.status }, item.status), collectionNames.get(item.collection_id) || "—",
        (item.pages ?? "—") + " / " + item.chunk_count, date(item.created), String(item.owner_id),
        node("div", { class: "row" }, action("Preview", () => preview(item.id)),
          canEdit ? action("Reindex", async () => { await api("/documents/" + item.id + "/reindex", "POST"); await render(); }) : null,
          canEdit ? action("Delete", async () => {
            if (confirm("Delete " + item.filename + "?")) { await api("/documents/" + item.id, "DELETE"); await render(); }
          }, "danger") : null)];
      })) : empty("No documents match these filters."));
  }
  [search, status, filter, categoryFilter].forEach((control) => control.addEventListener("input", draw));
  draw();
  const upload = node("form", { class: "stack" });
  const picker = node("input", { type: "file", name: "files", multiple: true, accept: ".pdf,.docx,.txt,.md,.markdown" });
  let dropped = null;
  const drop = field("Choose or drop PDF, DOCX, TXT or Markdown files", picker);
  drop.className = "drop";
  drop.addEventListener("dragover", (event) => { event.preventDefault(); drop.classList.add("active"); });
  drop.addEventListener("dragleave", () => drop.classList.remove("active"));
  drop.addEventListener("drop", (event) => {
    event.preventDefault();
    drop.classList.remove("active");
    dropped = Array.from(event.dataTransfer.files);
    notify(dropped.map((file) => file.name).join(", "));
  });
  picker.addEventListener("change", () => { dropped = null; });
  upload.append(drop, node("div", { class: "row" },
    field("Collection", select("collection_id", collections.filter((c) => state.user.role === "ADMIN" || c.owner_id === state.user.id)
      .map((c) => [c.id, c.name]), "No collection")),
    field("Category", node("input", { name: "category", maxlength: 100 })),
    field("Tags", node("input", { name: "tags", placeholder: "Comma-separated" }))), node("div", {}, send("Import documents")));
  submit(upload, async (data) => {
    if (dropped) { data.delete("files"); dropped.forEach((file) => data.append("files", file)); }
    const result = await api("/documents/upload", "POST", data);
    const failures = [...result.errors.map((item) => item.message), ...result.documents.filter((item) => item.error).map((item) => item.error)];
    notify(failures.length ? failures.join(" ") : "Documents indexed.");
    await render();
  });
  return node("div", { class: "stack" }, title(titles.knowledge, "Import, organize and inspect your documents"),
    state.user.role !== "VIEWER" ? card(node("h2", {}, "Import documents"), upload) : null,
    card(node("h2", {}, "Document library"), node("div", { class: "row" }, search, status, filter, categoryFilter), results));
}

function inlineAnswer(text, sourceCallback) {
  return text.split(/(\[\d+\]|\*\*[^*\n]+\*\*|`[^`\n]+`)/g).map((part) => {
    if (/^\[\d+\]$/.test(part)) return action(part, () => sourceCallback(Number(part.slice(1, -1))), "cite");
    if (part.startsWith("**") && part.endsWith("**") && part.length > 4) return node("strong", {}, part.slice(2, -2));
    if (part.startsWith("`") && part.endsWith("`") && part.length > 2) return node("code", {}, part.slice(1, -1));
    return part;
  });
}

async function assistant() {
  const [chats, collections, docs] = await Promise.all([api("/conversations"), api("/collections"), api("/documents")]);
  if (!chats.some((c) => c.id === state.conversation)) state.conversation = chats[0]?.id ?? null;
  const current = chats.find((c) => c.id === state.conversation);
  const history = current ? await api("/conversations/" + current.id + "/messages") : [];
  const sources = node("div");
  const messages = node("div", { class: "messages", "aria-live": "polite" });
  const collection = select("collection", collections.map((c) => [c.id, c.name]), "All collections");
  const documents = node("select", { multiple: true, size: 3, name: "documents" });
  function updateDocuments() {
    documents.replaceChildren(...docs.filter((d) => d.status === "Indexed" && (!collection.value || String(d.collection_id) === collection.value))
      .map((d) => node("option", { value: d.id }, d.filename)));
  }
  collection.addEventListener("change", updateDocuments);
  updateDocuments();
  const input = node("textarea", { name: "question", rows: 2, required: true, maxlength: 400, placeholder: "Ask a question about your documents…" });
  function inspect(message, rank) {
    const entries = message?.sources || [];
    sources.replaceChildren(...(entries.length ? entries.map((source) => node("article", {
      class: "source", "aria-current": rank === source.rank ? "true" : null, tabindex: "-1",
    }, node("h3", {}, "[" + source.rank + "] " + source.filename),
    empty(sourceLocation(source) + " · cosine " + number(source.score) + " · chunk " + source.chunk_id),
    node("p", { class: "passage" }, source.text),
    source.document_id ? action("Open document", () => preview(source.document_id)) : null))
      : [empty("Sources appear when the assistant retrieves relevant passages.")]));
    if (rank) sources.querySelector('[aria-current="true"]')?.focus();
  }
  function addMessage(message) {
    const voting = (value, label) => action(label, async () => {
      await api("/feedback", "POST", { message_id: message.id, value });
      notify("Feedback saved.");
    });
    messages.append(node("div", { class: "question" }, message.question),
      node("article", { class: "card" },
        empty(message.mode === "extractive" ? "Document excerpts · extractive mode" : "Ollama"),
        node("p", { class: "answer" }, inlineAnswer(message.answer, (rank) => inspect(message, rank))),
        node("div", { class: "row" }, action("Sources", () => inspect(message)),
          action("Copy", async () => { await navigator.clipboard.writeText(message.answer); notify("Copied."); }),
          voting(1, "Helpful"), voting(-1, "Not helpful"))));
  }
  history.forEach(addMessage);
  inspect(history.at(-1));
  const starter = node("div", { class: "stack" }, empty("Ask a question to find relevant passages."),
    ...docs.filter((d) => d.status === "Indexed").slice(0, 3).map((d) => action("Explore " + d.filename, () => {
      input.value = "What are the key points in " + d.filename + "?";
      input.focus();
    })));
  if (!history.length) messages.append(starter);
  const composer = node("form", { class: "stack" }, node("div", { class: "row" },
    field("Collection", collection), field("Specific documents (optional)", documents)),
    field("Question", input), node("div", {}, send("Ask DocuMind")));
  submit(composer, async () => {
    const question = input.value.trim();
    if (!question) return;
    const capturedRoute = state.route;
    const conversation = current || await api("/conversations", "POST", { title: question.slice(0, 100) });
    if (state.route === capturedRoute) state.conversation = conversation.id;
    const selected = Array.from(documents.selectedOptions, (option) => Number(option.value));
    const loading = empty("Searching documents…");
    messages.append(loading);
    try {
      const message = await api("/chat", "POST", { conversation_id: conversation.id, question,
        collection_id: Number(collection.value) || null, document_ids: selected.length ? selected : null });
      if (state.route !== capturedRoute) return;
      input.value = "";
      if (!current) { await render(); return; }
      starter.remove();
      addMessage(message);
      inspect(message);
      messages.scrollTop = messages.scrollHeight;
    } finally { loading.remove(); }
  });
  return node("div", {}, title(titles.assistant, "Ask questions grounded in your document library"),
    node("div", { class: "chat" },
      node("aside", { class: "card stack" }, node("h2", {}, "Conversations"),
        action("New conversation", async () => {
          const chat = await api("/conversations", "POST", { title: "New conversation" });
          state.conversation = chat.id;
          await render();
        }, "primary"),
        ...chats.map((chat) => action(chat.title, async () => { state.conversation = chat.id; await render(); })),
        current ? action("Rename", async () => {
          const name = prompt("Conversation title", current.title);
          if (name?.trim()) { await api("/conversations/" + current.id, "PATCH", { title: name }); await render(); }
        }) : null,
        current ? action("Delete conversation", async () => {
          if (confirm("Delete this conversation?")) { await api("/conversations/" + current.id, "DELETE"); await render(); }
        }, "danger") : null),
      node("section", { class: "card thread" }, node("h2", {}, current?.title || "New conversation"), messages, composer),
      node("aside", { class: "card inspector" }, node("h2", {}, "Source inspector"), sources)));
}

async function collectionView() {
  const list = await api("/collections");
  const create = node("form", { class: "row" }, field("Name", node("input", { name: "name", required: true, maxlength: 100 })), send("Create collection"));
  submit(create, async (data) => { await api("/collections", "POST", Object.fromEntries(data)); await render(); });
  const users = state.user.role === "ADMIN" ? await api("/users") : [];
  return node("div", { class: "stack" }, title(titles.collections, "Group documents and manage access"),
    state.user.role !== "VIEWER" ? card(create) : null,
    list.length ? card(table(["Name", "Owner", "Access"], list.map((item) => {
      const share = node("form", { class: "row" }, field("Account", select("user_id", users.map((user) => [user.id, user.email]))), send("Share"));
      submit(share, async (data) => {
        await api("/collections/" + item.id + "/members", "POST", { user_id: Number(data.get("user_id")) });
        notify("Collection access granted.");
      });
      return [item.name, String(item.owner_id), users.length ? share : "—"];
    }))) : card(empty("No collections yet.")));
}

async function userView() {
  const users = await api("/users");
  const form = node("form", { class: "stack settings-form" },
    field("Email", node("input", { name: "email", type: "email", required: true })),
    field("Password", node("input", { name: "password", type: "password", minlength: 12, autocomplete: "new-password", required: true })),
    field("Role", select("role", ["MEMBER", "VIEWER", "ADMIN"].map((role) => [role, role]))),
    node("div", {}, send("Create account")));
  submit(form, async (data) => { await api("/users", "POST", Object.fromEntries(data)); await render(); });
  return node("div", { class: "stack" }, title(titles.users), card(node("h2", {}, "Create account"), form),
    card(table(["Email", "Role"], users.map((u) => {
      if (u.id === state.user.id) return [u.email, u.role];
      const role = select("role", ["MEMBER", "VIEWER", "ADMIN"].map((name) => [name, name]));
      role.value = u.role;
      role.setAttribute("aria-label", "Role for " + u.email);
      const edit = node("form", { class: "row" }, role, send("Update"));
      submit(edit, async (data) => {
        await api("/users/" + u.id, "PATCH", Object.fromEntries(data));
        notify("Role updated.");
      });
      return [u.email, edit];
    }))));
}

async function settingsView() {
  const values = await api("/settings");
  const fields = {
    top_k: ["Top-K", 1, 10, 1], chunk_size: ["Chunk size (tokens)", 24, 512, 1], overlap: ["Overlap (tokens)", 0, 128, 1],
    threshold: ["Cosine threshold", .1, 1, .01], temperature: ["Temperature", 0, 1, .01], max_tokens: ["Output tokens", 32, 1024, 1],
  };
  const form = node("form", { class: "stack settings-form" }, Object.entries(fields).map(([name, [label, min, max, step]]) =>
    field(label, node("input", { type: "number", name, min, max, step, value: values[name], required: true }))),
  field("Ollama model", node("input", { name: "model", value: values.model, required: true })), node("div", {}, send("Save settings")));
  submit(form, async (data) => {
    const values = Object.fromEntries(data);
    Object.keys(fields).forEach((key) => { values[key] = Number(values[key]); });
    await api("/settings", "PUT", values);
    notify("Settings saved.");
  });
  return node("div", {}, title(titles.settings), card(empty("Reindex documents after changing chunk size or overlap. Chunk length is capped by the embedding model."), form));
}

async function system() {
  const d = await api("/system");
  let jenkins = null;
  if (d.jenkins_url && /^https?:\/\//i.test(d.jenkins_url)) jenkins = node("a", { href: d.jenkins_url, rel: "noopener" }, "Open Jenkins");
  return node("div", {}, title(titles.system),
    card(table(["Component", "Observed value"], [
      ["Flask API", d.status], ["SQLite", d.database], ["Vector store", d.vector_store],
      ["Embedding model", d.embedding_model + " · " + d.embeddings], ["Provider", d.provider],
      ["Ollama model availability", d.ollama_available === null ? "—" : d.ollama_available ? "Available" : "Unavailable"],
      ["Version", d.version], ["Build", d.build], ["Git commit", d.commit || "—"], ["Uptime", d.uptime_s + " s"],
      ["Jenkins", jenkins || "—"],
    ])));
}

async function evaluation() {
  const d = await api("/analytics");
  return node("div", { class: "stack" }, title(titles.evaluation, "Measured results on the fictional demonstration corpus"),
    d.evaluations.length ? d.evaluations.map((run) => card(node("h2", {}, date(run.created)),
      table(["Method", "Metric", "Value"], Object.entries(run.results).flatMap(([method, metrics]) =>
        Object.entries(metrics).map(([key, value]) => [method, key.replaceAll("_", " "), value === null ? "—" : String(value)])))))
      : card(empty("No evaluation runs have been recorded.")));
}

const pages = { overview: dashboard, assistant, knowledge, collections: collectionView, analytics: () => dashboard(true),
  evaluation, system, users: userView, settings: settingsView };

async function render() {
  if (!state.user) return;
  charts.forEach((chart) => chart.destroy());
  charts.clear();
  const route = ++state.route;
  const requested = locationHash();
  const page = ["settings", "users"].includes(requested) && state.user.role !== "ADMIN" ? "overview" : requested;
  $("#breadcrumb").textContent = "Workspace / " + titles[page];
  $("#nav").querySelectorAll("a").forEach((anchor) => {
    if (anchor.hash === "#" + page) anchor.setAttribute("aria-current", "page");
    else anchor.removeAttribute("aria-current");
  });
  view.replaceChildren(empty("Loading…"));
  try {
    const content = await pages[page]();
    if (state.route === route) view.replaceChildren(content);
  } catch (error) {
    if (state.route === route) view.replaceChildren(card(node("p", { class: "error", role: "alert" }, error.message), action("Retry", render)));
  }
}

function locationHash() {
  const hash = window.location.hash.slice(1);
  return Object.hasOwn(pages, hash) ? hash : "overview";
}

function showLogin(data) {
  charts.forEach((chart) => chart.destroy());
  charts.clear();
  state.token = data.csrf;
  state.user = data.user;
  state.conversation = null;
  state.search = "";
  state.route += 1;
  $("#login").hidden = Boolean(data.user);
  $("#shell").hidden = !data.user;
  $("#admin-nav").hidden = data.user?.role !== "ADMIN";
  if (data.user) {
    $("#profile").replaceChildren(node("strong", { title: data.user.email }, data.user.email),
      node("small", {}, data.user.role));
    render();
  } else {
    view.replaceChildren();
    $("#login-form").reset();
  }
}

submit($("#login-form"), async (data) => {
  $("#login-error").textContent = "";
  try { showLogin(await api("/auth/login", "POST", Object.fromEntries(data))); }
  catch (error) { $("#login-error").textContent = error.message; }
});
$("#logout").addEventListener("click", async () => {
  try { await api("/auth/logout", "POST"); showLogin(await api("/auth/session")); }
  catch (error) { notify(error.message); }
});
$("#toggle-nav").addEventListener("click", (event) => {
  const collapsed = $("#shell").classList.toggle("collapsed");
  event.currentTarget.setAttribute("aria-expanded", String(!collapsed));
});
$("#global-search").addEventListener("submit", (event) => {
  event.preventDefault();
  state.search = new FormData(event.currentTarget).get("query");
  if (locationHash() === "knowledge") render();
  else window.location.hash = "knowledge";
});
window.addEventListener("hashchange", render);
api("/auth/session").then(showLogin).catch((error) => notify(error.message));
