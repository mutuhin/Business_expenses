from flask import Flask, render_template, request
import sqlite3
from datetime import datetime

app = Flask(__name__)
DB = 'expenses.db'

def init_db():
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            amount REAL NOT NULL,
            category TEXT,
            description TEXT,
            date TEXT NOT NULL
        )
    ''')
    conn.commit()
    conn.close()

@app.route('/', methods=['GET', 'POST'])
def index():
    conn = sqlite3.connect(DB)
    c = conn.cursor()

    if request.method == 'POST':
        amount_str = request.form.get('amount', '').strip()
        amount = float(amount_str) if amount_str else 0.0

        category = request.form['category']
        description = request.form.get('description', '').strip()
        date = request.form.get('date') or datetime.now().strftime('%Y-%m-%d')

        form_type = request.form.get('form_type')
        if form_type == 'credit':
            amount = -abs(amount)  # store credit as negative
        else:
            amount = abs(amount)   # store expense as positive

        c.execute(
            "INSERT INTO expenses (amount, category, description, date) VALUES (?, ?, ?, ?)",
            (amount, category, description, date)
        )
        conn.commit()

    # Get categories for dropdown (distinct)
    c.execute("SELECT DISTINCT category FROM expenses")
    categories = [row[0] for row in c.fetchall()]

    # Filter by category if selected
    selected_category = request.args.get('category', '').strip()
    if selected_category:
        c.execute(
            "SELECT id, amount, category, description, date FROM expenses WHERE category = ? ORDER BY date DESC, id DESC",
            (selected_category,)
        )
    else:
        c.execute(
            "SELECT id, amount, category, description, date FROM expenses ORDER BY date DESC, id DESC"
        )
    rows = c.fetchall()

    # Group rows by date
    grouped = {}
    for row in rows:
        id_, amount, category, description, date = row
        grouped.setdefault(date, []).append({
            'id': id_,
            'amount': amount,
            'category': category,
            'description': description
        })

    # Calculate totals per date
    date_totals = {}
    for date, items in grouped.items():
        expense_sum = sum(item['amount'] for item in items if item['amount'] > 0)
        credit_sum = sum(-item['amount'] for item in items if item['amount'] < 0)
        date_totals[date] = {'expense_sum': expense_sum, 'credit_sum': credit_sum}

    # Grand totals (Credit - Expense)
    total_expense = 0
    total_credit = 0
    for items in grouped.values():
        for item in items:
            if item['amount'] > 0:
                total_expense += item['amount']
            elif item['amount'] < 0:
                total_credit += -item['amount']  # make credit positive

    grand_net = total_credit - total_expense

    conn.close()

    return render_template(
        'index.html',
        grouped=grouped,
        date_totals=date_totals,
        grand_net=grand_net,
        categories=categories,
        selected_category=selected_category,
        datetime_now=datetime.now().strftime('%Y-%m-%d')
    )

if __name__ == '__main__':
    init_db()
    app.run(debug=True)
