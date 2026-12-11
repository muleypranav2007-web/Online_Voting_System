from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import sqlite3
import hashlib
import os
from functools import wraps
from werkzeug.security import check_password_hash, generate_password_hash
import re

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'development-only-change-me')

BASE_DIR = app.root_path
DB_PATH = os.environ.get('DATABASE_PATH', os.path.join(BASE_DIR, 'voting.db'))

# ---------- DB SETUP ----------
def get_db():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON')
    return conn

def init_db():
    conn = get_db()
    try:
        c = conn.cursor()
        c.execute('''CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            voter_id TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            has_voted INTEGER DEFAULT 0,
            is_admin INTEGER DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )''')
        c.execute('''CREATE TABLE IF NOT EXISTS candidates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            party TEXT NOT NULL,
            symbol TEXT NOT NULL,
            description TEXT,
            votes INTEGER DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )''')
        c.execute('''CREATE TABLE IF NOT EXISTS votes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            candidate_id INTEGER NOT NULL,
            voted_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id),
            FOREIGN KEY(candidate_id) REFERENCES candidates(id)
        )''')
        c.execute('''DELETE FROM votes
                    WHERE id NOT IN (
                        SELECT MIN(id) FROM votes GROUP BY user_id
                    )''')
        c.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_votes_user ON votes(user_id)")
        # Seed admin account if missing
        if not c.execute("SELECT 1 FROM users WHERE voter_id='ADMIN001'").fetchone():
            admin_pass = hash_password('admin123')
            c.execute("INSERT OR IGNORE INTO users (full_name, email, voter_id, password, is_admin) VALUES (?,?,?,?,?)",
                      ('Administrator', 'admin@election.gov', 'ADMIN001', admin_pass, 1))
        conn.execute('UPDATE candidates SET votes = (SELECT COUNT(*) FROM votes WHERE votes.candidate_id = candidates.id)')
        conn.execute('UPDATE users SET has_voted = CASE WHEN EXISTS (SELECT 1 FROM votes WHERE votes.user_id = users.id) THEN 1 ELSE 0 END')
        conn.commit()
    finally:
        conn.close()

def hash_password(password):
    return generate_password_hash(password)

def verify_password(stored_password, password):
    if stored_password.startswith(('scrypt:', 'pbkdf2:', 'argon2:')):
        return check_password_hash(stored_password, password)
    return hashlib.sha256(password.encode()).hexdigest() == stored_password

# ---------- DECORATORS ----------
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            if request.path.startswith('/api/'):
                return jsonify({'error': 'Authentication required'}), 401
            flash('Please login to continue.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session or not session.get('is_admin'):
            flash('Admin access required.', 'danger')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

# ---------- ROUTES ----------

@app.route('/')
def index():
    return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        email = request.form.get('email', '').strip().lower()
        voter_id = request.form.get('voter_id', '').strip().upper()
        password = request.form.get('password', '')
        confirm = request.form.get('confirm_password', '')

        if not full_name or not email or not voter_id:
            flash('All required fields must be completed.', 'danger')
            return render_template('register.html')
        if any(ch.isspace() for ch in voter_id):
            flash('Voter ID cannot contain spaces.', 'danger')
            return render_template('register.html')
        if len(full_name) > 100 or len(email) > 255 or len(voter_id) > 50:
            flash('One or more fields are too long.', 'danger')
            return render_template('register.html')
        if not re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$', email):
            flash('Enter a valid email address.', 'danger')
            return render_template('register.html')
        if len(password) < 6:
            flash('Password must contain at least 6 characters.', 'danger')
            return render_template('register.html')
        if password != confirm:
            flash('Passwords do not match.', 'danger')
            return render_template('register.html')

        conn = get_db()
        c = conn.cursor()
        try:
            c.execute("INSERT INTO users (full_name, email, voter_id, password) VALUES (?,?,?,?)",
                      (full_name, email, voter_id, hash_password(password)))
            conn.commit()
            flash('Registration successful! Please login.', 'success')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('Email or Voter ID already registered.', 'danger')
        finally:
            conn.close()
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        voter_id = request.form.get('voter_id', '').strip().upper()
        password = request.form.get('password', '')
        conn = get_db()
        try:
            user = conn.execute("SELECT * FROM users WHERE voter_id=?", (voter_id,)).fetchone()
            valid_login = bool(user and verify_password(user['password'], password))
            if valid_login and not user['password'].startswith(('scrypt:', 'pbkdf2:', 'argon2:')):
                conn.execute("UPDATE users SET password=? WHERE id=?",
                             (hash_password(password), user['id']))
                conn.commit()
        finally:
            conn.close()
        if valid_login:
            session['user_id'] = user['id']
            session['full_name'] = user['full_name']
            session['voter_id'] = user['voter_id']
            session['has_voted'] = user['has_voted']
            session['is_admin'] = user['is_admin']
            if user['is_admin']:
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid Voter ID or Password.', 'danger')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    if session.get('is_admin'):
        return redirect(url_for('admin_dashboard'))
    conn = get_db()
    try:
        user = conn.execute("SELECT has_voted FROM users WHERE id=?", (session['user_id'],)).fetchone()
        if not user:
            session.clear()
            flash('Your account is no longer available. Please login again.', 'danger')
            return redirect(url_for('login'))
        session['has_voted'] = user['has_voted']
        candidates = conn.execute("SELECT * FROM candidates ORDER BY id ASC").fetchall()
        total_votes = conn.execute("SELECT SUM(votes) FROM candidates").fetchone()[0] or 0
    finally:
        conn.close()
    return render_template('dashboard.html', candidates=candidates, total_votes=total_votes)

@app.route('/vote', methods=['POST'])
@login_required
def vote():
    if session.get('is_admin'):
        flash('Administrators cannot cast votes.', 'warning')
        return redirect(url_for('admin_dashboard'))
    conn = get_db()
    try:
        user_id = session['user_id']
        user = conn.execute("SELECT has_voted FROM users WHERE id=?", (user_id,)).fetchone()
        if not user:
            session.clear()
            flash('Your account is no longer available. Please login again.', 'danger')
            return redirect(url_for('login'))
        if user['has_voted'] or conn.execute(
            "SELECT 1 FROM votes WHERE user_id=?", (user_id,)
        ).fetchone():
            session['has_voted'] = 1
            flash('You have already cast your vote.', 'warning')
            return redirect(url_for('dashboard'))

        candidate_id = request.form.get('candidate_id', '').strip()
        if not candidate_id.isdigit():
            flash('Please select a valid candidate.', 'danger')
            return redirect(url_for('dashboard'))

        candidate = conn.execute(
            "SELECT id FROM candidates WHERE id=?", (int(candidate_id),)
        ).fetchone()
        if not candidate:
            flash('The selected candidate is no longer available.', 'danger')
            return redirect(url_for('dashboard'))

        conn.execute("INSERT INTO votes (user_id, candidate_id) VALUES (?,?)",
                     (user_id, candidate['id']))
        conn.execute("UPDATE candidates SET votes = votes + 1 WHERE id=?", (candidate['id'],))
        conn.execute("UPDATE users SET has_voted=1 WHERE id=?", (user_id,))
        conn.commit()
        session['has_voted'] = 1
        flash('Your vote has been cast successfully!', 'success')
        return redirect(url_for('results'))
    except sqlite3.Error:
        conn.rollback()
        flash('Error casting vote. Please try again.', 'danger')
        return redirect(url_for('dashboard'))
    finally:
        conn.close()

@app.route('/results')
@login_required
def results():
    conn = get_db()
    try:
        candidates = conn.execute("SELECT * FROM candidates ORDER BY votes DESC, id ASC").fetchall()
        total_votes = conn.execute("SELECT SUM(votes) FROM candidates").fetchone()[0] or 0
    finally:
        conn.close()
    return render_template('results.html', candidates=candidates, total_votes=total_votes)

@app.route('/api/live-results')
@login_required
def live_results():
    conn = get_db()
    try:
        candidates = conn.execute("SELECT name, party, symbol, votes FROM candidates ORDER BY votes DESC, id ASC").fetchall()
        total = conn.execute("SELECT SUM(votes) FROM candidates").fetchone()[0] or 0
    finally:
        conn.close()
    return jsonify({
        'candidates': [dict(c) for c in candidates],
        'total': total
    })

# ---------- ADMIN ----------

@app.route('/admin')
@admin_required
def admin_dashboard():
    conn = get_db()
    try:
        candidates = conn.execute("SELECT * FROM candidates ORDER BY id DESC").fetchall()
        users = conn.execute("SELECT * FROM users WHERE is_admin=0 ORDER BY id DESC").fetchall()
        total_votes = conn.execute("SELECT SUM(votes) FROM candidates").fetchone()[0] or 0
        voted_count = conn.execute("SELECT COUNT(*) FROM users WHERE has_voted=1 AND is_admin=0").fetchone()[0]
    finally:
        conn.close()
    return render_template('admin.html', candidates=candidates, users=users,
                           total_votes=total_votes, voted_count=voted_count)

@app.route('/admin/add-candidate', methods=['POST'])
@admin_required
def add_candidate():
    name = request.form.get('name', '').strip()
    party = request.form.get('party', '').strip()
    symbol = request.form.get('symbol', '').strip()
    description = request.form.get('description', '').strip()
    if not name or not party or not symbol:
        flash('Name, party, and symbol are required.', 'danger')
        return redirect(url_for('admin_dashboard'))
    if len(name) > 100 or len(party) > 100 or len(symbol) > 20 or len(description) > 500:
        flash('Candidate information contains invalid or overly long values.', 'danger')
        return redirect(url_for('admin_dashboard'))
    conn = get_db()
    try:
        conn.execute("INSERT INTO candidates (name, party, symbol, description) VALUES (?,?,?,?)",
                     (name, party, symbol, description))
        conn.commit()
    finally:
        conn.close()
    flash(f'Candidate "{name}" added successfully.', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/delete-candidate/<int:cid>', methods=['POST'])
@admin_required
def delete_candidate(cid):
    conn = get_db()
    try:
        candidate = conn.execute("SELECT id FROM candidates WHERE id=?", (cid,)).fetchone()
        if not candidate:
            flash('Candidate not found.', 'warning')
        else:
            conn.execute("DELETE FROM votes WHERE candidate_id=?", (cid,))
            conn.execute("DELETE FROM candidates WHERE id=?", (cid,))
            conn.execute('UPDATE users SET has_voted=CASE WHEN EXISTS (SELECT 1 FROM votes WHERE votes.user_id=users.id) THEN 1 ELSE 0 END')
            conn.commit()
            flash('Candidate removed.', 'info')
    except sqlite3.Error:
        conn.rollback()
        flash('Could not remove candidate. Please try again.', 'danger')
    finally:
        conn.close()
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/reset-votes', methods=['POST'])
@admin_required
def reset_votes():
    conn = get_db()
    try:
        conn.execute("UPDATE candidates SET votes=0")
        conn.execute("UPDATE users SET has_voted=0")
        conn.execute("DELETE FROM votes")
        conn.commit()
        flash('All votes have been reset.', 'warning')
    except sqlite3.Error:
        conn.rollback()
        flash('Could not reset votes. Please try again.', 'danger')
    finally:
        conn.close()
    return redirect(url_for('admin_dashboard'))

init_db()

if __name__ == '__main__':
    app.run(debug=True)
