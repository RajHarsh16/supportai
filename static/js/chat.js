let activeConversationId = null;

function setActiveNav(elementId) {
    document.querySelectorAll(".sidebar .nav-item").forEach((el) => {
        el.classList.remove("active");
    });
    const target = document.getElementById(elementId);
    if (target) target.classList.add("active");
}

function openAssistantTab() {
    setActiveNav("navAssistant");
    const panel = document.getElementById("conversationsPanel");
    if (panel) panel.classList.remove("open");
    const input = document.getElementById("messageInput");
    if (input) input.focus();
}

function appendMessage(sender, text) {
    const chatArea = document.getElementById("chatArea");
    const welcome = document.getElementById("welcome");
    if (welcome) welcome.style.display = "none";

    const bubble = document.createElement("div");
    bubble.className = `msg-row ${sender === "user" ? "msg-user" : "msg-bot"}`;
    bubble.textContent = text;
    chatArea.appendChild(bubble);
    chatArea.scrollTop = chatArea.scrollHeight;
    return bubble;
}

function showTypingIndicator() {
    const chatArea = document.getElementById("chatArea");
    const welcome = document.getElementById("welcome");
    if (welcome) welcome.style.display = "none";

    removeTypingIndicator();
    const indicator = document.createElement("div");
    indicator.id = "typingIndicator";
    indicator.className = "msg-row msg-bot";
    indicator.textContent = "Thinking...";
    chatArea.appendChild(indicator);
    chatArea.scrollTop = chatArea.scrollHeight;
}

function removeTypingIndicator() {
    const indicator = document.getElementById("typingIndicator");
    if (indicator) indicator.remove();
}

function showWelcomeScreen() {
    removeTypingIndicator();
    const chatArea = document.getElementById("chatArea");
    if (chatArea) {
        chatArea.querySelectorAll(".msg-row").forEach((el) => el.remove());
    }
    const welcome = document.getElementById("welcome");
    if (welcome) welcome.style.display = "";
}

async function newChat() {
    activeConversationId = null;
    showWelcomeScreen();
    const titleEl = document.getElementById("chatHeaderTitle");
    const subEl = document.getElementById("chatHeaderSubtitle");
    if (titleEl) titleEl.textContent = "AI Customer Assistant";
    if (subEl) subEl.textContent = "Your intelligent support companion";
    openAssistantTab();

    try {
        await fetch("/api/conversations/new", { method: "POST" });
        await loadConversations();
    } catch (err) {
        console.error("Failed to start new chat:", err);
    }
}

function askQuestion(questionText) {
    const input = document.getElementById("messageInput");
    if (!input) return;
    input.value = questionText;
    sendMessage();
}

function handleEnter(event) {
    if (event.key === "Enter" && !event.shiftKey) {
        event.preventDefault();
        sendMessage();
    }
}

async function sendMessage() {
    const input = document.getElementById("messageInput");
    const sendBtn = document.getElementById("sendButton");
    if (!input) return;

    const message = input.value.trim();
    if (!message) return;

    appendMessage("user", message);
    input.value = "";
    if (sendBtn) sendBtn.disabled = true;
    showTypingIndicator();

    try {
        const res = await fetch("/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ message })
        });
        const data = await res.json();
        removeTypingIndicator();
        appendMessage("bot", data.reply || "No response received.");
        await loadConversations();
    } catch (err) {
        console.error("Send message failed:", err);
        removeTypingIndicator();
        appendMessage("bot", "Connection error. Please try again.");
    } finally {
        if (sendBtn) sendBtn.disabled = false;
        input.focus();
    }
}

async function toggleConversationsPanel() {
    setActiveNav("navConversations");
    const panel = document.getElementById("conversationsPanel");
    if (!panel) return;
    const willOpen = !panel.classList.contains("open");
    panel.classList.toggle("open", willOpen);
    if (willOpen) {
        await loadConversations();
    }
}

async function loadConversations() {
    const panel = document.getElementById("conversationsPanel");
    if (!panel) return;

    try {
        const res = await fetch("/api/conversations");
        if (!res.ok) return;
        const data = await res.json();
        const list = data.conversations || [];
        if (data.active_conversation_id) {
            activeConversationId = data.active_conversation_id;
        }

        if (!list.length) {
            panel.innerHTML = '<div style="color:#94a3b8;">No past conversations yet.</div>';
            return;
        }

        panel.innerHTML = "";
        list.forEach((conv) => {
            const row = document.createElement("div");
            row.className = "conv-item";
            if (conv.id === activeConversationId) {
                row.style.background = "rgba(99, 102, 241, 0.25)";
            }

            const titleSpan = document.createElement("span");
            titleSpan.className = "conv-title";
            titleSpan.textContent = conv.title;
            titleSpan.title = conv.title;
            titleSpan.onclick = () => openConversation(conv.id, conv.title);

            const delBtn = document.createElement("button");
            delBtn.type = "button";
            delBtn.className = "conv-del";
            delBtn.textContent = "✕";
            delBtn.title = "Delete conversation";
            delBtn.onclick = (e) => {
                e.stopPropagation();
                deleteConversation(conv.id);
            };

            row.appendChild(titleSpan);
            row.appendChild(delBtn);
            panel.appendChild(row);
        });
    } catch (err) {
        console.error("Failed to load conversations:", err);
    }
}

async function openConversation(conversationId, title) {
    try {
        const res = await fetch(`/api/conversations/${conversationId}/messages`);
        if (!res.ok) return;
        const data = await res.json();
        activeConversationId = conversationId;

        showWelcomeScreen();
        (data.messages || []).forEach((m) => appendMessage(m.sender, m.message));

        const titleEl = document.getElementById("chatHeaderTitle");
        const subEl = document.getElementById("chatHeaderSubtitle");
        if (titleEl) titleEl.textContent = title || `Conversation #${conversationId}`;
        if (subEl) subEl.textContent = "Viewing saved conversation";
        openAssistantTab();
        await loadConversations();
    } catch (err) {
        console.error("Failed to open conversation:", err);
    }
}

async function deleteConversation(conversationId) {
    try {
        const res = await fetch(`/api/conversations/${conversationId}`, {
            method: "DELETE"
        });
        if (res.ok) {
            if (activeConversationId === conversationId) {
                activeConversationId = null;
                showWelcomeScreen();
            }
            await loadConversations();
        }
    } catch (err) {
        console.error("Failed to delete conversation:", err);
    }
}

function contactSupport() {
    askQuestion("I would like to escalate my issue to a human support agent and create a ticket.");
}

window.addEventListener("DOMContentLoaded", () => {
    loadConversations();
});
