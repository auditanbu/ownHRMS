from datetime import date
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import current_user
from flask_login import login_required
from app.utils.decorators import hr_required
from app.models import PayrollRecord, Employee
from app import db

payroll_bp = Blueprint('payroll', __name__, url_prefix='/payroll')


@payroll_bp.route('/')
@hr_required
def index():
    today = date.today()
    month = request.args.get('month', today.month, type=int)
    year = request.args.get('year', today.year, type=int)
    status = request.args.get('status', '')

    q = PayrollRecord.query.filter_by(month=month, year=year)
    if status:
        q = q.filter_by(status=status)

    records = q.order_by(PayrollRecord.employee_id).all()
    total_net = sum(float(r.net_salary) for r in records)

    return render_template('payroll/index.html', records=records,
                           month=month, year=year, total_net=total_net,
                           status=status)


@payroll_bp.route('/generate', methods=['POST'])
@hr_required
def generate():
    month = request.form.get('month', type=int)
    year = request.form.get('year', type=int)

    emp_q = Employee.query.filter_by(status='active')
    if not current_user.is_super_admin and current_user.company_id:
        emp_q = emp_q.filter_by(company_id=current_user.company_id)
    employees = emp_q.all()
    created = 0
    for emp in employees:
        existing = PayrollRecord.query.filter_by(
            employee_id=emp.id, month=month, year=year).first()
        if not existing:
            basic = float(emp.salary or 0)
            allowances = round(basic * 0.10, 2)
            tax = round(basic * 0.15, 2)
            net = round(basic + allowances - tax, 2)
            rec = PayrollRecord(
                employee_id=emp.id,
                month=month,
                year=year,
                basic_salary=basic,
                allowances=allowances,
                deductions=0,
                tax=tax,
                net_salary=net,
                status='draft',
            )
            db.session.add(rec)
            created += 1
    db.session.commit()
    flash(f'Generated payroll for {created} employee(s).', 'success')
    return redirect(url_for('payroll.index', month=month, year=year))


@payroll_bp.route('/<int:id>/edit', methods=['GET', 'POST'])
@hr_required
def edit(id):
    record = PayrollRecord.query.get_or_404(id)
    if request.method == 'POST':
        record.basic_salary = float(request.form.get('basic_salary') or 0)
        record.allowances = float(request.form.get('allowances') or 0)
        record.deductions = float(request.form.get('deductions') or 0)
        record.tax = float(request.form.get('tax') or 0)
        record.net_salary = record.basic_salary + record.allowances - record.deductions - record.tax
        record.notes = request.form.get('notes', '').strip()
        db.session.commit()
        flash('Payroll record updated.', 'success')
        return redirect(url_for('payroll.index', month=record.month, year=record.year))
    return render_template('payroll/edit.html', record=record)


@payroll_bp.route('/bulk-action', methods=['POST'])
@hr_required
def bulk_action():
    action = request.form.get('action')
    month = request.form.get('month', type=int)
    year = request.form.get('year', type=int)
    record_ids = request.form.getlist('record_ids', type=int)

    if not record_ids:
        flash('No records selected.', 'warning')
        return redirect(url_for('payroll.index', month=month, year=year))

    new_status = {'process': 'processed', 'pay': 'paid'}.get(action)
    if new_status:
        PayrollRecord.query.filter(
            PayrollRecord.id.in_(record_ids)
        ).update({'status': new_status}, synchronize_session=False)
        db.session.commit()
        flash(f'{len(record_ids)} record(s) marked as {new_status}.', 'success')
    return redirect(url_for('payroll.index', month=month, year=year))


@payroll_bp.route('/<int:id>/slip')
@login_required
def slip(id):
    record = PayrollRecord.query.get_or_404(id)
    # Employees can only see their own slip
    if current_user.role == 'employee':
        if not current_user.employee_id or current_user.employee_id != record.employee_id:
            from flask import abort
            abort(403)
    return render_template('payroll/slip.html', record=record)
