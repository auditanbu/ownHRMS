from functools import wraps
from flask import abort, redirect, url_for, flash
from flask_login import current_user


def staff_required(f):
    """Allow only authenticated staff users."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for('auth.staff_login'))
        if current_user.user_type != 'staff':
            abort(403)
        if not current_user.is_active:
            flash('Your account is inactive. Contact admin.', 'danger')
            return redirect(url_for('auth.staff_login'))
        return f(*args, **kwargs)
    return decorated


def client_required(f):
    """Allow only authenticated client users."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for('auth.client_login'))
        if current_user.user_type != 'client':
            abort(403)
        if not current_user.is_active:
            flash('Your account is inactive. Contact admin.', 'danger')
            return redirect(url_for('auth.client_login'))
        return f(*args, **kwargs)
    return decorated


def role_required(*roles):
    """Restrict to specific staff roles."""
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if not current_user.is_authenticated:
                return redirect(url_for('auth.staff_login'))
            if current_user.role not in roles:
                flash('You do not have permission to access this page.', 'danger')
                abort(403)
            return f(*args, **kwargs)
        return decorated
    return decorator


def hr_required(f):
    """Allow super_admin and hr_manager."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for('auth.staff_login'))
        if not current_user.can_manage_hr:
            flash('HR access required.', 'danger')
            abort(403)
        return f(*args, **kwargs)
    return decorated


def manager_or_above(f):
    """Allow manager, hr_manager, super_admin."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for('auth.staff_login'))
        if current_user.role not in ('super_admin', 'hr_manager', 'manager'):
            flash('Manager access required.', 'danger')
            abort(403)
        return f(*args, **kwargs)
    return decorated
