from datetime import date, timedelta
from flask import Blueprint, render_template
from flask_login import login_required
from app.models import Employee, Attendance, LeaveRequest, PayrollRecord, Department
from app import db
from sqlalchemy import func

dashboard_bp = Blueprint('dashboard', __name__)


@dashboard_bp.route('/')
@login_required
def index():
    today = date.today()
    total_employees = Employee.query.filter_by(status='active').count()

    present_today = Attendance.query.filter_by(date=today, status='present').count()
    late_today = Attendance.query.filter_by(date=today, status='late').count()
    absent_today = total_employees - present_today - late_today

    pending_leaves = LeaveRequest.query.filter_by(status='pending').count()

    payroll_total = db.session.query(func.sum(PayrollRecord.net_salary)).filter_by(
        month=today.month, year=today.year
    ).scalar() or 0

    recent_leaves = (
        LeaveRequest.query
        .filter_by(status='pending')
        .order_by(LeaveRequest.applied_on.desc())
        .limit(5)
        .all()
    )

    trend = []
    for i in range(6, -1, -1):
        d = today - timedelta(days=i)
        count = Attendance.query.filter_by(date=d, status='present').count()
        trend.append({'date': d.strftime('%b %d'), 'count': count})

    return render_template(
        'dashboard/index.html',
        total_employees=total_employees,
        present_today=present_today,
        late_today=late_today,
        absent_today=max(absent_today, 0),
        pending_leaves=pending_leaves,
        payroll_total=payroll_total,
        recent_leaves=recent_leaves,
        trend=trend,
        today=today,
    )
