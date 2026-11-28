const API_BASE = window.STUDYWISE_API_BASE;
const token = localStorage.getItem("studywiseToken");

if (!token) {
  window.location.replace("login.html");
} else {
  document.querySelector("#student-name").textContent =
    localStorage.getItem("studywiseName") || "student";

  document.querySelector("#logout-button").addEventListener("click", signOut);
  document.querySelector("#download-history").addEventListener("click", downloadHistory);

  loadDashboard();
}

async function signOut() {
  try {
    const response = await fetch(`${API_BASE}/api/logout`, {
      method: "POST",
      headers: { "X-Session-Token": token },
    });
    if (!response.ok) throw new Error(`Session sign-out failed (${response.status}).`);
  } catch (error) {
    console.error("Could not invalidate the server session:", error);
  } finally {
    localStorage.removeItem("studywiseToken");
    localStorage.removeItem("studywiseName");
    window.location.href = "index.html";
  }
}

async function loadDashboard() {
  const historyList = document.querySelector("#history-list");
  try {
    const response = await fetch(`${API_BASE}/api/history`, {
      headers: { "X-Session-Token": token },
    });
    if (response.status === 401) {
      localStorage.removeItem("studywiseToken");
      window.location.replace("login.html");
      return;
    }
    if (!response.ok) throw new Error("Could not load prediction history.");
    const entries = await response.json();
    if (!entries.length) {
      historyList.innerHTML = '<p class="muted">No estimates yet. Try the score estimator to get started.</p>';
      return;
    }

    const latest = entries[0];
    document.querySelector("#latest-score").innerHTML =
      `${Number(latest.predicted_score).toFixed(1)}<small>/ 100</small>`;
    document.querySelector("#latest-band").textContent =
      `${latest.stage === "early" ? "Early-term" : "Late-term"} estimate · ${formatDate(latest.created_at)}`;
    historyList.innerHTML = entries.slice(0, 8).map((entry) => `
      <div class="history-item">
        <span class="history-date">${escapeHtml(formatDate(entry.created_at))}</span>
        <span class="history-detail">${escapeHtml(entry.stage)} term · G1 ${entry.g1 ?? "not used"} · G2 ${entry.g2 ?? "not used"}</span>
        <b>${Number(entry.predicted_score).toFixed(1)}<small> / 100</small></b>
      </div>`).join("");
  } catch (error) {
    historyList.innerHTML = `<p class="form-message">${escapeHtml(error.message)} Check that the backend is running.</p>`;
  }
}

async function loadModelOverview() {
  try {
    const response = await fetch(`${API_BASE}/api/model-info`);
    if (!response.ok) throw new Error(`Model information unavailable (${response.status}).`);
    const model = await response.json();
    document.querySelector("#dataset-records").textContent = model.training_rows;
    document.querySelector("#late-mae").textContent =
      model.scenarios.late.metrics.mae.toFixed(2);
    document.querySelector("#early-mae").textContent =
      model.scenarios.early.metrics.mae.toFixed(2);
  } catch (error) {
    document.querySelector("#dataset-records").textContent = "Unavailable";
    document.querySelector("#late-mae").textContent = "Unavailable";
    document.querySelector("#early-mae").textContent = "Unavailable";
    console.error("Could not load model summary:", error);
  }
}

async function downloadHistory() {
  const message = document.querySelector("#download-message");
  message.textContent = "";
  try {
    const response = await fetch(`${API_BASE}/api/history.csv`, {
      headers: { "X-Session-Token": token },
    });
    if (response.status === 401) {
      localStorage.removeItem("studywiseToken");
      window.location.replace("login.html");
      return;
    }
    if (!response.ok) throw new Error(`CSV download failed (${response.status}).`);
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "student-score-history.csv";
    link.click();
    URL.revokeObjectURL(url);
  } catch (error) {
    message.textContent = error instanceof TypeError
      ? "Could not connect to download your history."
      : error.message;
  }
}

function formatDate(value) {
  const timestamp = value.includes("T") ? value : value.replace(" ", "T");
  const dateValue = /Z|[+-]\d{2}:\d{2}$/.test(timestamp) ? timestamp : `${timestamp}Z`;
  return new Date(dateValue).toLocaleDateString(undefined, {
    month: "short",
    day: "numeric",
    year: "numeric",
  });
}

function escapeHtml(value) {
  return value.replace(/[&<>"']/g, (character) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  })[character]);
}

loadModelOverview();