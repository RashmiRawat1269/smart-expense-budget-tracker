import os
from datetime import date
from flask import Flask, render_template, request, redirect, url_for, flash
import mysql.connector

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "dev-secret-change-me")
from dotenv import load_dotenv
load_dotenv()

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", "Mysql@2026!"),
    "database": os.getenv("DB_NAME", "expense_tracker"),
}


def get_db():
    return mysql.connector.connect(**DB_CONFIG)


@app.route("/")
def dashboard():
    selected_month = request.args.get("month") or date.today().strftime("%Y-%m")
    month_start = f"{selected_month}-01"

    conn = get_db()
    cur = conn.cursor(dictionary=True)

    cur.execute(
        "SELECT monthly_limit FROM budgets WHERE month_year = %s",
        (selected_month,),
    )
    budget_row = cur.fetchone()
    monthly_limit = float(budget_row["monthly_limit"]) if budget_row else None

    cur.execute(
        """
        SELECT COALESCE(SUM(amount), 0) AS total_spent
        FROM expenses
        WHERE DATE_FORMAT(expense_date, '%Y-%m') = %s
        """,
        (selected_month,),
    )
    total_spent = float(cur.fetchone()["total_spent"])

    cur.execute(
        """
        SELECT category, SUM(amount) AS total
        FROM expenses
        WHERE DATE_FORMAT(expense_date, '%Y-%m') = %s
        GROUP BY category
        ORDER BY total DESC
        """,
        (selected_month,),
    )
    cat_rows = cur.fetchall()
    category_labels = [r["category"] for r in cat_rows]
    category_values = [float(r["total"]) for r in cat_rows]

    cur.execute(
        """
        SELECT DATE_FORMAT(expense_date, '%d %b') AS day_label, SUM(amount) AS total
        FROM expenses
        WHERE DATE_FORMAT(expense_date, '%Y-%m') = %s
        GROUP BY expense_date, day_label
        ORDER BY expense_date ASC
        """,
        (selected_month,),
    )
    day_rows = cur.fetchall()
    day_labels = [r["day_label"] for r in day_rows]
    day_values = [float(r["total"]) for r in day_rows]

    cur.execute(
        """
        SELECT id, title, amount, category, expense_date, notes
        FROM expenses
        WHERE DATE_FORMAT(expense_date, '%Y-%m') = %s
        ORDER BY expense_date DESC, id DESC
        """,
        (selected_month,),
    )
    expenses = cur.fetchall()

    cur.close()
    conn.close()

    usage_pct = None
    budget_status = None
    if monthly_limit and monthly_limit > 0:
        usage_pct = round((total_spent / monthly_limit) * 100, 1)
        if usage_pct >= 100:
            budget_status = "danger"
        elif usage_pct >= 80:
            budget_status = "warning"
        else:
            budget_status = "ok"

    return render_template(
        "dashboard.html",
        selected_month=selected_month,
        month_start=month_start,
        monthly_limit=monthly_limit,
        total_spent=total_spent,
        usage_pct=usage_pct,
        budget_status=budget_status,
        category_labels=category_labels,
        category_values=category_values,
        day_labels=day_labels,
        day_values=day_values,
        expenses=expenses,
    )


@app.route("/budget", methods=["POST"])
def set_budget():
    month_year = request.form.get("month_year")
    limit_val = request.form.get("monthly_limit")

    try:
        monthly_limit = float(limit_val)
        if monthly_limit <= 0:
            raise ValueError()
    except (TypeError, ValueError):
        flash("Please enter a valid positive budget amount.", "error")
        return redirect(url_for("dashboard", month=month_year))

    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO budgets (month_year, monthly_limit)
        VALUES (%s, %s)
        ON DUPLICATE KEY UPDATE monthly_limit = VALUES(monthly_limit)
        """,
        (month_year, monthly_limit),
    )
    conn.commit()
    cur.close()
    conn.close()

    flash("Monthly budget updated.", "success")
    return redirect(url_for("dashboard", month=month_year))


@app.route("/add", methods=["GET", "POST"])
def add_expense():
    if request.method == "POST":
        title = (request.form.get("title") or "").strip()
        category = request.form.get("category")
        expense_date = request.form.get("expense_date")
        notes = (request.form.get("notes") or "").strip()

        try:
            amount = float(request.form.get("amount"))
            if not title or amount <= 0 or not expense_date:
                raise ValueError()
        except (TypeError, ValueError):
            flash("Title, valid positive amount, and date are required.", "error")
            return redirect(url_for("add_expense"))

        conn = get_db()
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO expenses (title, amount, category, expense_date, notes)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (title, amount, category, expense_date, notes or None),
        )
        conn.commit()
        cur.close()
        conn.close()

        flash("Expense added.", "success")
        return redirect(url_for("dashboard", month=expense_date[:7]))

    return render_template("add_expense.html", today=date.today().isoformat())


@app.route("/delete/<int:expense_id>", methods=["POST"])
def delete_expense(expense_id):
    month = request.form.get("month") or date.today().strftime("%Y-%m")
    conn = get_db()
    cur = conn.cursor()
    cur.execute("DELETE FROM expenses WHERE id = %s", (expense_id,))
    conn.commit()
    cur.close()
    conn.close()

    flash("Expense deleted.", "success")
    return redirect(url_for("dashboard", month=month))


if __name__ == "__main__":
    app.run(debug=True)