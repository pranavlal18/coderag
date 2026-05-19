// app.js — all frontend logic for the CodeRAG chat interface

const API_BASE = "http://localhost:8000";

// unique session ID per browser tab — keeps conversation histories separate
const SESSION_ID = crypto.randomUUID();
let ACTIVE_REPO_ID = null;

// ── Repo indexing ──────────────────────────────────────────────────

async function indexRepo() {
  const input = document.getElementById("repo-input").value.trim();
  if (!input) return;
  
  let cleaned = input
  .replace("https://github.com/", "")
  .replace(".git", "")
  .trim();

  const parts = cleaned.split("/");
  if (parts.length !== 2 || !parts[0] || !parts[1]) {
    setIndexStatus("Format: owner/repo", "error");
    return;
  }

  const [owner, repo] = parts;
  const btn = document.getElementById("index-btn");
  btn.disabled = true;
  setIndexStatus("Indexing… this may take a minute", "loading");

  try {
    const res = await fetch(`${API_BASE}/index`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
  owner,
  repo
}),
    });

    const data = await res.json();

    if (res.ok) {

  ACTIVE_REPO_ID = data.repo_id;

  setIndexStatus(
    `✓ ${data.nodes_indexed} chunks indexed`,
    "success"
  );

  addMessage(
    "assistant",
    `Repository **${owner}/${repo}** indexed successfully with **${data.nodes_indexed}** chunks.\n\nRepo ID: \`${ACTIVE_REPO_ID}\`\n\nAsk me anything about the codebase!`
  );

} else {
  setIndexStatus(`Error: ${data.detail}`, "error");
}
  } catch (err) {
    setIndexStatus("Could not reach server", "error");
    console.error(err);
  } finally {
    btn.disabled = false;
  }
}

function setIndexStatus(text, type) {
  const el = document.getElementById("index-status");
  el.textContent = text;
  el.className = `index-status ${type}`;
}

// ── Chat ───────────────────────────────────────────────────────────

async function sendMessage() {
  const textarea = document.getElementById("question-input");
  const question = textarea.value.trim();
  if (!question) return;
  if (!ACTIVE_REPO_ID) {

  addMessage(
    "assistant",
    "Please index a repository first."
  );

  return;
}

  // render user message
  addMessage("user", question);
  textarea.value = "";
  autoResize(textarea);

  // show typing indicator
  const typingId = addTypingIndicator();

  try {
    const res = await fetch(`${API_BASE}/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
  repo_id: ACTIVE_REPO_ID,
  question,
  session_id: SESSION_ID,
}),
    });

    const data = await res.json();
    removeTypingIndicator(typingId);

    if (res.ok) {
      addMessage("assistant", data.answer, data.sources);
    } else {
      addMessage("assistant", `Error: ${data.detail}`);
    }
  } catch (err) {
    removeTypingIndicator(typingId);
    addMessage("assistant", "Could not reach the server. Is it running?");
    console.error(err);
  }
}

function handleKeydown(e) {
  // send on Enter, new line on Shift+Enter
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    sendMessage();
  }
  autoResize(e.target);
}

// ── Message rendering ──────────────────────────────────────────────

function addMessage(role, text, sources = []) {
  const container = document.getElementById("messages");

  const msg = document.createElement("div");
  msg.className = `message ${role}`;

  const bubble = document.createElement("div");
  bubble.className = "bubble";

  // render markdown-like formatting (bold, code blocks, inline code)
  bubble.innerHTML = renderText(text);

  // render source citations if provided
  if (sources && sources.length > 0) {
    bubble.appendChild(renderSources(sources));
  }

  msg.appendChild(bubble);
  container.appendChild(msg);
  scrollToBottom();
}

function addTypingIndicator() {
  const container = document.getElementById("messages");
  const id = "typing-" + Date.now();

  const msg = document.createElement("div");
  msg.className = "message assistant";
  msg.id = id;

  const bubble = document.createElement("div");
  bubble.className = "bubble typing";
  bubble.innerHTML = "<span></span><span></span><span></span>";

  msg.appendChild(bubble);
  container.appendChild(msg);
  scrollToBottom();
  return id;
}

function removeTypingIndicator(id) {
  const el = document.getElementById(id);
  if (el) el.remove();
}

function renderSources(sources) {
  const wrapper = document.createElement("div");
  wrapper.className = "sources";

  const label = document.createElement("div");
  label.className = "sources-label";
  label.textContent = `Sources (${sources.length})`;
  wrapper.appendChild(label);

  sources.forEach(src => {
    const card = document.createElement("div");
    card.className = "source-card";

    const info = document.createElement("div");
    info.style.flex = "1";

    // file link
    const link = document.createElement("a");
    link.href = src.url || "#";
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.textContent = src.file_path || src.file_name;
    info.appendChild(link);

    // meta line: class, function, lines
    const meta = document.createElement("div");
    meta.className = "source-meta";
    const parts = [];
    if (src.class_name)    parts.push(`class ${src.class_name}`);
    if (src.function_name) parts.push(`def ${src.function_name}`);
    if (src.start_line)    parts.push(`lines ${src.start_line}–${src.end_line}`);
    meta.textContent = parts.join("  ·  ");
    info.appendChild(meta);

    card.appendChild(info);

    // score badge
    if (src.score) {
      const score = document.createElement("div");
      score.className = "source-score";
      score.textContent = src.score.toFixed(3);
      card.appendChild(score);
    }

    wrapper.appendChild(card);
  });

  return wrapper;
}

// ── Text rendering ─────────────────────────────────────────────────

function renderText(text) {
  // escape HTML first
  let html = text
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");

  // fenced code blocks
  html = html.replace(/```(\w*)\n([\s\S]*?)```/g, (_, lang, code) =>
    `<pre><code>${code.trimEnd()}</code></pre>`
  );

  // inline code
  html = html.replace(/`([^`]+)`/g, "<code>$1</code>");

  // bold
  html = html.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");

  // line breaks
  html = html.replace(/\n/g, "<br>");

  return html;
}

// ── Helpers ────────────────────────────────────────────────────────

function scrollToBottom() {
  window.scrollTo({ top: document.body.scrollHeight, behavior: "smooth" });
}

function autoResize(textarea) {
  textarea.style.height = "auto";
  textarea.style.height = Math.min(textarea.scrollHeight, 140) + "px";
}