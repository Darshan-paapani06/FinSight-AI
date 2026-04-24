import csv
import io
import os
from datetime import date, datetime
from functools import wraps

from flask import Flask, jsonify, redirect, render_template, request, send_file, session, url_for
from mysql.connector import Error
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from werkzeug.security import check_password_hash, generate_password_hash

from config.db import get_db_connection, init_database


app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "smart-expense-tracker-dev-key")


def parse_iso_date(value):
    return datetime.strptime(value, "%Y-%m-%d").date()


def to_float(value):
    return float(value) if value is not None else 0.0


def login_required(view_func):
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            if request.path.startswith("/api/"):
                return jsonify({"success": False, "message": "Authentication required."}), 401
            return redirect(url_for("login_page"))
        return view_func(*args, **kwargs)

    return wrapped


def admin_required(view_func):
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            return jsonify({"success": False, "message": "Authentication required."}), 401
        if session.get("role") != "admin":
            return jsonify({"success": False, "message": "Admin access required."}), 403
        return view_func(*args, **kwargs)

    return wrapped


def current_user_id():
    return session.get("user_id")


def is_admin():
    return session.get("role") == "admin"


def calculate_prediction(monthly_total, monthly_history):
    if not monthly_history:
        return round(monthly_total, 2)

    recent_values = [to_float(item["total"]) for item in monthly_history[-3:]]
    average_recent = sum(recent_values) / len(recent_values)
    return round((monthly_total * 0.6) + (average_recent * 0.4), 2)


@app.route("/")
def index():
    if not session.get("user_id"):
        return redirect(url_for("login_page"))
    return render_template(
        "index.html",
        user_name=session.get("name", "User"),
        user_role=session.get("role", "user"),
    )


@app.route("/login", methods=["GET"])
def login_page():
    if session.get("user_id"):
        return redirect(url_for("index"))
    return render_template("login.html")


@app.route("/register", methods=["GET"])
def register_page():
    if session.get("user_id"):
        return redirect(url_for("index"))
    return render_template("register.html")


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify({"success": True, "message": "Logged out successfully."}), 200


@app.route("/api/auth/register", methods=["POST"])
def register_user():
    payload = request.get_json(silent=True) or {}
    name = payload.get("name", "").strip()
    email = payload.get("email", "").strip().lower()
    password = payload.get("password", "")

    if not name or not email or len(password) < 6:
        return (
            jsonify(
                {
                    "success": False,
                    "message": "Name, valid email, and password (min 6 chars) are required.",
                }
            ),
            400,
        )

    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT id FROM users WHERE email = %s;", (email,))
        if cursor.fetchone():
            return jsonify({"success": False, "message": "Email already registered."}), 409

        cursor.execute(
            """
            INSERT INTO users (name, email, password_hash, role)
            VALUES (%s, %s, %s, 'user');
            """,
            (name, email, generate_password_hash(password)),
        )
        conn.commit()
        return jsonify({"success": True, "message": "Registration successful."}), 201
    except Error as err:
        return jsonify({"success": False, "message": f"Failed to register user: {err}"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


@app.route("/api/auth/login", methods=["POST"])
def login_user():
    payload = request.get_json(silent=True) or {}
    email = payload.get("email", "").strip().lower()
    password = payload.get("password", "")

    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT id, name, email, role, password_hash FROM users WHERE email = %s;", (email,)
        )
        user = cursor.fetchone()
        if not user or not check_password_hash(user["password_hash"], password):
            return jsonify({"success": False, "message": "Invalid email or password."}), 401

        session["user_id"] = user["id"]
        session["name"] = user["name"]
        session["email"] = user["email"]
        session["role"] = user["role"]

        return jsonify({"success": True, "message": "Login successful."}), 200
    except Error as err:
        return jsonify({"success": False, "message": f"Login failed: {err}"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


@app.route("/api/expenses", methods=["GET"])
@login_required
def get_expenses():
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        if is_admin():
            cursor.execute(
                """
                SELECT e.id, e.title, e.amount, e.category, e.expense_date, e.notes, e.created_at, u.name AS user_name
                FROM expenses e
                LEFT JOIN users u ON u.id = e.user_id
                ORDER BY e.expense_date DESC, e.id DESC;
                """
            )
        else:
            cursor.execute(
                """
                SELECT id, title, amount, category, expense_date, notes, created_at
                FROM expenses
                WHERE user_id = %s
                ORDER BY expense_date DESC, id DESC;
                """,
                (current_user_id(),),
            )
        rows = cursor.fetchall()

        expenses = []
        for row in rows:
            item = {
                "id": row["id"],
                "title": row["title"],
                "amount": to_float(row["amount"]),
                "category": row["category"],
                "date": row["expense_date"].isoformat(),
                "notes": row["notes"] or "",
                "created_at": row["created_at"].isoformat() if row["created_at"] else None,
            }
            if is_admin():
                item["user_name"] = row.get("user_name") or "Unknown"
            expenses.append(item)
        return jsonify({"success": True, "data": expenses}), 200
    except Error as err:
        return jsonify({"success": False, "message": f"Failed to fetch expenses: {err}"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


@app.route("/api/expenses", methods=["POST"])
@login_required
def add_expense():
    payload = request.get_json(silent=True) or {}
    required_fields = ["title", "amount", "category", "date"]
    missing = [field for field in required_fields if not payload.get(field)]
    if missing:
        return (
            jsonify({"success": False, "message": f"Missing required fields: {', '.join(missing)}"}),
            400,
        )

    conn = None
    cursor = None
    try:
        amount = float(payload["amount"])
        if amount <= 0:
            return jsonify({"success": False, "message": "Amount must be greater than zero."}), 400

        expense_date = parse_iso_date(payload["date"])
        notes = payload.get("notes", "").strip()

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO expenses (title, amount, category, expense_date, notes, user_id)
            VALUES (%s, %s, %s, %s, %s, %s);
            """,
            (
                payload["title"].strip(),
                amount,
                payload["category"].strip(),
                expense_date,
                notes,
                current_user_id(),
            ),
        )
        conn.commit()
        return jsonify({"success": True, "message": "Expense added successfully."}), 201
    except ValueError:
        return jsonify({"success": False, "message": "Invalid amount or date format."}), 400
    except Error as err:
        return jsonify({"success": False, "message": f"Failed to add expense: {err}"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


@app.route("/api/expenses/<int:expense_id>", methods=["DELETE"])
@login_required
def delete_expense(expense_id):
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        if is_admin():
            cursor.execute("DELETE FROM expenses WHERE id = %s;", (expense_id,))
        else:
            cursor.execute(
                "DELETE FROM expenses WHERE id = %s AND user_id = %s;",
                (expense_id, current_user_id()),
            )
        conn.commit()

        if cursor.rowcount == 0:
            return jsonify({"success": False, "message": "Expense not found."}), 404
        return jsonify({"success": True, "message": "Expense deleted successfully."}), 200
    except Error as err:
        return jsonify({"success": False, "message": f"Failed to delete expense: {err}"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


@app.route("/api/budget", methods=["GET"])
@login_required
def get_budget():
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT monthly_limit FROM budgets WHERE user_id = %s;", (current_user_id(),))
        row = cursor.fetchone()
        budget = to_float(row["monthly_limit"]) if row else 0.0
        return jsonify({"success": True, "data": {"monthly_limit": budget}}), 200
    except Error as err:
        return jsonify({"success": False, "message": f"Failed to fetch budget: {err}"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


@app.route("/api/budget", methods=["POST"])
@login_required
def set_budget():
    payload = request.get_json(silent=True) or {}
    limit = payload.get("monthly_limit")
    try:
        monthly_limit = float(limit)
        if monthly_limit <= 0:
            raise ValueError()
    except (TypeError, ValueError):
        return jsonify({"success": False, "message": "Monthly budget must be greater than zero."}), 400

    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO budgets (user_id, monthly_limit)
            VALUES (%s, %s)
            ON DUPLICATE KEY UPDATE monthly_limit = VALUES(monthly_limit);
            """,
            (current_user_id(), monthly_limit),
        )
        conn.commit()
        return jsonify({"success": True, "message": "Budget updated successfully."}), 200
    except Error as err:
        return jsonify({"success": False, "message": f"Failed to save budget: {err}"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


@app.route("/api/charts", methods=["GET"])
@login_required
def chart_data():
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        scope_clause = "WHERE user_id = %s" if not is_admin() else ""
        params = (current_user_id(),) if not is_admin() else ()

        cursor.execute(
            f"""
            SELECT DATE_FORMAT(expense_date, '%%b %%Y') AS month_label, DATE_FORMAT(expense_date, '%%Y-%%m') AS month_key, COALESCE(SUM(amount), 0) AS total
            FROM expenses
            {scope_clause}
            GROUP BY month_key, month_label
            ORDER BY month_key;
            """,
            params,
        )
        monthly = cursor.fetchall()

        cursor.execute(
            f"""
            SELECT category, COALESCE(SUM(amount), 0) AS total
            FROM expenses
            {scope_clause}
            GROUP BY category
            ORDER BY total DESC;
            """,
            params,
        )
        categories = cursor.fetchall()

        return (
            jsonify(
                {
                    "success": True,
                    "data": {
                        "monthly": [{"label": r["month_label"], "total": to_float(r["total"])} for r in monthly],
                        "categories": [
                            {"category": r["category"], "total": to_float(r["total"])} for r in categories
                        ],
                    },
                }
            ),
            200,
        )
    except Error as err:
        return jsonify({"success": False, "message": f"Failed to load chart data: {err}"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


@app.route("/api/dashboard", methods=["GET"])
@login_required
def dashboard():
    conn = None
    cursor = None
    try:
        today = date.today()
        first_day = today.replace(day=1)
        scope_clause = "WHERE user_id = %s" if not is_admin() else ""
        params = (current_user_id(),) if not is_admin() else ()

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            f"""
            SELECT COALESCE(SUM(amount), 0) AS total
            FROM expenses
            {scope_clause};
            """,
            params,
        )
        total_expenses = to_float(cursor.fetchone()["total"])

        month_where = f"{scope_clause} {'AND' if scope_clause else 'WHERE'} expense_date >= %s AND expense_date <= %s"
        cursor.execute(
            f"""
            SELECT COALESCE(SUM(amount), 0) AS total
            FROM expenses
            {month_where};
            """,
            (*params, first_day, today),
        )
        monthly_total = to_float(cursor.fetchone()["total"])

        cursor.execute(
            f"""
            SELECT id, title, amount, category, expense_date, notes
            FROM expenses
            {scope_clause}
            ORDER BY expense_date DESC, id DESC
            LIMIT 5;
            """,
            params,
        )
        recent_rows = cursor.fetchall()
        recent = [
            {
                "id": row["id"],
                "title": row["title"],
                "amount": to_float(row["amount"]),
                "category": row["category"],
                "date": row["expense_date"].isoformat(),
                "notes": row["notes"] or "",
            }
            for row in recent_rows
        ]
        most_recent = recent[0] if recent else None

        days_passed = max(today.day, 1)
        days_in_month = 30
        projected_total = round((monthly_total / days_passed) * days_in_month, 2)

        cursor.execute(
            f"""
            SELECT category, COALESCE(SUM(amount), 0) AS total
            FROM expenses
            {month_where}
            GROUP BY category
            ORDER BY total DESC
            LIMIT 1;
            """,
            (*params, first_day, today),
        )
        top_category_row = cursor.fetchone()
        top_category = top_category_row["category"] if top_category_row else "N/A"
        top_category_total = to_float(top_category_row["total"]) if top_category_row else 0.0

        cursor.execute(
            f"""
            SELECT DATE_FORMAT(expense_date, '%%Y-%%m') AS month_key, COALESCE(SUM(amount), 0) AS total
            FROM expenses
            {scope_clause}
            GROUP BY month_key
            ORDER BY month_key;
            """,
            params,
        )
        monthly_history = cursor.fetchall()
        predicted_month_end = calculate_prediction(projected_total, monthly_history)

        budget_limit = 0.0
        budget_exceeded = False
        if not is_admin():
            cursor.execute("SELECT monthly_limit FROM budgets WHERE user_id = %s;", (current_user_id(),))
            budget_row = cursor.fetchone()
            budget_limit = to_float(budget_row["monthly_limit"]) if budget_row else 0.0
            budget_exceeded = budget_limit > 0 and monthly_total > budget_limit

        insight = (
            f"Your highest spend category this month is {top_category}. "
            f"At the current pace, projected monthly spend is ${projected_total:.2f}."
        )

        return (
            jsonify(
                {
                    "success": True,
                    "data": {
                        "total_expenses": total_expenses,
                        "this_month_spending": monthly_total,
                        "highest_spending_category": {
                            "name": top_category,
                            "amount": top_category_total,
                        },
                        "most_recent_expense": most_recent,
                        "monthly_total": monthly_total,
                        "recent_expenses": recent,
                        "smart_insight": insight,
                        "projected_total": projected_total,
                        "predicted_month_end": predicted_month_end,
                        "budget_limit": budget_limit,
                        "budget_exceeded": budget_exceeded,
                    },
                }
            ),
            200,
        )
    except Error as err:
        return jsonify({"success": False, "message": f"Failed to load dashboard data: {err}"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


@app.route("/api/expenses/export/csv", methods=["GET"])
@login_required
def export_csv():
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT title, amount, category, expense_date, notes
            FROM expenses
            WHERE user_id = %s
            ORDER BY expense_date DESC, id DESC;
            """,
            (current_user_id(),),
        )
        rows = cursor.fetchall()

        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["Title", "Amount", "Category", "Date", "Notes"])
        for row in rows:
            writer.writerow(
                [
                    row["title"],
                    f"{to_float(row['amount']):.2f}",
                    row["category"],
                    row["expense_date"].isoformat(),
                    row["notes"] or "",
                ]
            )

        buffer = io.BytesIO(output.getvalue().encode("utf-8"))
        buffer.seek(0)
        return send_file(
            buffer,
            as_attachment=True,
            download_name="expenses.csv",
            mimetype="text/csv",
        )
    except Error as err:
        return jsonify({"success": False, "message": f"CSV export failed: {err}"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


@app.route("/api/expenses/export/pdf", methods=["GET"])
@login_required
def export_pdf():
    conn = None
    cursor = None
    try:
        today = date.today()
        first_day = today.replace(day=1)
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT title, amount, category, expense_date, notes
            FROM expenses
            WHERE user_id = %s
            ORDER BY expense_date DESC, id DESC
            LIMIT 25;
            """,
            (current_user_id(),),
        )
        expenses = cursor.fetchall()

        cursor.execute(
            """
            SELECT COALESCE(SUM(amount), 0) AS total
            FROM expenses
            WHERE user_id = %s AND expense_date >= %s AND expense_date <= %s;
            """,
            (current_user_id(), first_day, today),
        )
        monthly_total = to_float(cursor.fetchone()["total"])

        cursor.execute(
            """
            SELECT category, COALESCE(SUM(amount), 0) AS total
            FROM expenses
            WHERE user_id = %s AND expense_date >= %s AND expense_date <= %s
            GROUP BY category
            ORDER BY total DESC
            LIMIT 1;
            """,
            (current_user_id(), first_day, today),
        )
        top = cursor.fetchone()
        top_name = top["category"] if top else "N/A"

        predicted = round((monthly_total / max(today.day, 1)) * 30, 2)

        pdf_bytes = io.BytesIO()
        pdf = canvas.Canvas(pdf_bytes, pagesize=A4)
        width, height = A4
        y = height - 40

        pdf.setFont("Helvetica-Bold", 16)
        pdf.drawString(40, y, "Smart Expense Tracker - Expense Report")
        y -= 26
        pdf.setFont("Helvetica", 11)
        pdf.drawString(40, y, f"Generated On: {today.isoformat()}")
        y -= 20
        pdf.drawString(40, y, f"Monthly Total: ${monthly_total:.2f}")
        y -= 18
        pdf.drawString(40, y, f"Highest Spending Category: {top_name}")
        y -= 18
        pdf.drawString(40, y, f"Predicted Month-End Expense: ${predicted:.2f}")
        y -= 24

        pdf.setFont("Helvetica-Bold", 12)
        pdf.drawString(40, y, "Expense List")
        y -= 16
        pdf.setFont("Helvetica", 10)
        for row in expenses:
            line = (
                f"{row['expense_date'].isoformat()} | {row['title']} | {row['category']} | "
                f"${to_float(row['amount']):.2f}"
            )
            pdf.drawString(40, y, line[:110])
            y -= 14
            if y < 50:
                pdf.showPage()
                y = height - 40
                pdf.setFont("Helvetica", 10)

        pdf.save()
        pdf_bytes.seek(0)
        return send_file(
            pdf_bytes,
            as_attachment=True,
            download_name="expense_report.pdf",
            mimetype="application/pdf",
        )
    except Error as err:
        return jsonify({"success": False, "message": f"PDF generation failed: {err}"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


@app.route("/admin")
@login_required
def admin_page():
    if not is_admin():
        return redirect(url_for("index"))
    return render_template("admin.html", user_name=session.get("name", "Admin"))


@app.route("/api/admin/users", methods=["GET"])
@admin_required
def admin_users():
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT u.id, u.name, u.email, u.role, u.created_at, COALESCE(SUM(e.amount), 0) AS total_spent
            FROM users u
            LEFT JOIN expenses e ON e.user_id = u.id
            GROUP BY u.id
            ORDER BY total_spent DESC;
            """
        )
        users = cursor.fetchall()
        data = [
            {
                "id": row["id"],
                "name": row["name"],
                "email": row["email"],
                "role": row["role"],
                "created_at": row["created_at"].isoformat() if row["created_at"] else None,
                "total_spent": to_float(row["total_spent"]),
            }
            for row in users
        ]
        return jsonify({"success": True, "data": data}), 200
    except Error as err:
        return jsonify({"success": False, "message": f"Failed to load users: {err}"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


@app.route("/api/admin/expenses", methods=["GET"])
@admin_required
def admin_expenses():
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT e.id, e.title, e.amount, e.category, e.expense_date, e.notes, u.name AS user_name
            FROM expenses e
            LEFT JOIN users u ON u.id = e.user_id
            ORDER BY e.expense_date DESC, e.id DESC;
            """
        )
        rows = cursor.fetchall()
        data = [
            {
                "id": row["id"],
                "title": row["title"],
                "amount": to_float(row["amount"]),
                "category": row["category"],
                "date": row["expense_date"].isoformat(),
                "notes": row["notes"] or "",
                "user_name": row["user_name"] or "Unknown",
            }
            for row in rows
        ]
        return jsonify({"success": True, "data": data}), 200
    except Error as err:
        return jsonify({"success": False, "message": f"Failed to load expenses: {err}"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


@app.route("/api/admin/expenses/<int:expense_id>", methods=["DELETE"])
@admin_required
def admin_delete_expense(expense_id):
    return delete_expense(expense_id)


@app.route("/api/admin/highest-spenders", methods=["GET"])
@admin_required
def admin_highest_spenders():
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT u.id, u.name, u.email, COALESCE(SUM(e.amount), 0) AS total_spent
            FROM users u
            LEFT JOIN expenses e ON e.user_id = u.id
            GROUP BY u.id
            ORDER BY total_spent DESC
            LIMIT 5;
            """
        )
        rows = cursor.fetchall()
        data = [
            {
                "id": row["id"],
                "name": row["name"],
                "email": row["email"],
                "total_spent": to_float(row["total_spent"]),
            }
            for row in rows
        ]
        return jsonify({"success": True, "data": data}), 200
    except Error as err:
        return jsonify({"success": False, "message": f"Failed to load spenders: {err}"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


if __name__ == "__main__":
    try:
        init_database()
    except RuntimeError as err:
        print(err)
        raise

    app.run(debug=True)
