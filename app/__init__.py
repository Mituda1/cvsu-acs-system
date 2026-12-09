from flask import Flask, redirect, url_for, render_template, request, session, abort
from .models import db
from .routes.auth import auth_bp
from .routes.student import student_bp
from .routes.officer import officer_bp
import os
import logging
from logging.handlers import RotatingFileHandler
import secrets

def _load_or_create_secret_key(instance_path):
    """Random secret key kept in instance/secret_key (instance/ is not in git)."""
    os.makedirs(instance_path, exist_ok=True)
    key_path = os.path.join(instance_path, 'secret_key')
    if os.path.exists(key_path):
        with open(key_path) as f:
            key = f.read().strip()
        if key:
            return key
    key = secrets.token_hex(32)
    with open(key_path, 'w') as f:
        f.write(key)
    return key

def create_app():
    app = Flask(__name__)
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY') or _load_or_create_secret_key(app.instance_path)
    app.config['SESSION_COOKIE_HTTPONLY'] = True
    app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'

    db.init_app(app)

    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(student_bp, url_prefix='/student')
    app.register_blueprint(officer_bp, url_prefix='/officer')

    # Configure logging
    if not app.debug:
        # Log to stdout
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]'
        )
        # Log to rotating file
        log_path = os.path.join(app.instance_path, 'app.log')
        file_handler = RotatingFileHandler(log_path, maxBytes=10240, backupCount=10)
        file_handler.setFormatter(logging.Formatter(
            '%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]'
        ))
        file_handler.setLevel(logging.INFO)
        app.logger.addHandler(file_handler)
        app.logger.setLevel(logging.INFO)
        app.logger.info('CVSU ACS startup')

    @app.template_filter('format_date')
    def format_date(value):
        return value.strftime('%A, %B %d, %Y')

    @app.template_filter('format_time_range')
    def format_time_range(start, end):
        return f"{start.strftime('%I:%M %p')} – {end.strftime('%I:%M %p')}"

    @app.route('/')
    def index():
        return redirect(url_for('auth.login'))

    # CSRF protection
    @app.before_request
    def csrf_protect():
        # Ensure CSRF token exists in session
        if '_csrf' not in session:
            session['_csrf'] = secrets.token_hex(16)
        # Check CSRF on POST requests
        if request.method == 'POST':
            token = request.form.get('csrf_token')
            if not token or not secrets.compare_digest(token, session['_csrf']):
                abort(400, description='Invalid CSRF token')

    @app.context_processor
    def inject_csrf_token():
        def csrf_token():
            if '_csrf' not in session:
                session['_csrf'] = secrets.token_hex(16)
            return session['_csrf']
        return dict(csrf_token=csrf_token)

    # Basic security headers
    @app.after_request
    def security_headers(response):
        response.headers.setdefault('X-Frame-Options', 'DENY')
        response.headers.setdefault('X-Content-Type-Options', 'nosniff')
        response.headers.setdefault('Referrer-Policy', 'same-origin')
        return response

    # Error handlers
    @app.errorhandler(400)
    def bad_request(e):
        app.logger.warning(f'Bad Request: {request.url} - {e}')
        return render_template('errors/400.html'), 400

    @app.errorhandler(404)
    def not_found(e):
        app.logger.warning(f'Not Found: {request.url}')
        return render_template('errors/404.html'), 404

    @app.errorhandler(500)
    def internal_error(e):
        app.logger.exception(f'Internal Server Error: {request.url}')
        return render_template('errors/500.html'), 500

    return app
