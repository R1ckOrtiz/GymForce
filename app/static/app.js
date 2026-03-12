const API_PREFIX = "/api/v1";
const TOKEN_STORAGE_KEY = "pulse_forge_token";

const state = {
  token: localStorage.getItem(TOKEN_STORAGE_KEY) || "",
  mode: "login",
  activeTab: "dashboard",
  me: null,
  dashboard: {
    sessions: [],
    plans: [],
    metricsSummary: null,
    users: [],
    exercises: [],
  },
  contacts: [],
  threads: [],
  activeThreadId: null,
  messages: [],
  poller: null,
  pollInFlight: false,
};

const el = {
  authPanel: document.querySelector("#auth-panel"),
  workspace: document.querySelector("#workspace"),
  modeLogin: document.querySelector("#mode-login"),
  modeRegister: document.querySelector("#mode-register"),
  authForm: document.querySelector("#auth-form"),
  nameGroup: document.querySelector("#name-group"),
  nameInput: document.querySelector("#name-input"),
  emailInput: document.querySelector("#email-input"),
  passwordInput: document.querySelector("#password-input"),
  authSubmit: document.querySelector("#auth-submit"),
  logoutBtn: document.querySelector("#logout-btn"),
  tabDashboard: document.querySelector("#tab-dashboard"),
  tabChat: document.querySelector("#tab-chat"),
  profileChip: document.querySelector("#profile-chip"),
  quickActionCard: document.querySelector("#quick-action-card"),
  refreshDashboardBtn: document.querySelector("#refresh-dashboard-btn"),
  dashboardTitle: document.querySelector("#dashboard-title"),
  kpiGrid: document.querySelector("#kpi-grid"),
  dashboardSections: document.querySelector("#dashboard-sections"),
  dashboardView: document.querySelector("#dashboard-view"),
  chatLayout: document.querySelector("#chat-layout"),
  contactFilter: document.querySelector("#contact-filter"),
  contactsList: document.querySelector("#contacts-list"),
  threadsList: document.querySelector("#threads-list"),
  refreshContactsBtn: document.querySelector("#refresh-contacts-btn"),
  refreshThreadsBtn: document.querySelector("#refresh-threads-btn"),
  emptyChat: document.querySelector("#empty-chat"),
  chatView: document.querySelector("#chat-view"),
  activeThreadHeader: document.querySelector("#active-thread-header"),
  messagesList: document.querySelector("#messages-list"),
  composerForm: document.querySelector("#composer-form"),
  messageInput: document.querySelector("#message-input"),
  sendBtn: document.querySelector("#send-btn"),
  toastStack: document.querySelector("#toast-stack"),
};

function roleLabel(role) {
  if (role === "admin") return "Admin";
  if (role === "coach") return "Coach";
  return "Aluno";
}

function formatDate(raw) {
  if (!raw) return "";
  const date = new Date(raw);
  return new Intl.DateTimeFormat("pt-BR", {
    day: "2-digit",
    month: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  }).format(date);
}

function showToast(message, type = "info") {
  const toast = document.createElement("div");
  toast.className = `toast ${type}`;
  toast.textContent = message;
  el.toastStack.appendChild(toast);
  setTimeout(() => toast.remove(), 2800);
}

function setAuthMode(mode) {
  state.mode = mode;
  const registerMode = mode === "register";
  el.modeLogin.classList.toggle("active", !registerMode);
  el.modeRegister.classList.toggle("active", registerMode);
  el.nameGroup.classList.toggle("hidden", !registerMode);
  el.authSubmit.textContent = registerMode ? "Criar conta" : "Entrar";
  el.nameInput.required = registerMode;
}

function setActiveTab(tab) {
  state.activeTab = tab;
  const isDashboard = tab === "dashboard";
  el.tabDashboard.classList.toggle("active", isDashboard);
  el.tabChat.classList.toggle("active", !isDashboard);
  el.dashboardView.classList.toggle("hidden", !isDashboard);
  el.chatLayout.classList.toggle("hidden", isDashboard);
}

async function apiRequest(path, options = {}) {
  const headers = new Headers(options.headers || {});
  headers.set("Accept", "application/json");

  let body = options.body;
  if (body && !(body instanceof FormData) && typeof body !== "string") {
    headers.set("Content-Type", "application/json");
    body = JSON.stringify(body);
  }

  if (state.token) headers.set("Authorization", `Bearer ${state.token}`);

  const response = await fetch(`${API_PREFIX}${path}`, {
    method: options.method || "GET",
    headers,
    body,
  });

  if (response.status === 204) return null;

  const contentType = response.headers.get("content-type") || "";
  const payload = contentType.includes("application/json") ? await response.json() : null;
  if (!response.ok) {
    const detail = payload?.detail;
    throw new Error(typeof detail === "string" ? detail : "Falha na requisicao");
  }
  return payload;
}

async function safeApi(path) {
  try {
    return await apiRequest(path);
  } catch (error) {
    return null;
  }
}

function renderProfile() {
  if (!state.me) {
    el.profileChip.innerHTML = "";
    return;
  }
  el.profileChip.innerHTML = `
    <p><strong>${state.me.full_name}</strong></p>
    <p>${state.me.email}</p>
    <p><span class="badge role-${state.me.role}">${roleLabel(state.me.role)}</span></p>
  `;
}

function renderKpis() {
  const sessionsCount = state.dashboard.sessions.length;
  const plansCount = state.dashboard.plans.length;
  const unreadCount = state.threads.reduce((acc, thread) => acc + (thread.unread_count || 0), 0);
  const metric = state.dashboard.metricsSummary;

  const kpis = [
    { label: "Sessoes", value: String(sessionsCount) },
    { label: "Planos", value: String(plansCount) },
    { label: "Nao lidas", value: String(unreadCount) },
  ];

  if (metric && typeof metric.adherence_pct_last_30_days === "number") {
    kpis.push({ label: "Adesao 30d", value: `${metric.adherence_pct_last_30_days.toFixed(1)}%` });
  } else if (state.me?.role === "coach" || state.me?.role === "admin") {
    kpis.push({ label: "Usuarios", value: String(state.dashboard.users.length) });
  } else {
    kpis.push({ label: "Peso atual", value: metric?.last_weight_kg ? `${metric.last_weight_kg} kg` : "-" });
  }

  el.kpiGrid.innerHTML = kpis
    .map(
      (kpi) => `
      <article class="kpi-card">
        <p class="kpi-label">${kpi.label}</p>
        <p class="kpi-value">${kpi.value}</p>
      </article>
    `
    )
    .join("");
}

function renderSectionList(items, emptyText, formatter) {
  if (!items.length) {
    return `<ul><li class="section-item">${emptyText}</li></ul>`;
  }
  return `<ul>${items.map((item) => `<li class="section-item">${formatter(item)}</li>`).join("")}</ul>`;
}

function renderDashboard() {
  if (!state.me) return;
  el.dashboardTitle.textContent = `Visao de ${state.me.full_name}`;
  renderKpis();

  const sections = [];
  sections.push(`
    <article class="section-card">
      <h4>Minhas sessoes recentes</h4>
      ${renderSectionList(
        state.dashboard.sessions,
        "Nenhuma sessao recente.",
        (session) => `${session.status} - ${formatDate(session.started_at)}`
      )}
    </article>
  `);

  sections.push(`
    <article class="section-card">
      <h4>Meus planos</h4>
      ${renderSectionList(
        state.dashboard.plans,
        "Nenhum plano encontrado.",
        (plan) => `${plan.title} - ${plan.items.length} exercicios`
      )}
    </article>
  `);

  if (state.me.role === "member") {
    const metric = state.dashboard.metricsSummary;
    sections.push(`
      <article class="section-card">
        <h4>Meu progresso (30 dias)</h4>
        <ul>
          <li class="section-item">Sessoes: ${metric?.sessions_last_30_days ?? 0}</li>
          <li class="section-item">Concluidas: ${metric?.completed_sessions_last_30_days ?? 0}</li>
          <li class="section-item">Peso atual: ${metric?.last_weight_kg ?? "-"} kg</li>
          <li class="section-item">Variacao: ${metric?.weight_change_30_days ?? "-"} kg</li>
        </ul>
      </article>
    `);
  } else {
    sections.push(`
      <article class="section-card">
        <h4>Usuarios ativos</h4>
        ${renderSectionList(
          state.dashboard.users,
          "Nenhum usuario encontrado.",
          (user) => `${user.full_name} - ${roleLabel(user.role)}`
        )}
      </article>
    `);

    sections.push(`
      <article class="section-card">
        <h4>Exercicios cadastrados</h4>
        ${renderSectionList(
          state.dashboard.exercises,
          "Nenhum exercicio encontrado.",
          (exercise) => `${exercise.name} - ${exercise.muscle_group}`
        )}
      </article>
    `);
  }

  el.dashboardSections.innerHTML = sections.join("");
}

function renderQuickAction() {
  if (!state.me) return;
  if (state.me.role === "member") {
    el.quickActionCard.innerHTML = `
      <h3>Acao rapida: registrar peso</h3>
      <p>Use isso para alimentar seu progresso no painel.</p>
      <form id="metric-form">
        <input id="metric-weight" type="number" min="1" step="0.1" placeholder="Peso em kg" required />
        <input id="metric-body-fat" type="number" min="0" max="80" step="0.1" placeholder="Gordura corporal % (opcional)" />
        <button class="btn btn-primary" type="submit">Salvar metrica</button>
      </form>
    `;
    document.querySelector("#metric-form").addEventListener("submit", handleMetricSubmit);
    return;
  }

  el.quickActionCard.innerHTML = `
    <h3>Acao rapida: criar exercicio</h3>
    <p>Coaches e admins criam exercicios aqui.</p>
    <form id="exercise-form">
      <input id="exercise-name" type="text" minlength="2" maxlength="120" placeholder="Nome do exercicio" required />
      <input id="exercise-muscle" type="text" minlength="2" maxlength="120" placeholder="Grupo muscular" required />
      <select id="exercise-difficulty">
        <option value="beginner">beginner</option>
        <option value="intermediate">intermediate</option>
        <option value="advanced">advanced</option>
      </select>
      <button class="btn btn-primary" type="submit">Criar exercicio</button>
    </form>
  `;
  document.querySelector("#exercise-form").addEventListener("submit", handleExerciseSubmit);
}

async function loadDashboardData() {
  state.dashboard.sessions = (await safeApi("/sessions/me?limit=6")) || [];
  state.dashboard.plans = (await safeApi("/plans/me?limit=6")) || [];

  if (state.me?.role === "member") {
    state.dashboard.metricsSummary = await safeApi("/metrics/dashboard/me");
    state.dashboard.users = [];
    state.dashboard.exercises = [];
  } else {
    state.dashboard.metricsSummary = null;
    state.dashboard.users = (await safeApi("/users?limit=6")) || [];
    state.dashboard.exercises = (await safeApi("/exercises?limit=6")) || [];
  }
}

async function handleMetricSubmit(event) {
  event.preventDefault();
  const weightInput = document.querySelector("#metric-weight");
  const fatInput = document.querySelector("#metric-body-fat");
  const weightValue = Number(weightInput.value);
  const fatValue = fatInput.value ? Number(fatInput.value) : null;

  try {
    await apiRequest("/metrics/", {
      method: "POST",
      body: {
        weight_kg: weightValue,
        body_fat_pct: fatValue,
      },
    });
    showToast("Metrica registrada.", "success");
    weightInput.value = "";
    fatInput.value = "";
    await loadDashboardData();
    renderDashboard();
  } catch (error) {
    showToast(error.message, "error");
  }
}

async function handleExerciseSubmit(event) {
  event.preventDefault();
  const nameInput = document.querySelector("#exercise-name");
  const muscleInput = document.querySelector("#exercise-muscle");
  const difficultyInput = document.querySelector("#exercise-difficulty");

  try {
    await apiRequest("/exercises/", {
      method: "POST",
      body: {
        name: nameInput.value.trim(),
        muscle_group: muscleInput.value.trim(),
        difficulty: difficultyInput.value,
      },
    });
    showToast("Exercicio criado.", "success");
    nameInput.value = "";
    muscleInput.value = "";
    await loadDashboardData();
    renderDashboard();
  } catch (error) {
    showToast(error.message, "error");
  }
}

function renderContacts() {
  const filter = (el.contactFilter.value || "").trim().toLowerCase();
  const contacts = state.contacts.filter((contact) => {
    if (!filter) return true;
    return (
      contact.full_name.toLowerCase().includes(filter) ||
      contact.email.toLowerCase().includes(filter)
    );
  });

  if (!contacts.length) {
    el.contactsList.innerHTML = `<div class="card-item"><div class="card-subtitle">Sem contatos.</div></div>`;
    return;
  }

  el.contactsList.innerHTML = "";
  for (const contact of contacts) {
    const card = document.createElement("button");
    card.type = "button";
    card.className = "card-item";
    card.innerHTML = `
      <div class="card-row">
        <div class="card-title">${contact.full_name}</div>
        <span class="badge role-${contact.role}">${roleLabel(contact.role)}</span>
      </div>
      <div class="card-subtitle">${contact.email}</div>
    `;
    card.addEventListener("click", async () => {
      try {
        const thread = await apiRequest("/chat/threads", {
          method: "POST",
          body: { participant_id: contact.id },
        });
        await loadThreads(false);
        state.activeThreadId = thread.id;
        await openThread(thread.id);
        setActiveTab("chat");
      } catch (error) {
        showToast(error.message, "error");
      }
    });
    el.contactsList.appendChild(card);
  }
}

function activeThread() {
  return state.threads.find((thread) => thread.id === state.activeThreadId) || null;
}

function renderThreads() {
  if (!state.threads.length) {
    el.threadsList.innerHTML = `<div class="card-item"><div class="card-subtitle">Nenhuma conversa.</div></div>`;
    return;
  }

  el.threadsList.innerHTML = "";
  for (const thread of state.threads) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = `card-item ${thread.id === state.activeThreadId ? "active" : ""}`;
    button.innerHTML = `
      <div class="card-row">
        <div class="card-title">${thread.other_participant.full_name}</div>
        ${thread.unread_count > 0 ? `<span class="badge unread">${thread.unread_count}</span>` : ""}
      </div>
      <div class="card-subtitle">${thread.last_message_content || "Sem mensagens"}</div>
      <div class="card-subtitle">${formatDate(thread.last_message_at || thread.created_at)}</div>
    `;
    button.addEventListener("click", async () => {
      await openThread(thread.id);
      setActiveTab("chat");
    });
    el.threadsList.appendChild(button);
  }
}

function renderThreadHeader() {
  const thread = activeThread();
  if (!thread) {
    el.emptyChat.classList.remove("hidden");
    el.chatView.classList.add("hidden");
    return;
  }

  el.emptyChat.classList.add("hidden");
  el.chatView.classList.remove("hidden");
  el.activeThreadHeader.innerHTML = `
    <h3>${thread.other_participant.full_name}</h3>
    <p>${thread.other_participant.email} - ${roleLabel(thread.other_participant.role)}</p>
  `;
}

function renderMessages() {
  if (!state.messages.length) {
    el.messagesList.innerHTML = `<div class="card-item"><div class="card-subtitle">Envie a primeira mensagem.</div></div>`;
    return;
  }

  el.messagesList.innerHTML = "";
  for (const message of state.messages) {
    const bubble = document.createElement("article");
    const self = message.sender.id === state.me?.id;
    bubble.className = `message-bubble ${self ? "self" : ""}`;
    bubble.innerHTML = `
      <p class="message-meta">${message.sender.full_name} - ${formatDate(message.created_at)}</p>
      <p class="message-content">${message.content}</p>
    `;
    el.messagesList.appendChild(bubble);
  }
  el.messagesList.scrollTop = el.messagesList.scrollHeight;
}

async function loadContacts() {
  state.contacts = await apiRequest("/chat/contacts?limit=200");
  renderContacts();
}

async function loadThreads(keepActive = true) {
  const threads = await apiRequest("/chat/threads?limit=200");
  state.threads = threads.sort((a, b) => {
    const left = new Date(a.last_message_at || a.created_at).getTime();
    const right = new Date(b.last_message_at || b.created_at).getTime();
    return right - left;
  });

  if (!keepActive || !state.threads.find((thread) => thread.id === state.activeThreadId)) {
    state.activeThreadId = state.threads[0]?.id || null;
  }
  renderThreads();
  renderThreadHeader();
}

async function loadMessages(threadId) {
  if (!threadId) {
    state.messages = [];
    renderMessages();
    return;
  }
  state.messages = await apiRequest(`/chat/threads/${threadId}/messages?limit=200`);
  renderMessages();
}

async function markRead(threadId) {
  if (!threadId) return;
  await apiRequest(`/chat/threads/${threadId}/read`, { method: "POST" });
}

async function openThread(threadId) {
  state.activeThreadId = threadId;
  renderThreads();
  renderThreadHeader();
  await loadMessages(threadId);
  await markRead(threadId);
  await loadThreads(true);
  renderKpis();
}

function showWorkspace() {
  el.authPanel.classList.remove("show");
  el.workspace.classList.remove("hidden");
  renderProfile();
  renderQuickAction();
  renderDashboard();
  renderContacts();
  renderThreads();
  renderThreadHeader();
  renderMessages();
  setActiveTab("dashboard");
}

function showAuth() {
  el.workspace.classList.add("hidden");
  el.authPanel.classList.add("show");
}

function stopPolling() {
  if (state.poller) {
    clearInterval(state.poller);
    state.poller = null;
  }
}

function startPolling() {
  stopPolling();
  state.poller = setInterval(async () => {
    if (!state.token || state.pollInFlight) return;
    state.pollInFlight = true;
    try {
      await loadThreads(true);
      if (state.activeThreadId) {
        await loadMessages(state.activeThreadId);
        const thread = activeThread();
        if (thread && thread.unread_count > 0) {
          await markRead(state.activeThreadId);
          await loadThreads(true);
        }
      }
      renderKpis();
    } catch (error) {
      console.error(error);
    } finally {
      state.pollInFlight = false;
    }
  }, 4000);
}

async function bootstrap() {
  if (!state.token) {
    showAuth();
    return;
  }

  try {
    state.me = await apiRequest("/users/me");
    await Promise.all([loadContacts(), loadThreads(false), loadDashboardData()]);
    if (state.activeThreadId) {
      await loadMessages(state.activeThreadId);
      await markRead(state.activeThreadId);
      await loadThreads(true);
    }
    showWorkspace();
    startPolling();
  } catch (error) {
    state.token = "";
    localStorage.removeItem(TOKEN_STORAGE_KEY);
    state.me = null;
    showAuth();
    showToast(error.message, "error");
  }
}

async function handleAuthSubmit(event) {
  event.preventDefault();
  const email = el.emailInput.value.trim().toLowerCase();
  const password = el.passwordInput.value;
  const fullName = el.nameInput.value.trim();

  if (!email || !password) {
    showToast("Preencha email e senha.", "error");
    return;
  }

  el.authSubmit.disabled = true;
  try {
    if (state.mode === "register") {
      if (!fullName) throw new Error("Informe seu nome.");

      await apiRequest("/auth/register", {
        method: "POST",
        body: {
          email,
          full_name: fullName,
          password,
        },
      });
      showToast("Conta criada. Faca login.", "success");
      setAuthMode("login");
    } else {
      const form = new URLSearchParams();
      form.append("username", email);
      form.append("password", password);
      const response = await fetch(`${API_PREFIX}/auth/token`, {
        method: "POST",
        headers: {
          "Content-Type": "application/x-www-form-urlencoded",
          Accept: "application/json",
        },
        body: form,
      });
      const payload = await response.json();
      if (!response.ok) {
        const detail = payload?.detail;
        throw new Error(typeof detail === "string" ? detail : "Falha no login");
      }
      state.token = payload.access_token;
      localStorage.setItem(TOKEN_STORAGE_KEY, state.token);
      el.passwordInput.value = "";
      await bootstrap();
      showToast("Bem-vindo.", "success");
    }
  } catch (error) {
    showToast(error.message, "error");
  } finally {
    el.authSubmit.disabled = false;
  }
}

async function handleSendMessage(event) {
  event.preventDefault();
  const content = el.messageInput.value.trim();
  if (!content) return;
  if (!state.activeThreadId) {
    showToast("Escolha uma conversa primeiro.", "error");
    return;
  }

  el.sendBtn.disabled = true;
  try {
    await apiRequest(`/chat/threads/${state.activeThreadId}/messages`, {
      method: "POST",
      body: { content },
    });
    el.messageInput.value = "";
    await loadMessages(state.activeThreadId);
    await loadThreads(true);
    renderKpis();
  } catch (error) {
    showToast(error.message, "error");
  } finally {
    el.sendBtn.disabled = false;
  }
}

function bindEvents() {
  el.modeLogin.addEventListener("click", () => setAuthMode("login"));
  el.modeRegister.addEventListener("click", () => setAuthMode("register"));
  el.authForm.addEventListener("submit", handleAuthSubmit);

  el.tabDashboard.addEventListener("click", () => setActiveTab("dashboard"));
  el.tabChat.addEventListener("click", () => setActiveTab("chat"));

  el.logoutBtn.addEventListener("click", () => {
    stopPolling();
    state.token = "";
    state.me = null;
    state.dashboard = { sessions: [], plans: [], metricsSummary: null, users: [], exercises: [] };
    state.contacts = [];
    state.threads = [];
    state.activeThreadId = null;
    state.messages = [];
    localStorage.removeItem(TOKEN_STORAGE_KEY);
    showAuth();
  });

  el.refreshDashboardBtn.addEventListener("click", async () => {
    try {
      await loadDashboardData();
      renderDashboard();
      showToast("Painel atualizado.", "success");
    } catch (error) {
      showToast(error.message, "error");
    }
  });

  el.contactFilter.addEventListener("input", renderContacts);
  el.refreshContactsBtn.addEventListener("click", async () => {
    try {
      await loadContacts();
    } catch (error) {
      showToast(error.message, "error");
    }
  });
  el.refreshThreadsBtn.addEventListener("click", async () => {
    try {
      await loadThreads(true);
      if (state.activeThreadId) await loadMessages(state.activeThreadId);
      renderKpis();
    } catch (error) {
      showToast(error.message, "error");
    }
  });
  el.composerForm.addEventListener("submit", handleSendMessage);
}

setAuthMode("login");
bindEvents();
bootstrap();
