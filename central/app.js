"use strict";
const $ = (id) => document.getElementById(id);
let csrf = "",
  busy = false,
  timer,
  lastRemoteRefresh = 0;
const number = (value) =>
  new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 1 }).format(value);
const bytes = (value) => number(value / 1024 ** 3) + " GB";
const date = (value) => new Date(value).toLocaleString("pt-BR");
async function api(path, body) {
  const response = await fetch(path, {
    method: body === undefined ? "GET" : "POST",
    headers:
      body === undefined
        ? {}
        : { "Content-Type": "application/json", "X-CSRF-Token": csrf },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const data = await response.json();
  if (!response.ok) {
    if (response.status === 401 && path !== "/api/login") showLogin();
    throw new Error(data.error || "Não foi possível concluir.");
  }
  return data;
}
function showLogin() {
  clearTimeout(timer);
  $("login").hidden = false;
  $("dashboard").hidden = true;
  $("logout").hidden = true;
  csrf = "";
}
function text(id, value) {
  $(id).textContent = value;
}
function render(state) {
  text("device-address", "ID " + state.device.id + " · " + state.device.host);
  text("notice", state.error || "");
  const d = state.data?.diagnostic;
  const stale = !d || Date.now() - new Date(d.collected_at).getTime() > 120000;
  text(
    "connection",
    state.error
      ? "Sem comunicação"
      : stale
        ? "Coleta desatualizada"
        : "Diagnóstico recebido",
  );
  $("connection").className = "badge" + (state.error || stale ? " failed" : "");
  if (d) {
    text("hostname", d.hostname);
    text("collected", "Coleta local: " + date(d.collected_at));
    const memory = 100 * (1 - d.memory.available_bytes / d.memory.total_bytes),
      disk = (100 * d.disk.used_bytes) / d.disk.total_bytes;
    text("memory", number(memory) + "%");
    text(
      "memory-detail",
      bytes(d.memory.available_bytes) +
        " disponíveis de " +
        bytes(d.memory.total_bytes),
    );
    $("memory-bar").value = memory;
    text("disk", number(disk) + "%");
    text(
      "disk-detail",
      bytes(d.disk.free_bytes) + " livres de " + bytes(d.disk.total_bytes),
    );
    $("disk-bar").value = disk;
    text("cpu", number(d.cpu.load_average[0]));
    text("cpu-detail", d.cpu.logical_count + " CPUs lógicas · carga, não %");
    const hours = Math.floor(d.uptime_seconds / 3600);
    text(
      "uptime",
      hours >= 24
        ? Math.floor(hours / 24) + " d " + (hours % 24) + " h"
        : hours + " h " + Math.floor((d.uptime_seconds % 3600) / 60) + " min",
    );
    text("kernel", "Kernel " + d.kernel);
    const history = $("history");
    history.replaceChildren();
    const actions = [...state.data.actions].reverse();
    if (!actions.length) {
      const row = history.insertRow();
      const cell = row.insertCell();
      cell.colSpan = 5;
      cell.textContent = "Nenhuma ação registrada.";
    }
    for (const action of actions) {
      const row = history.insertRow();
      row.insertCell().textContent = date(action.started_at);
      const actionCell = row.insertCell();
      actionCell.textContent =
        action.action === "restart" ? "Reinício" : "Consulta";
      const actor = document.createElement("small");
      actor.textContent = action.actor || "local-cli";
      actionCell.append(actor);
      const badge = document.createElement("span");
      badge.className = "badge" + (action.success ? "" : " failed");
      badge.textContent = action.success ? "Verificada" : "Falha";
      row.insertCell().append(badge);
      row.insertCell().textContent =
        (action.before?.MainPID || "—") +
        " → " +
        (action.after?.MainPID || "—");
      row.insertCell().textContent = number(action.duration_ms / 1000) + " s";
    }
  }
  const job = state.job;
  const running = job?.state === "running";
  $("status").disabled = running;
  $("restart").disabled = running;
  if (job) {
    $("action-result").hidden = false;
    text(
      "action-result",
      running
        ? "Executando e verificando o resultado no equipamento…"
        : job.state === "completed"
          ? "Ação concluída e verificada. Processo atual: " +
            job.result.after.MainPID +
            "."
          : job.error,
    );
  }
  $("refresh").disabled = state.collecting;
  text("refresh", state.collecting ? "Consultando…" : "Consultar equipamento");
  return running || state.collecting;
}
async function poll() {
  clearTimeout(timer);
  if (busy || document.hidden || !csrf) return;
  busy = true;
  let fast = false;
  try {
    if (Date.now() - lastRemoteRefresh > 30000) {
      await api("/api/refresh", {});
      lastRemoteRefresh = Date.now();
    }
    fast = render(await api("/api/state"));
  } catch (error) {
    text("notice", error.message);
  } finally {
    busy = false;
    if (csrf) timer = setTimeout(poll, fast ? 1500 : 5000);
  }
}
async function session() {
  const data = await api("/api/session");
  csrf = data.csrf;
  $("login").hidden = true;
  $("dashboard").hidden = false;
  $("logout").hidden = false;
  await poll();
}
$("login-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const button = event.submitter;
  button.disabled = true;
  text("login-error", "");
  try {
    await api("/api/login", {
      username: $("username").value,
      password: $("password").value,
    });
    $("password").value = "";
    await session();
  } catch (error) {
    text("login-error", error.message);
  } finally {
    button.disabled = false;
  }
});
$("logout").addEventListener("click", async () => {
  try {
    await api("/api/logout", {});
    showLogin();
  } catch (error) {
    text("notice", error.message);
  }
});
$("refresh").addEventListener("click", () => {
  lastRemoteRefresh = 0;
  poll();
});
async function action(name) {
  try {
    await api("/api/action", { action: name });
    await poll();
  } catch (error) {
    text("notice", error.message);
  }
}
$("status").addEventListener("click", () => action("status"));
$("restart").addEventListener("click", () => $("confirm").showModal());
$("confirm").addEventListener("close", () => {
  if ($("confirm").returnValue === "confirm") action("restart");
});
document.addEventListener("visibilitychange", () => {
  if (document.hidden) clearTimeout(timer);
  else poll();
});
session().catch(showLogin);
