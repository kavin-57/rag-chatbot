/* ══════════════════════════════════════════════════════════════
   RAG Chatbot – Frontend Logic (vanilla JS, no frameworks)
   ══════════════════════════════════════════════════════════════ */

const API = "/api";                          // base URL for all API calls
const chatArea   = document.getElementById("chat-area");
const chatForm   = document.getElementById("chat-form");
const userInput  = document.getElementById("user-input");
const sendBtn    = document.getElementById("send-btn");
const docList    = document.getElementById("doc-list");
const docStats   = document.getElementById("doc-stats");
const fileInput  = document.getElementById("file-input");
const uploadBtn  = document.getElementById("upload-btn");
const clearChat  = document.getElementById("clear-chat-btn");
const clearAll   = document.getElementById("clear-all-btn");
const menuBtn    = document.getElementById("menu-btn");
const sidebar    = document.getElementById("sidebar");
const overlay    = document.getElementById("sidebar-overlay");
const sideClose  = document.getElementById("sidebar-close");
const statusBadge = document.getElementById("status-badge");

/* ────────── Sidebar toggle (mobile) ────────── */
menuBtn.addEventListener("click", () => { sidebar.classList.add("open"); overlay.classList.add("open"); });
sideClose.addEventListener("click", closeSidebar);
overlay.addEventListener("click", closeSidebar);
function closeSidebar() { sidebar.classList.remove("open"); overlay.classList.remove("open"); }

/* ────────── Auto-resize textarea ────────── */
userInput.addEventListener("input", () => {
    userInput.style.height = "auto";
    userInput.style.height = Math.min(userInput.scrollHeight, 120) + "px";
});

/* ────────── Enter sends, Shift+Enter makes a new line ────────── */
userInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey && !e.isComposing) {
        e.preventDefault();
        chatForm.requestSubmit();
    }
});

/* ────────── Submit chat ────────── */
chatForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const question = userInput.value.trim();
    if (!question) return;

    // Show user message
    appendMsg("user", question);
    userInput.value = "";
    userInput.style.height = "auto";

    // Show typing indicator
    const typingEl = appendTyping();

    try {
        const res = await fetch(`${API}/chat`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ question }),
        });

        typingEl.remove();

        if (!res.ok) {
            const err = await res.json().catch(() => ({ detail: res.statusText }));
            appendMsg("bot", `⚠️ Error: ${err.detail || "Unknown error"}`);
            return;
        }

        const data = await res.json();
        appendBotMsg(data.answer, data.sources || []);

    } catch (err) {
        typingEl.remove();
        appendMsg("bot", `⚠️ Network error: ${err.message}`);
    }
});

/* ────────── Clear chat ────────── */
clearChat.addEventListener("click", () => {
    chatArea.innerHTML = `
        <div class="welcome-msg">
            <h2>👋 Welcome!</h2>
            <p>Upload documents using the sidebar, then ask questions about them.</p>
        </div>`;
});

/* ────────── File upload ────────── */
uploadBtn.addEventListener("click", () => fileInput.click());
fileInput.addEventListener("change", async () => {
    if (!fileInput.files.length) return;

    const formData = new FormData();
    for (const f of fileInput.files) formData.append("files", f);

    uploadBtn.disabled = true;
    uploadBtn.textContent = "⏳ Uploading…";

    try {
        const res = await fetch(`${API}/upload`, { method: "POST", body: formData });
        const data = await res.json();

        if (res.ok) {
            appendMsg("bot", `✅ ${data.message} (${data.chunks_added} chunks added)`);
        } else {
            appendMsg("bot", `⚠️ Upload failed: ${data.detail}`);
        }
    } catch (err) {
        appendMsg("bot", `⚠️ Upload error: ${err.message}`);
    }

    uploadBtn.disabled = false;
    uploadBtn.textContent = "📤 Upload Files";
    fileInput.value = "";
    refreshDocs();
});

/* ────────── Delete all docs ────────── */
clearAll.addEventListener("click", async () => {
    if (!confirm("Delete ALL ingested documents?")) return;
    try {
        const res = await fetch(`${API}/documents`, { method: "DELETE" });
        const data = await res.json();
        appendMsg("bot", `🗑️ ${data.message}`);
    } catch (err) {
        appendMsg("bot", `⚠️ ${err.message}`);
    }
    refreshDocs();
});

/* ────────── Delete single doc ────────── */
async function deleteDoc(source) {
    if (!confirm(`Delete "${source}"?`)) return;
    try {
        await fetch(`${API}/documents/${encodeURIComponent(source)}`, { method: "DELETE" });
    } catch (err) { console.error(err); }
    refreshDocs();
}

/* ────────── Refresh document list ────────── */
async function refreshDocs() {
    try {
        const res = await fetch(`${API}/documents`);
        const data = await res.json();

        docStats.textContent = `${data.total_documents} file(s) · ${data.total_chunks} chunks`;

        docList.innerHTML = "";
        data.documents.forEach(d => {
            const li = document.createElement("li");
            li.innerHTML = `
                <span class="doc-name">📄 ${escapeHtml(d.source)}</span>
                <span class="doc-chunks">${d.chunks} ch</span>
                <button class="del-btn" title="Delete">✕</button>`;
            li.querySelector(".del-btn").addEventListener("click", () => deleteDoc(d.source));
            docList.appendChild(li);
        });
    } catch (err) { console.error("refreshDocs:", err); }
}

/* ────────── Health check ────────── */
async function checkHealth() {
    try {
        const res = await fetch(`${API}/health`);
        const data = await res.json();
        if (data.ollama_running) {
            statusBadge.textContent = "● Online";
            statusBadge.className = "badge badge-ok";
        } else {
            statusBadge.textContent = "● Ollama Off";
            statusBadge.className = "badge badge-err";
        }
    } catch {
        statusBadge.textContent = "● Offline";
        statusBadge.className = "badge badge-err";
    }
}

/* ────────── DOM helpers ────────── */
function escapeHtml(value) {
    return String(value).replace(/[&<>"']/g,
        c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function appendMsg(role, text) {
    // Remove welcome message if present
    const welcome = chatArea.querySelector(".welcome-msg");
    if (welcome) welcome.remove();

    const div = document.createElement("div");
    div.className = `msg ${role}`;
    div.textContent = text;
    chatArea.appendChild(div);
    scrollBottom();
}

function appendBotMsg(answer, sources) {
    const welcome = chatArea.querySelector(".welcome-msg");
    if (welcome) welcome.remove();

    const div = document.createElement("div");
    div.className = "msg bot";

    // Answer text
    const textDiv = document.createElement("div");
    textDiv.className = "msg-text";
    textDiv.textContent = answer;
    div.appendChild(textDiv);

    // Sources
    if (sources.length > 0) {
        const card = document.createElement("div");
        card.className = "sources-card";

        const btn = document.createElement("button");
        btn.className = "sources-toggle";
        btn.textContent = `📎 ${sources.length} source(s) — click to view`;
        card.appendChild(btn);

        const list = document.createElement("div");
        list.className = "sources-list";
        sources.forEach(s => {
            const item = document.createElement("div");
            item.className = "source-item";
            item.innerHTML = `
                <div class="src-header">
                    <span>📄 ${escapeHtml(s.source)} (chunk ${s.chunk_index + 1}/${s.total_chunks})</span>
                    <span class="src-score">${(s.relevance_score * 100).toFixed(1)}%</span>
                </div>
                <div class="src-text">${escapeHtml(s.content)}</div>`;
            list.appendChild(item);
        });

        btn.addEventListener("click", () => list.classList.toggle("open"));
        card.appendChild(list);
        div.appendChild(card);
    }

    chatArea.appendChild(div);
    scrollBottom();
}

function appendTyping() {
    const div = document.createElement("div");
    div.className = "msg bot";
    div.innerHTML = `<div class="typing-indicator"><span></span><span></span><span></span></div>`;
    chatArea.appendChild(div);
    scrollBottom();
    return div;
}

function scrollBottom() {
    requestAnimationFrame(() => chatArea.scrollTop = chatArea.scrollHeight);
}

/* ────────── Init ────────── */
refreshDocs();
checkHealth();
setInterval(checkHealth, 30000);   // re-check every 30s