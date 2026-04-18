from datetime import date, datetime, time
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import current_user
from app.models import Attendance, Employee
from app.utils.decorators import manager_or_above, hr_required
from app import db

attendance_bp = Blueprint('attendance', __name__, url_prefix='/attendance')


@attendance_bp.route('/')
@hr_required
def index():
    selected_date = request.args.get('date', date.today().isoformat())
    try:
        selected_date = date.fromisoformat(selected_date)
    except ValueError:
        selected_date = date.today()

    dept_id = request.args.get('department', type=int)

    emp_q = Employee.query.filter_by(status='active')
    if not current_user.is_super_admin and current_user.company_id:
        emp_q = emp_q.filter_by(company_id=current_user.company_id)
    if dept_id:
        emp_q = emp_q.filter_by(department_id=dept_id)
    employees = emp_q.order_by(Employee.first_name).all()

    records = {
        r.employee_id: r
        for r in Attendance.query.filter_by(date=selected_date).all()
    }

    from app.models import Department
    departments = Department.query.order_by(Department.name).all()

    return render_template('attendance/index.html',
                           employees=employees, records=records,
                           selected_date=selected_date,
                           departments=departments, dept_id=dept_id)


@attendance_bp.route('/mark', methods=['POST'])
@hr_required
def mark():
    selected_date_str = request.form.get('date', date.today().isoformat())
    selected_date = date.fromisoformat(selected_date_str)

    employee_ids = request.form.getlist('employee_ids')
    for emp_id in employee_ids:
        emp_id = int(emp_id)
        status = request.form.get(f'status_{emp_id}', 'absent')
        check_in_str = request.form.get(f'check_in_{emp_id}', '').strip()
        check_out_str = request.form.get(f'check_out_{emp_id}', '').strip()
        notes = request.form.get(f'notes_{emp_id}', '').strip()

        record = Attendance.query.filter_by(employee_id=emp_id, date=selected_date).first()
        if not record:
            record = Attendance(employee_id=emp_id, date=selected_date)
            db.session.add(record)

        record.status = status
        record.notes = notes
        if check_in_str:
            try:
                h, m = check_in_str.split(':')
                record.check_in = time(int(h), int(m))
            except Exception:
                record.check_in = None
        if check_out_str:
            try:
                h, m = check_out_str.split(':')
                record.check_out = time(int(h), int(m))
            except Exception:
                record.check_out = None

    db.session.commit()
    flash(f'Attendance for {selected_date.strftime("%B %d, %Y")} saved.', 'success')
    return redirect(url_for('attendance.index', date=selected_date_str))


@attendance_bp.route('/report')
@manager_or_above
def report():
    today = date.today()
    month = request.args.get('month', today.month, type=int)
    year = request.args.get('year', today.year, type=int)
    emp_id = request.args.get('employee_id', type=int)

    emp_filter = Employee.query.filter_by(status='active')
    if not current_user.is_super_admin and current_user.company_id:
        emp_filter = emp_filter.filter_by(company_id=current_user.company_id)

    q = Attendance.query.join(Employee).filter(
        db.extract('month', Attendance.date) == month,
        db.extract('year', Attendance.date) == year,
    )
    if not current_user.is_super_admin and current_user.company_id:
        q = q.filter(Employee.company_id == current_user.company_id)
    if emp_id:
        q = q.filter(Attendance.employee_id == emp_id)

    records = q.order_by(Attendance.date, Attendance.employee_id).all()
    employees = emp_filter.order_by(Employee.first_name).all()

    summary = {}
    for r in records:
        s = summary.setdefault(r.employee_id, {'present': 0, 'absent': 0, 'late': 0, 'half-day': 0})
        s[r.status] = s.get(r.status, 0) + 1

    return render_template('attendance/report.html',
                           records=records, employees=employees,
                           summary=summary, month=month, year=year,
                           selected_emp=emp_id)
