from flask import Blueprint, render_template, redirect, url_for, flash, request
from app.models import User, Company, Employee, Client
from app.utils.decorators import role_required
from app import db

users_bp = Blueprint('users', __name__, url_prefix='/users')

STAFF_ROLES = [
    ('super_admin', 'Super Admin'),
    ('hr_manager', 'HR Manager'),
    ('manager', 'Manager'),
    ('employee', 'Employee (Self-Service)'),
]


@users_bp.route('/')
@role_required('super_admin')
def index():
    role_filter = request.args.get('role', '')
    utype_filter = request.args.get('user_type', '')
    q = User.query
    if role_filter:
        q = q.filter_by(role=role_filter)
    if utype_filter:
        q = q.filter_by(user_type=utype_filter)
    users = q.order_by(User.full_name).all()
    companies = Company.query.order_by(Company.name).all()
    return render_template('users/index.html', users=users,
                           companies=companies, staff_roles=STAFF_ROLES,
                           role_filter=role_filter, utype_filter=utype_filter)


@users_bp.route('/new', methods=['GET', 'POST'])
@role_required('super_admin')
def new():
    companies = Company.query.filter_by(status='active').order_by(Company.name).all()
    employees = Employee.query.filter_by(status='active').order_by(Employee.first_name).all()
    if request.method == 'POST':
        user_type = request.form.get('user_type', 'staff')
        role = request.form.get('role', 'employee')
        username = request.form['username'].strip()
        email = request.form['email'].strip()
        full_name = request.form['full_name'].strip()
        password = request.form['password']
        company_id = request.form.get('company_id', type=int)
        employee_id = request.form.get('employee_id', type=int) or None

        if User.query.filter_by(username=username).first():
            flash('Username already taken.', 'danger')
        elif User.query.filter_by(email=email).first():
            flash('Email already registered.', 'danger')
        elif len(password) < 6:
            flash('Password must be at least 6 characters.', 'danger')
        else:
            u = User(
                username=username, email=email, full_name=full_name,
                user_type=user_type, role=role,
                company_id=company_id, employee_id=employee_id,
            )
            u.set_password(password)
            db.session.add(u)
            db.session.flush()

            # If client user → create Client record
            if user_type == 'client' and company_id:
                cli = Client(
                    user_id=u.id,
                    company_id=company_id,
                    contact_name=full_name,
                    position=request.form.get('position', '').strip(),
                    phone=request.form.get('phone', '').strip(),
                    notes=request.form.get('notes', '').strip(),
                )
                db.session.add(cli)

            db.session.commit()
            flash(f'User "{username}" created.', 'success')
            return redirect(url_for('users.index'))
    return render_template('users/form.html', user=None, companies=companies,
                           employees=employees, staff_roles=STAFF_ROLES)


@users_bp.route('/<int:id>/edit', methods=['GET', 'POST'])
@role_required('super_admin')
def edit(id):
    u = User.query.get_or_404(id)
    companies = Company.query.filter_by(status='active').order_by(Company.name).all()
    employees = Employee.query.filter_by(status='active').order_by(Employee.first_name).all()
    if request.method == 'POST':
        u.full_name = request.form['full_name'].strip()
        u.email = request.form['email'].strip()
        u.user_type = request.form.get('user_type', 'staff')
        u.role = request.form.get('role', 'employee')
        u.company_id = request.form.get('company_id', type=int)
        u.employee_id = request.form.get('employee_id', type=int) or None
        u.is_active = bool(request.form.get('is_active'))
        new_pw = request.form.get('password', '').strip()
        if new_pw:
            if len(new_pw) < 6:
                flash('Password must be at least 6 characters.', 'danger')
                return render_template('users/form.html', user=u, companies=companies,
                                       employees=employees, staff_roles=STAFF_ROLES)
            u.set_password(new_pw)

        # Sync client record
        if u.user_type == 'client':
            cli = Client.query.filter_by(user_id=u.id).first()
            if cli:
                cli.company_id = u.company_id
                cli.contact_name = u.full_name
                cli.position = request.form.get('position', '').strip()
                cli.phone = request.form.get('phone', '').strip()
                cli.notes = request.form.get('notes', '').strip()
            elif u.company_id:
                db.session.add(Client(
                    user_id=u.id, company_id=u.company_id,
                    contact_name=u.full_name,
                    position=request.form.get('position', '').strip(),
                    phone=request.form.get('phone', '').strip(),
                    notes=request.form.get('notes', '').strip(),
                ))
        db.session.commit()
        flash('User updated.', 'success')
        return redirect(url_for('users.index'))
    cli = Client.query.filter_by(user_id=u.id).first()
    return render_template('users/form.html', user=u, companies=companies,
                           employees=employees, staff_roles=STAFF_ROLES, client=cli)


@users_bp.route('/<int:id>/toggle', methods=['POST'])
@role_required('super_admin')
def toggle_active(id):
    u = User.query.get_or_404(id)
    u.is_active = not u.is_active
    db.session.commit()
    status = 'activated' if u.is_active else 'deactivated'
    flash(f'User {u.username} {status}.', 'success')
    return redirect(url_for('users.index'))


@users_bp.route('/<int:id>/delete', methods=['POST'])
@role_required('super_admin')
def delete(id):
    u = User.query.get_or_404(id)
    if u.role == 'super_admin':
        flash('Cannot delete super admin account.', 'danger')
        return redirect(url_for('users.index'))
    db.session.delete(u)
    db.session.commit()
    flash('User deleted.', 'success')
    return redirect(url_for('users.index'))
