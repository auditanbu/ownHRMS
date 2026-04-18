from datetime import datetime, date
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import current_user
from app.utils.decorators import hr_required, manager_or_above
from app.models import LeaveRequest, LeaveType, Employee
from app import db

leave_bp = Blueprint('leave', __name__, url_prefix='/leave')


def _seed_leave_types():
    defaults = [
        ('Annual Leave', 15),
        ('Sick Leave', 10),
        ('Maternity Leave', 90),
        ('Paternity Leave', 5),
        ('Unpaid Leave', 0),
    ]
    for name, days in defaults:
        if not LeaveType.query.filter_by(name=name).first():
            db.session.add(LeaveType(name=name, days_allowed=days))
    db.session.commit()


@leave_bp.route('/')
@manager_or_above
def index():
    _seed_leave_types()
    status = request.args.get('status', '')
    emp_id = request.args.get('employee_id', type=int)

    q = LeaveRequest.query.join(Employee)
    if not current_user.is_super_admin and current_user.company_id:
        q = q.filter(Employee.company_id == current_user.company_id)
    if status:
        q = q.filter(LeaveRequest.status == status)
    if emp_id:
        q = q.filter(LeaveRequest.employee_id == emp_id)

    requests = q.order_by(LeaveRequest.applied_on.desc()).all()
    emp_q = Employee.query.filter_by(status='active')
    if not current_user.is_super_admin and current_user.company_id:
        emp_q = emp_q.filter_by(company_id=current_user.company_id)
    employees = emp_q.order_by(Employee.first_name).all()
    leave_types = LeaveType.query.all()

    return render_template('leave/index.html', requests=requests,
                           employees=employees, leave_types=leave_types,
                           status=status, emp_id=emp_id)


@leave_bp.route('/new', methods=['GET', 'POST'])
@hr_required
def new():
    _seed_leave_types()
    employees = Employee.query.filter_by(status='active').order_by(Employee.first_name).all()
    leave_types = LeaveType.query.all()

    if request.method == 'POST':
        emp_id = request.form.get('employee_id', type=int)
        lt_id = request.form.get('leave_type_id', type=int)
        start = date.fromisoformat(request.form['start_date'])
        end = date.fromisoformat(request.form['end_date'])
        reason = request.form.get('reason', '').strip()

        if end < start:
            flash('End date must be after start date.', 'danger')
        else:
            lr = LeaveRequest(
                employee_id=emp_id,
                leave_type_id=lt_id,
                start_date=start,
                end_date=end,
                reason=reason,
            )
            db.session.add(lr)
            db.session.commit()
            flash('Leave request submitted.', 'success')
            return redirect(url_for('leave.index'))

    return render_template('leave/form.html', employees=employees, leave_types=leave_types)


@leave_bp.route('/<int:id>/review', methods=['POST'])
@manager_or_above
def review(id):
    lr = LeaveRequest.query.get_or_404(id)
    action = request.form.get('action')
    note = request.form.get('review_note', '').strip()

    if action in ('approved', 'rejected'):
        lr.status = action
        lr.reviewed_by = current_user.id
        lr.reviewed_on = datetime.utcnow()
        lr.review_note = note
        db.session.commit()
        flash(f'Leave request {action}.', 'success')
    return redirect(url_for('leave.index'))


@leave_bp.route('/<int:id>/delete', methods=['POST'])
@hr_required
def delete(id):
    lr = LeaveRequest.query.get_or_404(id)
    db.session.delete(lr)
    db.session.commit()
    flash('Leave request deleted.', 'success')
    return redirect(url_for('leave.index'))


@leave_bp.route('/types')
@hr_required
def types():
    _seed_leave_types()
    leave_types = LeaveType.query.all()
    return render_template('leave/types.html', leave_types=leave_types)


@leave_bp.route('/types/new', methods=['POST'])
@hr_required
def new_type():
    name = request.form.get('name', '').strip()
    days = request.form.get('days_allowed', 0, type=int)
    if name:
        lt = LeaveType(name=name, days_allowed=days)
        db.session.add(lt)
        db.session.commit()
        flash(f'Leave type "{name}" created.', 'success')
    return redirect(url_for('leave.types'))
