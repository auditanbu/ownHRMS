from datetime import date
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import current_user
from app.models import Employee, Department, Role, Company
from app.utils.decorators import staff_required, hr_required, manager_or_above
from app import db

employees_bp = Blueprint('employees', __name__, url_prefix='/employees')


def _next_employee_id():
    last = Employee.query.order_by(Employee.id.desc()).first()
    return f'EMP{((last.id + 1) if last else 1):04d}'


def _scoped_employee_query():
    """Filter employees to the current user's company if not super_admin."""
    q = Employee.query
    if not current_user.is_super_admin and current_user.company_id:
        q = q.filter_by(company_id=current_user.company_id)
    return q


@employees_bp.route('/')
@manager_or_above
def index():
    search = request.args.get('search', '').strip()
    dept_id = request.args.get('department', type=int)
    company_id = request.args.get('company_id', type=int)
    status = request.args.get('status', 'active')

    q = _scoped_employee_query()
    if search:
        q = q.filter(db.or_(
            Employee.first_name.ilike(f'%{search}%'),
            Employee.last_name.ilike(f'%{search}%'),
            Employee.employee_id.ilike(f'%{search}%'),
            Employee.email.ilike(f'%{search}%'),
        ))
    if dept_id:
        q = q.filter_by(department_id=dept_id)
    if company_id and current_user.is_super_admin:
        q = q.filter_by(company_id=company_id)
    if status:
        q = q.filter_by(status=status)

    employees = q.order_by(Employee.first_name).all()
    departments = Department.query.order_by(Department.name).all()
    companies = Company.query.filter_by(status='active').order_by(Company.name).all() if current_user.is_super_admin else []

    return render_template('employees/index.html', employees=employees,
                           departments=departments, companies=companies,
                           search=search, dept_id=dept_id,
                           company_id=company_id, status=status)


@employees_bp.route('/new', methods=['GET', 'POST'])
@hr_required
def new():
    departments = Department.query.order_by(Department.name).all()
    roles = Role.query.order_by(Role.name).all()
    companies = Company.query.filter_by(status='active').order_by(Company.name).all()
    if request.method == 'POST':
        company_id = request.form.get('company_id', type=int)
        if not current_user.is_super_admin:
            company_id = current_user.company_id
        emp = Employee(
            employee_id=_next_employee_id(),
            first_name=request.form['first_name'].strip(),
            last_name=request.form['last_name'].strip(),
            email=request.form['email'].strip(),
            phone=request.form.get('phone', '').strip(),
            gender=request.form.get('gender'),
            address=request.form.get('address', '').strip(),
            salary=float(request.form.get('salary') or 0),
            department_id=request.form.get('department_id', type=int),
            role_id=request.form.get('role_id', type=int),
            company_id=company_id,
            status=request.form.get('status', 'active'),
        )
        dob_str = request.form.get('date_of_birth')
        if dob_str:
            emp.date_of_birth = date.fromisoformat(dob_str)
        joined_str = request.form.get('date_joined')
        emp.date_joined = date.fromisoformat(joined_str) if joined_str else date.today()
        try:
            db.session.add(emp)
            db.session.commit()
            flash(f'Employee {emp.full_name} added.', 'success')
            return redirect(url_for('employees.detail', id=emp.id))
        except Exception as e:
            db.session.rollback()
            flash(f'Error: {e}', 'danger')
    return render_template('employees/form.html', employee=None,
                           departments=departments, roles=roles, companies=companies)


@employees_bp.route('/<int:id>')
@manager_or_above
def detail(id):
    emp = Employee.query.get_or_404(id)
    if not current_user.has_company_access(emp.company_id):
        flash('Access denied.', 'danger')
        return redirect(url_for('employees.index'))
    recent_attendance = emp.attendances.order_by(db.desc('date')).limit(10).all()
    recent_leaves = emp.leave_requests.order_by(db.desc('applied_on')).limit(5).all()
    return render_template('employees/detail.html', employee=emp,
                           recent_attendance=recent_attendance,
                           recent_leaves=recent_leaves)


@employees_bp.route('/<int:id>/edit', methods=['GET', 'POST'])
@hr_required
def edit(id):
    emp = Employee.query.get_or_404(id)
    if not current_user.has_company_access(emp.company_id):
        flash('Access denied.', 'danger')
        return redirect(url_for('employees.index'))
    departments = Department.query.order_by(Department.name).all()
    roles = Role.query.order_by(Role.name).all()
    companies = Company.query.filter_by(status='active').order_by(Company.name).all()
    if request.method == 'POST':
        emp.first_name = request.form['first_name'].strip()
        emp.last_name = request.form['last_name'].strip()
        emp.email = request.form['email'].strip()
        emp.phone = request.form.get('phone', '').strip()
        emp.gender = request.form.get('gender')
        emp.address = request.form.get('address', '').strip()
        emp.salary = float(request.form.get('salary') or 0)
        emp.department_id = request.form.get('department_id', type=int)
        emp.role_id = request.form.get('role_id', type=int)
        emp.status = request.form.get('status', 'active')
        if current_user.is_super_admin:
            emp.company_id = request.form.get('company_id', type=int)
        dob_str = request.form.get('date_of_birth')
        if dob_str:
            emp.date_of_birth = date.fromisoformat(dob_str)
        joined_str = request.form.get('date_joined')
        if joined_str:
            emp.date_joined = date.fromisoformat(joined_str)
        try:
            db.session.commit()
            flash('Employee updated.', 'success')
            return redirect(url_for('employees.detail', id=emp.id))
        except Exception as e:
            db.session.rollback()
            flash(f'Error: {e}', 'danger')
    return render_template('employees/form.html', employee=emp,
                           departments=departments, roles=roles, companies=companies)


@employees_bp.route('/<int:id>/delete', methods=['POST'])
@hr_required
def delete(id):
    emp = Employee.query.get_or_404(id)
    if not current_user.has_company_access(emp.company_id):
        flash('Access denied.', 'danger')
        return redirect(url_for('employees.index'))
    name = emp.full_name
    db.session.delete(emp)
    db.session.commit()
    flash(f'Employee {name} removed.', 'success')
    return redirect(url_for('employees.index'))


@employees_bp.route('/departments')
@hr_required
def departments():
    if current_user.is_super_admin:
        depts = Department.query.order_by(Department.name).all()
    else:
        depts = Department.query.filter(
            db.or_(Department.company_id == current_user.company_id,
                   Department.company_id == None)
        ).order_by(Department.name).all()
    companies = Company.query.filter_by(status='active').order_by(Company.name).all()
    return render_template('employees/departments.html', departments=depts, companies=companies)


@employees_bp.route('/departments/new', methods=['POST'])
@hr_required
def new_department():
    name = request.form.get('name', '').strip()
    company_id = request.form.get('company_id', type=int) or current_user.company_id
    if name:
        db.session.add(Department(name=name, company_id=company_id))
        db.session.commit()
        flash(f'Department "{name}" created.', 'success')
    return redirect(url_for('employees.departments'))


@employees_bp.route('/departments/<int:id>/delete', methods=['POST'])
@hr_required
def delete_department(id):
    d = Department.query.get_or_404(id)
    if d.employees.count() > 0:
        flash('Cannot delete department with employees.', 'danger')
    else:
        db.session.delete(d)
        db.session.commit()
        flash(f'Department "{d.name}" deleted.', 'success')
    return redirect(url_for('employees.departments'))
