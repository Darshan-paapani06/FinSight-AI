const form = document.getElementById("expense-form");
const formMessage = document.getElementById("form-message");
const tableBody = document.getElementById("expense-table-body");
const totalExpensesEl = document.getElementById("total-expenses");
const thisMonthSpendingEl = document.getElementById("this-month-spending");
const highestCategoryEl = document.getElementById("highest-category");
const highestCategoryMetaEl = document.getElementById("highest-category-meta");
const mostRecentExpenseEl = document.getElementById("most-recent-expense");
const mostRecentMetaEl = document.getElementById("most-recent-meta");
const smartInsightEl = document.getElementById("smart-insight");
const predictedExpenseEl = document.getElementById("predicted-expense");
const budgetAlertEl = document.getElementById("budget-alert");
const recentExpensesList = document.getElementById("recent-expenses-list");
const dateInput = document.getElementById("date");
const budgetLimitInput = document.getElementById("budget-limit");
const saveBudgetBtn = document.getElementById("save-budget-btn");
const exportCsvBtn = document.getElementById("export-csv-btn");
const exportPdfBtn = document.getElementById("export-pdf-btn");
const logoutBtn = document.getElementById("logout-btn");
const monthlyChartCtx = document.getElementById("monthly-chart");
const categoryChartCtx = document.getElementById("category-chart");

let monthlyChart;
let categoryChart;

dateInput.value = new Date().toISOString().split("T")[0];

function currency(amount) {
  return `$${Number(amount).toFixed(2)}`;
}

function formatDate(dateValue) {
  if (!dateValue) return "N/A";
  return new Date(dateValue).toLocaleDateString("en-US", {
    year: "numeric",
    month: "short",
    day: "numeric",
  });
}

function showMessage(message, isError = false) {
  formMessage.textContent = message;
  formMessage.style.color = isError ? "#dc2626" : "#15803d";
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

function showBudgetAlert(show) {
  budgetAlertEl.classList.toggle("hidden", !show);
}

function drawCharts(chartData) {
  const monthlyLabels = chartData.monthly.map((item) => item.label);
  const monthlyValues = chartData.monthly.map((item) => Number(item.total));
  const categoryLabels = chartData.categories.map((item) => item.category);
  const categoryValues = chartData.categories.map((item) => Number(item.total));

  if (monthlyChart) monthlyChart.destroy();
  if (categoryChart) categoryChart.destroy();

  monthlyChart = new Chart(monthlyChartCtx, {
    type: "bar",
    data: {
      labels: monthlyLabels,
      datasets: [
        {
          label: "Monthly Expense",
          data: monthlyValues,
          backgroundColor: "rgba(37, 99, 235, 0.75)",
          borderRadius: 8,
        },
      ],
    },
    options: {
      responsive: true,
      plugins: { legend: { display: false } },
    },
  });

  categoryChart = new Chart(categoryChartCtx, {
    type: "pie",
    data: {
      labels: categoryLabels,
      datasets: [
        {
          data: categoryValues,
          backgroundColor: [
            "#2563eb",
            "#7c3aed",
            "#0891b2",
            "#16a34a",
            "#ea580c",
            "#dc2626",
            "#4f46e5",
          ],
        },
      ],
    },
    options: { responsive: true },
  });
}

function renderExpenses(expenses) {
  if (!expenses.length) {
    tableBody.innerHTML = `<tr><td colspan="6">No expenses yet.</td></tr>`;
    return;
  }

  tableBody.innerHTML = expenses
    .map(
      (expense) => `
      <tr>
        <td>${expense.title}</td>
        <td>${expense.category}</td>
        <td>${expense.date}</td>
        <td>${currency(expense.amount)}</td>
        <td>${expense.notes || "-"}</td>
        <td>
          <button class="btn-delete" data-id="${expense.id}">Delete</button>
        </td>
      </tr>
    `
    )
    .join("");
}

function renderRecentExpenses(expenses) {
  if (!expenses.length) {
    recentExpensesList.innerHTML = "<li>No recent expenses found.</li>";
    return;
  }

  recentExpensesList.innerHTML = expenses
    .map(
      (expense) =>
        `<li><strong>${expense.title}</strong> - ${expense.category} - ${currency(expense.amount)} on ${expense.date}</li>`
    )
    .join("");
}

async function loadExpenses() {
  try {
    const result = await fetchJSON("/api/expenses");
    renderExpenses(result.data);
  } catch (error) {
    tableBody.innerHTML = `<tr><td colspan="6">${error.message}</td></tr>`;
  }
}

async function loadDashboard() {
  try {
    const result = await fetchJSON("/api/dashboard");
    const dashboard = result.data;
    const highestCategory = dashboard.highest_spending_category || {};
    const mostRecentExpense = dashboard.most_recent_expense;

    totalExpensesEl.textContent = currency(dashboard.total_expenses || 0);
    thisMonthSpendingEl.textContent = currency(dashboard.this_month_spending || 0);
    highestCategoryEl.textContent = highestCategory.name || "N/A";
    highestCategoryMetaEl.textContent =
      highestCategory.name && highestCategory.name !== "N/A"
        ? `${currency(highestCategory.amount || 0)} this month`
        : "No category data this month";

    if (mostRecentExpense) {
      mostRecentExpenseEl.textContent = mostRecentExpense.title;
      mostRecentMetaEl.textContent = `${currency(mostRecentExpense.amount)} in ${mostRecentExpense.category} on ${formatDate(mostRecentExpense.date)}`;
    } else {
      mostRecentExpenseEl.textContent = "No expense yet";
      mostRecentMetaEl.textContent = "Add an expense to populate";
    }

    smartInsightEl.textContent = dashboard.smart_insight;
    predictedExpenseEl.textContent = `Predicted Month-End Expense: ₹${Number(
      dashboard.predicted_month_end || 0
    ).toFixed(2)}`;
    showBudgetAlert(Boolean(dashboard.budget_exceeded));
    if (dashboard.budget_limit) {
      budgetLimitInput.value = Number(dashboard.budget_limit).toFixed(2);
    }
    renderRecentExpenses(dashboard.recent_expenses);
  } catch (error) {
    smartInsightEl.textContent = error.message;
    highestCategoryMetaEl.textContent = "Unable to load data";
    mostRecentMetaEl.textContent = "Unable to load data";
  }
}

async function loadCharts() {
  try {
    const result = await fetchJSON("/api/charts");
    drawCharts(result.data);
  } catch (error) {
    showMessage(error.message, true);
  }
}

async function loadBudget() {
  try {
    const result = await fetchJSON("/api/budget");
    if (result.data.monthly_limit) {
      budgetLimitInput.value = Number(result.data.monthly_limit).toFixed(2);
    }
  } catch (error) {
    showMessage(error.message, true);
  }
}

async function createExpense(event) {
  event.preventDefault();

  const payload = {
    title: form.title.value.trim(),
    amount: form.amount.value,
    category: form.category.value,
    date: form.date.value,
    notes: form.notes.value.trim(),
  };

  try {
    await fetchJSON("/api/expenses", {
      method: "POST",
      body: JSON.stringify(payload),
    });

    form.reset();
    dateInput.value = new Date().toISOString().split("T")[0];
    showMessage("Expense added successfully.");
    await Promise.all([loadExpenses(), loadDashboard()]);
  } catch (error) {
    showMessage(error.message, true);
  }
}

async function handleDelete(event) {
  const button = event.target.closest(".btn-delete");
  if (!button) return;

  const expenseId = button.dataset.id;
  if (!confirm("Delete this expense?")) return;

  try {
    await fetchJSON(`/api/expenses/${expenseId}`, { method: "DELETE" });
    await Promise.all([loadExpenses(), loadDashboard(), loadCharts()]);
  } catch (error) {
    alert(error.message);
  }
}

async function saveBudget() {
  try {
    await fetchJSON("/api/budget", {
      method: "POST",
      body: JSON.stringify({ monthly_limit: budgetLimitInput.value }),
    });
    showMessage("Budget updated successfully.");
    await loadDashboard();
  } catch (error) {
    showMessage(error.message, true);
  }
}

function triggerDownload(url) {
  window.location.href = url;
}

async function logout() {
  try {
    await fetchJSON("/logout", { method: "POST" });
    window.location.href = "/login";
  } catch (error) {
    showMessage(error.message, true);
  }
}

form.addEventListener("submit", createExpense);
tableBody.addEventListener("click", handleDelete);
saveBudgetBtn.addEventListener("click", saveBudget);
exportCsvBtn.addEventListener("click", () => triggerDownload("/api/expenses/export/csv"));
exportPdfBtn.addEventListener("click", () => triggerDownload("/api/expenses/export/pdf"));
logoutBtn.addEventListener("click", logout);

Promise.all([loadExpenses(), loadDashboard(), loadCharts(), loadBudget()]);
