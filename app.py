from flask import Flask, render_template, request, redirect, url_for, flash, session
import sqlite3
import os
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = 'replace_this_with_a_long_random_string'  # change to a secure secret

DB_PATH = 'database.db'

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

# Create tables if they don't exist
def init_db():
    conn = get_db_connection()
    conn.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS patients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            age INTEGER,
            gender TEXT,
            contact TEXT,
            diagnosis TEXT,
            treatment TEXT
        )
    ''')
    conn.commit()
    conn.close()

# If database file missing, init it (safe to call every start)
if not os.path.exists(DB_PATH):
    init_db()
else:
    # still ensure tables exist (in case DB exists but missing columns)
    init_db()

# ----------------- AUTH ROUTES -----------------
@app.route('/')
def root():
    if 'username' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']
        if not username or not password:
            flash('Please provide username and password', 'danger')
            return render_template('signup.html')

        hashed = generate_password_hash(password)
        try:
            conn = get_db_connection()
            conn.execute('INSERT INTO users (username, password) VALUES (?, ?)', (username, hashed))
            conn.commit()
            conn.close()
            flash('Account created — please log in.', 'success')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('Username already taken - choose another.', 'danger')
            return render_template('signup.html')
    return render_template('signup.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']
        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE username=?', (username,)).fetchone()
        conn.close()
        if user and check_password_hash(user['password'], password):
            session['username'] = username
            flash('Logged in successfully', 'success')
            return redirect(url_for('dashboard'))
        flash('Invalid username or password', 'danger')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('username', None)
    flash('Logged out', 'info')
    return redirect(url_for('login'))

# ----------------- DASHBOARD & SEARCH -----------------
@app.route('/dashboard')
def dashboard():
    if 'username' not in session:
        return redirect(url_for('login'))

    q = request.args.get('search', '').strip()
    conn = get_db_connection()
    if q:
        q_like = f'%{q}%'
        patients = conn.execute(
            "SELECT * FROM patients WHERE name LIKE ? OR diagnosis LIKE ? OR contact LIKE ?",
            (q_like, q_like, q_like)
        ).fetchall()
    else:
        patients = conn.execute('SELECT * FROM patients').fetchall()
    conn.close()
    return render_template('index.html', patients=patients, search_query=q, username=session['username'])

# ----------------- ADD -----------------
@app.route('/add_patient', methods=['GET', 'POST'])
def add_patient():
    if 'username' not in session:
        return redirect(url_for('login'))
    if request.method == 'POST':
        name = request.form.get('name','').strip()
        age = request.form.get('age','').strip() or None
        gender = request.form.get('gender','').strip()
        contact = request.form.get('contact','').strip()
        diagnosis = request.form.get('diagnosis','').strip()
        treatment = request.form.get('treatment','').strip()
        conn = get_db_connection()
        conn.execute('''
            INSERT INTO patients (name, age, gender, contact, diagnosis, treatment)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (name, age, gender, contact, diagnosis, treatment))
        conn.commit()
        conn.close()
        flash('Patient added successfully', 'success')
        return redirect(url_for('dashboard'))
    return render_template('add_patient.html')

# ----------------- VIEW -----------------
@app.route('/view_patient/<int:id>')
def view_patient(id):
    if 'username' not in session:
        return redirect(url_for('login'))
    conn = get_db_connection()
    patient = conn.execute('SELECT * FROM patients WHERE id=?', (id,)).fetchone()
    conn.close()
    if not patient:
        flash('Patient not found', 'warning')
        return redirect(url_for('dashboard'))
    return render_template('view_patient.html', patient=patient)

# ----------------- EDIT -----------------
@app.route('/edit_patient/<int:id>', methods=['GET', 'POST'])
def edit_patient(id):
    if 'username' not in session:
        return redirect(url_for('login'))
    conn = get_db_connection()
    patient = conn.execute('SELECT * FROM patients WHERE id=?', (id,)).fetchone()
    if not patient:
        conn.close()
        flash('Patient not found', 'warning')
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        name = request.form.get('name','').strip()
        age = request.form.get('age','').strip() or None
        gender = request.form.get('gender','').strip()
        contact = request.form.get('contact','').strip()
        diagnosis = request.form.get('diagnosis','').strip()
        treatment = request.form.get('treatment','').strip()

        conn.execute('''
            UPDATE patients SET name=?, age=?, gender=?, contact=?, diagnosis=?, treatment=? WHERE id=?
        ''', (name, age, gender, contact, diagnosis, treatment, id))
        conn.commit()
        conn.close()
        flash('Patient updated successfully', 'success')
        return redirect(url_for('dashboard'))

    conn.close()
    return render_template('edit_patient.html', patient=patient)

# ----------------- DELETE -----------------
@app.route('/delete_patient/<int:id>')
def delete_patient(id):
    if 'username' not in session:
        return redirect(url_for('login'))
    conn = get_db_connection()
    conn.execute('DELETE FROM patients WHERE id=?', (id,))
    conn.commit()
    conn.close()
    flash('Patient deleted', 'info')
    return redirect(url_for('dashboard'))

# -------------- Run --------------
if __name__ == '__main__':
    app.run(debug=True)



