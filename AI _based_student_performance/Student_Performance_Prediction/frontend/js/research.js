const API_BASE = window.STUDYWISE_API_BASE;
const token = localStorage.getItem("studywiseToken");
let modelInfo;

if (!token) {
  window.location.replace("login.html");
} else {
  document.querySelector("#logout-button").addEventListener("click", signOut);
  for (const selector of ["#comparison-stage", "#importance-stage"]) {
    document.querySelector(selector).addEventListener("change", renderResearch);
  }
  loadResearch();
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

async function loadResearch() {
  try {
    const response = await fetch(`${API_BASE}/api/model-info`);
    if (!response.ok) throw new Error(`Research details unavailable (${response.status}).`);
    modelInfo = await response.json();
    document.querySelector("#dataset-name").textContent = modelInfo.dataset_name;
    document.querySelector("#dataset-note").textContent = modelInfo.data_note;
    document.querySelector("#dataset-source").href = modelInfo.dataset_source;
    document.querySelector("#dataset-license").textContent = modelInfo.dataset_license;
    document.querySelector("#record-count").textContent = modelInfo.training_rows;
    document.querySelector("#target-name").textContent = "G3";
    document.querySelector("#evaluation-note").textContent = modelInfo.evaluation_note;
    for (const stage of ["early", "late"]) {
      const scenario = modelInfo.scenarios[stage];
      document.querySelector(`#${stage}-mae`).textContent = scenario.metrics.mae.toFixed(2);
      document.querySelector(`#${stage}-r2`).textContent = scenario.metrics.r2.toFixed(2);
      document.querySelector(`#${stage}-model`).textContent =
        `Selected by training-fold CV: ${scenario.model_type}. Test RMSE: ${scenario.metrics.rmse.toFixed(2)} /20.`;
    }
    renderResearch();
  } catch (error) {
    document.querySelector("#dataset-name").textContent = "Unable to load model research.";
    document.querySelector("#dataset-note").textContent = error.message;
    document.querySelector("#comparison-body").replaceChildren();
    const row = document.createElement("tr");
    const cell = document.createElement("td");
    cell.colSpan = 5;
    cell.textContent = error.message;
    row.append(cell);
    document.querySelector("#comparison-body").append(row);
  }
}

function renderResearch() {
  if (!modelInfo) return;
  const comparisonStage = document.querySelector("#comparison-stage").value;
  const comparisonBody = document.querySelector("#comparison-body");
  comparisonBody.replaceChildren();
  for (const item of modelInfo.scenarios[comparisonStage].model_comparison) {
    const row = document.createElement("tr");
    const values = [
      item.name,
      `${item.cv_mae.toFixed(3)} ± ${item.cv_mae_std.toFixed(3)}`,
      item.mae.toFixed(3),
      item.rmse.toFixed(3),
      item.r2.toFixed(3),
    ];
    for (const value of values) {
      const cell = document.createElement("td");
      cell.textContent = value;
      row.append(cell);
    }
    if (item.name === modelInfo.scenarios[comparisonStage].model_type) {
      row.classList.add("selected-model");
      row.setAttribute("aria-label", `${item.name}, selected by cross-validation`);
    }
    comparisonBody.append(row);
  }

  const importanceStage = document.querySelector("#importance-stage").value;
  renderImportance(modelInfo.scenarios[importanceStage].feature_importance);
}

function renderImportance(items) {
  const container = document.querySelector("#importance-list");
  container.replaceChildren();
  const maximum = Math.max(0, ...items.map((item) => item.importance));
  for (const item of items) {
    const row = document.createElement("div");
    row.className = "importance-row";
    const label = document.createElement("span");
    label.textContent = item.label;
    const track = document.createElement("span");
    track.className = "importance-track";
    const bar = document.createElement("span");
    bar.className = "importance-bar";
    bar.style.width = maximum > 0
      ? `${Math.max(0, item.importance) / maximum * 100}%`
      : "0%";
    track.append(bar);
    const value = document.createElement("strong");
    value.textContent = item.importance.toFixed(3);
    row.append(label, track, value);
    container.append(row);
  }
}
