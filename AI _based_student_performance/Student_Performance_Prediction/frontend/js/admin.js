const API_BASE = window.STUDYWISE_API_BASE;
const loginForm = document.querySelector("#admin-login-form");
const loginPanel = document.querySelector("#admin-login-panel");
const adminData = document.querySelector("#admin-data");
let adminAuthorization = "";

loginForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const message = document.querySelector("#admin-message");
  const username = loginForm.elements.username.value;
  const password = loginForm.elements.password.value;
  const encodedCredentials = new TextEncoder().encode(`${username}:${password}`);
  const binaryCredentials = Array.from(encodedCredentials, (byte) =>
    String.fromCharCode(byte),
  ).join("");
  adminAuthorization = `Basic ${btoa(binaryCredentials)}`;
  loginForm.elements.password.value = "";
  message.textContent = "";

  try {
    await loadOverview();
    loginPanel.hidden = true;
    adminData.hidden = false;
  } catch (error) {
    adminAuthorization = "";
    message.textContent = error.message;
  }
});

document.querySelector("#admin-refresh").addEventListener("click", async () => {
  const message = document.querySelector("#admin-refresh-message");
  message.textContent = "";
  try {
    await loadOverview();
  } catch (error) {
    message.textContent = error.message;
  }
});

document.querySelector("#admin-signout").addEventListener("click", () => {
  adminAuthorization = "";
  adminData.hidden = true;
  loginPanel.hidden = false;
  loginForm.reset();
  clearRecords();
  document.querySelector("#admin-message").textContent = "Signed out.";
});

async function loadOverview() {
  let response;
  try {
    response = await fetch(`${API_BASE}/api/admin/overview`, {
      headers: { Authorization: adminAuthorization },
      cache: "no-store",
    });
  } catch (error) {
    if (error instanceof TypeError) {
      throw new Error("Cannot connect to the app. Start the backend and use this computer.");
    }
    throw error;
  }

  if (response.status === 401) {
    throw new Error("Admin username/password is incorrect.");
  }
  if (response.status === 403) {
    throw new Error("Admin access is restricted to the computer running the app.");
  }
  if (response.status === 503) {
    const body = await response.json();
    throw new Error(body.detail || "Configure admin credentials in the backend terminal.");
  }
  if (!response.ok) {
    throw new Error(`Could not load admin overview (${response.status}).`);
  }

  renderOverview(await response.json());
}

function renderOverview(data) {
  document.querySelector("#account-count").textContent = data.account_count;
  document.querySelector("#prediction-count").textContent = data.prediction_count;
  const accountsBody = document.querySelector("#accounts-body");
  accountsBody.replaceChildren();

  if (!data.accounts.length) {
    accountsBody.append(makeMessageRow(4, "No accounts have registered yet."));
  } else {
    for (const account of data.accounts) {
      accountsBody.append(makeRow([
        account.name,
        account.email,
        formatDate(account.created_at),
        account.prediction_count,
      ]));
    }
  }

  const predictionsBody = document.querySelector("#predictions-body");
  predictionsBody.replaceChildren();
  if (!data.recent_predictions.length) {
    predictionsBody.append(makeMessageRow(10, "No predictions have been saved yet."));
    return;
  }
  for (const prediction of data.recent_predictions) {
    predictionsBody.append(makeRow([
      formatDate(prediction.created_at),
      `${prediction.user_name} · ${prediction.user_email}`,
      prediction.stage,
      prediction.studytime,
      prediction.failures,
      prediction.absences,
      prediction.g1 ?? "—",
      prediction.g2 ?? "—",
      `${Number(prediction.predicted_score).toFixed(1)} / 100`,
      prediction.model_name,
    ]));
  }
}

function makeRow(values) {
  const row = document.createElement("tr");
  for (const value of values) {
    const cell = document.createElement("td");
    cell.textContent = String(value);
    row.append(cell);
  }
  return row;
}

function makeMessageRow(columnCount, message) {
  const row = document.createElement("tr");
  const cell = document.createElement("td");
  cell.colSpan = columnCount;
  cell.textContent = message;
  row.append(cell);
  return row;
}

function clearRecords() {
  document.querySelector("#account-count").textContent = "—";
  document.querySelector("#prediction-count").textContent = "—";
  document.querySelector("#accounts-body").replaceChildren();
  document.querySelector("#predictions-body").replaceChildren();
}

function formatDate(value) {
  const timestamp = value.includes("T") ? value : value.replace(" ", "T");
  const dateValue = /Z|[+-]\d{2}:\d{2}$/.test(timestamp) ? timestamp : `${timestamp}Z`;
  return new Date(dateValue).toLocaleString();
}
