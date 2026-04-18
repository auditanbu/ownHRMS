from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from app.models import User, Client
from app import db

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')

# Redirect root to landing
from flask import Blueprint as _BP
_root = _BP('root', __name__)

@_root.route('/')
def root():
    from flask import redirect, url_for
    from flask_login import current_user
    if current_user.is_authenticated:
        if current_user.user_type == 'client':
            return redirect(url_for('client_portal.dashboard'))
        if current_user.role == 'employee':
            return redirect(url_for('self_service.dashboard'))
        return redirect(url_for('dashboard.index'))
    return redirect(url_for('auth.landing'))


# ─── Landing ─────────────────────────────────────────────────────────────────

@auth_bp.route('/')
def landing():
    if current_user.is_authenticated:
        return _post_login_redirect(current_user)
    return render_template('auth/landing.html')


# ─── Staff Login ─────────────────────────────────────────────────────────────

@auth_bp.route('/login', methods=['GET', 'POST'])
def staff_login():
    if current_user.is_authenticated:
        return _post_login_redirect(current_user)
    error = None
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        remember = bool(request.form.get('remember'))
        user = User.query.filter(
            (User.username == username) | (User.email == username),
            User.user_type == 'staff'
        ).first()
        if user and user.check_password(password):
            if not user.is_active:
                error = 'Your account has been deactivated. Contact admin.'
            else:
                user.last_login = datetime.utcnow()
                db.session.commit()
                login_user(user, remember=remember)
                return _post_login_redirect(user)
        else:
            error = 'Invalid username or password.'
    return render_template('auth/staff_login.html', error=error)


# ─── Client Login ────────────────────────────────────────────────────────────

@auth_bp.route('/client-login', methods=['GET', 'POST'])
def client_login():
    if current_user.is_authenticated:
        return _post_login_redirect(current_user)
    error = None
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        remember = bool(request.form.get('remember'))
        user = User.query.filter(
            (User.username == username) | (User.email == username),
            User.user_type == 'client'
        ).first()
        if user and user.check_password(password):
            if not user.is_active:
                error = 'Your account has been deactivated. Contact admin.'
            else:
                user.last_login = datetime.utcnow()
                db.session.commit()
                login_user(user, remember=remember)
                return redirect(url_for('client_portal.dashboard'))
        else:
            error = 'Invalid credentials.'
    return render_template('auth/client_login.html', error=error)


# ─── Logout ──────────────────────────────────────────────────────────────────

@auth_bp.route('/logout')
@login_required
def logout():
    was_client = current_user.user_type == 'client'
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('auth.client_login') if was_client else url_for('auth.staff_login'))


# ─── Change Password ─────────────────────────────────────────────────────────

@auth_bp.route('/change-password', methods=['GET', 'POST'])
@login_required
def change_password():
    if request.method == 'POST':
        current_pw = request.form.get('current_password', '')
        new_pw = request.form.get('new_password', '')
        confirm_pw = request.form.get('confirm_password', '')
        if not current_user.check_password(current_pw):
            flash('Current password is incorrect.', 'danger')
        elif new_pw != confirm_pw:
            flash('New passwords do not match.', 'danger')
        elif len(new_pw) < 6:
            flash('Password must be at least 6 characters.', 'danger')
        else:
            current_user.set_password(new_pw)
            db.session.commit()
            flash('Password updated successfully.', 'success')
            return _post_login_redirect(current_user)
    tmpl = 'client_portal/change_password.html' if current_user.user_type == 'client' else 'auth/change_password.html'
    return render_template(tmpl)


# ─── Helper ──────────────────────────────────────────────────────────────────

def _post_login_redirect(user):
    if user.user_type == 'client':
        return redirect(url_for('client_portal.dashboard'))
    if user.role == 'employee':
        return redirect(url_for('self_service.dashboard'))
    return redirect(url_for('dashboard.index'))
