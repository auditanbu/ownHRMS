from datetime import date, timedelta
from flask import Blueprint, render_template
from flask_login import login_required, current_user
from app.models import Employee, Attendance, LeaveRequest, PayrollRecord, Company
from app import db
from sqlalchemy import func

dashboard_bp = Blueprint('dashboard', __name__)


@dashboard_bp.route('/')
@login_required
def index():
    # Redirect employees/clients to their own portals
    if current_user.user_type == 'client':
        from flask import redirect, url_for
        return redirect(url_for('client_portal.dashboard'))
    if current_user.role == 'employee':
        from flask import redirect, url_for
        return redirect(url_for('self_service.dashboard'))

    today = date.today()

    # Scope queries to company if applicable
    def emp_q():
        q = Employee.query
        if not current_user.is_super_admin and current_user.company_id:
            q = q.filter_by(company_id=current_user.company_id)
        return q

    total_employees = emp_q().filter_by(status='active').count()

    # Today attendance
    att_q = db.session.query(Attendance).join(Employee)
    if not current_user.is_super_admin and current_user.company_id:
        att_q = att_q.filter(Employee.company_id == current_user.company_id)

    present_today = att_q.filter(Attendance.date == today, Attendance.status == 'present').count()
    late_today = att_q.filter(Attendance.date == today, Attendance.status == 'late').count()
    absent_today = max(total_employees - present_today - late_today, 0)

    # Pending leaves
    leave_q = db.session.query(LeaveRequest).join(Employee)
    if not current_user.is_super_admin and current_user.company_id:
        leave_q = leave_q.filter(Employee.company_id == current_user.company_id)
    pending_leaves = leave_q.filter(LeaveRequest.status == 'pending').count()

    # Payroll total
    pr_q = db.session.query(func.sum(PayrollRecord.net_salary)).join(Employee)
    if not current_user.is_super_admin and current_user.company_id:
        pr_q = pr_q.filter(Employee.company_id == current_user.company_id)
    payroll_total = pr_q.filter(
        PayrollRecord.month == today.month, PayrollRecord.year == today.year
    ).scalar() or 0

    # Recent pending leave requests
    rlq = db.session.query(LeaveRequest).join(Employee)
    if not current_user.is_super_admin and current_user.company_id:
        rlq = rlq.filter(Employee.company_id == current_user.company_id)
    recent_leaves = rlq.filter(LeaveRequest.status == 'pending').order_by(
        LeaveRequest.applied_on.desc()).limit(5).all()

    # 7-day attendance trend
    trend = []
    for i in range(6, -1, -1):
        d = today - timedelta(days=i)
        q2 = att_q.filter(Attendance.date == d, Attendance.status == 'present')
        trend.append({'date': d.strftime('%b %d'), 'count': q2.count()})

    # Company count (super admin)
    company_count = Company.query.count() if current_user.is_super_admin else None

    return render_template(
        'dashboard/index.html',
        total_employees=total_employees,
        present_today=present_today,
        late_today=late_today,
        absent_today=absent_today,
        pending_leaves=pending_leaves,
        payroll_total=payroll_total,
        recent_leaves=recent_leaves,
        trend=trend,
        today=today,
        company_count=company_count,
    )
