from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import current_user
from app.models import Company, Employee, Client, Department
from app.utils.decorators import role_required
from app import db

companies_bp = Blueprint('companies', __name__, url_prefix='/companies')


@companies_bp.route('/')
@role_required('super_admin')
def index():
    companies = Company.query.order_by(Company.name).all()
    return render_template('companies/index.html', companies=companies)


@companies_bp.route('/new', methods=['GET', 'POST'])
@role_required('super_admin')
def new():
    if request.method == 'POST':
        co = Company(
            name=request.form['name'].strip(),
            industry=request.form.get('industry', '').strip(),
            registration_no=request.form.get('registration_no', '').strip(),
            tax_id=request.form.get('tax_id', '').strip(),
            email=request.form.get('email', '').strip(),
            phone=request.form.get('phone', '').strip(),
            address=request.form.get('address', '').strip(),
            website=request.form.get('website', '').strip(),
            status=request.form.get('status', 'active'),
            notes=request.form.get('notes', '').strip(),
        )
        try:
            db.session.add(co)
            db.session.commit()
            flash(f'Company "{co.name}" created.', 'success')
            return redirect(url_for('companies.detail', id=co.id))
        except Exception as e:
            db.session.rollback()
            flash(f'Error: {e}', 'danger')
    return render_template('companies/form.html', company=None)


@companies_bp.route('/<int:id>')
@role_required('super_admin', 'hr_manager')
def detail(id):
    co = Company.query.get_or_404(id)
    if not current_user.is_super_admin and not current_user.has_company_access(id):
        flash('Access denied.', 'danger')
        return redirect(url_for('companies.index'))
    employees = co.employees.order_by(Employee.first_name).all()
    clients = co.clients.all()
    depts = co.departments.all()
    emp_count_active = co.employees.filter_by(status='active').count()
    return render_template('companies/detail.html', company=co, employees=employees,
                           clients=clients, departments=depts,
                           emp_count_active=emp_count_active)


@companies_bp.route('/<int:id>/edit', methods=['GET', 'POST'])
@role_required('super_admin')
def edit(id):
    co = Company.query.get_or_404(id)
    if request.method == 'POST':
        co.name = request.form['name'].strip()
        co.industry = request.form.get('industry', '').strip()
        co.registration_no = request.form.get('registration_no', '').strip()
        co.tax_id = request.form.get('tax_id', '').strip()
        co.email = request.form.get('email', '').strip()
        co.phone = request.form.get('phone', '').strip()
        co.address = request.form.get('address', '').strip()
        co.website = request.form.get('website', '').strip()
        co.status = request.form.get('status', 'active')
        co.notes = request.form.get('notes', '').strip()
        try:
            db.session.commit()
            flash('Company updated.', 'success')
            return redirect(url_for('companies.detail', id=co.id))
        except Exception as e:
            db.session.rollback()
            flash(f'Error: {e}', 'danger')
    return render_template('companies/form.html', company=co)


@companies_bp.route('/<int:id>/delete', methods=['POST'])
@role_required('super_admin')
def delete(id):
    co = Company.query.get_or_404(id)
    if co.employees.count() > 0 or co.clients.count() > 0:
        flash('Cannot delete company that has employees or clients.', 'danger')
        return redirect(url_for('companies.detail', id=id))
    name = co.name
    db.session.delete(co)
    db.session.commit()
    flash(f'Company "{name}" deleted.', 'success')
    return redirect(url_for('companies.index'))
