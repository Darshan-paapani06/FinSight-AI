const usersBody = document.getElementById("admin-users-body");
const expensesBody = document.getElementById("admin-expenses-body");
const spendersList = document.getElementById("highest-spenders-list");
const totalUsersEl = document.getElementById("admin-total-users");
const totalExpensesEl = document.getElementById("admin-total-expenses");
const logoutBtn = document.getElementById("logout-btn");

function currency(amount) {
  return `$${Number(amount).toFixed(2)}`;
}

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

function renderUsers(users) {
  totalUsersEl.textContent = users.length;
  usersBody.innerHTML = users
    .map(
      (user) => `
      <tr>
        <td>${user.name}</td>
        <td>${user.email}</td>
        <td>${user.role}</td>
        <td>${currency(user.total_spent)}</td>
      </tr>
    `
    )
    .join("");
}

function renderExpenses(expenses) {
  totalExpensesEl.textContent = expenses.length;
  expensesBody.innerHTML = expenses
    .map(
      (expense) => `
      <tr>
        <td>${expense.user_name}</td>
        <td>${expense.title}</td>
        <td>${expense.category}</td>
        <td>${expense.date}</td>
        <td>${currency(expense.amount)}</td>
        <td><button class="btn-delete" data-id="${expense.id}">Delete</button></td>
      </tr>
    `
    )
    .join("");
}

function renderSpenders(spenders) {
  spendersList.innerHTML = spenders
    .map((item) => `<li><strong>${item.name}</strong> - ${currency(item.total_spent)}</li>`)
    .join("");
}

async function loadAdminData() {
  try {
    const [usersRes, expensesRes, spendersRes] = await Promise.all([
      fetchJSON("/api/admin/users"),
      fetchJSON("/api/admin/expenses"),
      fetchJSON("/api/admin/highest-spenders"),
    ]);
    renderUsers(usersRes.data);
    renderExpenses(expensesRes.data);
    renderSpenders(spendersRes.data);
  } catch (error) {
    usersBody.innerHTML = `<tr><td colspan="4">${error.message}</td></tr>`;
  }
}

expensesBody.addEventListener("click", async (event) => {
  const button = event.target.closest(".btn-delete");
  if (!button) return;
  if (!confirm("Delete this expense?")) return;

  try {
    await fetchJSON(`/api/admin/expenses/${button.dataset.id}`, { method: "DELETE" });
    await loadAdminData();
  } catch (error) {
    alert(error.message);
  }
});

logoutBtn.addEventListener("click", async () => {
  try {
    await fetchJSON("/logout", { method: "POST" });
    window.location.href = "/login";
  } catch (error) {
    alert(error.message);
  }
});

loadAdminData();
