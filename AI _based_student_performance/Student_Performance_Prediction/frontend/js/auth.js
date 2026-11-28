const API_BASE = window.STUDYWISE_API_BASE;

const form = document.querySelector("#auth-form");
if (form) {
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const message = form.querySelector(".form-message");
    const button = form.querySelector("button[type='submit']");
    const formData = new FormData(form);
    const payload = Object.fromEntries(formData.entries());
    message.textContent = "";
    button.disabled = true;
    button.textContent = "Please wait…";

    try {
      const response = await fetch(`${API_BASE}/api/${form.dataset.mode}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await response.json();
      if (!response.ok) {
        const detail = Array.isArray(data.detail) ? data.detail.map((item) => item.msg).join(" ") : data.detail;
        throw new Error(detail || "Unable to continue. Please check your details.");
      }
      localStorage.setItem("studywiseToken", data.token);
      localStorage.setItem("studywiseName", data.name);
      window.location.href = "dashboard.html";
    } catch (error) {
      message.textContent = error instanceof TypeError
        ? "Cannot connect to the API. Start the backend and try again."
        : error.message;
    } finally {
      button.disabled = false;
      button.innerHTML = `${form.dataset.mode === "login" ? "Sign in" : "Create account"} <span aria-hidden="true">→</span>`;
    }
  });
}