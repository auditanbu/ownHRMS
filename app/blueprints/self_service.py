from datetime import date, datetime, time
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import current_user
from app.models import Employee, Attendance, LeaveRequest, LeaveType, PayrollRecord
from app.utils.decorators import role_required
from app import db

self_service_bp = Blueprint('self_service', __name__, url_prefix='/me')


def _my_employee():
    """Return the Employee record linked to the current user, or None."""
    if current_user.employee_id:
        return Employee.query.get(current_user.employee_id)
    return None


@self_service_bp.route('/')
@role_required('employee', 'manager')
def dashboard():
    emp = _my_employee()
    if not emp:
        return render_template('self_service/no_profile.html')

    today = date.today()
    today_att = Attendance.query.filter_by(employee_id=emp.id, date=today).first()
    pending_leaves = emp.leave_requests.filter_by(status='pending').count()
    approved_this_month = (
        emp.leave_requests
        .filter_by(status='approved')
        .filter(
            db.extract('month', LeaveRequest.start_date) == today.month,
            db.extract('year', LeaveRequest.start_date) == today.year,
        ).count()
    )
    latest_payslip = (
        emp.payroll_records
        .order_by(PayrollRecord.year.desc(), PayrollRecord.month.desc())
        .first()
    )
    recent_attendance = emp.attendances.order_by(db.desc('date')).limit(7).all()

    return render_template('self_service/dashboard.html',
                           emp=emp, today_att=today_att,
                           pending_leaves=pending_leaves,
                           approved_this_month=approved_this_month,
                           latest_payslip=latest_payslip,
                           recent_attendance=recent_attendance,
                           today=today)


@self_service_bp.route('/profile')
@role_required('employee', 'manager')
def profile():
    emp = _my_employee()
    if not emp:
        return render_template('self_service/no_profile.html')
    return render_template('self_service/profile.html', emp=emp)


@self_service_bp.route('/attendance')
@role_required('employee', 'manager')
def attendance():
    emp = _my_employee()
    if not emp:
        return render_template('self_service/no_profile.html')
    today = date.today()
    month = request.args.get('month', today.month, type=int)
    year = request.args.get('year', today.year, type=int)
    records = (
        emp.attendances
        .filter(
            db.extract('month', Attendance.date) == month,
            db.extract('year', Attendance.date) == year,
        )
        .order_by(Attendance.date)
        .all()
    )
    summary = {'present': 0, 'late': 0, 'half-day': 0, 'absent': 0}
    for r in records:
        summary[r.status] = summary.get(r.status, 0) + 1
    return render_template('self_service/attendance.html',
                           emp=emp, records=records, summary=summary,
                           month=month, year=year)


@self_service_bp.route('/leaves')
@role_required('employee', 'manager')
def leaves():
    emp = _my_employee()
    if not emp:
        return render_template('self_service/no_profile.html')
    leave_types = LeaveType.query.all()
    requests = emp.leave_requests.order_by(LeaveRequest.applied_on.desc()).all()
    return render_template('self_service/leaves.html',
                           emp=emp, requests=requests, leave_types=leave_types)


@self_service_bp.route('/leaves/apply', methods=['POST'])
@role_required('employee', 'manager')
def apply_leave():
    emp = _my_employee()
    if not emp:
        flash('No employee profile linked.', 'danger')
        return redirect(url_for('self_service.leaves'))
    lt_id = request.form.get('leave_type_id', type=int)
    start = date.fromisoformat(request.form['start_date'])
    end = date.fromisoformat(request.form['end_date'])
    reason = request.form.get('reason', '').strip()
    if end < start:
        flash('End date must be after start date.', 'danger')
    else:
        lr = LeaveRequest(employee_id=emp.id, leave_type_id=lt_id,
                          start_date=start, end_date=end, reason=reason)
        db.session.add(lr)
        db.session.commit()
        flash('Leave request submitted.', 'success')
    return redirect(url_for('self_service.leaves'))


@self_service_bp.route('/payslips')
@role_required('employee', 'manager')
def payslips():
    emp = _my_employee()
    if not emp:
        return render_template('self_service/no_profile.html')
    records = emp.payroll_records.order_by(
        PayrollRecord.year.desc(), PayrollRecord.month.desc()).all()
    return render_template('self_service/payslips.html', emp=emp, records=records)
