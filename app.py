from flask import Flask, render_template, request, redirect, session
from database import (
    init_db, add_ticket, get_all_tickets,
    update_status, delete_ticket, get_ticket
)

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB

import os
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "supersecretkey"

# Initialize DB
init_db()

# ===============================
# LOAD ML MODEL
# ===============================

data = pd.read_csv("training_data.csv")

vectorizer = TfidfVectorizer()
X = vectorizer.fit_transform(data["description"])

model_category = MultinomialNB().fit(X, data["category"])
model_severity = MultinomialNB().fit(X, data["severity"])
model_priority = MultinomialNB().fit(X, data["priority"])

# ===============================
# USERS (ROLE BASED)
# ===============================

USERS = {
    "admin": {"password": "1234", "role": "Admin"},
    "agent": {"password": "1111", "role": "Agent"}
}

# ===============================
# EMPLOYEE TEAMS
# ===============================

TEAMS = {
    "Low": ["Ravi", "Arjun"],
    "Medium": ["Priya", "Kiran"],
    "High": ["Ahmed", "Sneha"]
}

ASSIGNMENT_INDEX = {
    "Low": 0,
    "Medium": 0,
    "High": 0
}

# ===============================
# EMAIL SIMULATION
# ===============================

def send_email(subject, message):
    print("\n📧 EMAIL NOTIFICATION")
    print("Subject:", subject)
    print("Message:", message)
    print("---------------------------------------\n")

# ===============================
# SMART ASSIGNMENT (ROUND ROBIN + WORKLOAD)
# ===============================

def assign_employee(severity):
    team = TEAMS.get(severity, [])
    if not team:
        return "Unassigned"

    tickets = get_all_tickets()

    workload = {member: 0 for member in team}

    for t in tickets:
        # t[5] = status, t[6] = assigned_to
        if t[5] == "Open" and t[6] in workload:
            workload[t[6]] += 1

    min_work = min(workload.values())
    candidates = [emp for emp, count in workload.items() if count == min_work]

    index = ASSIGNMENT_INDEX[severity] % len(candidates)
    selected = candidates[index]

    ASSIGNMENT_INDEX[severity] += 1

    return selected

# ===============================
# ROUTES
# ===============================

@app.route('/')
def home():
    return redirect('/login')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        user = USERS.get(username)

        if user and user["password"] == password:
            session['user'] = username
            session['role'] = user["role"]
            return redirect('/dashboard')
        else:
            return render_template("login.html", error="Invalid Credentials")

    return render_template("login.html")


@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')


@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect('/login')

    tickets = get_all_tickets()
    return render_template("dashboard.html",
                           tickets=tickets,
                           role=session['role'])


@app.route('/create')
def create_ticket():
    if 'user' not in session:
        return redirect('/login')

    return render_template("index.html")


@app.route('/submit', methods=['POST'])
def submit_ticket():
    if 'user' not in session:
        return redirect('/login')

    description = request.form['description']
    file = request.files.get('screenshot')

    # 🔥 SAFE UPLOAD PATH (NO WINDOWS ERROR)
    upload_folder = os.path.join(app.root_path, "static", "uploads")
    os.makedirs(upload_folder, exist_ok=True)

    screenshot_filename = None

    if file and file.filename.strip() != "":
        filename = secure_filename(file.filename)
        upload_path = os.path.join(upload_folder, filename)
        file.save(upload_path)
        screenshot_filename = filename

    # ML Prediction
    new_vector = vectorizer.transform([description])

    category = model_category.predict(new_vector)[0]
    severity = model_severity.predict(new_vector)[0]
    priority = model_priority.predict(new_vector)[0]
    confidence = max(model_severity.predict_proba(new_vector)[0]) * 100

    assigned_to = assign_employee(severity)
    status = "Open"

    add_ticket(description, category, severity,
               priority, status, assigned_to,
               round(confidence, 2),
               screenshot_filename)

    send_email(
        "New Ticket Created",
        f"Ticket assigned to {assigned_to} with severity {severity}"
    )

    return redirect('/dashboard')


@app.route('/ticket/<int:ticket_id>')
def view_ticket(ticket_id):
    if 'user' not in session:
        return redirect('/login')

    ticket = get_ticket(ticket_id)
    return render_template("ticket_detail.html",
                           ticket=ticket,
                           role=session['role'])


@app.route('/update_status', methods=['POST'])
def change_status():
    if 'user' not in session:
        return redirect('/login')

    ticket_id = request.form['ticket_id']
    new_status = request.form['status']

    update_status(ticket_id, new_status)

    send_email(
        "Ticket Status Updated",
        f"Ticket {ticket_id} changed to {new_status}"
    )

    return redirect('/dashboard')


@app.route('/delete/<int:ticket_id>')
def delete(ticket_id):
    if 'user' not in session:
        return redirect('/login')

    if session['role'] != "Admin":
        return "Access Denied"

    delete_ticket(ticket_id)

    send_email(
        "Ticket Deleted",
        f"Ticket {ticket_id} deleted"
    )

    return redirect('/dashboard')


if __name__ == "__main__":
    app.run(debug=True)