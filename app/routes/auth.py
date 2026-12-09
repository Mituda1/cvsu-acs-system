from flask import Blueprint, render_template, request, redirect, url_for, session, flash, current_app
from werkzeug.security import generate_password_hash, check_password_hash
from app.models import db, User, Student
import re
import time

auth_bp = Blueprint('auth', __name__)

# In-memory login throttle: ip -> [timestamps of failed attempts]
_login_failures = {}

def _cleanup_old_failures(ip, window=300):
    """Remove failure timestamps older than window seconds."""
    now = time.time()
    if ip in _login_failures:
        _login_failures[ip] = [t for t in _login_failures[ip] if now - t < window]

def _is_throttled(ip, max_attempts=5, window=300, lockout=300):
    """Check if IP is throttled. Returns (bool, remaining_seconds)."""
    _cleanup_old_failures(ip, window)
    now = time.time()
    if ip not in _login_failures:
        return False, 0
    attempts = _login_failures[ip]
    if len(attempts) >= max_attempts:
        # Check if still in lockout period from the oldest attempt in window
        oldest = min(attempts)
        if now - oldest < lockout:
            remaining = int(lockout - (now - oldest))
            return True, remaining
        else:
            # Lockout expired, clear
            del _login_failures[ip]
    return False, 0

def _record_failure(ip):
    """Record a failed login attempt."""
    now = time.time()
    if ip not in _login_failures:
        _login_failures[ip] = []
    _login_failures[ip].append(now)

def _clear_failures(ip):
    """Clear failure record on successful login."""
    if ip in _login_failures:
        del _login_failures[ip]

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        ip = request.remote_addr or 'unknown'
        throttled, remaining = _is_throttled(ip)
        if throttled:
            flash(f'Too many failed attempts. Please try again in {remaining} seconds.', 'danger')
            return render_template('auth/login.html')

        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            _clear_failures(ip)
            session['user_id'] = user.id
            session['role'] = user.role
            session['username'] = user.username

            if user.role == 'Officer':
                return redirect(url_for('officer.dashboard'))
            else:
                return redirect(url_for('student.dashboard'))
        else:
            _record_failure(ip)
            flash('Invalid username or password', 'danger')

    return render_template('auth/login.html')

@auth_bp.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        form = {k: (request.form.get(k) or '').strip() for k in
                ['student_number', 'email', 'first_name', 'middle_name', 'last_name',
                 'year_level', 'student_status', 'username']}
        form['email'] = form['email'].lower()
        password = request.form.get('password') or ''
        confirm_password = request.form.get('confirm_password') or ''

        def fail(message):
            flash(message, 'error')
            return render_template('auth/signup.html', form=form)

        required = ['student_number', 'email', 'first_name', 'last_name', 'year_level', 'student_status', 'username']
        if any(not form[k] for k in required):
            return fail('Please fill in all required fields.')
        if not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', form['email']):
            return fail('Please enter a valid email address.')
        if form['year_level'] not in ['1st Year', '2nd Year', '3rd Year', '4th Year']:
            return fail('Please choose a valid year level.')
        if form['student_status'] not in ['Regular', 'Irregular', 'Transferee', 'Shiftee', 'Returnee']:
            return fail('Please choose a valid student status.')
        if not re.fullmatch(r'[A-Za-z0-9._-]{3,80}', form['username']):
            return fail('Username must be 3-80 characters: letters, numbers, dot, dash or underscore.')
        if len(password) < 8:
            return fail('Password must be at least 8 characters.')
        if password != confirm_password:
            return fail('Passwords do not match.')
        if User.query.filter_by(username=form['username']).first():
            return fail('That username is already taken.')
        if Student.query.filter_by(student_number=form['student_number']).first():
            return fail('That student number already has an account.')
        if Student.query.filter_by(email=form['email']).first():
            return fail('That email already has an account.')

        try:
            # Atomic transaction for user and student creation
            user = User(username=form['username'], password=generate_password_hash(password),
                        role='Student', middle_name=form['middle_name'] or None)
            db.session.add(user)
            db.session.flush()  # Get user.id

            student = Student(
                user_id=user.id,
                student_number=form['student_number'],
                email=form['email'],
                first_name=form['first_name'],
                last_name=form['last_name'],
                year_level=form['year_level'],
                student_status=form['student_status']
            )
            db.session.add(student)
            db.session.commit()

            flash('Account created successfully! Please sign in.', 'success')
            return redirect(url_for('auth.login'))
        except Exception:
            db.session.rollback()
            current_app.logger.exception('Signup failed')
            return fail('Something went wrong while creating your account. Please try again.')

    return render_template('auth/signup.html', form={})

@auth_bp.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('auth.login'))
