const loginForm = document.getElementById("login-form");
const registerForm = document.getElementById("register-form");
const authMessage = document.getElementById("auth-message");

async function fetchJSON(url, options = {}) {
  const response = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await response.json();
  if (!response.ok || !data.success) {
    throw new Error(data.message || "Request failed");
  }
  return data;
}

function setMessage(message, isError = false) {
  authMessage.textContent = message;
  authMessage.style.color = isError ? "#dc2626" : "#15803d";
}

if (loginForm) {
  loginForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    try {
      await fetchJSON("/api/auth/login", {
        method: "POST",
        body: JSON.stringify({
          email: loginForm.email.value.trim(),
          password: loginForm.password.value,
        }),
      });
      window.location.href = "/";
    } catch (error) {
      setMessage(error.message, true);
    }
  });
}

if (registerForm) {
  registerForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    try {
      await fetchJSON("/api/auth/register", {
        method: "POST",
        body: JSON.stringify({
          name: registerForm.name.value.trim(),
          email: registerForm.email.value.trim(),
          password: registerForm.password.value,
        }),
      });
      setMessage("Registration successful. Redirecting to login...");
      setTimeout(() => {
        window.location.href = "/login";
      }, 1000);
    } catch (error) {
      setMessage(error.message, true);
    }
  });
}
