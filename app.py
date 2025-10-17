from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
import os

app = Flask(__name__)
app.secret_key = 'secret123'

# ---------- DATABASE SETUP ----------
def init_db():
    if not os.path.exists('database.db'):
        conn = sqlite3.connect('database.db')
        conn.execute('''
            CREATE TABLE patients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                age INTEGER,
                gender TEXT,
                condition TEXT
            )
        ''')
        conn.commit()
        conn.close()

init_db()

# ---------- LOGIN ----------
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "1234"

@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session['logged_in'] = True
            flash('Login successful!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password.', 'danger')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('logged_in', None)
    flash('Logged out successfully.', 'info')
    return redirect(url_for('login'))

# ---------- DASHBOARD ----------
@app.route('/dashboard')
def dashboard():
    if not session.get('logged_in'):
        return redirect(url_for('login'))

    search_query = request.args.get('search', '')

    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    if search_query:
        patients = conn.execute(
            "SELECT * FROM patients WHERE name LIKE ? OR condition LIKE ?",
            ('%' + search_query + '%', '%' + search_query + '%')
        ).fetchall()
    else:
        patients = conn.execute("SELECT * FROM patients").fetchall()
    conn.close()

    return render_template('index.html', patients=patients, search_query=search_query)

# ---------- ADD PATIENT ----------
@app.route('/add', methods=['GET', 'POST'])
def add_patient():
    if not session.get('logged_in'):
        return redirect(url_for('login'))

    if request.method == 'POST':
        name = request.form['name']
        age = request.form['age']
        gender = request.form['gender']
        condition = request.form['condition']

        conn = sqlite3.connect('database.db')
        conn.execute(
            "INSERT INTO patients (name, age, gender, condition) VALUES (?, ?, ?, ?)",
            (name, age, gender, condition)
        )
        conn.commit()
        conn.close()

        flash('Patient added successfully!', 'success')
        return redirect(url_for('dashboard'))

    return render_template('add_patient.html')

# ---------- VIEW PATIENT ----------
@app.route('/view/<int:id>')
def view_patient(id):
    if not session.get('logged_in'):
        return redirect(url_for('login'))

    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    patient = conn.execute("SELECT * FROM patients WHERE id=?", (id,)).fetchone()
    conn.close()

    return render_template('view_patient.html', patient=patient)

# ---------- EDIT PATIENT ----------
@app.route('/edit/<int:id>', methods=['GET', 'POST'])
def edit_patient(id):
    if not session.get('logged_in'):
        return redirect(url_for('login'))

    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    patient = conn.execute("SELECT * FROM patients WHERE id=?", (id,)).fetchone()

    if request.method == 'POST':
        name = request.form['name']
        age = request.form['age']
        gender = request.form['gender']
        condition = request.form['condition']

        conn.execute(
            "UPDATE patients SET name=?, age=?, gender=?, condition=? WHERE id=?",
            (name, age, gender, condition, id)
        )
        conn.commit()
        conn.close()
        flash('Patient updated successfully!', 'info')
        return redirect(url_for('dashboard'))

    conn.close()
    return render_template('edit_patient.html', patient=patient)

# ---------- DELETE PATIENT ----------
@app.route('/delete/<int:id>')
def delete_patient(id):
    if not session.get('logged_in'):
        return redirect(url_for('login'))

    conn = sqlite3.connect('database.db')
    conn.execute("DELETE FROM patients WHERE id=?", (id,))
    conn.commit()
    conn.close()

    flash('Patient deleted successfully.', 'danger')
    return redirect(url_for('dashboard'))

# ---------- RUN APP ----------
if __name__ == '__main__':
    app.run(debug=True)
