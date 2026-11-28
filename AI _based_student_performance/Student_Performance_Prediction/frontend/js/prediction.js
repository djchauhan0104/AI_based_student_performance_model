const API_BASE = window.STUDYWISE_API_BASE;
const token = localStorage.getItem("studywiseToken");
const form = document.querySelector("#prediction-form");
const resultCard = document.querySelector("#result-card");
const stageInput = document.querySelector("#stage");
const priorGradeFields = document.querySelector("#prior-grade-fields");

if (!token) {
  window.location.replace("login.html");
} else {
  document.querySelector("#logout-button").addEventListener("click", signOut);
  stageInput.addEventListener("change", updateStageFields);
  updateStageFields();
  loadModelInfo();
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

function updateStageFields() {
  const lateStage = stageInput.value === "late";
  priorGradeFields.hidden = !lateStage;
  for (const field of priorGradeFields.querySelectorAll("input")) {
    field.required = lateStage;
    field.disabled = !lateStage;
  }
  document.querySelector("#stage-hint").textContent = lateStage
    ? "Later-term model uses first- and second-period grades. This gives it more information and is not an early-warning estimate."
    : "Early-term model excludes first- and second-period grades to test what can be estimated before those results are available.";
  document.querySelector("#model-name").textContent = "Loading model details…";
  loadModelInfo();
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const message = form.querySelector(".form-message");
  const button = form.querySelector("button[type='submit']");
  message.textContent = "";
  button.disabled = true;
  button.textContent = "Estimating…";
  const payload = Object.fromEntries(new FormData(form).entries());
  for (const key of ["studytime", "failures", "absences", "g1", "g2"]) {
    if (key in payload) payload[key] = Number(payload[key]);
  }

  try {
    const response = await fetch(`${API_BASE}/api/predict`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-Session-Token": token,
      },
      body: JSON.stringify(payload),
    });
    const data = await response.json();
    if (response.status === 401) {
      localStorage.removeItem("studywiseToken");
      window.location.replace("login.html");
      return;
    }
    if (!response.ok) {
      const detail = Array.isArray(data.detail)
        ? data.detail.map((item) => item.msg).join(" ")
        : data.detail;
      throw new Error(detail || "Unable to estimate a score.");
    }
    document.querySelector("#result-score").innerHTML =
      `${Number(data.predicted_score).toFixed(1)}<small>/ 100</small>`;
    document.querySelector("#result-band").textContent = data.performance_band;
    document.querySelector("#result-grade").textContent =
      `Source target estimate: ${Number(data.predicted_grade).toFixed(1)} / 20`;
    document.querySelector("#result-note").textContent = data.note;
    resultCard.classList.add("result-ready");
    renderExplanations(data.explanations);
  } catch (error) {
    message.textContent = error instanceof TypeError
      ? "Cannot connect to the API. Start the backend and try again."
      : error.message;
  } finally {
    button.disabled = false;
    button.innerHTML = 'Estimate final score <span aria-hidden="true">→</span>';
  }
});

function renderExplanations(explanations) {
  const card = document.querySelector("#explanation-card");
  const list = document.querySelector("#explanation-list");
  list.replaceChildren();
  for (const item of explanations) {
    const row = document.createElement("div");
    row.className = "explanation-row";
    const text = document.createElement("span");
    text.textContent = item.label;
    const delta = document.createElement("strong");
    const change = Number(item.estimated_change_points);
    delta.textContent = `${change > 0 ? "+" : ""}${change.toFixed(1)} pts`;
    delta.classList.toggle("change-positive", change > 0);
    delta.classList.toggle("change-negative", change < 0);
    row.append(text, delta);
    list.append(row);
  }
  card.hidden = explanations.length === 0;
  card.setAttribute(
    "aria-label",
    document.querySelector("#result-note").textContent,
  );
}

async function loadModelInfo() {
  try {
    const response = await fetch(`${API_BASE}/api/model-info`);
    if (!response.ok) throw new Error(`Model details unavailable (${response.status}).`);
    const model = await response.json();
    const scenario = model.scenarios[stageInput.value];
    document.querySelector("#model-name").textContent =
      `${scenario.model_type} · ${stageInput.value} estimate`;
    document.querySelector("#model-description").textContent =
      `${model.dataset_name} · ${model.training_rows} records.`;
    document.querySelector("#model-mae").textContent = scenario.metrics.mae.toFixed(2);
    document.querySelector("#model-rmse").textContent = scenario.metrics.rmse.toFixed(2);
    document.querySelector("#model-r2").textContent = scenario.metrics.r2.toFixed(2);
    document.querySelector("#model-cv").textContent = model.evaluation_note;
  } catch (error) {
    document.querySelector("#model-name").textContent = "Model information unavailable";
    document.querySelector("#model-description").textContent = error.message;
  }
}
